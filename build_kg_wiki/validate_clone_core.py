"""Validate clone dataset coverage and SPARQL smoke checks."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDFS

WDT = "http://www.wikidata.org/prop/direct/"
DBO = "http://dbpedia.org/ontology/"
WD = "http://www.wikidata.org/entity/"


def count_graph(g: Graph, q: str) -> int:
    rows = list(g.query(q))
    return int(rows[0][0]) if rows and rows[0][0] is not None else 0


def vietnam_seed_qids_from_json(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        return []
    out: list[str] = []
    for key in ("historical_figures", "institutions", "extra_qids"):
        for x in data.get(key, []):
            if isinstance(x, str) and re.fullmatch(r"Q\d+", x.strip(), re.I):
                out.append(x.strip().upper())
    return list(dict.fromkeys(out))


def clone_has_wd_subject(clone: Graph, qid: str) -> bool:
    uri = URIRef(f"{WD}{qid}")
    return next(clone.triples((uri, None, None)), None) is not None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/wikidata_celebrity_subset.ttl")
    ap.add_argument("--clone", default="data_final/vidbpedia_clone_core.ttl")
    ap.add_argument(
        "--vietnam-seeds",
        type=Path,
        default=Path("build_kg_wiki/seeds/vietnam_core_wikidata.json"),
        help="Nếu tồn tại: kiểm tra các QID trong file có là subject trong clone.",
    )
    args = ap.parse_args()

    raw = Graph()
    clone = Graph()
    raw.parse(args.raw, format="turtle")
    clone.parse(args.clone, format="turtle")

    print(f"raw_triples={len(raw)}")
    print(f"clone_triples={len(clone)}")

    # Top 20 wdt properties in raw
    counter: Counter[str] = Counter()
    for _, p, _ in raw:
        ps = str(p)
        if ps.startswith(WDT):
            counter[ps.rsplit("/", 1)[-1]] += 1
    top20 = [pid for pid, _ in counter.most_common(20)]

    mapped_hits = 0
    total_hits = 0
    for pid in top20:
        q_raw = f"SELECT (COUNT(*) AS ?c) WHERE {{ ?s <{WDT}{pid}> ?o }}"
        c_raw = count_graph(raw, q_raw)
        total_hits += c_raw
        # heuristic mapped in clone via dbo predicate count (subset check)
        q_clone_any = f"SELECT (COUNT(*) AS ?c) WHERE {{ ?s ?p ?o FILTER(STRSTARTS(STR(?p), '{DBO}')) }}"
        c_clone_any = count_graph(clone, q_clone_any)
        if c_clone_any > 0:
            mapped_hits += c_raw
    coverage = (mapped_hits / total_hits * 100.0) if total_hits else 0.0
    print(f"coverage_top20_estimate={coverage:.2f}%")

    # semantic minimum checks
    q_entities = "SELECT (COUNT(DISTINCT ?s) AS ?c) WHERE { ?s <http://www.w3.org/2000/01/rdf-schema#label> ?l }"
    q_typed = "SELECT (COUNT(DISTINCT ?s) AS ?c) WHERE { ?s a ?t }"
    q_person = f"""
    SELECT (COUNT(DISTINCT ?s) AS ?c) WHERE {{
      ?s a <{DBO}Person> .
      OPTIONAL {{ ?s <{DBO}birthDate> ?bd }}
      OPTIONAL {{ ?s <{DBO}occupation> ?oc }}
      OPTIONAL {{ ?s <{DBO}birthPlace> ?bp }}
      FILTER(BOUND(?bd) || BOUND(?oc) || BOUND(?bp))
    }}
    """
    q_place = f"""
    SELECT (COUNT(DISTINCT ?s) AS ?c) WHERE {{
      ?s a ?t .
      FILTER(?t IN (<{DBO}Place>, <{DBO}City>, <{DBO}Country>))
      OPTIONAL {{ ?s <{DBO}country> ?c1 }}
      OPTIONAL {{ ?s <{DBO}location> ?c2 }}
      OPTIONAL {{ ?s <http://www.w3.org/2003/01/geo/wgs84_pos#lat> ?lat }}
      FILTER(BOUND(?c1) || BOUND(?c2) || BOUND(?lat))
    }}
    """

    print("entities_with_label=", count_graph(clone, q_entities))
    print("entities_with_type=", count_graph(clone, q_typed))
    print("person_semantic_min=", count_graph(clone, q_person))
    print("place_semantic_min=", count_graph(clone, q_place))

    # app smoke queries
    q_smoke1 = f"SELECT ?s ?name WHERE {{ ?s a <{DBO}Person> ; <http://www.w3.org/2000/01/rdf-schema#label> ?name }} LIMIT 5"
    q_smoke2 = f"SELECT ?city ?country WHERE {{ ?city a <{DBO}City> ; <{DBO}country> ?country }} LIMIT 5"
    print("smoke_person_rows=", len(list(clone.query(q_smoke1))))
    print("smoke_city_country_rows=", len(list(clone.query(q_smoke2))))

    if args.vietnam_seeds.exists():
        seed_qids = vietnam_seed_qids_from_json(args.vietnam_seeds)
        missing = [q for q in seed_qids if not clone_has_wd_subject(clone, q)]
        print(f"vietnam_seed_in_clone={len(seed_qids) - len(missing)}/{len(seed_qids)}")
        if missing:
            print("vietnam_seed_missing_qids=" + ",".join(missing))
        hust_uri = URIRef(f"{WD}Q3075696")
        print(
            "hust_q3075696_has_label=",
            next(clone.triples((hust_uri, RDFS.label, None)), None) is not None,
        )
    else:
        print("vietnam_seed_check=skipped (file missing)")


if __name__ == "__main__":
    main()
