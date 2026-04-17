import argparse
import bz2
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import quote

import mwparserfromhell

WIKI_NS = "http://vi.dbpedia.org/resource/"
PROP_NS = "http://vi.dbpedia.org/property/"
CAT_NS = "http://vi.dbpedia.org/category/"
RDF_TYPE = "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
RDFS_LABEL = "<http://www.w3.org/2000/01/rdf-schema#label>"
RDFS_COMMENT = "<http://www.w3.org/2000/01/rdf-schema#comment>"
DCT_SUBJECT = "<http://purl.org/dc/terms/subject>"
WIKI_LINK = "<http://dbpedia.org/ontology/wikiPageWikiLink>"
WIKI_REDIRECT = "<http://dbpedia.org/ontology/wikiPageRedirects>"

# Mẫu thường gặp trên viwiki nhưng không phải hộp dữ liệu (tránh nổ triple).
_TEMPLATE_SKIP_PREFIXES = (
    "navbox",
    "ambox",
    "tmbox",
    "imbox",
    "cmbox",
    "fmbox",
    "ombox",
    "smbox",
    "dmbox",
    "reflist",
    "refbegin",
    "refend",
    "notelist",
    "cite ",
    "cite-",
    "chú thích",
    "citation needed",
    "main article",
    "định hướng",
    "about",
    "see also",
    "for2",
    "for3",
    "commons category",
    "commonscat",
    "portal",
    "defaultsort",
    "sortname",
    "coord",
    "convert",
    "flagicon",
    "flagcountry",
    "flagdeco",
    "icon",
    "legend",
    "ubl",
    "plainlist",
    "hlist",
    "columns-list",
    "div col",
    "small",
    "smaller",
    "midsize",
    "nowrap",
    "date",
    "birth date",
    "death date",
    "start date",
    "end date",
)

IGNORED_NAMESPACES = (
    "Tập tin:",
    "File:",
    "Category:",
    "Thể loại:",
    "Wikipedia:",
    "Mẫu:",
    "Template:",
    "Trợ giúp:",
    "Bản mẫu:",
)


def clean_title(raw_title: str) -> str:
    return raw_title.strip()


def to_resource_uri(title: str) -> str:
    normalized = title.replace(" ", "_")
    return f"<{WIKI_NS}{quote(normalized, safe='()_')}>"


def to_property_uri(prop_name: str) -> str:
    """Tên thuộc tính infobox -> IRI dbp: (giữ Unicode, percent-encode an toàn cho đường dẫn)."""
    key = re.sub(r"\s+", "_", prop_name.strip())
    if not key:
        key = "unknown"
    return f"<{PROP_NS}{quote(key, safe='')}>"


def escape_literal(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").strip()
    return escaped


def should_skip_title(title: str) -> bool:
    return any(title.startswith(prefix) for prefix in IGNORED_NAMESPACES)


def extract_lead_comment(wikitext: str) -> Optional[str]:
    """Extract short lead description from article wikitext."""
    no_comments = re.sub(r"<!--.*?-->", "", wikitext, flags=re.S)
    no_refs = re.sub(r"<ref[^>/]*/>", "", no_comments, flags=re.I)
    no_refs = re.sub(r"<ref[^>]*>.*?</ref>", "", no_refs, flags=re.I | re.S)
    code = mwparserfromhell.parse(no_refs)
    plain_text = code.strip_code(normalize=True, collapse=True)

    for line in plain_text.splitlines():
        candidate = line.strip()
        if len(candidate) < 40:
            continue
        if candidate.startswith("="):
            continue
        cleaned = re.sub(r"\s+", " ", candidate).strip()
        if cleaned:
            return cleaned[:500]
    return None


def _template_name_str(template: mwparserfromhell.nodes.Template) -> str:
    return str(template.name).strip()


def _should_skip_template(name: str) -> bool:
    n = name.strip().casefold()
    return any(n.startswith(p) for p in _TEMPLATE_SKIP_PREFIXES)


def _is_infobox_like_template(name: str) -> bool:
    """Nhận diện hộp thông tin / infobox phổ biến trên viwiki (đủ trường tham số)."""
    n = name.strip().casefold()
    if _should_skip_template(n):
        return False
    if n.startswith("hộp thông tin") or n.startswith("infobox"):
        return True
    if n.startswith(
        (
            "chembox",
            "taxobox",
            "speciesbox",
            "automatic taxobox",
            "paraphyletic group",
            "subabox",
            "fungus box",
        )
    ):
        return True
    if "infobox" in n and n.startswith("sidebar"):
        return True
    return False


def _template_has_named_param(template: mwparserfromhell.nodes.Template) -> bool:
    for p in template.params:
        kn = str(p.name).strip()
        if kn and not kn.isdigit():
            return True
    return False


def _param_value_to_literal(raw: str, max_len: int = 4000) -> str:
    v = raw.strip()
    if not v:
        return ""
    try:
        plain = mwparserfromhell.parse(v).strip_code(normalize=True, collapse=True)
    except Exception:
        plain = v
    plain = re.sub(r"\s+", " ", plain).strip()[:max_len]
    return escape_literal(plain)


def parse_infobox_triples(subject_uri: str, wikitext: str) -> Iterable[str]:
    code = mwparserfromhell.parse(wikitext)
    typed = False
    for template in code.filter_templates(recursive=True):
        tname = _template_name_str(template)
        if not _is_infobox_like_template(tname):
            continue
        if not _template_has_named_param(template):
            continue
        if not typed:
            yield f"{subject_uri} {RDF_TYPE} <http://dbpedia.org/ontology/Thing> ."
            typed = True
        for param in template.params:
            key = str(param.name).strip()
            if not key or key.isdigit():
                continue
            lit = _param_value_to_literal(str(param.value))
            if not lit:
                continue
            predicate = to_property_uri(key)
            yield f'{subject_uri} {predicate} "{lit}"@vi .'


def parse_category_triples(subject_uri: str, wikitext: str) -> Iterable[str]:
    code = mwparserfromhell.parse(wikitext)
    for link in code.filter_wikilinks(recursive=True):
        target = str(link.title).strip()
        if target.lower().startswith("thể loại:"):
            category_name = target.split(":", 1)[1].strip()
            if not category_name:
                continue
            category_uri = f"<{CAT_NS}{quote(category_name.replace(' ', '_'), safe='_')}>"
            yield f"{subject_uri} {DCT_SUBJECT} {category_uri} ."


def parse_internal_link_triples(subject_uri: str, wikitext: str) -> Iterable[str]:
    code = mwparserfromhell.parse(wikitext)
    for link in code.filter_wikilinks(recursive=True):
        target = str(link.title).strip()
        if not target or ":" in target:
            continue
        target = target.split("#", 1)[0].strip()
        if not target:
            continue
        object_uri = to_resource_uri(target)
        yield f"{subject_uri} {WIKI_LINK} {object_uri} ."


def extract_page_fields(page_elem: ET.Element) -> tuple[Optional[str], Optional[str], Optional[str]]:
    title_elem = page_elem.find("{*}title")
    revision_elem = page_elem.find("{*}revision")
    text_elem = revision_elem.find("{*}text") if revision_elem is not None else None

    title = title_elem.text if title_elem is not None else None
    text = text_elem.text if text_elem is not None else None

    redirect_elem = page_elem.find("{*}redirect")
    redirect_target = redirect_elem.attrib.get("title") if redirect_elem is not None else None

    return title, text, redirect_target


def emit_page_triples(
    title: str,
    text: str,
    redirect_target: Optional[str],
) -> list[str]:
    page_title = clean_title(title)
    if should_skip_title(page_title):
        return []

    subject_uri = to_resource_uri(page_title)
    triples: list[str] = [f'{subject_uri} {RDFS_LABEL} "{escape_literal(page_title)}"@vi .']

    if redirect_target:
        redirect_uri = to_resource_uri(redirect_target)
        triples.append(f"{subject_uri} {WIKI_REDIRECT} {redirect_uri} .")
        return triples

    lead_comment = extract_lead_comment(text)
    if lead_comment:
        triples.append(f'{subject_uri} {RDFS_COMMENT} "{escape_literal(lead_comment)}"@vi .')

    triples.extend(parse_infobox_triples(subject_uri, text))
    triples.extend(parse_category_triples(subject_uri, text))
    triples.extend(parse_internal_link_triples(subject_uri, text))
    return triples


def iterate_pages_from_dump(dump_path: Path) -> Iterable[ET.Element]:
    open_func = bz2.open if dump_path.suffix == ".bz2" else open
    with open_func(dump_path, "rb") as file_handle:
        context = ET.iterparse(file_handle, events=("end",))
        for _, elem in context:
            if elem.tag.endswith("page"):
                yield elem
                elem.clear()


def _write_ttl_prefix(out) -> None:
    out.write("@prefix dbr: <http://vi.dbpedia.org/resource/> .\n")
    out.write("@prefix dbp: <http://vi.dbpedia.org/property/> .\n")
    out.write("@prefix dbc: <http://vi.dbpedia.org/category/> .\n\n")


def build_ttl(
    dump_path: Path,
    output_path: Path,
    max_pages: Optional[int] = None,
    pages_per_chunk: Optional[int] = None,
) -> None:
    """
    Trích TTL từ dump viwiki.

    - Mặc định: một file `output_path` (.ttl).
    - Nếu `pages_per_chunk` > 0: `output_path` là **thư mục**; sinh `viwiki_part_00001.ttl`, ...
      (mỗi file tối đa `pages_per_chunk` bài có triple; hữu ích khi dump đầy đủ rất lớn).
    """
    processed = 0
    written = 0
    chunk_index = 0
    articles_in_chunk = 0
    out = None

    def open_next_chunk() -> None:
        nonlocal out, chunk_index, articles_in_chunk
        if out is not None:
            out.close()
            out = None
        chunk_index += 1
        articles_in_chunk = 0
        if pages_per_chunk:
            output_path.mkdir(parents=True, exist_ok=True)
            chunk_file = output_path / f"viwiki_part_{chunk_index:05d}.ttl"
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            chunk_file = output_path
        out = chunk_file.open("w", encoding="utf-8")
        _write_ttl_prefix(out)
        print(f"[INFO] Open chunk: {chunk_file}")

    for page in iterate_pages_from_dump(dump_path):
        title, text, redirect_target = extract_page_fields(page)
        if not title or text is None:
            continue

        triples = emit_page_triples(title=title, text=text, redirect_target=redirect_target)
        if not triples:
            continue

        if pages_per_chunk:
            if out is None or articles_in_chunk >= pages_per_chunk:
                open_next_chunk()
        else:
            if out is None:
                open_next_chunk()

        assert out is not None
        for triple in triples:
            out.write(triple + "\n")
            written += 1

        processed += 1
        articles_in_chunk += 1
        if processed % 1000 == 0:
            print(f"[INFO] Processed pages: {processed:,} | Triples: {written:,} | Chunks: {chunk_index}")

        if max_pages is not None and processed >= max_pages:
            break

    if out is not None:
        out.close()

    print(f"[INFO] Done. Processed pages: {processed:,}")
    print(f"[INFO] Total triples: {written:,}")
    if pages_per_chunk:
        print(f"[INFO] Chunk files: {chunk_index} in {output_path}")
    else:
        print(f"[INFO] Output: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract basic RDF triples from Vietnamese Wikipedia dump."
    )
    parser.add_argument(
        "--dump-path",
        default="data/raw/viwiki-latest-pages-articles.xml.bz2",
        help="Path to .xml or .xml.bz2 dump file.",
    )
    parser.add_argument(
        "--output-path",
        default="data/viwiki_extracted.ttl",
        help="Path to output Turtle file.",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Optional page limit for quick test runs.",
    )
    parser.add_argument(
        "--pages-per-chunk",
        type=int,
        default=None,
        help="If set, output_path must be a directory; split into viwiki_part_XXXXX.ttl every N articles.",
    )
    args = parser.parse_args()

    build_ttl(
        dump_path=Path(args.dump_path),
        output_path=Path(args.output_path),
        max_pages=args.max_pages,
        pages_per_chunk=args.pages_per_chunk,
    )


if __name__ == "__main__":
    main()
