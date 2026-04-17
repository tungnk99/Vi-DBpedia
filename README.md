# VI-DBPedia (Vietnamese DBpedia)

Một cơ sở tri thức tiếng Việt (Knowledge Graph) mã nguồn mở, được xây dựng hoàn toàn bằng **Python** thay vì stack Java/Virtuoso truyền thống. Hệ thống tuân thủ hoàn toàn tiêu chuẩn **5-Star Linked Data** của W3C.

## 🌟 Tính năng chính

1. **Backend Python Thuần**: Sử dụng FastAPI, gọn nhẹ và dễ dàng deploy. Không cần cài đặt Virtuoso hay Tomcat.
2. **RDF & SPARQL 1.1**: Với Docker, dữ liệu nằm trên **Apache Jena Fuseki**; ứng dụng truy vấn qua SPARQL. Chạy local không Docker có thể dùng store nội bộ (xem `.env.example`).
3. **Content Negotiation**: Các URI (ví dụ: `http://vi.dbpedia.org/resource/Hà_Nội`) có khả năng dereference trả về:
   - Giao diện **HTML đẹp mắt** (Glassmorphism design) cho người dùng.
   - Dữ liệu **Turtle (RDF)** hoặc **JSON-LD** cho máy móc/ứng dụng.
4. **SPARQL Endpoint Tích Hợp**: Giao diện thực thi truy vấn SPARQL trực tiếp trên trình duyệt hoặc qua API (`POST /sparql`).
5. **Tìm kiếm Tiếng Việt**: Tìm kiếm entities dễ dàng thông qua giao diện hoặc API.

---

## 🚀 Hướng dẫn cài đặt & chạy nhanh (Docker)

Yêu cầu:
- Docker Desktop (đã bật Docker Compose v2)
- Port trống: `8000` (app), `3030` (Fuseki)

Chạy toàn bộ hệ thống:

```bash
docker compose up -d
```

Hệ thống sẽ chạy 3 service:
- `fuseki`: RDF store/SPARQL endpoint tại `http://localhost:3030`
- `data-loader`: tự import dữ liệu trong `data_final/` vào Fuseki (chỉ import khi DB đang trống)
- `vidbpedia`: web app tại `http://localhost:8000`

Kiểm tra log:

```bash
docker compose logs -f
```

Mở ứng dụng:
- App UI: `http://localhost:8000`
- SPARQL endpoint: `http://localhost:3030/ds/sparql`

### Tuỳ chọn: chạy Python trên máy (không Docker)

1. Python 3.10+
2. `pip install -r requirements.txt`
3. Cấu hình `.env` theo `.env.example` (Fuseki local hoặc store nội bộ).
4. `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

---

## 📂 Tổ chức dự án

- `app/main.py`: Ứng dụng FastAPI và vòng đời nạp dữ liệu.
- `app/routes/`: API (entity, search, SPARQL, ontology).
- `app/services/graph.py`: Kết nối Fuseki (SPARQL) hoặc store local qua `rdflib`.
- `app/templates/`: Giao diện HTML (Jinja2).
- `data_final/`: **Dữ liệu Turtle final** dùng cho `docker compose` (service `data-loader` import vào Fuseki).
- `data/`: Dữ liệu bổ sung / pipeline (ví dụ clone Wikidata, nhãn, abstract); có thể import thủ công nếu cần.
- `data/subset/`: Tập con do `build_kg/create_subset.py` sinh ra (khác với `data_final`).
- `build_kg/`, `build_kg_wiki/`: Script tải dump, trích xuất RDF, validate.
- `fuseki_config/`: Cấu hình dataset Fuseki.
- `docker-compose.yml`: Fuseki + loader + app.
- `static/`: CSS, JS, font.

---

## 📦 Dữ liệu đã xử lý sẵn (final) trong repo

Repo hiện đã có sẵn dữ liệu để demo/chạy ngay:

- `data_final/viwiki_extracted_100mb.ttl`:
  bộ dữ liệu tiếng Việt tổng quát, trích xuất từ nguồn DBpedia VI/Wikipedia (phù hợp chạy demo với Docker).
- `data_final/ontology_dbpedia.ttl`:
  ontology DBpedia để enrich schema (class/property).
- `data_final/vidbpedia_clone_core.ttl`:
  bộ clone DBpedia-like (Wikidata-first), tập trung miền **nhân vật/người nổi tiếng + địa điểm** (core subset).

Lưu ý: luồng dữ liệu Docker mặc định sẽ nạp từ `data_final/`.

## 🗂️ Tách riêng 3 nhánh dữ liệu để triển khai độc lập

Repo đã có sẵn 3 thư mục theo đúng 3 nhánh pipeline tại `data_deploy/`:

- `data_deploy/pipeline_a/`:
  nhánh A (Wikipedia/DBpedia): `viwiki_extracted_100mb.ttl` + `ontology_dbpedia.ttl`.
- `data_deploy/pipeline_b/`:
  nhánh B (Wikidata-first clone): `vidbpedia_clone_core.ttl` + `ontology_dbpedia.ttl`.
- `data_deploy/pipeline_c/`:
  nhánh C (overlay sameAs): `viwiki_extracted_100mb.ttl` + `viwiki_sameas_wikidata_overlay.ttl` + `ontology_dbpedia.ttl`.

Triển khai riêng từng nhánh bằng biến môi trường `DATA_DIR` (không cần sửa `docker-compose.yml`):

```bash
# Nhánh A
DATA_DIR=/app/data_deploy/pipeline_a docker compose up -d

# Nhánh B
DATA_DIR=/app/data_deploy/pipeline_b docker compose up -d

# Nhánh C
DATA_DIR=/app/data_deploy/pipeline_c docker compose up -d
```

Trên PowerShell:

```powershell
$env:DATA_DIR="/app/data_deploy/pipeline_a"; docker compose up -d
```

## 🧱 Hướng dẫn tạo dữ liệu (các bước)

### Pipeline A - Từ dump Wikipedia tiếng Việt

1) Tải dump:

```bash
python build_kg_wiki/download_viwiki_dump.py
```

2) Trích xuất sang TTL:

```bash
python build_kg_wiki/extract_viwiki_to_ttl.py
```

3) (Tuỳ chọn) Tạo pack giàu ontology ~100MB:

```bash
python build_kg_wiki/create_rich_100mb.py --target-mb 100
```

Sau bước này thường có các file để chạy Docker:
- `data/viwiki_rich_100mb.ttl`
- `data/ontology_dbpedia.ttl`

Copy sang `data_final/` để Docker auto import:

```bash
copy data\viwiki_rich_100mb.ttl data_final\viwiki_extracted_100mb.ttl /Y
copy data\ontology_dbpedia.ttl data_final\ontology_dbpedia.ttl /Y
```

### Pipeline B — Clone core Wikidata-first (miền người nổi tiếng + địa điểm)

Sinh dữ liệu clone:

```bash
python build_kg_wiki/extract_wikidata_celebrity_subset.py --limit-person 80 --seed-places 40
```

Validate chất lượng:

```bash
python build_kg_wiki/validate_clone_core.py --raw data/wikidata_celebrity_subset.ttl
```

### Pipeline C — `owl:sameAs` cho `viwiki_extracted_100mb.ttl`

Bổ sung liên kết Wikidata (qua bài vi.wikipedia) vào tệp overlay, không sửa trực tiếp file ~100MB:

```bash
python build_kg_wiki/enrich_viwiki_sameas_wikidata.py --max-unique 5000
```

Đặt `--max-unique` lớn hơn hoặc bỏ để quét toàn bộ (lâu). Đầu ra: `data_final/viwiki_sameas_wikidata_overlay.ttl` (cùng được Docker import).

## 📥 Nếu chưa có dữ liệu thì import như thế nào?

### Cách 1 (khuyên dùng): để Docker tự import

1) Đặt file `.ttl` vào thư mục `data_final/` (hoặc một thư mục khác rồi gán `DATA_DIR`).
2) Chạy:

```bash
docker compose up -d
```

Service `data-loader` sẽ nạp toàn bộ file `.ttl` trong `data_final/` vào dataset `ds` của Fuseki khi DB đang rỗng.

### Cách 2: import thủ công vào Fuseki đang chạy

Khi bạn muốn nạp thêm file mới (không phụ thuộc cơ chế auto):

```bash
docker compose exec vidbpedia python build_kg_wiki/import_viwiki_to_fuseki.py --ttl-path data_final/vidbpedia_clone_core.ttl
```

Bạn có thể thay `--ttl-path` bằng bất kỳ file `.ttl` nào.

### Khi cần nạp lại dữ liệu từ đầu (reset)

Nếu Fuseki đã có dữ liệu cũ và bạn muốn import sạch lại:

```bash
docker compose down -v
docker compose up -d
```

`-v` sẽ xoá volume `fuseki_data` để dataset trở về trạng thái trống, sau đó `data-loader` sẽ import lại từ `data_final/`.

---

## ✅ Chuẩn bị nộp bài / bàn giao

- Sao chép `.env.example` thành `.env` nếu cần chỉnh biến môi trường (thường Docker không bắt buộc).
- Đảm bảo trong `data_final/` có đủ file `.ttl` cần demo (repo đã kèm bộ mặc định).
- Chạy `docker compose up -d` và kiểm tra `http://localhost:8000` cùng SPARQL trên Fuseki.
- Không commit file nhạy cảm, dump thô (`data/raw/`), hay thư mục `.venv` (đã liệt kê trong `.gitignore`).
- Trước khi đóng gói/nộp: xóa `oxigraph_db/` nếu có (store tạm khi chạy không Docker). Nếu Windows báo file `LOCK` đang bị giữ, tắt hết tiến trình `python`/`uvicorn` của project rồi xóa lại.
- Triển khai công khai: đặt `PUBLIC_BASE_URL` (xem `.env.example`) và đọc `docs/URI_POLICY.md` về chính sách URI và liên kết `owl:sameAs`.

---

## 💡 Query SPARQL mẫu

Bạn có thể chạy câu query sau trong endpoint **http://localhost:8000/sparql**:

```sparql
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX dbo:  <http://dbpedia.org/ontology/>

SELECT ?city ?label ?pop WHERE {
  ?city a dbo:City ;
        rdfs:label ?label ;
        dbo:populationTotal ?pop .
  FILTER(lang(?label) = "vi")
}
ORDER BY DESC(?pop)
```

**Ngôn ngữ được hỗ trợ:** Tiếng Việt (`@vi`) và Tiếng Anh (`@en`).
