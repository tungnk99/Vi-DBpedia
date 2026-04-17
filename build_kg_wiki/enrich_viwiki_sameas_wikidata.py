"""
Bổ sung owl:sameAs từ thực thể http://vi.dbpedia.org/resource/* tới Wikidata (QID)
bằng cách khớp bài vi.wikipedia.org tương ứng (schema.org trong Wikidata).

Đầu ra mặc định là tệp overlay nhỏ (chỉ các triple sameAs) để nạp cùng viwiki_extracted_100mb.ttl,
tránh phải đọc/ghi lại toàn bộ tệp ~100MB bằng rdflib.

Cần mạng và tuân thủ User-Agent Wikidata.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, unquote

import httpx

WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
USER_AGENT = "VI-DBPediaSameAsEnrich/1.0 (educational; https://www.wikidata.org/wiki/Wikidata:Data_access)"

VIWIKI_BASE = "https://vi.wikipedia.org/wiki/"
VI_DB_RESOURCE_PREFIX = "http://vi.dbpedia.org/resource/"
WD_ENTITY_PREFIX = "http://www.wikidata.org/entity/"

# Chỉ bắt chủ thể ở đầu dòng N-Triples/Turtle kiểu <uri> <p> <o> .
SUBJECT_LINE_RE = re.compile(
    r"^<http://vi\.dbpedia\.org/resource/([^>]+)>\s+<",
)


def sparql_post(query: str, accept: str = "application/sparql-results+json") -> str:
    headers = {"Accept": accept, "User-Agent": USER_AGENT}
    last_error: Exception | None = None
    for attempt in range(1, 6):
        try:
            with httpx.Client(timeout=120.0) as client:
                r = client.post(WIKIDATA_SPARQL, data={"query": query}, headers=headers)
                if r.status_code in (429, 502, 503, 504):
                    raise httpx.HTTPStatusError(
                        f"Retryable {r.status_code}", request=r.request, response=r
                    )
                r.raise_for_status()
                return r.text
        except Exception as e:
            last_error = e
            time.sleep(min(2 * attempt, 12))
    assert last_error is not None
    raise last_error


def viwiki_article_iris_for_resource(dbpedia_resource_uri: str, max_candidates: int = 2) -> list[str]:
    """
    Từ URI DBpedia VI, sinh một vài ứng viên URL bài vi.wikipedia (IRI HTTPS)
    để hỏi schema:about trong Wikidata.
    """
    if not dbpedia_resource_uri.startswith(VI_DB_RESOURCE_PREFIX):
        return []
    tail = dbpedia_resource_uri[len(VI_DB_RESOURCE_PREFIX) :]
    decoded = unquote(tail)
    slug_decoded = decoded.replace(" ", "_")
    slug_raw = tail.replace(" ", "_")

    candidates: list[str] = []
    for s in (slug_decoded, slug_raw):
        s = s.strip()
        if not s:
            continue
        iri = VIWIKI_BASE + quote(s, safe="%():!%")
        if iri not in candidates:
            candidates.append(iri)
        if len(candidates) >= max_candidates:
            break
    return candidates


def collect_unique_vi_resource_uris(ttl_path: Path, max_unique: int | None) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    with ttl_path.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            m = SUBJECT_LINE_RE.match(line)
            if not m:
                continue
            tail = m.group(1)
            uri = f"{VI_DB_RESOURCE_PREFIX}{tail}"
            if uri in seen:
                continue
            seen.add(uri)
            ordered.append(uri)
            if max_unique is not None and len(ordered) >= max_unique:
                break
    return ordered


def sparql_articles_to_wikidata(article_iris: list[str]) -> dict[str, str]:
    """Trả về map IRI bài vi.wikipedia -> IRI thực thể Wikidata."""
    if not article_iris:
        return {}
    values = " ".join(f"<{iri}>" for iri in article_iris)
    query = f"""
    PREFIX schema: <http://schema.org/>
    SELECT ?article ?item WHERE {{
      VALUES ?article {{ {values} }}
      ?article schema:about ?item .
    }}
    """
    raw = sparql_post(query.strip())
    rows = json.loads(raw).get("results", {}).get("bindings", [])
    out: dict[str, str] = {}
    for b in rows:
        art = b.get("article", {}).get("value", "")
        item = b.get("item", {}).get("value", "")
        if art and item and item.startswith(WD_ENTITY_PREFIX):
            out[art] = item
    return out


def write_overlay_ttl(path: Path, pairs: list[tuple[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        out.write("@prefix owl: <http://www.w3.org/2002/07/owl#> .\n\n")
        for db_uri, wd_uri in pairs:
            out.write(f"<{db_uri}> owl:sameAs <{wd_uri}> .\n")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Enrich vi.dbpedia.org resource URIs with owl:sameAs to Wikidata via vi.wikipedia sitelinks."
    )
    ap.add_argument(
        "--input",
        type=Path,
        default=Path("data_final/viwiki_extracted_100mb.ttl"),
        help="Tệp Turtle gốc (chỉ quét chủ thể vi.dbpedia.org/resource).",
    )
    ap.add_argument(
        "--output",
        type=Path,
        default=Path("data_final/viwiki_sameas_wikidata_overlay.ttl"),
        help="Tệp overlay chỉ chứa owl:sameAs (nạp cùng input trong Fuseki).",
    )
    ap.add_argument(
        "--resource-batch",
        type=int,
        default=18,
        help="Số thực thể vi.dbpedia xử lý mỗi vòng (trước khi gộp URL wiki).",
    )
    ap.add_argument(
        "--max-unique",
        type=int,
        default=None,
        help="Giới hạn số URI vi.dbpedia duy nhất (None = hết tệp; cảnh báo thời gian).",
    )
    ap.add_argument(
        "--sleep",
        type=float,
        default=0.55,
        help="Nghỉ giữa các truy vấn SPARQL (giây).",
    )
    ap.add_argument(
        "--candidates-per-resource",
        type=int,
        default=2,
        help="Số ứng viên URL vi.wikipedia mỗi resource.",
    )
    args = ap.parse_args()

    if not args.input.is_file():
        raise SystemExit(f"Input not found: {args.input}")

    print(f"[INFO] Scanning subjects from {args.input} ...")
    resources = collect_unique_vi_resource_uris(args.input, args.max_unique)
    print(f"[INFO] Unique vi.dbpedia.org resource URIs: {len(resources):,}")

    all_pairs: list[tuple[str, str]] = []
    linked_db_uri: set[str] = set()
    total_batches = (len(resources) + args.resource_batch - 1) // args.resource_batch

    for bi in range(total_batches):
        batch = resources[bi * args.resource_batch : (bi + 1) * args.resource_batch]
        art_to_dbs: dict[str, list[str]] = defaultdict(list)
        for db_uri in batch:
            if db_uri in linked_db_uri:
                continue
            for art in viwiki_article_iris_for_resource(
                db_uri, max_candidates=max(1, args.candidates_per_resource)
            ):
                art_to_dbs[art].append(db_uri)

        articles = sorted(art_to_dbs.keys())
        if not articles:
            continue
        print(f"[INFO] Batch {bi + 1}/{total_batches}: Wikidata lookup for {len(articles)} vi.wikipedia URLs ...")
        try:
            art_to_wd = sparql_articles_to_wikidata(articles)
        except Exception as e:
            print(f"[WARN] SPARQL batch {bi + 1} failed: {e}")
            time.sleep(2.0)
            continue

        for art in articles:
            wd = art_to_wd.get(art)
            if not wd:
                continue
            for db_uri in art_to_dbs[art]:
                if db_uri in linked_db_uri:
                    continue
                linked_db_uri.add(db_uri)
                all_pairs.append((db_uri, wd))

        time.sleep(args.sleep)

    print(f"[INFO] Writing {len(all_pairs):,} owl:sameAs triples -> {args.output}")
    write_overlay_ttl(args.output, all_pairs)
    print("[INFO] Done.")


if __name__ == "__main__":
    main()
