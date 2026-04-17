import argparse
from pathlib import Path

import requests


ONTOLOGY_OWL_URL = "https://raw.githubusercontent.com/dbpedia/extraction-framework/master/ontology.owl"

def subject_from_line(line: str) -> str | None:
    if not line or not line.startswith("<"):
        return None
    parts = line.split(" ", 1)
    if not parts:
        return None
    return parts[0]


def collect_entities(instance_types_path: Path, max_entities: int) -> set[str]:
    entities: set[str] = set()
    with instance_types_path.open("r", encoding="utf-8", errors="ignore") as fin:
        for line in fin:
            s = subject_from_line(line)
            if not s:
                continue
            entities.add(s)
            if len(entities) >= max_entities:
                break
    return entities


def append_filtered(
    input_path: Path,
    output_handle,
    allowed_entities: set[str],
    target_bytes: int,
    current_bytes: int,
) -> tuple[int, int]:
    written_lines = 0
    with input_path.open("r", encoding="utf-8", errors="ignore") as fin:
        for line in fin:
            s = subject_from_line(line)
            if not s or s not in allowed_entities:
                continue

            encoded = line.encode("utf-8")
            if current_bytes + len(encoded) > target_bytes:
                return current_bytes, written_lines

            output_handle.write(line)
            current_bytes += len(encoded)
            written_lines += 1
    return current_bytes, written_lines


def build_rich_pack(
    data_dir: Path,
    output_path: Path,
    target_mb: int,
    max_entities: int,
) -> None:
    files_order = [
        "instance-types_vi.ttl",
        "labels_vi.ttl",
        "short-abstracts_vi.ttl",
        "mappingbased-objects_vi.ttl",
        "mappingbased-literals_vi.ttl",
    ]

    source_paths = [data_dir / f for f in files_order]
    for path in source_paths:
        if not path.exists():
            raise FileNotFoundError(f"Missing source file: {path}")

    instance_types_path = source_paths[0]
    target_bytes = target_mb * 1024 * 1024
    output_path.parent.mkdir(parents=True, exist_ok=True)

    entities = collect_entities(instance_types_path, max_entities=max_entities)
    print(f"[INFO] Collected entities: {len(entities):,}")
    print(f"[INFO] Target size: {target_mb} MB")

    current_bytes = 0
    with output_path.open("w", encoding="utf-8") as out:
        for src in source_paths:
            if current_bytes >= target_bytes:
                break
            current_bytes, line_count = append_filtered(
                input_path=src,
                output_handle=out,
                allowed_entities=entities,
                target_bytes=target_bytes,
                current_bytes=current_bytes,
            )
            print(
                f"[INFO] Added from {src.name}: {line_count:,} lines | "
                f"size={current_bytes / (1024 * 1024):.2f} MB"
            )

    print(f"[INFO] Done: {output_path}")
    print(f"[INFO] Final size: {current_bytes / (1024 * 1024):.2f} MB")


def ensure_ontology_files(data_dir: Path) -> tuple[Path, Path]:
    """Ensure DBpedia ontology files exist (owl + ttl)."""
    owl_path = data_dir / "ontology_dbpedia.owl"
    ttl_path = data_dir / "ontology_dbpedia.ttl"

    if not owl_path.exists():
        print(f"[INFO] Downloading ontology OWL: {ONTOLOGY_OWL_URL}")
        response = requests.get(ONTOLOGY_OWL_URL, timeout=120)
        response.raise_for_status()
        owl_path.write_bytes(response.content)
        print(f"[INFO] Saved OWL: {owl_path}")

    if not ttl_path.exists():
        print("[INFO] Converting ontology OWL -> TTL")
        from rdflib import Graph

        graph = Graph()
        graph.parse(str(owl_path), format="xml")
        graph.serialize(destination=str(ttl_path), format="turtle")
        print(f"[INFO] Saved TTL: {ttl_path}")

    return owl_path, ttl_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a ~100MB DBpedia VI pack with richer ontology coverage."
    )
    parser.add_argument("--data-dir", default="data", help="Directory of DBpedia VI .ttl files.")
    parser.add_argument(
        "--output-path",
        default="data/viwiki_rich_100mb.ttl",
        help="Output Turtle path.",
    )
    parser.add_argument("--target-mb", type=int, default=100, help="Target pack size in MB.")
    parser.add_argument(
        "--max-entities",
        type=int,
        default=250000,
        help="Max entities seeded from instance-types.",
    )
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    # Always ensure ontology is present so users don't need extra flags.
    ensure_ontology_files(data_dir)

    build_rich_pack(
        data_dir=data_dir,
        output_path=Path(args.output_path),
        target_mb=args.target_mb,
        max_entities=args.max_entities,
    )


if __name__ == "__main__":
    main()
