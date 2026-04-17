"""
Build Wikidata subset and DBpedia-like clone (Wikidata-first).

Outputs:
- raw subset ttl (wdt-centric)
- clone ttl (dbo-centric, rdf:type + mapped properties + labels/comments)
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_VIETNAM_CORE_JSON = SCRIPT_DIR / "seeds" / "vietnam_core_wikidata.json"
from typing import Iterable
from urllib.parse import quote, unquote

import httpx
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
USER_AGENT = "VI-DBPediaCloneBuilder/1.0 (educational; https://www.wikidata.org/wiki/Wikidata:Data_access)"

WD = "http://www.wikidata.org/entity/"
WDT = "http://www.wikidata.org/prop/direct/"
GEO_ROOTS = ("Q6256", "Q515", "Q486972", "Q2709622", "Q10864048")

DBO = Namespace("http://dbpedia.org/ontology/")
GEO = Namespace("http://www.w3.org/2003/01/geo/wgs84_pos#")


def sparql_post(query: str, accept: str) -> str:
    headers = {
        "Accept": accept,
        "User-Agent": USER_AGENT,
    }
    last_error: Exception | None = None
    for attempt in range(1, 6):
        try:
            with httpx.Client(timeout=120.0) as client:
                r = client.post(WIKIDATA_SPARQL, data={"query": query}, headers=headers)
                if r.status_code in (429, 502, 503, 504):
                    raise httpx.HTTPStatusError(
                        f"Retryable status {r.status_code}", request=r.request, response=r
                    )
                r.raise_for_status()
                return r.text
        except Exception as e:
            last_error = e
            sleep_s = min(2 * attempt, 12)
            print(f"[WARN] SPARQL failed ({attempt}/5): {e}. Retry in {sleep_s}s...")
            time.sleep(sleep_s)
    assert last_error is not None
    raise last_error


def q_list_to_values(qids: Iterable[str]) -> str:
    out = []
    for q in qids:
        q = q.strip().upper()
        if re.fullmatch(r"Q\d+", q):
            out.append(f"wd:{q}")
    return " ".join(out)


def qid_from_uri(u: str) -> str | None:
    if not u.startswith(WD):
        return None
    tail = u.rsplit("/", 1)[-1]
    return tail if re.fullmatch(r"Q\d+", tail) else None


def select_person_qids(limit: int, require_viwiki: bool) -> list[str]:
    wiki_clause = ""
    if require_viwiki:
        wiki_clause = """
          ?article schema:about ?person ;
                   schema:isPartOf <https://vi.wikipedia.org/> .
        """
    q = f"""
    SELECT DISTINCT ?person WHERE {{
      ?person wdt:P31 wd:Q5 .
      {wiki_clause}
    }}
    LIMIT {int(limit)}
    """
    raw = sparql_post(q, "application/sparql-results+json")
    rows = json.loads(raw).get("results", {}).get("bindings", [])
    qids: list[str] = []
    for b in rows:
        u = b.get("person", {}).get("value", "")
        qid = qid_from_uri(u)
        if qid:
            qids.append(qid)
    return qids


def select_vietnam_admin_p150() -> list[str]:
    """Các đơn vị hành chính cấp một của Việt Nam: wdt:P150 của wd:Q881 (theo Wikidata)."""
    q = """
    SELECT DISTINCT ?item WHERE {
      wd:Q881 wdt:P150 ?item .
    }
    """
    raw = sparql_post(q.strip(), "application/sparql-results+json")
    rows = json.loads(raw).get("results", {}).get("bindings", [])
    out: list[str] = []
    for b in rows:
        qid = qid_from_uri(b.get("item", {}).get("value", ""))
        if qid:
            out.append(qid)
    return out


def load_vietnam_core_seeds(path: Path) -> tuple[list[str], list[str]]:
    """
    Đọc QID từ JSON (danh nhân, trường ĐH, extra).
    Trả về (tất cả QID hợp lệ, riêng danh sách historical_figures — dùng cho lớp cross wdt).
    """
    if not path.exists():
        return [], []
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        return [], []

    def clean_list(key: str) -> list[str]:
        raw_list = data.get(key, [])
        if not isinstance(raw_list, list):
            return []
        out: list[str] = []
        for q in raw_list:
            if isinstance(q, str) and re.fullmatch(r"Q\d+", q.strip(), flags=re.I):
                out.append(q.strip().upper())
        return out

    hist = clean_list("historical_figures")
    inst = clean_list("institutions")
    extra = clean_list("extra_qids")
    all_qids = list(dict.fromkeys([*hist, *inst, *extra]))
    return all_qids, hist


def select_seed_places(limit: int) -> list[str]:
    q = f"""
    SELECT DISTINCT ?place WHERE {{
      VALUES ?cls {{ wd:Q6256 wd:Q515 wd:Q486972 wd:Q2709622 }}
      ?place wdt:P31/wdt:P279* ?cls .
      ?article schema:about ?place ;
               schema:isPartOf <https://vi.wikipedia.org/> .
    }}
    LIMIT {int(limit)}
    """
    raw = sparql_post(q, "application/sparql-results+json")
    rows = json.loads(raw).get("results", {}).get("bindings", [])
    qids: list[str] = []
    for b in rows:
        u = b.get("place", {}).get("value", "")
        qid = qid_from_uri(u)
        if qid:
            qids.append(qid)
    return qids


def construct_direct_from_persons(qids: list[str], batch_size: int, include_incoming: bool) -> Graph:
    g = Graph()
    for i in range(0, len(qids), batch_size):
        values = q_list_to_values(qids[i : i + batch_size])
        if not values:
            continue
        union_block = ""
        if include_incoming:
            union_block = f"""
      UNION {{
        VALUES ?person {{ {values} }}
        ?s ?p ?person .
      }}"""
        q = f"""
    PREFIX wd: <http://www.wikidata.org/entity/>
    PREFIX wdt: <http://www.wikidata.org/prop/direct/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX wikibase: <http://wikiba.se/ontology#>
    PREFIX bd: <http://www.bigdata.com/rdf#>

    CONSTRUCT {{
      ?person ?p ?o .
      ?s ?p ?person .
      ?person rdfs:label ?personLabel .
      ?o rdfs:label ?oLabel .
      ?s rdfs:label ?sLabel .
    }}
    WHERE {{
      {{ VALUES ?person {{ {values} }} ?person ?p ?o . }}
      {union_block}
      FILTER (STRSTARTS(STR(?p), "http://www.wikidata.org/prop/direct/"))
      FILTER (!STRSTARTS(STR(?p), "http://www.wikidata.org/prop/direct-normalized/"))
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "vi,en". }}
    }}
    """
        g.parse(data=sparql_post(q.strip(), "text/turtle"), format="turtle")
        time.sleep(1.0)
    return g


def construct_instance_types(qids: list[str], batch_size: int) -> Graph:
    g = Graph()
    for i in range(0, len(qids), batch_size):
        values = q_list_to_values(qids[i : i + batch_size])
        if not values:
            continue
        q = f"""
    PREFIX wd: <http://www.wikidata.org/entity/>
    PREFIX wdt: <http://www.wikidata.org/prop/direct/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX wikibase: <http://wikiba.se/ontology#>
    PREFIX bd: <http://www.bigdata.com/rdf#>

    CONSTRUCT {{
      ?item wdt:P31 ?type .
      ?item rdfs:label ?itemLabel .
      ?type rdfs:label ?typeLabel .
    }}
    WHERE {{
      VALUES ?item {{ {values} }}
      ?item wdt:P31 ?type .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "vi,en". }}
    }}
    """
        g.parse(data=sparql_post(q.strip(), "text/turtle"), format="turtle")
        time.sleep(1.0)
    return g


def construct_descriptions(qids: list[str], batch_size: int) -> Graph:
    g = Graph()
    for i in range(0, len(qids), batch_size):
        values = q_list_to_values(qids[i : i + batch_size])
        if not values:
            continue
        q = f"""
    PREFIX wd: <http://www.wikidata.org/entity/>
    PREFIX wdt: <http://www.wikidata.org/prop/direct/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX schema: <http://schema.org/>

    CONSTRUCT {{
      ?item rdfs:comment ?itemDesc .
      ?type rdfs:comment ?typeDesc .
    }}
    WHERE {{
      VALUES ?item {{ {values} }}
      OPTIONAL {{ ?item schema:description ?itemDesc . FILTER(LANG(?itemDesc) IN ("vi","en")) }}
      OPTIONAL {{ ?item wdt:P31 ?type . ?type schema:description ?typeDesc . FILTER(LANG(?typeDesc) IN ("vi","en")) }}
    }}
    """
        g.parse(data=sparql_post(q.strip(), "text/turtle"), format="turtle")
        time.sleep(1.0)
    return g


def select_geographic_qids_among(qids: Iterable[str], batch_size: int) -> set[str]:
    out: set[str] = set()
    qids_list = [q for q in qids if re.fullmatch(r"Q\d+", str(q).strip().upper())]
    roots = " ".join(f"wd:{r}" for r in GEO_ROOTS)
    for i in range(0, len(qids_list), batch_size):
        values = q_list_to_values(qids_list[i : i + batch_size])
        if not values:
            continue
        q = f"""
    PREFIX wd: <http://www.wikidata.org/entity/>
    PREFIX wdt: <http://www.wikidata.org/prop/direct/>
    SELECT DISTINCT ?item WHERE {{
      VALUES ?item {{ {values} }}
      ?item wdt:P31/wdt:P279* ?root .
      VALUES ?root {{ {roots} }}
    }}
    """
        rows = json.loads(sparql_post(q.strip(), "application/sparql-results+json")).get("results", {}).get("bindings", [])
        for b in rows:
            qid = qid_from_uri(b.get("item", {}).get("value", ""))
            if qid:
                out.add(qid)
        time.sleep(0.5)
    return out


def construct_cross_class_wdt(person_qids: set[str], place_qids: set[str], batch_person: int, batch_place: int) -> Graph:
    g = Graph()
    people, places = sorted(person_qids), sorted(place_qids)
    if not people or not places:
        return g
    for i in range(0, len(people), batch_person):
        pv = q_list_to_values(people[i : i + batch_person])
        if not pv:
            continue
        for j in range(0, len(places), batch_place):
            plv = q_list_to_values(places[j : j + batch_place])
            if not plv:
                continue
            q = f"""
    PREFIX wd: <http://www.wikidata.org/entity/>
    PREFIX wdt: <http://www.wikidata.org/prop/direct/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX wikibase: <http://wikiba.se/ontology#>
    PREFIX bd: <http://www.bigdata.com/rdf#>
    CONSTRUCT {{
      ?a ?p ?b .
      ?a rdfs:label ?aLabel .
      ?b rdfs:label ?bLabel .
    }}
    WHERE {{
      {{ VALUES ?a {{ {pv} }} VALUES ?b {{ {plv} }} ?a ?p ?b . }}
      UNION
      {{ VALUES ?a {{ {plv} }} VALUES ?b {{ {pv} }} ?a ?p ?b . }}
      FILTER (STRSTARTS(STR(?p), "http://www.wikidata.org/prop/direct/"))
      FILTER (!STRSTARTS(STR(?p), "http://www.wikidata.org/prop/direct-normalized/"))
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "vi,en". }}
    }}
    """
            g.parse(data=sparql_post(q.strip(), "text/turtle"), format="turtle")
            time.sleep(1.0)
    return g


def collect_item_qids_from_graph(g: Graph) -> set[str]:
    qids: set[str] = set()
    for s, _, o in g:
        for node in (s, o):
            if isinstance(node, URIRef):
                qid = qid_from_uri(str(node))
                if qid:
                    qids.add(qid)
    return qids


def load_json_map(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid mapping format: {path}")
    out: dict[str, str] = {}
    for k, v in data.items():
        if isinstance(k, str) and isinstance(v, str):
            out[k.strip()] = v.strip()
    return out


def _wiki_article_iri_to_title(iri: str) -> str | None:
    if "/wiki/" not in iri:
        return None
    tail = iri.split("/wiki/", 1)[1].split("#")[0]
    return unquote(tail) if tail else None


def fetch_wikipedia_titles_for_qids(qids: list[str], batch_size: int = 45) -> dict[str, tuple[str | None, str | None]]:
    """
    Với mỗi QID, lấy tiêu đề bài viết (local name sau /wiki/) trên en.wikipedia và vi.wikipedia
    qua schema.org trong Wikidata. Phục vụ owl:sameAs tới dbpedia.org/resource và vi.dbpedia.org/resource.
    """
    out: dict[str, tuple[str | None, str | None]] = {}
    clean = [q.strip().upper() for q in qids if re.fullmatch(r"Q\d+", q.strip(), re.I)]
    for i in range(0, len(clean), batch_size):
        batch = clean[i : i + batch_size]
        vals = " ".join(f"wd:{q}" for q in batch)
        query = f"""
        PREFIX schema: <http://schema.org/>
        SELECT ?item ?enArt ?viArt WHERE {{
          VALUES ?item {{ {vals} }}
          OPTIONAL {{
            ?enArt schema:about ?item ;
                   schema:isPartOf <https://en.wikipedia.org/> .
          }}
          OPTIONAL {{
            ?viArt schema:about ?item ;
                   schema:isPartOf <https://vi.wikipedia.org/> .
          }}
        }}
        """
        raw = sparql_post(query.strip(), "application/sparql-results+json")
        rows = json.loads(raw).get("results", {}).get("bindings", [])
        for b in rows:
            iu = b.get("item", {}).get("value", "")
            qid = qid_from_uri(iu)
            if not qid:
                continue
            en_title = None
            vi_title = None
            if "enArt" in b:
                en_title = _wiki_article_iri_to_title(b["enArt"].get("value", ""))
            if "viArt" in b:
                vi_title = _wiki_article_iri_to_title(b["viArt"].get("value", ""))
            out[qid] = (en_title, vi_title)
        time.sleep(0.5)
    return out


def add_sameas_dbpedia_sitelinks(clone: Graph, qid_to_titles: dict[str, tuple[str | None, str | None]]) -> None:
    """Thêm owl:sameAs từ thực thể Wikidata tới URI DBpedia (en + vi) khi có sitelink."""
    en_base = "http://dbpedia.org/resource/"
    vi_base = "http://vi.dbpedia.org/resource/"

    def to_dbpedia_resource_name(title: str) -> str:
        # Keep DBpedia-style underscore for spaces, then percent-encode unsafe chars.
        # This avoids invalid IRIs when titles contain quotes or punctuation.
        normalized = title.strip().replace(" ", "_")
        return quote(normalized, safe="!$&'()*+,;=:@._~-")

    for qid, (en_t, vi_t) in qid_to_titles.items():
        subj = URIRef(f"{WD}{qid}")
        if en_t:
            name = to_dbpedia_resource_name(en_t)
            if name:
                clone.add((subj, OWL.sameAs, URIRef(en_base + name)))
        if vi_t:
            name = to_dbpedia_resource_name(vi_t)
            if name:
                clone.add((subj, OWL.sameAs, URIRef(vi_base + name)))


def parse_wkt_point(text: str) -> tuple[float, float] | None:
    # Point(lon lat)
    m = re.match(r"^\s*Point\(([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\)\s*$", text)
    if not m:
        return None
    lon = float(m.group(1))
    lat = float(m.group(2))
    return lat, lon


def build_clone_graph(raw_graph: Graph, class_map: dict[str, str], prop_map: dict[str, str], keep_raw_wdt: bool = False) -> Graph:
    clone = Graph()
    clone.bind("dbo", DBO)
    clone.bind("geo", GEO)
    clone.bind("owl", OWL)
    clone.bind("rdf", RDF)
    clone.bind("rdfs", RDFS)

    inferred_place: set[URIRef] = set()
    inferred_person: set[URIRef] = set()

    # Pass-through core labels/comments.
    for s, p, o in raw_graph:
        ps = str(p)
        if ps in (str(RDFS.label), str(RDFS.comment)):
            clone.add((s, p, o))

    for s, p, o in raw_graph:
        ps = str(p)
        if not ps.startswith(WDT):
            continue
        pid = ps.rsplit("/", 1)[-1]

        # Type mapping
        if pid == "P31" and isinstance(o, URIRef):
            qid = qid_from_uri(str(o))
            if qid and qid in class_map:
                clone.add((s, RDF.type, URIRef(class_map[qid])))
            if keep_raw_wdt:
                clone.add((s, p, o))
            continue

        target = prop_map.get(pid)
        if not target:
            if keep_raw_wdt:
                clone.add((s, p, o))
            continue

        target_p = URIRef(target)
        if pid == "P625" and isinstance(o, Literal):
            parsed = parse_wkt_point(str(o))
            if parsed:
                lat, lon = parsed
                clone.add((s, URIRef(str(GEO.lat)), Literal(lat, datatype=XSD.float)))
                clone.add((s, URIRef(str(GEO.long)), Literal(lon, datatype=XSD.float)))
                inferred_place.add(s)
            if keep_raw_wdt:
                clone.add((s, p, o))
            continue

        clone.add((s, target_p, o))
        if pid in {"P17", "P131", "P2046", "P1082"}:
            inferred_place.add(s)
        if pid in {"P569", "P570", "P106", "P19", "P20"}:
            inferred_person.add(s)

    for s in inferred_place:
        clone.add((s, RDF.type, URIRef(str(DBO.Place))))
    for s in inferred_person:
        clone.add((s, RDF.type, URIRef(str(DBO.Person))))

    return clone


def main() -> None:
    ap = argparse.ArgumentParser(description="Build Wikidata subset and DBpedia-like clone core.")
    ap.add_argument("--out", type=Path, default=Path("data/wikidata_celebrity_subset.ttl"), help="Raw subset TTL output")
    ap.add_argument("--clone-out", type=Path, default=Path("data_final/vidbpedia_clone_core.ttl"), help="DBpedia-like clone TTL output")
    ap.add_argument("--class-map", type=Path, default=Path("build_kg_wiki/mappings/wdclass_to_dbo.json"))
    ap.add_argument("--prop-map", type=Path, default=Path("build_kg_wiki/mappings/wdt_to_dbo.json"))
    ap.add_argument("--limit-person", type=int, default=300)
    ap.add_argument("--seed-places", type=int, default=0)
    ap.add_argument(
        "--vietnam-core-json",
        type=Path,
        default=DEFAULT_VIETNAM_CORE_JSON,
        help="JSON chứa historical_figures, institutions, extra_qids (Wikidata QID).",
    )
    ap.add_argument(
        "--no-vietnam-core-seeds",
        action="store_true",
        help="Không đọc file vietnam_core_wikidata.json.",
    )
    ap.add_argument(
        "--no-vietnam-admin1",
        action="store_true",
        help="Không thêm đơn vị cấp một Việt Nam (bỏ truy vấn P150 của Q881).",
    )
    ap.add_argument("--batch-size", type=int, default=20)
    ap.add_argument("--desc-batch-size", type=int, default=35)
    ap.add_argument("--no-viwiki", action="store_true")
    ap.add_argument("--include-incoming", action="store_true")
    ap.add_argument("--no-cross-class-hop", action="store_true")
    ap.add_argument("--cross-batch-person", type=int, default=8)
    ap.add_argument("--cross-batch-place", type=int, default=80)
    ap.add_argument("--keep-raw-wdt-in-clone", action="store_true")
    ap.add_argument(
        "--no-sitelink-sameas",
        action="store_true",
        help="Không truy vấn Wikidata để thêm owl:sameAs tới dbpedia.org và vi.dbpedia.org (offline / nhanh).",
    )
    ap.add_argument(
        "--sameas-batch-size",
        type=int,
        default=45,
        help="Kích thước lô QID khi hỏi sitelink cho sameAs.",
    )
    args = ap.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.clone_out.parent.mkdir(parents=True, exist_ok=True)

    core_from_file, vietnam_hist_qids = ([], [])
    if not args.no_vietnam_core_seeds:
        core_from_file, vietnam_hist_qids = load_vietnam_core_seeds(args.vietnam_core_json)

    vietnam_admin: list[str] = []
    if not args.no_vietnam_admin1:
        vietnam_admin = select_vietnam_admin_p150()
        print(f"Vietnam admin-1 (P150 of Q881): {len(vietnam_admin)} entities")

    print("Fetching person Q-ids...")
    people = (
        select_person_qids(args.limit_person, require_viwiki=not args.no_viwiki)
        if args.limit_person > 0
        else []
    )
    if not people and args.limit_person > 0:
        print("[WARN] No person Q-ids returned; continuing if Vietnam seeds / core lists are non-empty.")

    place_seeds = select_seed_places(args.seed_places) if args.seed_places > 0 else []
    core_qids = list(dict.fromkeys([*core_from_file, *vietnam_admin]))
    seeds = list(dict.fromkeys([*people, *place_seeds, *core_qids]))
    if not seeds:
        raise SystemExit(
            "No seed entities: increase --limit-person, drop --no-vietnam-admin1 / --no-vietnam-core-seeds, or check network."
        )

    print(
        f"Seeds: {len(seeds)} entities (people={len(people)}, geo_seeds={len(place_seeds)}, "
        f"vietnam_core={len(core_qids)}); fetching one wdt hop..."
    )
    raw_graph = construct_direct_from_persons(seeds, args.batch_size, args.include_incoming)

    all_items = collect_item_qids_from_graph(raw_graph) | set(seeds)
    print(f"Fetching P31 + labels for {len(all_items)} items...")
    raw_graph += construct_instance_types(sorted(all_items), batch_size=max(30, args.batch_size))

    if not args.no_cross_class_hop:
        print("Classifying geographic items + cross-class wdt layer...")
        place_qids = select_geographic_qids_among(all_items, batch_size=max(30, args.batch_size))
        place_qids |= set(vietnam_admin)
        person_for_cross = set(people) | set(vietnam_hist_qids)
        cross_g = construct_cross_class_wdt(
            person_for_cross, place_qids, args.cross_batch_person, args.cross_batch_place
        )
        raw_graph += cross_g
        new_q = collect_item_qids_from_graph(cross_g) - all_items
        if new_q:
            print(f"Fetching P31 + labels for {len(new_q)} new items from cross hop...")
            raw_graph += construct_instance_types(sorted(new_q), batch_size=max(30, args.batch_size))

    desc_items = sorted(collect_item_qids_from_graph(raw_graph) | set(seeds))
    print(f"Fetching descriptions for {len(desc_items)} items/types...")
    raw_graph += construct_descriptions(desc_items, batch_size=max(10, args.desc_batch_size))

    raw_graph.serialize(destination=args.out, format="turtle")
    print(f"Wrote raw subset: {args.out.name} (~{len(raw_graph)} triples).")

    print("Loading mapping tables...")
    class_map = load_json_map(args.class_map)
    prop_map = load_json_map(args.prop_map)

    print("Building DBpedia-like clone graph...")
    clone = build_clone_graph(raw_graph, class_map, prop_map, keep_raw_wdt=args.keep_raw_wdt_in_clone)

    if not args.no_sitelink_sameas:
        qids_for_sameas = sorted(
            {
                qid
                for s in clone.subjects()
                if isinstance(s, URIRef) and (qid := qid_from_uri(str(s))) is not None
            }
        )
        if qids_for_sameas:
            print(
                f"Fetching Wikipedia sitelinks for owl:sameAs ({len(qids_for_sameas)} Wikidata entities)..."
            )
            title_map = fetch_wikipedia_titles_for_qids(
                qids_for_sameas, batch_size=max(10, args.sameas_batch_size)
            )
            add_sameas_dbpedia_sitelinks(clone, title_map)

    clone.serialize(destination=args.clone_out, format="turtle")
    print(f"Wrote clone subset: {args.clone_out.name} (~{len(clone)} triples).")


if __name__ == "__main__":
    main()
