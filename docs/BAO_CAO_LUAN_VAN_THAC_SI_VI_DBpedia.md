# Tài liệu báo cáo học thuật (khung luận văn thạc sĩ)

**Đề tài:** VI-DBPedia — Hệ thống cơ sở tri thức tiếng Việt trên nền tảng Linked Data  

**Phạm vi văn bản:** Trình bày tổng quan đề tài, quy trình hiệu chỉnh và tích hợp dữ liệu, kiến trúc hệ thống phần mềm, mô hình ontology đang được sử dụng, cùng đánh giá mức đạt của tập dữ liệu theo lược đồ năm mức (5-Star Linked Data) của Berners-Lee.

---

## Tóm tắt

VI-DBPedia là hệ mã nguồn mở nhằm cung cấp đồ thị tri thức (knowledge graph) gắn với miền tiếng Việt, tuân thủ các đặc tả RDF, SPARQL và các nguyên tắc Linked Data. Kiến trúc tổng thể gồm ba phân hệ: (1) lớp lưu trữ RDF tập trung trên Apache Jena Fuseki; (2) lớp ứng dụng Web trên nền FastAPI kèm giao diện HTML; (3) các quy trình (pipeline) hiệu chỉnh dữ liệu từ DBpedia tiếng Việt, bản dump Wikipedia, và Wikidata ở dạng tập con có kiểm soát.

Văn bản này mô tả phương pháp xây dựng dữ liệu, thành phần phần mềm, kiến trúc ontology và từ vựng phản ánh trong tập dữ liệu triển khai hiện hành (thư mục `data_final/`), đồng thời phân tích định tính và định hướng đánh giá theo mô hình năm sao, kèm chỉ ra ưu điểm, hạn chế và điều kiện áp dụng.

---

## 1. Giới thiệu

### 1.1. Bối cảnh và vấn đề nghiên cứu

DBpedia là một trong các dự án Linked Data có quy mô lớn, trích xuất thông tin có cấu trúc từ Wikipedia và ánh xạ sang ontology chuẩn hóa (không gian tên `dbo:`). Đối với tiếng Việt, nhu cầu tương tự được thể hiện trong các hướng ứng dụng truy vấn ngữ nghĩa, liên kết thực thể, tích hợp dữ liệu mở, phục vụ đào tạo và nghiên cứu Semantic Web.

Hệ thống VI-DBPedia hướng tới các mục tiêu sau:

- Cung cấp điểm cuối SPARQL và giao diện người dùng phục vụ tra cứu thực thể.
- Sử dụng định danh URI theo quy ước `http://vi.dbpedia.org/resource/...` và tương thích thực thể Wikidata dạng `http://www.wikidata.org/entity/Q...`.
- Cho phép tái lập quy trình xử lý từ các nguồn mở: dump Wikipedia, phân phối DBpedia (Databus), và dữ liệu thực thể Wikidata.

### 1.2. Phạm vi tập dữ liệu trong triển khai hiện tại

Thư mục `data_final/` chứa các khối RDF sau (trong triển khai mặc định của kho mã có đủ bốn tệp `.ttl` kèm ontology):

| Tệp tin | Chức năng |
|---------|-----------|
| `viwiki_extracted_100mb.ttl` | Tập RDF quy mô trung bình (khoảng 100 MB) từ nguồn DBpedia/Wikipedia tiếng Việt: nhãn ngôn ngữ, liên kết trang wiki, một phần thuộc tính infobox dạng `dbp:`; phục vụ khảo sát tổng quát. |
| `viwiki_sameas_wikidata_overlay.ttl` | Tệp overlay (chủ yếu các bộ ba `owl:sameAs`) nối URI `http://vi.dbpedia.org/resource/...` tới `http://www.wikidata.org/entity/Q...` khi khớp bài vi.wikipedia trong Wikidata; sinh bởi `enrich_viwiki_sameas_wikidata.py`, không cần ghi đè tệp ~100 MB. |
| `ontology_dbpedia.ttl` | Ontology DBpedia: lớp lược đồ (class, property), miền và giá trị, quan hệ `rdfs:subClassOf`, v.v.; phục vụ duyệt ontology và phân tích cấu trúc khái niệm. |
| `vidbpedia_clone_core.ttl` | Tập con được ánh xạ từ Wikidata sang biểu diễn gần với DBpedia: thuộc tính dạng `wdt:P*` được chuyển tới `dbo:` thông qua tệp ánh xạ; phục vụ miền nhân vật và địa điểm với ngữ nghĩa thống nhất hơn theo trục DBpedia. |

Như vậy, tập dữ liệu hiện hành kết hợp hai xu hướng biểu diễn: (i) trích xuất theo phong cách DBpedia–Việt Nam (`dbp:`, liên kết wiki), có thể bổ sung liên kết ra Wikidata qua overlay; (ii) lớp thực thể Wikidata được chuẩn hóa lại theo ontology DBpedia (`dbo:`).

### 1.3. Đóng góp kỹ thuật

- Tách biệt rõ ràng các giai đoạn: tải dump, trích xuất Turtle, nạp vào Fuseki; đối với nhánh Wikidata có thêm bước kiểm thử tự động; đối với tập viwiki có pipeline overlay `owl:sameAs` tới Wikidata mà không chỉnh sửa trực tiếp tệp lớn.
- Triển khai tích hợp bằng Docker Compose: Fuseki, thành phần nạp dữ liệu, ứng dụng Web; chạy không Docker có thể dùng Oxigraph cục bộ theo cấu hình `.env`.
- Hỗ trợ đàm phán nội dung (content negotiation) cho tài nguyên thực thể: HTML, Turtle, JSON-LD.

---

## 2. Cơ sở lý thuyết

### 2.1. RDF và đồ thị tri thức

Ngôn ngữ RDF biểu diễn khẳng định dưới dạng bộ ba (chủ thể, vị ngữ, đối tượng). Tập hợp các bộ ba tạo thành đồ thị có hướng có nhãn. Việc sử dụng URI cho chủ thể và vị ngữ tạo điều kiện đồng nhất định danh giữa các nguồn dữ liệu.

### 2.2. SPARQL

SPARQL là ngôn ngữ truy vấn chuẩn cho dữ liệu RDF. Trong triển khai này, điểm cuối truy vấn được cung cấp bởi Fuseki (`/ds/sparql`); tầng ứng dụng chuyển tiếp truy vấn thông qua thư viện rdflib kết nối tới SPARQL Store.

### 2.3. Ontology và lược đồ (RDFS, OWL)

- RDFS (`rdfs:Class`, `rdfs:subClassOf`, `rdfs:domain`, `rdfs:range`, …) mô tả phân cấp khái niệm và ràng buộc lược đồ ở mức cơ bản.
- OWL bổ sung biểu diễn ngữ nghĩa phức tạp hơn (ví dụ tương đương lớp, `equivalentClass`, …).
- DBpedia Ontology (`http://dbpedia.org/ontology/`) đóng vai trò từ vựng miền cho thực thể có nguồn gốc Wikipedia.

### 2.4. Mô hình năm mức của Berners-Lee (5-Star Linked Data)

Mô hình mô tả mức độ mở và mức độ liên kết của dữ liệu trên Web:

1. **Mức một:** Đưa dữ liệu lên Web với giấy phép mở, ở bất kỳ định dạng nào.  
2. **Mức hai:** Dữ liệu có cấu trúc, có thể xử lý tự động (ví dụ bảng, không chỉ hình ảnh quét).  
3. **Mức ba:** Sử dụng định dạng không độc quyền; trong miền đồ thị tri thức, RDF là định dạng chuẩn mở điển hình.  
4. **Mức bốn:** Sử dụng URI để định danh thực thể, hỗ trợ tham chiếu chéo.  
5. **Mức năm:** Liên kết dữ liệu cục bộ với dữ liệu bên ngoài trên Web (đám mây Linked Open Data).

Phân tích chi tiết đối với VI-DBPedia được trình bày tại Mục 7.

---

## 3. Quy trình xây dựng và tích hợp dữ liệu

Phần này mô tả logic nghiệp vụ của các pipeline trong mã nguồn dự án, nhằm làm rõ nguồn gốc và các bước biến đổi dữ liệu.

### 3.1. Tổng quan luồng dữ liệu

```mermaid
flowchart LR
  subgraph nguon["Nguồn dữ liệu"]
    W[("Wikipedia tiếng Việt\n(bản dump XML)")]
    D[("DBpedia tiếng Việt\n(Databus / TTL)")]
    K[("Wikidata\n(API / thực thể)")]
  end

  subgraph pipe_wiki["Pipeline Wikipedia / gói DBpedia"]
    A["download_viwiki_dump.py"]
    B["extract_viwiki_to_ttl.py"]
    C["create_rich_100mb.py"]
    SA["enrich_viwiki_sameas_wikidata.py\n(overlay sameAs)"]
  end

  subgraph pipe_wd["Pipeline Wikidata, biểu diễn gần DBpedia"]
    E["extract_wikidata_celebrity_subset.py"]
    M[("ánh xạ:\nwdt_to_dbo.json\nwdclass_to_dbo.json")]
    V["validate_clone_core.py"]
  end

  subgraph store["Lưu trữ và phục vụ"]
    F[("Apache Jena Fuseki\ntập dữ liệu ds")]
    U[("Ứng dụng VI-DBPedia\nFastAPI")]
  end

  W --> A --> B
  D --> C
  C --> DF[("data_final/*.ttl")]
  C -.-> SA
  SA -.-> DF
  E --> M --> DF
  E --> V
  DF --> F
  F --> U
```

### 3.2. Pipeline A — Từ dump Wikipedia và gói DBpedia kèm ontology

**Bước 1 — Thu thập dump:** `build_kg_wiki/download_viwiki_dump.py`  
Tải tệp `viwiki-latest-pages-articles.xml.bz2` vào `data/raw/`. Đây là nguồn thô, dung lượng lớn, phù hợp khi cần trích xuất trực tiếp từ hệ thống MediaWiki.

**Bước 2 — Trích xuất RDF:** `extract_viwiki_to_ttl.py`  
Đọc XML nén, trích xuất thực thể và quan hệ cơ bản. Các nhóm bộ ba điển hình gồm: `rdfs:label` (tiếng Việt), `dbo:wikiPageWikiLink`, `dbo:wikiPageRedirects`, `dct:subject`, và thuộc tính infobox dạng `dbp:`. Dữ liệu thu được mang tính chất gần Wikipedia; mức đầy đủ không tương đương toàn bộ khung trích xuất chính thức của DBpedia, song đủ để minh họa liên kết nội bộ và gán nhãn ngôn ngữ.

**Bước 3 — Đóng gói khoảng 100 MB:** `create_rich_100mb.py`  
Kết hợp nhiều tệp DBpedia tiếng Việt (instance-types, labels, short-abstracts, mappingbased-objects, mappingbased-literals, …) thành một tệp Turtle có quy mô kiểm soát được. Đồng thời đảm bảo có ontology DBpedia (`ontology_dbpedia.owl` từ nguồn tham chiếu, chuyển sang TTL khi cần). Đầu ra điển hình: `data/viwiki_rich_100mb.ttl` và `data/ontology_dbpedia.ttl`, sau đó được đặt vào `data_final/` phục vụ triển khai.

**Ý nghĩa:** Tạo tập dữ liệu ổn định cho thực nghiệm SPARQL, duyệt ontology và đánh giá chất lượng mà không bắt buộc nạp toàn bộ phân phối DBpedia tiếng Việt.

### 3.3. Pipeline B — Ưu tiên Wikidata, chuẩn hóa theo ontology DBpedia

**Mục tiêu:** Khai thác độ phủ và tính nhất quán của Wikidata đối với một số thuộc tính, đồng thời biểu diễn lại bằng các vị ngữ `dbo:` để thống nhất với hệ sinh thái DBpedia.

**Thành phần chính:** `build_kg_wiki/extract_wikidata_celebrity_subset.py`  
Thu thập tập con thực thể loại người và địa điểm với giới hạn số lượng có chủ đích. Sinh hai đầu ra:  
- `data/wikidata_celebrity_subset.ttl`: biểu diễn thô, nhiều `wdt:P*`.  
- `data_final/vidbpedia_clone_core.ttl`: biểu diễn sau ánh xạ sang `dbo:` và kiểu `rdf:type` tương thích DBpedia hơn.

**Ánh xạ:**  
- `build_kg_wiki/mappings/wdt_to_dbo.json`: ánh xạ mã thuộc tính Wikidata sang URI thuộc tính DBpedia hoặc FOAF, WGS84.  
- `wdclass_to_dbo.json`: ánh xạ lớp Wikidata (QID) sang lớp `dbo:`.

**Kiểm thử:** `validate_clone_core.py`  
Đo mức phủ ánh xạ, kiểm tra điều kiện ngữ nghĩa tối thiểu cho thực thể người và địa điểm, và thực hiện truy vấn SPARQL kiểm thử sơ bộ. Các chỉ số này phục vụ đánh giá định lượng kèm luận giải định tính trong luận văn.

### 3.4. Pipeline C — Bổ sung `owl:sameAs` Wikidata cho tập viwiki (overlay)

**Mục tiêu:** Neo các thực thể `http://vi.dbpedia.org/resource/...` trong tập kiểu Wikipedia/DBpedia–Việt Nam với QID Wikidata, tăng mức liên kết ra đám mây LOD mà không phải đọc/ghi lại toàn bộ tệp lớn.

**Thành phần:** `build_kg_wiki/enrich_viwiki_sameas_wikidata.py`  
Quét các chủ thể tiền tố `vi.dbpedia.org/resource/` trong tệp nguồn (mặc định `data_final/viwiki_extracted_100mb.ttl`), truy vấn Wikidata theo lô để tìm thực thể có sitelink tới bài vi.wikipedia tương ứng, rồi ghi **tệp overlay** chủ yếu gồm các bộ ba `owl:sameAs`. Đầu ra mặc định: `data_final/viwiki_sameas_wikidata_overlay.ttl`. Tham số `--max-unique` giới hạn số URI khác nhau cần tra cứu (hữu ích khi thử nhanh); cần mạng và tuân thủ chính sách truy cập Wikidata (User-Agent).

**Triển khai:** Đặt overlay cạnh các tệp khác trong `data_final/`; `import_fuseki.py` (Docker `data-loader`) nạp mọi `*.ttl` trong thư mục này khi dataset Fuseki còn trống. Chi tiết chính sách URI và vai trò `sameAs` xem `docs/URI_POLICY.md`.

### 3.5. Pipeline tùy chọn — Tải phân phối DBpedia đầy đủ (Databus)

Thư mục `build_kg/` chứa `download_data.py` để tải các gói `.ttl.bz2` từ DBpedia Databus về `data/`. Đây là phương án quy mô đầy đủ, đòi hỏi dung lượng lưu trữ và thời gian xử lý lớn. `create_subset.py` có thể tạo tập con trong `data/subset/`.

### 3.6. Nạp dữ liệu vào kho RDF (Fuseki)

`build_kg/import_fuseki.py` đọc mọi tệp `*.ttl` trong `data_final/` (biến môi trường `DATA_DIR`), gửi lần lượt tới điểm cuối nạp của Fuseki (`/ds/data?default`). **Cơ chế idempotent theo dataset:** trước khi nạp, script hỏi SPARQL `COUNT` toàn đồ thị; nếu đã có bộ ba (`count > 0`) thì **bỏ qua toàn bộ import** (tránh trùng lặp khi container `data-loader` khởi chạy lại). Khi cần nạp lại từ đầu (ví dụ thêm tệp overlay mới), phải xóa volume dữ liệu Fuseki hoặc dùng đường import thủ công. Trong môi trường Docker, thành phần `data-loader` thực thi script sau khi Fuseki ở trạng thái sẵn sàng.

**Nạp bổ sung khi Fuseki đã có dữ liệu:** có thể dùng `build_kg_wiki/import_viwiki_to_fuseki.py` với tham số `--ttl-path` trỏ tới một tệp cụ thể (theo hướng dẫn trong `README.md`).

---

## 4. Hệ thống Web: thành phần và kiến trúc triển khai

### 4.1. Kiến trúc thời gian chạy (Docker Compose)

```mermaid
flowchart TB
  subgraph docker["Docker Compose"]
    FU["Fuseki\nApache Jena, cổng 3030"]
    LD["Thành phần nạp dữ liệu\nPython, import_fuseki.py"]
    AP["Ứng dụng VI-DBPedia\nFastAPI, uvicorn, cổng 8000"]
  end

  DF[("Máy chủ: data_final/*.ttl")]
  VOL[("Ổ đĩa logic fuseki_data")]

  DF --> LD
  LD -->|"HTTP POST"| FU
  FU --- VOL
  AP -->|"SPARQL\nbiến môi trường SPARQL_ENDPOINT"| FU
  C["Máy khách"] --> AP
  C -->|"SPARQL trực tiếp (tùy chọn)"| FU
```

**Diễn giải:**

- Fuseki lưu trữ RDF bền vững trong volume và công bố điểm cuối SPARQL.  
- Thành phần nạp dữ liệu không phục vụ người dùng cuối; đóng vai trò khởi tạo dữ liệu.  
- Ứng dụng VI-DBPedia truy cập đồ thị qua SPARQL tới tập `ds`.

**Ghi chú phương pháp:** Khi biến môi trường `SPARQL_ENDPOINT` được thiết lập (mặc định trong Docker Compose), lớp `GraphService` truy vấn Fuseki từ xa và không cần nạp toàn bộ Turtle vào RAM ứng dụng. Khi chạy local không Docker và không đặt `SPARQL_ENDPOINT`, ứng dụng có thể dùng Oxigraph + tệp TTL theo `.env`; khi đó cần lưu ý dung lượng RAM và thư mục `oxigraph_db/`.

### 4.2. Cấu trúc mã nguồn ứng dụng

| Thành phần | Đường dẫn | Nhiệm vụ |
|------------|-----------|----------|
| Khởi tạo và vòng đời | `app/main.py` | Ứng dụng FastAPI, tài nguyên tĩnh, cấu hình `.env`, đăng ký router, ghi nhận thống kê khi khởi động. |
| Dịch vụ đồ thị | `app/services/graph.py` | Trừu tượng hóa SPARQL Store (Fuseki qua `SPARQL_ENDPOINT`) hoặc kho **Oxigraph** cục bộ khi không dùng Docker; nguồn RDF có thể khai báo qua `RDF_DATA_SOURCES` / `RDF_DATA_DIR` trong `.env` (xem `.env.example`). Tìm kiếm, thực thể, đồ thị ontology, thống kê. |
| Thực thể và đàm phán nội dung | `app/routes/entity.py` | Đường dẫn `/resource/{name}`: HTML, Turtle, N-Triples, RDF/XML, JSON-LD. |
| Tìm kiếm | `app/routes/search.py` | `/search`, `/search/suggest`; truy vấn theo `rdfs:label` tiếng Việt. |
| SPARQL | `app/routes/sparql_route.py` | Giao diện và giao diện lập trình ứng dụng cho truy vấn. |
| Duyệt ontology | `app/routes/ontology.py` | Liệt kê lớp DBpedia, chi tiết lớp; đồ thị ontology khi bật `ONTOLOGY_GRAPH_ENABLED`. |
| Giao diện | `app/templates/*.html` | Mẫu Jinja2. |
| Tài nguyên tĩnh | `static/` | Biểu định kiểu, mã kịch bản phía máy khách. |

### 4.3. Luồng xử lý yêu cầu (mức logic)

```mermaid
sequenceDiagram
  participant U as Máy khách
  participant W as FastAPI
  participant G as GraphService
  participant S as Fuseki SPARQL

  U->>W: GET /search?q=...
  W->>G: search(truy vấn)
  G->>S: SPARQL SELECT (nhãn tiếng Việt)
  S-->>G: kết quả ràng buộc
  G-->>W: danh sách thực thể
  W-->>U: HTML hoặc JSON

  U->>W: GET /resource/X (Accept: text/turtle)
  W->>G: get_entity(X)
  G->>S: ASK / SELECT / CONSTRUCT (theo nhánh xử lý)
  S-->>G: bộ ba quanh thực thể
  G-->>W: mô hình hiển thị
  W-->>U: Turtle tuần tự hóa
```

---

## 5. Các chức năng chính

1. **Tra cứu thực thể theo URI hoặc tên:** Hỗ trợ tên kiểu Wikipedia, đường dẫn tài nguyên, và trong nhiều trường hợp mã Q của Wikidata (xử lý trong `GraphService`).

2. **Đàm phán nội dung:** Cùng một định danh logic có thể trả về HTML cho người đọc hoặc RDF / JSON-LD cho phần mềm, phù hợp nguyên tắc một URI — nhiều biểu diễn.

3. **Tìm kiếm tiếng Việt:** Truy vấn theo chuỗi trên `rdfs:label` có ngôn ngữ `vi`; có cơ chế gợi ý kết hợp dữ liệu thực tế và danh mục gợi ý cố định.

4. **Truy vấn SPARQL:** Người dùng có trình độ có thể thực hiện truy vấn qua giao diện ứng dụng hoặc trực tiếp qua Fuseki (cổng 3030 trong môi trường phát triển).

5. **Duyệt ontology:** Liệt kê lớp trong phạm vi `dbo` và liên quan, đếm số thể hiện, xem ví dụ minh họa; hỗ trợ mô tả lược đồ trong báo cáo.

6. **Tái lập triển khai:** Lệnh `docker compose up -d` khởi tạo kho, nạp `data_final/`, khởi chạy ứng dụng; giảm rào cản tái hiện kết quả nghiên cứu.

---

## 6. Kiến trúc ontology và lược đồ dữ liệu hiện tại

### 6.1. Ba lớp từ vựng đồng tồn tại

Dữ liệu trong `data_final/` không tương ứng với một ontology đơn nhất mà hình thành cấu trúc chồng lớp:

1. **Lớp lược đồ DBpedia** (`ontology_dbpedia.ttl`): class, property OWL/RDFS, phân cấp, miền và giá trị.  
2. **Lớp thực thể kiểu Wikipedia / DBpedia–Việt Nam** (`viwiki_extracted_100mb.ttl`): nhiều `dbp:`, `rdfs:label`, liên kết wiki, có thể có `dbo:` tùy quy trình trích xuất; có thể kèm **tệp overlay** `viwiki_sameas_wikidata_overlay.ttl` bổ sung `owl:sameAs` tới Wikidata.  
3. **Lớp thực thể Wikidata đã ánh xạ** (`vidbpedia_clone_core.ttl`): ưu tiên `dbo:` cho thuộc tính đã định nghĩa trong ánh xạ; có thể còn dấu vết `wdt:` hoặc URI Wikidata tùy pipeline.

Hiện tượng này phản ánh thực tế tích hợp: ontology lý tưởng (DBpedia) và dữ liệu thực địa (Wikipedia, Wikidata) không trùng khít hoàn toàn; hệ thống chấp nhận đa dạng biểu diễn song neo vào `dbo:` làm trục ngữ nghĩa chung.

### 6.2. Sơ đồ khái niệm (mức khối)

```mermaid
flowchart TB
  subgraph vocab["Không gian tên từ vựng"]
    RDFS["rdfs:\nlớp, nhãn, chú thích, subClassOf, domain, range"]
    OWL["owl:\nlớp, ObjectProperty, DatatypeProperty, ..."]
    DBO["dbo:\nPerson, Place, Country, City, ...\nvà thuộc tính miền DBpedia"]
    DBP["dbp:\nthuộc tính infobox"]
    DCT["dct:\nchủ đề tài liệu, ..."]
    FOAF["foaf:\nảnh đại diện, trang chủ"]
    GEO["geo:\ntọa độ / điểm"]
    WD["wd: / wdt:\nthực thể và thuộc tính Wikidata\ntrong tập con"]
  end

  subgraph data["Lớp thực thể"]
    VI["URI dạng vi.dbpedia.org/resource/*"]
    Q["URI dạng www.wikidata.org/entity/Q*"]
  end

  DBO --> VI
  DBP --> VI
  DCT --> VI
  FOAF --> VI
  GEO --> VI
  DBO --> Q
  WD --> Q

  RDFS --- DBO
  OWL --- DBO
```

**Diễn giải:**  
- `ontology_dbpedia.ttl` chủ yếu bổ sung các đỉnh lược đồ và quan hệ giữa chúng.  
- `viwiki_extracted_100mb.ttl` chủ yếu bổ sung khẳng định về thể hiện và thuộc tính đặc thù Wikipedia (`dbp:`).  
- `vidbpedia_clone_core.ttl` thể hiện chiến lược ánh xạ: chuyển khẳng định Wikidata sang vị ngữ chuẩn hóa hơn (`dbo:`, `foaf:`, …) nhằm giảm phân mảnh ngữ nghĩa khi truy vấn.

### 6.3. Ví dụ ánh xạ Wikidata sang DBpedia

Theo `wdt_to_dbo.json`, một phần ánh xạ thuộc miền địa lý và nhân khẩu học:

- Hành chính và quốc gia: `P17` → `dbo:country`, `P131` → `dbo:location`  
- Sinh, tử, nghề nghiệp: `P569` → `dbo:birthDate`, `P570` → `dbo:deathDate`, `P106` → `dbo:occupation`  
- Không gian và số liệu: `P625` → `geo:point`, `P1082` → `dbo:populationTotal`, `P2046` → `dbo:areaTotal`  
- Ảnh và web: `P18` → `foaf:depiction`, `P856` → `foaf:homepage`

Việc giữ nguyên biểu diễn Wikidata cho phép chi tiết hóa cao hơn song khó thống nhất mẫu truy vấn; ánh xạ sang `dbo:` thuận lợi cho tái sử dụng mẫu DBpedia nhưng có thể làm mất thông tin đối với các mã thuộc tính chưa được ánh xạ. Đây là điểm cần luận giải trong mục thiết kế ánh xạ và đánh đổi (trade-off).

---

## 7. Đánh giá tập dữ liệu theo mô hình năm mức (5-Star Linked Data)

Đánh giá được áp dụng trên tập triển khai trong `data_final/` và kiến trúc Fuseki kèm ứng dụng VI-DBPedia. Cần phân biệt: (a) nội dung các tệp TTL; (b) khả năng phân giải HTTP công khai của URI — trong môi trường cục bộ, (b) chỉ mang tính minh họa.

### Mức một — Đưa dữ liệu lên Web với giấy phép mở

- **Nhận định:** Trong phạm vi thực nghiệm nội bộ, dữ liệu RDF được phục vụ qua HTTP (Fuseki, FastAPI).  
- **Hạn chế:** URI dạng `http://localhost:...` không tương đương đưa dữ liệu lên không gian Web công cộng. Để đáp ứng đầy đủ tinh thần mức một trên Internet, cần triển khai máy chủ công khai và tuân thủ giấy phép từng nguồn (Wikipedia, Wikidata, DBpedia).  
- **Khuyến nghị ghi chép trong luận văn:** Trích dẫn CC BY–SA (Wikipedia), CC0 (Wikidata), và điều khoản phân phối DBpedia.

### Mức hai — Dữ liệu có cấu trúc, máy đọc được

- **Nhận định:** Mức đạt cao. RDF cung cấp mô hình đồ thị có cấu trúc; SPARQL hỗ trợ truy vấn có biểu thức logic.

### Mức ba — Định dạng không độc quyền

- **Nhận định:** Mức đạt cao. Turtle (`.ttl`) là định dạng văn bản theo chuẩn W3C; hệ sinh thái công cụ mở (Apache Jena, rdflib, Protégé, …) hỗ trợ xử lý.

### Mức bốn — URI định danh thực thể

- **Nhận định:** Đồ thị sử dụng URI trong các không gian tên chuẩn (`http://dbpedia.org/ontology/`, `http://vi.dbpedia.org/resource/`, `http://www.wikidata.org/entity/`).  
- **Cơ chế đã triển khai:** Văn bản `docs/URI_POLICY.md` quy định không gian tên và yêu cầu hạ tầng (HTTPS, reverse proxy, URI bền vững). Ứng dụng hỗ trợ biến môi trường `PUBLIC_BASE_URL`: khi đặt, phản hồi HTML của `/resource/{name}` kèm header `Link: <...>; rel="canonical"`; biểu diễn JSON-LD dùng cùng URI làm `@id`. Điều này củng cố định danh tài nguyên trên máy chủ công khai sau khi triển khai.  
- **Điều kiện còn lại:** Phân giải HTTP toàn cục cho URI `vi.dbpedia.org` trên Internet vẫn phụ thuộc cấu hình DNS trỏ về hệ thống hoặc chuyển hướng thống nhất với URI trong đồ thị.

### Mức năm — Liên kết với dữ liệu bên ngoài

- **Nhận định:** Mức đạt được củng cố so với phiên bản chỉ tham chiếu ngầm tới không gian tên ngoài.  
- **Cơ chế đã triển khai (hai nhánh):**  
  1. **Tập viwiki / DBpedia–Việt Nam:** script `enrich_viwiki_sameas_wikidata.py` sinh `viwiki_sameas_wikidata_overlay.ttl`, thêm `owl:sameAs` từ `http://vi.dbpedia.org/resource/...` tới `http://www.wikidata.org/entity/Q...` khi khớp bài vi.wikipedia trong Wikidata.  
  2. **Tập clone Wikidata:** trong `extract_wikidata_celebrity_subset.py`, sau khi dựng đồ thị clone, hệ thống (mặc định) truy vấn Wikidata theo lô để lấy sitelink Wikipedia tiếng Anh và tiếng Việt, rồi bổ sung `owl:sameAs` từ thực thể Wikidata tới `http://dbpedia.org/resource/{tiêu đề}` và `http://vi.dbpedia.org/resource/{tiêu đề}` khi sitelink tồn tại. Có thể tắt bằng `--no-sitelink-sameas` (ví dụ môi trường offline).  
- **Hướng mở rộng:** Bổ sung `sameAs` tới các bộ định danh khác (GeoNames, VIAF, …) và đo mật độ liên kết bằng SPARQL trên đồ thị sau mỗi lần mở rộng.

### Bảng tổng hợp định tính

| Mức | Tiêu chí (Berners-Lee) | Mức đạt trong triển khai | Ghi chú |
|-----|------------------------|---------------------------|---------|
| ★ | Dữ liệu mở trên Web | Đạt trong môi trường cục bộ; cần máy chủ công khai | Bổ sung siêu dữ liệu giấy phép |
| ★★ | Có cấu trúc | Đạt cao | RDF, SPARQL |
| ★★★ | Không độc quyền | Đạt cao | Turtle |
| ★★★★ | URI cho thực thể | Đạt; có chính sách URI và header canonical khi cấu hình `PUBLIC_BASE_URL` | Xem `docs/URI_POLICY.md`; triển khai DNS/HTTPS |
| ★★★★★ | Liên kết ngoài | Khá đến tốt | Nhánh viwiki: overlay `sameAs` tới Wikidata; nhánh clone: `sameAs` tới DBpedia en/vi qua sitelink; có thể mở rộng thêm |

---

## 8. Đánh giá bổ sung (ngoài mô hình năm mức)

### 8.1. Độ đầy đủ và nhất quán

- **Đầy đủ:** Tệp khoảng 100 MB là tập con có kiểm soát; không đại diện toàn bộ Wikipedia tiếng Việt. Trong luận văn cần ghi rõ đây là tập đánh giá (evaluation subset).  
- **Nhất quán:** Đồng thời tồn tại `dbp:`, `dbo:`, và có thể `wdt:` ở các phần khác nhau làm tăng tính không đồng nhất; ánh xạ Wikidata → `dbo:` giảm nhưng không loại bỏ hoàn toàn hiện tượng này.

### 8.2. Khả năng truy vấn và hiệu năng

Fuseki với chỉ mục SPARQL phù hợp truy vấn phức tạp hơn so với đồ thị chỉ lưu trong bộ nhớ. Tham số bộ nhớ JVM (`JVM_ARGS=-Xmx2g`) có thể trở thành giới hạn khi mở rộng tập TTL; nên bổ sung đo đạc hiệu năng nếu luận văn có chương thực nghiệm.

### 8.3. Tính tái lập (reproducibility)

Kết hợp Docker Compose, thư mục `data_final/` và các script pipeline tạo điều kiện tái lập kết quả nghiên cứu; đây là ưu điểm đáng kể về mặt phương pháp.

---

## 9. Kết luận

VI-DBPedia là khung nghiên cứu và triển khai phù hợp cho đồ thị tri thức tiếng Việt: tách biệt pipeline xây dựng dữ liệu và tầng phục vụ SPARQL, hỗ trợ giao diện người dùng và ontology DBpedia, đồng thời tích hợp Wikidata theo hướng ánh xạ có kiểm soát.

Xét theo mô hình năm mức, triển khai đạt mức cao ở các lớp hai và ba; lớp bốn được củng cố bằng chính sách URI và header chuẩn hóa khi cấu hình máy chủ công khai; lớp năm được củng cố bằng `owl:sameAs` có kiểm soát: (i) từ thực thể vi.dbpedia sang Wikidata nhờ overlay; (ii) từ thực thể Wikidata trong tập clone sang DBpedia (en/vi) khi có sitelink. Mức một vẫn phụ thuộc công bố dịch vụ trên Internet và siêu dữ liệu giấy phép đầy đủ.

---

## 10. Phụ lục gợi ý cho bản luận văn chính thức

- Bảng thống kê `total_triples`, số chủ thể theo không gian tên (đo bằng SPARQL trên Fuseki).  
- Biểu đồ thời gian thực thi từng bước pipeline (wall-clock).  
- Tài liệu tham chiếu chuẩn: RDF 1.1, SPARQL 1.1, mô hình dữ liệu Wikidata, tài liệu DBpedia.  
- Xuất sơ đồ Mermaid sang hình ảnh để chèn vào văn bản Word hoặc LaTeX.

---

*Văn bản được biên soạn phù hợp với cấu trúc kho mã VI-DBPedia tại thời điểm hiệu chỉnh (2026): pipeline trong `build_kg_wiki/` (gồm trích xuất viwiki, clone Wikidata, làm giàu `sameAs`, validate), `build_kg/` (Databus, import Fuseki), ứng dụng `app/` (Fuseki hoặc Oxigraph theo `.env`), dữ liệu `data_final/` (gồm overlay `viwiki_sameas_wikidata_overlay.ttl` khi có trong kho).*
