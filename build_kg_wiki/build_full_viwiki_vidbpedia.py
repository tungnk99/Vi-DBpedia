"""
Chạy trích xuất đầy đủ dump Wikipedia tiếng Việt -> RDF Turtle (namespace vi.dbpedia.org).

Bọc extract_viwiki_to_ttl.build_ttl: nhãn, abstract, infobox (dbp:), thể loại (dct:subject),
liên kết nội bộ (dbo:wikiPageWikiLink), redirect (dbo:wikiPageRedirects).

Chạy từ thư mục gốc repo:

    python build_kg_wiki/build_full_viwiki_vidbpedia.py

Tùy chọn: tải dump trước; tách nhiều file .ttl khi dump quá lớn (nạp lần lượt vào Fuseki).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from download_viwiki_dump import DEFAULT_FILE_NAME, download_file, resolve_dump_url
from extract_viwiki_to_ttl import build_ttl

DEFAULT_DUMP = Path("data/raw") / DEFAULT_FILE_NAME
DEFAULT_OUTPUT_FILE = Path("data/viwiki_vidbpedia_full.ttl")
DEFAULT_OUTPUT_DIR = Path("data/viwiki_vidbpedia_full")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Full Vietnamese Wikipedia dump -> Turtle (vi.dbpedia.org namespaces). Run from repo root."
    )
    ap.add_argument(
        "--dump-path",
        type=Path,
        default=DEFAULT_DUMP,
        help="Path to viwiki-*-pages-articles.xml.bz2",
    )
    ap.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output .ttl file (default data/viwiki_vidbpedia_full.ttl) or directory if --pages-per-chunk is set.",
    )
    ap.add_argument(
        "--pages-per-chunk",
        type=int,
        default=None,
        metavar="N",
        help="Split into viwiki_part_XXXXX.ttl every N articles with triples; default output dir data/viwiki_vidbpedia_full/",
    )
    ap.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Cap article count for quick tests (default: no cap, full dump).",
    )
    ap.add_argument(
        "--download",
        action="store_true",
        help="Download dump before extract (see --dump-version).",
    )
    ap.add_argument(
        "--dump-version",
        default="latest",
        help="With --download: dumps.wikimedia.org folder (e.g. 20260401) or latest.",
    )
    args = ap.parse_args()

    if args.download:
        url = resolve_dump_url(args.dump_version, args.dump_path.name)
        download_file(url, args.dump_path)

    if not args.dump_path.exists():
        raise SystemExit(
            f"Dump not found: {args.dump_path}\nUse --download or set --dump-path to the .xml.bz2 file."
        )

    if args.output is None:
        out = DEFAULT_OUTPUT_DIR if args.pages_per_chunk else DEFAULT_OUTPUT_FILE
    else:
        out = args.output

    if args.pages_per_chunk is not None and args.pages_per_chunk <= 0:
        raise SystemExit("--pages-per-chunk must be > 0")

    print(f"[INFO] Dump:  {args.dump_path.resolve()}")
    print(f"[INFO] Output: {out.resolve()} (chunk={args.pages_per_chunk})")

    build_ttl(
        dump_path=args.dump_path,
        output_path=out,
        max_pages=args.max_pages,
        pages_per_chunk=args.pages_per_chunk,
    )


if __name__ == "__main__":
    main()
