"""
Graph Service – Quản lý RDF graph với rdflib và hỗ trợ Apache Jena Fuseki
"""
import os
import glob
import logging
import time
from typing import Any
import re
import unicodedata
from urllib.parse import quote, unquote

import rdflib
from rdflib import Graph, URIRef, Literal, RDF, RDFS, OWL, XSD
from rdflib.namespace import FOAF, DCTERMS
from rdflib.plugins.stores.sparqlstore import SPARQLStore, SPARQLUpdateStore

logger = logging.getLogger(__name__)

# ── Namespace shortcuts ────────────────────────────────────────
DBO   = rdflib.Namespace("http://dbpedia.org/ontology/")
DBP   = rdflib.Namespace("http://dbpedia.org/property/")
GEO   = rdflib.Namespace("http://www.w3.org/2003/01/geo/wgs84_pos#")
VIDB  = rdflib.Namespace("http://vi.dbpedia.org/resource/")
VIPROP= rdflib.Namespace("http://vi.dbpedia.org/property/")
WD    = rdflib.Namespace("http://www.wikidata.org/entity/")
WDT   = rdflib.Namespace("http://www.wikidata.org/prop/direct/")

# ── Nhãn thân thiện cho các type ──────────────────────────────
TYPE_LABELS = {
    str(DBO.City):                 ("🏙️", "Thành phố"),
    str(DBO.Country):              ("🌏", "Quốc gia"),
    str(DBO.Person):               ("👤", "Nhân vật"),
    str(DBO.University):           ("🎓", "Đại học"),
    str(DBO.NaturalPlace):         ("🌿", "Địa danh tự nhiên"),
    str(DBO.WorldHeritageSite):    ("🏛️", "Di sản thế giới"),
    str(DBO.Food):                 ("🍜", "Ẩm thực"),
    str(DBO.Language):             ("💬", "Ngôn ngữ"),
    str(DBO.Clothing):             ("👘", "Trang phục"),
    str(DBO.Region):               ("📍", "Vùng / Tỉnh"),
    str(DBO.Settlement):           ("🏘️", "Khu dân cư"),
    str(DBO.EducationalInstitution):("🎓", "Cơ sở giáo dục"),
    str(DBO.Royalty):              ("👑", "Danh nhân / hoàng gia"),
    str(DBO.AdministrativeRegion): ("📍", "Địa danh trọng điểm"),
}

# Trang chủ: xen kẽ danh nhân lịch sử (figure) và địa danh trọng điểm (place).
FEATURED_HOME_ITEMS: list[dict[str, str]] = [
    {"slug": "Trần_Hưng_Đạo", "role": "figure"},
    {"slug": "Hà_Nội", "role": "place"},
    {"slug": "Nguyễn_Trãi", "role": "figure"},
    {"slug": "Thành_phố_Hồ_Chí_Minh", "role": "place"},
    {"slug": "Lê_Thái_Tổ", "role": "figure"},
    {"slug": "Huế", "role": "place"},
]

FEATURED_ROLE_UI = {
    "figure": {
        "card_class": "entity-card--figure",
        "type_icon": "👑",
        "type_label": "Danh nhân lịch sử",
    },
    "place": {
        "card_class": "entity-card--place",
        "type_icon": "📍",
        "type_label": "Địa danh trọng điểm",
    },
}

PINNED_SEARCH_HINTS = [
    "Hồ Chí Minh",
    "Hà Nội",
    "Việt Nam",
    "Bách khoa",
    "Quang Trung",
    "Đà Nẵng",
    "Phở",
    "Máy tính",
    "Web ngữ nghĩa",
]

PROP_LABELS_VI = {
    str(RDFS.label):       "Tên gọi",
    str(RDFS.comment):     "Mô tả",
    str(DBO.country):      "Quốc gia",
    str(DBO.capital):      "Thủ đô",
    str(DBO.populationTotal): "Dân số",
    str(DBO.areaTotal):    "Diện tích (km²)",
    str(GEO.lat):          "Vĩ độ",
    str(GEO.long):         "Kinh độ",
    str(DBO.foundingDate): "Ngày thành lập",
    str(DBO.birthDate):    "Ngày sinh",
    str(DBO.deathDate):    "Ngày mất",
    str(DBO.birthPlace):   "Nơi sinh",
    str(DBO.nationality):  "Quốc tịch",
    str(DBO.occupation):   "Nghề nghiệp",
    str(DBO.city):         "Thành phố",
    str(DBO.location):     "Vị trí",
    str(DBO.formerName):   "Tên cũ",
    str(DBO.currency):     "Đơn vị tiền tệ",
    str(DBO.officialLanguage): "Ngôn ngữ chính thức",
    str(DBO.origin):       "Nguồn gốc",
    str(DBO.spokenIn):     "Sử dụng tại",
    str(OWL.sameAs):       "Liên kết ngoài",
    str(FOAF.depiction):   "Hình ảnh",
    str(FOAF.homepage):    "Trang web",
    str(DCTERMS.subject):  "Chủ đề",
    # Wikidata direct properties (phổ biến)
    "http://www.wikidata.org/prop/direct/P31": "instance_of (P31)",
    "http://www.wikidata.org/prop/direct/P17": "Quốc gia (P17)",
    "http://www.wikidata.org/prop/direct/P27": "Quốc tịch (P27)",
    "http://www.wikidata.org/prop/direct/P131": "Thuộc đơn vị hành chính (P131)",
    "http://www.wikidata.org/prop/direct/P625": "Tọa độ (P625)",
    "http://www.wikidata.org/prop/direct/P1082": "Dân số (P1082)",
    "http://www.wikidata.org/prop/direct/P2046": "Diện tích (P2046)",
    "http://www.wikidata.org/prop/direct/P571": "Ngày thành lập (P571)",
    "http://www.wikidata.org/prop/direct/P569": "Ngày sinh (P569)",
    "http://www.wikidata.org/prop/direct/P570": "Ngày mất (P570)",
    "http://www.wikidata.org/prop/direct/P19": "Nơi sinh (P19)",
    "http://www.wikidata.org/prop/direct/P20": "Nơi mất (P20)",
    "http://www.wikidata.org/prop/direct/P106": "Nghề nghiệp (P106)",
    "http://www.wikidata.org/prop/direct/P18": "Hình ảnh (P18)",
    "http://www.wikidata.org/prop/direct/P856": "Trang web chính thức (P856)",
    "http://www.wikidata.org/prop/direct/P735": "Tên riêng (P735)",
    "http://www.wikidata.org/prop/direct/P734": "Họ (P734)",
    "http://www.wikidata.org/prop/direct/P21": "Giới tính (P21)",
    "http://www.wikidata.org/prop/direct/P166": "Giải thưởng (P166)",
    "http://www.wikidata.org/prop/direct/P463": "Thành viên của (P463)",
    "http://www.wikidata.org/prop/direct/P39": "Chức vụ (P39)",
    "http://www.wikidata.org/prop/direct/P54": "Đội/CLB (P54)",
    "http://www.wikidata.org/prop/direct/P69": "Học tại (P69)",
    "http://www.wikidata.org/prop/direct/P101": "Lĩnh vực hoạt động (P101)",
    "http://www.wikidata.org/prop/direct/P276": "Địa điểm (P276)",
    "http://www.wikidata.org/prop/direct/P159": "Trụ sở chính (P159)",
    "http://www.wikidata.org/prop/direct/P580": "Bắt đầu (P580)",
    "http://www.wikidata.org/prop/direct/P582": "Kết thúc (P582)",
    "http://www.wikidata.org/prop/direct/P361": "Thuộc một phần của (P361)",
    "http://www.wikidata.org/prop/direct/P460": "Được cho là giống (P460)",
}


class GraphService:
    """Quản lý RDF graph với lựa chọn Oxigraph hoặc Fuseki (SPARQL endpoint)."""

    def __init__(self):
        sparql_endpoint = os.getenv("SPARQL_ENDPOINT")
        
        if sparql_endpoint:
            # Sử dụng Apache Jena Fuseki
            logger.info(f"Using SPARQL endpoint: {sparql_endpoint}")
            # Dùng SPARQLUpdateStore để có quyền ghi (query + update)
            update_endpoint = sparql_endpoint.replace("/sparql", "/update").replace("/query", "/update")
            
            user = os.getenv("FUSEKI_USER")
            password = os.getenv("FUSEKI_PASSWORD")
            auth = (user, password) if user and password else None
            
            store = SPARQLUpdateStore(query_endpoint=sparql_endpoint, update_endpoint=update_endpoint, auth=auth)
            self.graph = Graph(store=store)
            self.is_remote = True
        else:
            # Sử dụng Oxigraph nội bộ (đổi OXIGRAPH_DB_PATH nếu bị lock bởi tiến trình khác)
            db_path = os.getenv("OXIGRAPH_DB_PATH", "oxigraph_db")
            logger.info(f"Using local Oxigraph store at: {db_path}")
            self.graph = Graph(store="Oxigraph")
            self.graph.open(db_path)
            self.is_remote = False
        
        self._bind_namespaces()
        self._ontology_graph_cache: dict[tuple[int, str, str], tuple[float, dict[str, list[dict[str, Any]]]]] = {}
        self._uri_label_cache: dict[str, str] = {}

    def _bind_namespaces(self):
        self.graph.bind("dbo",    DBO)
        self.graph.bind("dbp",    DBP)
        self.graph.bind("foaf",   FOAF)
        self.graph.bind("geo",    GEO)
        self.graph.bind("vidb",   VIDB)
        self.graph.bind("viprop", VIPROP)
        self.graph.bind("dct",    DCTERMS)
        self.graph.bind("wd",     WD)
        self.graph.bind("wdt",    WDT)

    def _decode_resource_name(self, raw_name: str) -> str:
        """Decode percent-encoded resource name for UI labels."""
        return unquote(raw_name).replace("_", " ")

    def _fallback_label(self, label: str | None, resource_name: str) -> str:
        """Return cleaned label or decoded resource name when missing."""
        if label and label.strip():
            return label.strip()
        return self._decode_resource_name(resource_name)

    def _extract_search_terms(self, text: str, max_terms: int = 6) -> list[str]:
        """Normalize free-form query text into meaningful search terms."""
        if not text:
            return []
        raw = re.sub(r"[^\w\sÀ-ỹà-ỹ]+", " ", text, flags=re.UNICODE)
        chunks = [c.strip() for c in re.split(r"\s{2,}", raw) if c.strip()]
        if not chunks:
            chunks = [raw.strip()]

        terms: list[str] = []
        for chunk in chunks:
            if len(chunk) >= 2:
                terms.append(chunk)
            words = [w for w in chunk.split() if len(w) >= 2]
            if len(words) >= 2:
                # Add sliding bi-grams to support phrases like "bách khoa", "hồ chí minh"
                for i in range(len(words) - 1):
                    terms.append(f"{words[i]} {words[i + 1]}")
        # De-duplicate while preserving order
        unique: list[str] = []
        seen = set()
        for t in terms:
            key = t.lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(t)
            if len(unique) >= max_terms:
                break
        return unique

    def _sparql_escape_literal(self, value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')

    def _normalize_no_diacritics(self, text: str) -> str:
        normalized = unicodedata.normalize("NFD", text or "")
        ascii_like = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
        return ascii_like.lower().strip()

    def _is_good_suggestion_label(self, text: str) -> bool:
        if not text:
            return False
        s = text.strip()
        if len(s) < 3 or len(s) > 120:
            return False
        # Reject noisy labels often seen in imported dumps.
        if not s[0].isalpha():
            return False
        if s[0] in "\"'$%&*.,:;!?-_/\\()[]{}":
            return False
        if any(x in s for x in ["{{", "}}", "[[", "]]", "http://", "https://"]):
            return False
        # Keep only labels with reasonable ratio of letters/spaces/digits.
        allowed = sum(1 for ch in s if ch.isalnum() or ch.isspace() or ch in "-–,./()")
        return allowed / max(len(s), 1) >= 0.8

    def _parse_rdf_file(self, filepath: str) -> None:
        fmt = (
            "turtle"
            if filepath.endswith(".ttl")
            else "n3"
            if filepath.endswith(".n3")
            else "nt"
            if filepath.endswith(".nt")
            else "xml"
        )
        self.graph.parse(filepath, format=fmt)
        logger.info("✅ Đã import: %s", filepath)

    def _exclude_basenames_from_env(self) -> set[str]:
        raw = os.getenv("RDF_EXCLUDE", "").strip()
        if not raw:
            return set()
        return {os.path.basename(x.strip()) for x in raw.split(",") if x.strip()}

    def _begin_local_load(self) -> bool:
        """
        Chuẩn bị load vào Oxigraph: trả False nếu remote hoặc DB đã có và không RDF_FORCE_RELOAD.
        """
        if self.is_remote:
            try:
                count = len(self)
                logger.info(f"🔗 Đang kết nối tới Fuseki remote. Hiện có {count} triples.")
            except Exception as e:
                logger.warning(f"⚠️ Không thể đếm triples từ Fuseki: {e}")
            return False

        try:
            current_triples = len(self)
        except Exception:
            current_triples = 0

        force_reload = os.getenv("RDF_FORCE_RELOAD", "").lower() in ("1", "true", "yes")
        if current_triples > 0 and not force_reload:
            logger.info(f"📦 DB đã có sẵn {current_triples} triples. Bỏ qua việc load.")
            return False

        if force_reload and current_triples > 0:
            logger.info("🔄 RDF_FORCE_RELOAD: xóa toàn bộ triple local rồi nạp lại.")
            self.graph.remove((None, None, None))

        return True

    def load_files(self, filepaths: list[str]) -> None:
        """Nạp đúng danh sách file RDF (đường dẫn tuyệt đối hoặc đã resolve)."""
        if not self._begin_local_load():
            return
        logger.info("📂 RDF_DATA_SOURCES: nạp %s file…", len(filepaths))
        for filepath in filepaths:
            filepath = os.path.normpath(filepath)
            if not os.path.isfile(filepath):
                logger.warning("⚠️ Bỏ qua (không tìm thấy file): %s", filepath)
                continue
            try:
                self._parse_rdf_file(filepath)
            except Exception as e:
                logger.error("❌ Lỗi khi import %s: %s", filepath, e)
        logger.info("🏁 Hoàn thành import (danh sách file).")

    def load_directory(self, directory: str):
        """Tải mọi *.ttl / *.rdf / *.nt / *.n3 trong thư mục (trừ tên trong RDF_EXCLUDE)."""
        if not self._begin_local_load():
            return

        exclude = self._exclude_basenames_from_env()
        if exclude:
            logger.info("🚫 RDF_EXCLUDE: %s", ", ".join(sorted(exclude)))

        logger.info(f"📂 Đang load dữ liệu từ thư mục: {directory}...")
        patterns = ["*.ttl", "*.rdf", "*.nt", "*.n3"]
        for pattern in patterns:
            for filepath in sorted(glob.glob(os.path.join(directory, pattern))):
                base = os.path.basename(filepath)
                if base in exclude:
                    logger.info("⏭️ Bỏ qua (exclude): %s", base)
                    continue
                try:
                    self._parse_rdf_file(filepath)
                except Exception as e:
                    logger.error(f"❌ Lỗi khi import {filepath}: {e}")

        logger.info("🏁 Hoàn thành import.")

    def __len__(self):
        if self.is_remote:
            count_query = "SELECT (COUNT(*) as ?count) WHERE { ?s ?p ?o }"
            try:
                result = list(self.graph.query(count_query))
                if result and result[0][0] is not None:
                    return int(result[0][0])
            except Exception as e:
                logger.warning(f"__len__ query failed: {e}")
            return 0
        return len(self.graph)

    # ── Query helpers ──────────────────────────────────────────

    def get_entity(self, name: str) -> dict[str, Any] | None:
        """Lấy toàn bộ thông tin về một entity theo tên."""
        uri = self._resolve_entity_uri(name)
        if uri is None:
            return None

        if self.is_remote:
            triples = self._fetch_entity_triples(uri)
            label_vi, label_en, comment_vi, comment_en = self._extract_labels_and_comments(triples, name)
            types = self._extract_types(triples)
            depiction = self._extract_first_uri(triples, FOAF.depiction)
            same_as = self._extract_all_uris(triples, OWL.sameAs)
            lat = self._extract_first_literal(triples, GEO.lat)
            lon = self._extract_first_literal(triples, GEO.long)
            props = self._build_props_from_triples(triples)
        else:
            label_vi   = self._get_lang(uri, RDFS.label, "vi") or name.replace("_", " ")
            label_en   = self._get_lang(uri, RDFS.label, "en")
            comment_vi = self._get_lang(uri, RDFS.comment, "vi")
            comment_en = self._get_lang(uri, RDFS.comment, "en")

            types = []
            for _, _, t in self.graph.triples((uri, RDF.type, None)):
                ts = str(t)
                if ts in TYPE_LABELS:
                    icon, label = TYPE_LABELS[ts]
                    types.append({"uri": ts, "label": label, "icon": icon})

            depiction = None
            for _, _, img in self.graph.triples((uri, FOAF.depiction, None)):
                depiction = str(img)
                break

            same_as = []
            for _, _, sa in self.graph.triples((uri, OWL.sameAs, None)):
                same_as.append(str(sa))

            lat = self._get_value(uri, GEO.lat)
            lon = self._get_value(uri, GEO.long)
            props = self._build_props(uri)

        comment_vi = comment_vi or self._fallback_entity_comment(uri, props)

        return {
            "uri":        str(uri),
            "name":       name,
            "label_vi":   label_vi,
            "label_en":   label_en,
            "comment_vi": comment_vi,
            "comment_en": comment_en,
            "types":      types,
            "depiction":  depiction,
            "same_as":    same_as,
            "lat":        lat,
            "lon":        lon,
            "props":      props,
            "related_entities": self._extract_related_entities(props, str(uri)),
        }

    def _resolve_entity_uri(self, name: str) -> URIRef | None:
        vi_base = "http://vi.dbpedia.org/resource/"
        wd_base = "http://www.wikidata.org/entity/"
        encoded_name = quote(name, safe=",_-().~")
        candidates: list[URIRef] = []

        # Full URI path (e.g. pasted from search results)
        if name.startswith("http://") or name.startswith("https://"):
            candidates.append(URIRef(name))

        # Compact ID path (e.g. /resource/Q1858 should resolve to Wikidata)
        if re.fullmatch(r"Q\d+", name, flags=re.I):
            qid = name.upper()
            candidates.append(URIRef(f"{wd_base}{qid}"))
            if encoded_name != qid:
                candidates.append(URIRef(f"{wd_base}{quote(qid, safe=',_-().~')}"))

        # Legacy VI-DBpedia resource fallback
        candidates.append(URIRef(f"{vi_base}{name}"))
        if encoded_name != name:
            candidates.append(URIRef(f"{vi_base}{encoded_name}"))

        for uri in candidates:
            exists_query = f"ASK {{ <{uri}> ?p ?o }}"
            try:
                if bool(self.graph.query(exists_query)):
                    return uri
            except Exception as e:
                logger.debug(f"ASK failed for {uri}: {e}")
                continue
        return None

    def _fetch_entity_triples(self, uri: URIRef) -> list[tuple[URIRef, rdflib.term.Node]]:
        query = f"SELECT ?p ?o WHERE {{ <{uri}> ?p ?o }}"
        triples: list[tuple[URIRef, rdflib.term.Node]] = []
        try:
            for row in self.graph.query(query):
                if row.p is not None and row.o is not None:
                    triples.append((row.p, row.o))
        except Exception as e:
            logger.error(f"Entity fetch error for {uri}: {e}")
        return triples

    def _extract_labels_and_comments(self, triples, fallback_name: str):
        label_vi = fallback_name.replace("_", " ")
        label_en = None
        comment_vi = None
        comment_en = None
        for p, o in triples:
            if str(p) == str(RDFS.label) and isinstance(o, Literal):
                if o.language == "vi" and label_vi == fallback_name.replace("_", " "):
                    label_vi = str(o)
                elif o.language == "en" and label_en is None:
                    label_en = str(o)
            if str(p) == str(RDFS.comment) and isinstance(o, Literal):
                if o.language == "vi" and comment_vi is None:
                    comment_vi = str(o)
                elif o.language == "en" and comment_en is None:
                    comment_en = str(o)
        return label_vi, label_en, comment_vi, comment_en

    def _extract_types(self, triples):
        types = []
        for p, o in triples:
            if str(p) != str(RDF.type):
                continue
            ts = str(o)
            if ts in TYPE_LABELS:
                icon, label = TYPE_LABELS[ts]
                types.append({"uri": ts, "label": label, "icon": icon})
        return types

    def _extract_first_uri(self, triples, predicate: URIRef) -> str | None:
        pred = str(predicate)
        for p, o in triples:
            if str(p) == pred and isinstance(o, URIRef):
                return str(o)
        return None

    def _extract_all_uris(self, triples, predicate: URIRef) -> list[str]:
        pred = str(predicate)
        vals: list[str] = []
        for p, o in triples:
            if str(p) == pred and isinstance(o, URIRef):
                vals.append(str(o))
        return vals

    def _extract_first_literal(self, triples, predicate: URIRef) -> str | None:
        pred = str(predicate)
        for p, o in triples:
            if str(p) == pred:
                return str(o)
        return None

    def _build_props_from_triples(self, triples: list[tuple[URIRef, rdflib.term.Node]]) -> list[dict]:
        skip = {str(FOAF.depiction), str(OWL.sameAs), str(RDF.type)}
        groups: dict[str, dict[str, Any]] = {}
        for p, o in triples:
            ps = str(p)
            if ps in skip:
                continue
            label = PROP_LABELS_VI.get(ps, ps.split("/")[-1].split("#")[-1])
            value = self._format_object(o)
            if value:
                bucket = groups.setdefault(ps, {"label": label, "uri": self._property_doc_link(ps), "values": []})
                bucket["values"].append(value)
        return list(groups.values())

    def _build_props(self, uri: URIRef) -> list[dict]:
        """Tạo danh sách properties hiển thị (có nhãn tiếng Việt)."""
        skip = {str(FOAF.depiction), str(OWL.sameAs), str(RDF.type)}
        groups: dict[str, dict[str, Any]] = {}

        for _, p, o in self.graph.triples((uri, None, None)):
            ps = str(p)
            if ps in skip:
                continue
            label = PROP_LABELS_VI.get(ps, ps.split("/")[-1].split("#")[-1])
            value = self._format_object(o)
            if value:
                bucket = groups.setdefault(ps, {"label": label, "uri": self._property_doc_link(ps), "values": []})
                bucket["values"].append(value)

        return list(groups.values())

    def _property_doc_link(self, predicate_uri: str) -> str | None:
        """Link tài liệu cho predicate khi biết nguồn chuẩn (ưu tiên Wikidata Property)."""
        if predicate_uri.startswith("http://www.wikidata.org/prop/direct/P"):
            pid = predicate_uri.rsplit("/", 1)[-1]
            return f"https://www.wikidata.org/wiki/Property:{pid}"
        return None

    def _extract_related_entities(
        self,
        props: list[dict],
        entity_uri: str,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Extract one-hop related internal entities from property values."""
        related_map: dict[str, dict[str, Any]] = {}
        for prop in props:
            prop_label = str(prop.get("label", ""))
            for value in prop.get("values", []):
                if not isinstance(value, dict) or value.get("type") != "internal_link":
                    continue
                uri = str(value.get("uri", ""))
                if not uri or uri == entity_uri:
                    continue
                name = str(value.get("name", ""))
                label = str(value.get("label", name.replace("_", " ")))
                item = related_map.get(uri)
                if item is None:
                    related_map[uri] = {
                        "uri": uri,
                        "name": name,
                        "label": label,
                        "score": 1,
                        "via_props": [prop_label] if prop_label else [],
                    }
                else:
                    item["score"] += 1
                    if prop_label and prop_label not in item["via_props"]:
                        item["via_props"].append(prop_label)

        ranked = sorted(
            related_map.values(),
            key=lambda x: (-int(x["score"]), str(x["label"]).lower()),
        )
        return ranked[:limit]

    def _format_object(self, obj) -> dict | None:
        if isinstance(obj, URIRef):
            s = str(obj)
            if s.startswith("http://vi.dbpedia.org/resource/"):
                name = s.split("/")[-1]
                label = self._label_for_internal_uri(s)
                return {"type": "internal_link", "uri": s, "name": name, "label": label}
            if s.startswith("http://www.wikidata.org/entity/"):
                name = s.split("/")[-1]
                label = self._label_for_internal_uri(s)
                return {"type": "internal_link", "uri": s, "name": name, "label": label}
            return {"type": "external_link", "uri": s, "label": s}
        if isinstance(obj, Literal):
            lang = obj.language
            val  = str(obj)
            if lang == "vi":
                return {"type": "literal_vi", "value": val}
            if lang == "en":
                return {"type": "literal_en", "value": val}
            return {"type": "literal", "value": val}
        return None

    def _label_for_internal_uri(self, uri_str: str) -> str:
        """
        Resolve human-readable label for internal links.
        Prefer vi/en rdfs:label; fallback to decoded local name.
        """
        cached = self._uri_label_cache.get(uri_str)
        if cached:
            return cached

        tail = uri_str.rstrip("/").split("/")[-1]
        default_label = self._decode_resource_name(tail)
        uri = URIRef(uri_str)

        try:
            label_vi = self._get_lang(uri, RDFS.label, "vi")
            if label_vi:
                self._uri_label_cache[uri_str] = label_vi
                return label_vi
            label_en = self._get_lang(uri, RDFS.label, "en")
            if label_en:
                self._uri_label_cache[uri_str] = label_en
                return label_en
        except Exception:
            pass

        self._uri_label_cache[uri_str] = default_label
        return default_label

    def _get_lang(self, uri, pred, lang: str) -> str | None:
        query = f"""
        SELECT ?o WHERE {{
          <{uri}> <{pred}> ?o .
          FILTER(lang(?o) = "{lang}")
        }} LIMIT 1
        """
        results = self.graph.query(query)
        for row in results:
            return str(row[0])
        return None

    def _get_value(self, uri, pred) -> str | None:
        for _, _, o in self.graph.triples((uri, pred, None)):
            return str(o)
        return None

    def _first_prop_value_label(self, props: list[dict], prop_keys: list[str]) -> str | None:
        key_set = set(prop_keys)
        for prop in props:
            label = str(prop.get("label", ""))
            if label not in key_set:
                continue
            for v in prop.get("values", []):
                if not isinstance(v, dict):
                    continue
                if v.get("type") in {"internal_link", "external_link"}:
                    text = str(v.get("label") or v.get("name") or "").strip()
                else:
                    text = str(v.get("value") or "").strip()
                if text:
                    return text
        return None

    def _fallback_entity_comment(self, uri: URIRef, props: list[dict]) -> str | None:
        """
        Fallback mô tả cho dữ liệu Wikidata khi thiếu rdfs:comment.
        Ưu tiên P31 (instance of), sau đó bổ sung thông tin ngữ cảnh nếu có.
        """
        type_label = self._first_prop_value_label(props, ["P31", "type"])
        nation = self._first_prop_value_label(props, ["P17", "country", "nationality", "P27"])
        place = self._first_prop_value_label(props, ["P131", "location", "city", "P159"])
        job = self._first_prop_value_label(props, ["P106", "occupation"])

        uri_text = str(uri)
        if not any([type_label, nation, place, job]):
            if "wikidata.org/entity/" in uri_text:
                return "Thực thể Wikidata (chưa có mô tả chi tiết trong tập con dữ liệu)."
            return None

        parts: list[str] = []
        if type_label:
            parts.append(f"Kiểu: {type_label}")
        if nation:
            parts.append(f"Thuộc: {nation}")
        if place:
            parts.append(f"Vị trí: {place}")
        if job:
            parts.append(f"Nghề nghiệp: {job}")
        return " • ".join(parts)

    def search(self, query: str, limit: int = 20) -> list[dict]:
        """Tìm kiếm entity theo tên (label) tiếng Việt bằng SPARQL."""
        terms = self._extract_search_terms(query, max_terms=6)
        if not terms:
            return []
        term_filters = " || ".join(
            f'CONTAINS(LCASE(STR(?label)), LCASE("{self._sparql_escape_literal(t)}"))'
            for t in terms
        )
        sparql = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX foaf: <http://xmlns.com/foaf/0.1/>
        PREFIX dbo: <http://dbpedia.org/ontology/>

        SELECT DISTINCT ?s ?label ?comment ?img WHERE {{
          ?s rdfs:label ?label .
          FILTER({term_filters})
          FILTER(lang(?label) = "vi")
          
          OPTIONAL {{ ?s rdfs:comment ?comment . FILTER(lang(?comment) = "vi") }}
          OPTIONAL {{ ?s foaf:depiction ?img }}
        }} LIMIT {limit}
        """
        
        results = []
        try:
            query_results = self.graph.query(sparql)
            for row in query_results:
                s         = row.s
                label_vi  = str(row.label)
                comment   = str(row.comment) if row.comment else ""
                depiction = str(row.img) if row.img else None
                name      = str(s).split("/")[-1]
                decoded_name = self._decode_resource_name(name)
                safe_label = self._fallback_label(label_vi, name)

                # Dữ liệu Wikidata subset thường thiếu rdfs:comment, nên fallback ngắn gọn.
                if not comment:
                    uri_ref = URIRef(str(s))
                    p31 = self._get_value(uri_ref, URIRef("http://www.wikidata.org/prop/direct/P31"))
                    if p31:
                        tail = str(p31).rstrip("/").split("/")[-1]
                        comment = f"Thực thể Wikidata (P31: {tail})"
                    elif str(s).startswith("http://www.wikidata.org/entity/"):
                        comment = "Thực thể Wikidata."

                results.append({
                    "uri":       str(s),
                    "name":      name,
                    "name_decoded": decoded_name,
                    "label_vi":  safe_label,
                    "comment":   comment[:160] + "…" if len(comment) > 160 else comment,
                    "depiction": depiction,
                    "types":     [],
                })
        except Exception as e:
            logger.error(f"Search error: {e}")
            
        return results

    def get_search_suggestions(self, prefix: str = "", limit: int = 8) -> list[str]:
        """Lấy danh sách gợi ý tìm kiếm theo dữ liệu thật."""
        terms = self._extract_search_terms(prefix, max_terms=1)
        safe_prefix = terms[-1] if terms else ""
        safe_prefix = self._sparql_escape_literal(safe_prefix)

        def prepend_pinned(items: list[str]) -> list[str]:
            pinned: list[str] = []
            prefix_norm = self._normalize_no_diacritics(safe_prefix)
            for hint in PINNED_SEARCH_HINTS:
                hint_norm = self._normalize_no_diacritics(hint)
                if prefix_norm and prefix_norm not in hint_norm:
                    continue
                if hint not in pinned:
                    pinned.append(hint)
            merged: list[str] = []
            for x in pinned + items:
                if x not in merged:
                    merged.append(x)
                if len(merged) >= limit:
                    break
            return merged

        # When user has not typed anything, show "popular" entities
        # from meaningful ontology classes (person/place/region/...).
        if not safe_prefix:
            return prepend_pinned(self.get_popular_search_suggestions(limit=limit))

        if safe_prefix:
            filter_clause = f'FILTER(CONTAINS(LCASE(STR(?label)), LCASE("{safe_prefix}")))'
        else:
            filter_clause = ""

        sparql = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT DISTINCT ?label WHERE {{
          ?s rdfs:label ?label .
          FILTER(lang(?label) = "vi")
          {filter_clause}
        }}
        ORDER BY STRLEN(STR(?label)) ?label
        LIMIT {limit}
        """

        suggestions: list[str] = []
        try:
            for row in self.graph.query(sparql):
                if row.label:
                    text = str(row.label).strip()
                    if self._is_good_suggestion_label(text) and text not in suggestions:
                        suggestions.append(text)
        except Exception as e:
            logger.error(f"Search suggestion error: {e}")
        return prepend_pinned(suggestions)

    def get_popular_search_suggestions(self, limit: int = 8) -> list[str]:
        """Popular search suggestions (real entities) from key ontology types."""
        query_limit = max(limit * 25, 120)
        sparql = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX dbo:  <http://dbpedia.org/ontology/>
        SELECT ?label (COUNT(?p) AS ?score) WHERE {{
          ?s rdfs:label ?label ;
             a ?type ;
             ?p ?o .
          FILTER(lang(?label) = "vi")
          FILTER(?type IN (
            dbo:Person,
            dbo:PopulatedPlace,
            dbo:AdministrativeRegion,
            dbo:Royalty,
            dbo:Film,
            dbo:MusicalArtist
          ))
        }}
        GROUP BY ?label
        ORDER BY DESC(?score)
        LIMIT {query_limit}
        """

        suggestions: list[str] = []
        try:
            for row in self.graph.query(sparql):
                text = str(row.label).strip() if row.label else ""
                if self._is_good_suggestion_label(text) and text not in suggestions:
                    suggestions.append(text)
                    if len(suggestions) >= limit:
                        break
        except Exception as e:
            logger.error(f"Popular search suggestion error: {e}")
        return suggestions

    def get_featured_entities(self, limit: int = 6) -> list[dict]:
        """Entity giới thiệu trên trang chủ: danh nhân lịch sử & địa danh trọng điểm (danh sách cố định)."""
        results: list[dict] = []
        items = FEATURED_HOME_ITEMS[: max(1, limit)]
        for item in items:
            slug = item.get("slug", "")
            role = item.get("role", "figure")
            ui = FEATURED_ROLE_UI.get(role, FEATURED_ROLE_UI["figure"])
            uri = self._resolve_entity_uri(slug)
            if uri is None:
                logger.warning("Featured slug not in graph: %s", slug)
                continue
            sparql = f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            PREFIX foaf: <http://xmlns.com/foaf/0.1/>
            SELECT ?label ?comment ?img WHERE {{
              <{uri}> rdfs:label ?label .
              FILTER(lang(?label) = "vi")
              OPTIONAL {{ <{uri}> rdfs:comment ?comment . FILTER(lang(?comment) = "vi") }}
              OPTIONAL {{ <{uri}> foaf:depiction ?img }}
            }}
            LIMIT 1
            """
            try:
                rows = list(self.graph.query(sparql))
            except Exception as e:
                logger.error("Featured entity query error for %s: %s", slug, e)
                continue
            if not rows:
                continue
            row = rows[0]
            name = str(uri).split("/")[-1]
            decoded_name = self._decode_resource_name(name)
            comment = str(row.comment) if row.comment else ""
            row_label = str(row.label) if row.label else None
            safe_label = self._fallback_label(row_label, name)
            depiction = str(row.img) if row.img else ""
            results.append({
                "name": name,
                "name_decoded": decoded_name,
                "label_vi": safe_label,
                "comment": comment[:120] + "…" if len(comment) > 120 else comment,
                "depiction": depiction,
                "type_icon": ui["type_icon"],
                "type_label": ui["type_label"],
                "role": role,
                "card_class": ui["card_class"],
            })
        return results

    def _scalar_count(self, query: str) -> int:
        try:
            rows = list(self.graph.query(query))
            if not rows or rows[0][0] is None:
                return 0
            return int(rows[0][0])
        except Exception as e:
            logger.warning("Count query failed: %s", e)
            return 0

    def get_stats(self) -> dict:
        """Thống kê cơ bản về graph (DBpedia VI + Wikidata). Truy vấn đơn giản để Oxigraph/rdflib ổn định."""
        try:
            total = len(self)
            # Không dùng isIRI: một số backend SPARQL xử lý khác nhau với Oxigraph.
            subjects = self._scalar_count(
                """
                SELECT (COUNT(DISTINCT ?s) AS ?count) WHERE {
                  ?s ?p ?o .
                  FILTER(
                    STRSTARTS(STR(?s), "http://www.wikidata.org/entity/") ||
                    STRSTARTS(STR(?s), "http://vi.dbpedia.org/resource/")
                  )
                }
                """
            )
            c_dbp = self._scalar_count(
                """
                SELECT (COUNT(DISTINCT ?c) AS ?count) WHERE {
                  {
                    ?s a ?c .
                  }
                  UNION
                  {
                    ?c a <http://www.w3.org/2002/07/owl#Class> .
                  }
                  FILTER(?c != <http://www.w3.org/2002/07/owl#Thing>)
                  FILTER(
                    STRSTARTS(STR(?c), "http://dbpedia.org/ontology/") ||
                    STRSTARTS(STR(?c), "http://vi.dbpedia.org/ontology/")
                  )
                }
                """
            )
            c_wd = self._scalar_count(
                """
                SELECT (COUNT(DISTINCT ?c) AS ?count) WHERE {
                  ?x <http://www.wikidata.org/prop/direct/P31> ?c .
                  FILTER(STRSTARTS(STR(?c), "http://www.wikidata.org/entity/"))
                }
                """
            )
            classes = c_dbp + c_wd

            return {
                "total_triples": total,
                "total_entities": subjects,
                "total_classes": classes,
            }
        except Exception as e:
            logger.error(f"Stats error: {e}")
            return {"total_triples": 0, "total_entities": 0, "total_classes": 0}

    def _ontology_label_from_uri(self, uri: str) -> str:
        if "#" in uri:
            return uri.split("#")[-1]
        return uri.rstrip("/").split("/")[-1]

    def _ontology_keyword_clause(self, keyword: str | None) -> str:
        if not keyword:
            return ""
        safe = keyword.replace("\\", "\\\\").replace('"', '\\"')
        return f'FILTER(CONTAINS(LCASE(STR(?c)), LCASE("{safe}")))'

    def get_ontology_class_count(self, keyword: str | None = None) -> int:
        """Đếm tổng số class ontology theo từ khóa."""
        keyword_clause = self._ontology_keyword_clause(keyword)
        query = f"""
        SELECT (COUNT(DISTINCT ?c) AS ?total)
        WHERE {{
          {{
            ?inst a ?c .
          }}
          UNION
          {{
            ?c a <http://www.w3.org/2002/07/owl#Class> .
          }}
          FILTER(isIRI(?c))
          FILTER(
            CONTAINS(STR(?c), "dbpedia.org/ontology/") ||
            CONTAINS(STR(?c), "vi.dbpedia.org/ontology/")
          )
          {keyword_clause}
        }}
        """
        try:
            rows = list(self.graph.query(query))
            if rows and rows[0][0] is not None:
                return int(rows[0][0])
        except Exception as e:
            logger.error(f"Ontology class count query error: {e}")
        return 0

    def get_ontology_classes(
        self,
        limit: int = 200,
        offset: int = 0,
        keyword: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lấy danh sách ontology classes và số instance."""
        keyword_clause = self._ontology_keyword_clause(keyword)
        query = f"""
        SELECT ?c
               (COUNT(DISTINCT ?inst) AS ?instances)
        WHERE {{
          {{
            ?inst a ?c .
          }}
          UNION
          {{
            ?c a <http://www.w3.org/2002/07/owl#Class> .
          }}
          FILTER(isIRI(?c))
          FILTER(
            CONTAINS(STR(?c), "dbpedia.org/ontology/") ||
            CONTAINS(STR(?c), "vi.dbpedia.org/ontology/")
          )
          {keyword_clause}
        }}
        GROUP BY ?c
        ORDER BY DESC(?instances)
        LIMIT {limit}
        OFFSET {offset}
        """
        classes: list[dict[str, Any]] = []
        try:
            for row in self.graph.query(query):
                class_uri = str(row["c"])
                instances_val = getattr(row, "instances", None)
                label_vi = None
                label_en = None
                classes.append({
                    "uri": class_uri,
                    "name": self._ontology_label_from_uri(class_uri),
                    "label_vi": label_vi,
                    "label_en": label_en,
                    "label": label_vi or label_en or self._ontology_label_from_uri(class_uri),
                    "instances": int(instances_val) if instances_val is not None else 0,
                })
        except Exception as e:
            logger.error(f"Ontology classes query error: {e}")
        return classes

    def get_ontology_predicate_count(self, keyword: str | None = None) -> int:
        """Đếm tổng số predicate ontology theo từ khóa."""
        keyword_clause = ""
        if keyword:
            safe = keyword.replace("\\", "\\\\").replace('"', '\\"')
            keyword_clause = f'FILTER(CONTAINS(LCASE(STR(?p)), LCASE("{safe}")))'
        query = f"""
        SELECT (COUNT(DISTINCT ?p) AS ?total)
        WHERE {{
          ?s ?p ?o .
          FILTER(isIRI(?p))
          FILTER(
            CONTAINS(STR(?p), "dbpedia.org/ontology/") ||
            CONTAINS(STR(?p), "vi.dbpedia.org/ontology/") ||
            CONTAINS(STR(?p), "dbpedia.org/property/") ||
            CONTAINS(STR(?p), "vi.dbpedia.org/property/")
          )
          {keyword_clause}
        }}
        """
        try:
            rows = list(self.graph.query(query))
            if rows and rows[0][0] is not None:
                return int(rows[0][0])
        except Exception as e:
            logger.error(f"Ontology predicate count query error: {e}")
        return 0

    def get_ontology_predicates(
        self,
        limit: int = 120,
        offset: int = 0,
        keyword: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lấy danh sách predicate ontology và số lần sử dụng."""
        keyword_clause = ""
        if keyword:
            safe = keyword.replace("\\", "\\\\").replace('"', '\\"')
            keyword_clause = f'FILTER(CONTAINS(LCASE(STR(?p)), LCASE("{safe}")))'
        query = f"""
        SELECT ?p (COUNT(*) AS ?usage)
        WHERE {{
          ?s ?p ?o .
          FILTER(isIRI(?p))
          FILTER(
            CONTAINS(STR(?p), "dbpedia.org/ontology/") ||
            CONTAINS(STR(?p), "vi.dbpedia.org/ontology/") ||
            CONTAINS(STR(?p), "dbpedia.org/property/") ||
            CONTAINS(STR(?p), "vi.dbpedia.org/property/")
          )
          {keyword_clause}
        }}
        GROUP BY ?p
        ORDER BY DESC(?usage)
        LIMIT {limit}
        OFFSET {offset}
        """
        predicates: list[dict[str, Any]] = []
        try:
            for row in self.graph.query(query):
                pred_uri = str(row["p"])
                usage_val = getattr(row, "usage", None)
                predicates.append({
                    "uri": pred_uri,
                    "name": self._ontology_label_from_uri(pred_uri),
                    "label": self._ontology_label_from_uri(pred_uri),
                    "usage": int(usage_val) if usage_val is not None else 0,
                })
        except Exception as e:
            logger.error(f"Ontology predicates query error: {e}")
        return predicates

    def get_ontology_graph(
        self,
        limit_nodes: int = 120,
        mode: str = "hierarchy",
        relation: str = "all",
    ) -> dict[str, list[dict[str, Any]]]:
        """Tạo dữ liệu nodes/edges ontology từ quan hệ có thật trong dữ liệu."""
        cache_key = (limit_nodes, mode, relation)
        now = time.time()
        cached = self._ontology_graph_cache.get(cache_key)
        if cached:
            ts, payload = cached
            if now - ts < 120:
                return payload

        classes = self.get_ontology_classes(limit=limit_nodes)
        nodes = [{"id": c["uri"], "label": c["label"], "instances": c["instances"], "kind": "class"} for c in classes]
        class_set = {c["uri"] for c in classes}
        node_ids = {n["id"] for n in nodes}
        edges: list[dict[str, Any]] = []

        def ensure_node(uri: str, *, kind: str = "class"):
            if uri in node_ids:
                return
            nodes.append({
                "id": uri,
                "label": self._ontology_label_from_uri(uri),
                "instances": 0,
                "kind": kind,
            })
            node_ids.add(uri)

        if mode in ("hierarchy", "all") and relation in ("all", "rdfs:subClassOf"):
            edge_query = f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            SELECT DISTINCT ?child ?parent WHERE {{
              ?child rdfs:subClassOf ?parent .
              FILTER(
                (CONTAINS(STR(?child), "dbpedia.org/ontology/") || CONTAINS(STR(?child), "vi.dbpedia.org/ontology/")) &&
                (CONTAINS(STR(?parent), "dbpedia.org/ontology/") || CONTAINS(STR(?parent), "vi.dbpedia.org/ontology/"))
              )
            }}
            LIMIT {limit_nodes * 12}
            """
            try:
                seen_sub: set[tuple[str, str]] = set()
                for row in self.graph.query(edge_query):
                    child = str(row["child"])
                    parent = str(row["parent"])
                    if child not in class_set and parent not in class_set:
                        continue
                    key = (child, parent)
                    if key in seen_sub:
                        continue
                    seen_sub.add(key)
                    ensure_node(child)
                    ensure_node(parent)
                    edges.append({"from": child, "to": parent, "label": "rdfs:subClassOf"})
            except Exception as e:
                logger.error(f"Ontology hierarchy query: {e}")

        if mode in ("schema", "all") and relation in ("all", "rdfs:domain", "rdfs:range", "owl:equivalentClass"):
            try:
                schema_edge_count_before = len(edges)
                if relation in ("all", "rdfs:domain"):
                    domain_query = f"""
                    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
                    SELECT DISTINCT ?prop ?cls WHERE {{
                      ?prop rdfs:domain ?cls .
                      FILTER(
                        (CONTAINS(STR(?prop), "dbpedia.org/ontology/") || CONTAINS(STR(?prop), "vi.dbpedia.org/ontology/")) &&
                        (CONTAINS(STR(?cls), "dbpedia.org/ontology/") || CONTAINS(STR(?cls), "vi.dbpedia.org/ontology/"))
                      )
                    }}
                    LIMIT {limit_nodes * 8}
                    """
                    for row in self.graph.query(domain_query):
                        prop = str(row["prop"])
                        cls = str(row["cls"])
                        ensure_node(prop, kind="property")
                        ensure_node(cls, kind="class")
                        edges.append({"from": prop, "to": cls, "label": "rdfs:domain"})

                if relation in ("all", "rdfs:range"):
                    range_query = f"""
                    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
                    SELECT DISTINCT ?prop ?cls WHERE {{
                      ?prop rdfs:range ?cls .
                      FILTER(
                        (CONTAINS(STR(?prop), "dbpedia.org/ontology/") || CONTAINS(STR(?prop), "vi.dbpedia.org/ontology/")) &&
                        (CONTAINS(STR(?cls), "dbpedia.org/ontology/") || CONTAINS(STR(?cls), "vi.dbpedia.org/ontology/"))
                      )
                    }}
                    LIMIT {limit_nodes * 8}
                    """
                    for row in self.graph.query(range_query):
                        prop = str(row["prop"])
                        cls = str(row["cls"])
                        ensure_node(prop, kind="property")
                        ensure_node(cls, kind="class")
                        edges.append({"from": prop, "to": cls, "label": "rdfs:range"})

                if relation in ("all", "owl:equivalentClass"):
                    equiv_query = f"""
                    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
                    SELECT DISTINCT ?s ?o WHERE {{
                      ?s owl:equivalentClass ?o .
                      FILTER(
                        (CONTAINS(STR(?s), "dbpedia.org/ontology/") || CONTAINS(STR(?s), "vi.dbpedia.org/ontology/")) &&
                        (CONTAINS(STR(?o), "dbpedia.org/ontology/") || CONTAINS(STR(?o), "vi.dbpedia.org/ontology/"))
                      )
                    }}
                    LIMIT {limit_nodes * 4}
                    """
                    for row in self.graph.query(equiv_query):
                        s = str(row["s"])
                        o = str(row["o"])
                        ensure_node(s, kind="class")
                        ensure_node(o, kind="class")
                        edges.append({"from": s, "to": o, "label": "owl:equivalentClass"})

                # Fallback for clone datasets without explicit ontology schema triples:
                # infer domain/range from actual dbo:* predicate usage on typed instances.
                if len(edges) == schema_edge_count_before and relation in ("all", "rdfs:domain", "rdfs:range"):
                    if relation in ("all", "rdfs:domain"):
                        infer_domain_query = f"""
                        PREFIX dbo: <http://dbpedia.org/ontology/>
                        SELECT ?p ?c (COUNT(*) AS ?cnt) WHERE {{
                          ?s a ?c ; ?p ?o .
                          FILTER(
                            STRSTARTS(STR(?p), STR(dbo:)) &&
                            STRSTARTS(STR(?c), STR(dbo:))
                          )
                        }}
                        GROUP BY ?p ?c
                        ORDER BY DESC(?cnt)
                        LIMIT {limit_nodes * 10}
                        """
                        for row in self.graph.query(infer_domain_query):
                            prop = str(row["p"])
                            cls = str(row["c"])
                            ensure_node(prop, kind="property")
                            ensure_node(cls, kind="class")
                            edges.append({"from": prop, "to": cls, "label": "rdfs:domain"})

                    if relation in ("all", "rdfs:range"):
                        infer_range_query = f"""
                        PREFIX dbo: <http://dbpedia.org/ontology/>
                        SELECT ?p ?c (COUNT(*) AS ?cnt) WHERE {{
                          ?s ?p ?o .
                          ?o a ?c .
                          FILTER(
                            STRSTARTS(STR(?p), STR(dbo:)) &&
                            STRSTARTS(STR(?c), STR(dbo:))
                          )
                        }}
                        GROUP BY ?p ?c
                        ORDER BY DESC(?cnt)
                        LIMIT {limit_nodes * 10}
                        """
                        for row in self.graph.query(infer_range_query):
                            prop = str(row["p"])
                            cls = str(row["c"])
                            ensure_node(prop, kind="property")
                            ensure_node(cls, kind="class")
                            edges.append({"from": prop, "to": cls, "label": "rdfs:range"})
            except Exception as e:
                logger.error(f"Ontology schema query error: {e}")

        result = {"nodes": nodes, "edges": edges}
        self._ontology_graph_cache[cache_key] = (now, result)
        return result

    def get_ontology_neighborhood(self, class_uri: str, limit_nodes: int = 120) -> dict[str, list[dict[str, Any]]]:
        """Lấy vùng ontology lân cận quanh một class để expand tương tác."""
        classes = self.get_ontology_classes(limit=limit_nodes)
        class_map = {c["uri"]: c for c in classes}
        nodes: dict[str, dict[str, Any]] = {}
        edges: dict[tuple[str, str, str], dict[str, Any]] = {}

        def add_node(uri: str):
            if uri in nodes:
                return
            c = class_map.get(uri)
            if c:
                nodes[uri] = {"id": uri, "label": c["label"], "instances": c["instances"]}
            else:
                nodes[uri] = {"id": uri, "label": self._ontology_label_from_uri(uri), "instances": 0}

        def add_edge(child: str, parent: str, label: str = "subClassOf"):
            key = (child, parent, label)
            if key not in edges:
                edges[key] = {"from": child, "to": parent, "label": label}

        add_node(class_uri)

        query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT DISTINCT ?child ?parent WHERE {{
          {{
            BIND(<{class_uri}> AS ?child)
            ?child rdfs:subClassOf ?parent .
          }}
          UNION
          {{
            ?child rdfs:subClassOf <{class_uri}> .
            BIND(<{class_uri}> AS ?parent)
          }}
          UNION
          {{
            ?child rdfs:subClassOf ?parent .
            ?parent rdfs:subClassOf <{class_uri}> .
          }}
          UNION
          {{
            ?child rdfs:subClassOf ?parent .
            <{class_uri}> rdfs:subClassOf ?child .
          }}
          FILTER(
            (CONTAINS(STR(?child), "dbpedia.org/ontology/") || CONTAINS(STR(?child), "vi.dbpedia.org/ontology/")) &&
            (CONTAINS(STR(?parent), "dbpedia.org/ontology/") || CONTAINS(STR(?parent), "vi.dbpedia.org/ontology/"))
          )
        }}
        LIMIT {max(40, min(limit_nodes * 3, 600))}
        """

        try:
            for row in self.graph.query(query):
                child = str(row["child"])
                parent = str(row["parent"])
                add_node(child)
                add_node(parent)
                add_edge(child, parent)
        except Exception as e:
            logger.error(f"Ontology neighborhood query error: {e}")

        return {"nodes": list(nodes.values()), "edges": list(edges.values())}

    def get_ontology_class_detail(self, class_uri: str) -> dict[str, Any] | None:
        """Lấy chi tiết một ontology class."""
        if not class_uri:
            return None
        safe_uri = class_uri.strip()
        if not (safe_uri.startswith("http://") or safe_uri.startswith("https://")):
            return None

        # Use smaller, explicit queries because aggregate+OPTIONAL patterns
        # are fragile across some SPARQL backends/connectors.
        label_vi = self._get_lang(URIRef(safe_uri), RDFS.label, "vi")
        label_en = self._get_lang(URIRef(safe_uri), RDFS.label, "en")
        comment_vi = self._get_lang(URIRef(safe_uri), RDFS.comment, "vi")
        comment_en = self._get_lang(URIRef(safe_uri), RDFS.comment, "en")

        instances_query = f"""
        SELECT (COUNT(DISTINCT ?inst) AS ?instances)
        WHERE {{
          ?inst a <{safe_uri}> .
        }}
        """
        parents_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT DISTINCT ?parent WHERE {{ <{safe_uri}> rdfs:subClassOf ?parent . }}
        ORDER BY ?parent
        """
        children_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT DISTINCT ?child WHERE {{ ?child rdfs:subClassOf <{safe_uri}> . }}
        ORDER BY ?child
        """
        examples_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT DISTINCT ?inst ?label_vi ?label_en
        WHERE {{
          ?inst a <{safe_uri}> .
          OPTIONAL {{ ?inst rdfs:label ?label_vi . FILTER(lang(?label_vi)="vi") }}
          OPTIONAL {{ ?inst rdfs:label ?label_en . FILTER(lang(?label_en)="en") }}
        }}
        LIMIT 20
        """
        try:
            instances_rows = list(self.graph.query(instances_query))
            instances_val = instances_rows[0][0] if instances_rows and instances_rows[0][0] is not None else 0
            detail: dict[str, Any] = {
                "uri": safe_uri,
                "name": self._ontology_label_from_uri(safe_uri),
                "label_vi": label_vi,
                "label_en": label_en,
                "label": label_vi or label_en or self._ontology_label_from_uri(safe_uri),
                "comment_vi": comment_vi,
                "comment_en": comment_en,
                "instances": int(instances_val) if instances_val is not None else 0,
                "parents": [],
                "children": [],
                "examples": [],
            }
            try:
                for prow in self.graph.query(parents_query):
                    p = str(prow["parent"])
                    detail["parents"].append({"uri": p, "name": self._ontology_label_from_uri(p)})
            except Exception as e:
                logger.warning("Ontology parents query error for %s: %s", safe_uri, e)

            try:
                for crow in self.graph.query(children_query):
                    c = str(crow["child"])
                    detail["children"].append({"uri": c, "name": self._ontology_label_from_uri(c)})
            except Exception as e:
                logger.warning("Ontology children query error for %s: %s", safe_uri, e)

            seen_examples: set[str] = set()
            try:
                for erow in self.graph.query(examples_query):
                    inst_uri = str(erow["inst"])
                    if inst_uri in seen_examples:
                        continue
                    seen_examples.add(inst_uri)
                    e_vi_val = getattr(erow, "label_vi", None)
                    e_en_val = getattr(erow, "label_en", None)
                    e_vi = str(e_vi_val) if e_vi_val is not None else None
                    e_en = str(e_en_val) if e_en_val is not None else None
                    detail["examples"].append({
                        "uri": inst_uri,
                        "name": inst_uri.split("/")[-1],
                        "label": e_vi or e_en or inst_uri.split("/")[-1],
                    })
            except Exception as e:
                logger.warning("Ontology examples query error for %s: %s", safe_uri, e)
            return detail
        except Exception as e:
            logger.error(f"Ontology class detail query error: {e}")
            return None

    def sparql_query(self, query_str: str) -> dict:
        """Thực thi SPARQL query và trả về kết quả JSON."""
        try:
            results = self.graph.query(query_str)
            graph_result = getattr(results, "graph", None)
            if graph_result is not None:
                rows = []
                vars_ = ["s", "p", "o"]
                for s, p, o in graph_result:
                    row = {}
                    for key, val in (("s", s), ("p", p), ("o", o)):
                        val_type = "uri" if isinstance(val, URIRef) else "literal"
                        row[key] = {"value": str(val), "type": val_type}
                    rows.append(row)
                return {"vars": vars_, "results": rows, "error": None}

            rows = []
            result_vars = list(results.vars) if hasattr(results, "vars") and results.vars else []
            vars_ = [str(v) for v in result_vars]
            for row in results:
                r = {}
                for idx, var_name in enumerate(vars_):
                    val = row[idx] if idx < len(row) else None
                    if val is not None:
                        r[var_name] = {"value": str(val),
                                  "type": "uri" if isinstance(val, URIRef) else "literal"}
                rows.append(r)
            return {"vars": vars_, "results": rows, "error": None}
        except Exception as e:
            logger.error(f"SPARQL execution error: {e}")
            return {"vars": [], "results": [], "error": str(e)}
