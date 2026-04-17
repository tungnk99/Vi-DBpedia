# Build KG from Vietnamese Wikipedia

Thư mục này chứa pipeline tối giản để:

1. Tải Wikipedia dump tiếng Việt.
2. Parse dump để lấy thực thể + liên kết cơ bản.
3. Xuất RDF Turtle (`.ttl`) để nạp vào Fuseki/GraphDB.

## 0) Trích **toàn bộ** viwiki → Turtle kiểu vi.dbpedia (một lệnh)

Từ thư mục gốc repo, xử lý **hết** các bài trong dump (không giới hạn `--max-pages`), ghi RDF dùng namespace `http://vi.dbpedia.org/resource/` (và `property/`, `category/`). Infobox: **mọi tham số có tên** từ các mẫu `Hộp thông tin…`, `Infobox…`, hóa/sinh học (`chembox`, `taxobox`, …), giá trị đã `strip_code`; tên thuộc tính **Unicode đầy đủ** trong `dbp:` (percent-encode).

```bash
python build_kg_wiki/build_full_viwiki_vidbpedia.py
```

Tải dump rồi trích (mạng):

```bash
python build_kg_wiki/build_full_viwiki_vidbpedia.py --download
```

Dump rất lớn → tách nhiều file `.ttl` (ví dụ mỗi 200 000 bài có triple) để nạp dần vào Fuseki:

```bash
python build_kg_wiki/build_full_viwiki_vidbpedia.py --pages-per-chunk 200000
```

(Mặc định thư mục chunk: `data/viwiki_vidbpedia_full/`.) Cùng logic có trong `extract_viwiki_to_ttl.py` với `--pages-per-chunk`.

## 1) Tải dump viwiki

```bash
python build_kg_wiki/download_viwiki_dump.py
```

Mặc định script tải file:
- `viwiki-latest-pages-articles.xml.bz2`
- lưu vào `data/raw/`

Bạn có thể chỉ định phiên bản cụ thể:

```bash
python build_kg_wiki/download_viwiki_dump.py --version 20260401
```

## 2) Trích xuất sang RDF (.ttl)

```bash
python build_kg_wiki/extract_viwiki_to_ttl.py
```

Mặc định:
- input: `data/raw/viwiki-latest-pages-articles.xml.bz2`
- output: `data/viwiki_extracted.ttl`

Chạy thử nhanh với số trang giới hạn:

```bash
python build_kg_wiki/extract_viwiki_to_ttl.py --max-pages 5000
```

## 3) Nạp vào Fuseki

```bash
python build_kg_wiki/import_viwiki_to_fuseki.py
```

Mặc định script nạp file `data/viwiki_extracted.ttl` vào endpoint:
- `FUSEKI_URL=http://localhost:3030/ds/data?default`

Có thể override bằng env var:

```bash
set FUSEKI_URL=http://localhost:3030/ds/data?default
set FUSEKI_PING=http://localhost:3030/$/ping
set FUSEKI_AUTH_USER=admin
set FUSEKI_AUTH_PASS=admin
```

## 4) Tạo pack 100MB giàu ontology (DBpedia gốc)

```bash
python build_kg_wiki/create_rich_100mb.py --target-mb 100
```

Lệnh trên sẽ tự động:
- tạo `data/viwiki_rich_100mb.ttl` từ các dump DBpedia VI chính thống
- tải `data/ontology_dbpedia.owl` nếu chưa có
- sinh `data/ontology_dbpedia.ttl` nếu chưa có

Sau đó copy vào `data_final/` và import:

```bash
copy data\viwiki_rich_100mb.ttl data_final\viwiki_extracted_100mb.ttl /Y
copy data\ontology_dbpedia.ttl data_final\ontology_dbpedia.ttl /Y
python build_kg_wiki/import_viwiki_to_fuseki.py --ttl-path data_final/viwiki_extracted_100mb.ttl
python build_kg_wiki/import_viwiki_to_fuseki.py --ttl-path data_final/ontology_dbpedia.ttl
```

## Triple hiện tại đang sinh

- `rdfs:label` (nhãn tiếng Việt)
- `dbo:wikiPageRedirects` (redirect)
- `dbo:wikiPageWikiLink` (liên kết nội bộ)
- `dct:subject` (thể loại)
- một số thuộc tính infobox dạng `dbp:*`

## 5) Build bản clone DBpedia tiếng Việt (Wikidata-first, core)

Pipeline này tạo 2 file:
- `data/wikidata_celebrity_subset.ttl` (raw Wikidata subset, wdt-centric)
- `data_final/vidbpedia_clone_core.ttl` (clone DBpedia-like, dbo-centric)

**Bao phủ tối thiểu cho đề tài (mặc định script):**
- **Danh nhân lịch sử Việt Nam** + **Đại học Bách khoa Hà Nội** (`Q3075696`): QID trong `build_kg_wiki/seeds/vietnam_core_wikidata.json` (đối chiếu sitelink vi.wikipedia).
- **Đơn vị hành chính cấp một** (tỉnh / thành trực thuộc TW): tự động thêm mọi `?x` thỏa `wd:Q881 wdt:P150 ?x` trên Wikidata. *Số lượng phụ thuộc dữ liệu Wikidata (sau cải cách hành chính có thể khác 63/64);* có thể bổ sung QID vào `extra_qids` trong file JSON trên.
- Tắt lớp địa lý này: `--no-vietnam-admin1`. Tắt file seed: `--no-vietnam-core-seeds`.

Chạy (cần mạng, SPARQL Wikidata):

```bash
python build_kg_wiki/extract_wikidata_celebrity_subset.py --limit-person 200 --seed-places 40
```

Chỉ dữ liệu “cốt Việt Nam” (ít ngẫu nhiên hơn), có thể giảm `--limit-person` và tăng batch nếu bị 429.

Mapping dùng file:
- `build_kg_wiki/mappings/wdt_to_dbo.json`
- `build_kg_wiki/mappings/wdclass_to_dbo.json`

Sau khi dựng đồ thị clone, script (mặc định) truy vấn Wikidata theo lô để lấy sitelink Wikipedia (en/vi) và thêm `owl:sameAs` tới `http://dbpedia.org/resource/...` và `http://vi.dbpedia.org/resource/...`. Tắt bằng `--no-sitelink-sameas` nếu chạy offline.

Kiểm thử chất lượng dataset clone:

```bash
python build_kg_wiki/validate_clone_core.py --raw data/wikidata_celebrity_subset.ttl --vietnam-seeds build_kg_wiki/seeds/vietnam_core_wikidata.json
```

(`--vietnam-seeds` báo số QID trong seed có xuất hiện trong bản clone hay không.)

Các chỉ số chính cần theo dõi:
- `coverage_top20_estimate` (độ phủ map thuộc tính phổ biến)
- `person_semantic_min`, `place_semantic_min` (điều kiện semantic tối thiểu)
- `smoke_person_rows`, `smoke_city_country_rows` (SPARQL smoke test)

## 6) owl:sameAs cho `viwiki_extracted_100mb.ttl` (overlay)

Ánh xạ `http://vi.dbpedia.org/resource/...` → Wikidata qua URL bài `vi.wikipedia.org` (schema.org trong Wikidata):

```bash
python build_kg_wiki/enrich_viwiki_sameas_wikidata.py
```

Mặc định đọc `data_final/viwiki_extracted_100mb.ttl`, ghi `data_final/viwiki_sameas_wikidata_overlay.ttl`. Tệp gốc không bị sửa. Chạy thử nhỏ:

```bash
python build_kg_wiki/enrich_viwiki_sameas_wikidata.py --max-unique 3000
```

Toàn bộ tệp 100MB có thể mất nhiều phút và nhiều truy vấn SPARQL; tăng `--sleep` nếu bị giới hạn tốc độ.

## Lưu ý

- Đây là bản khởi tạo để bạn dựng dữ liệu tiếng Việt nhanh.
- Infobox mapping hiện đang generic (`dbp:*`), có thể mở rộng map sang ontology `dbo:*` ở bước sau.
- Dump full khá lớn, nên chạy thử với `--max-pages` trước để kiểm tra pipeline.
