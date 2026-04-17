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

Phần này trình bày theo hướng **ra quyết định triển khai**: vì sao hệ thống không dùng một pipeline duy nhất, khi nào chọn mỗi hướng, các đánh đổi kỹ thuật, và các bước thao tác có thể tái lập.

### 3.1. Vì sao cần nhiều hướng build dữ liệu?

Thiết kế dữ liệu của VI-DBPedia xuất phát từ ba ràng buộc thực tế:

1. **Độ phủ và chất lượng không đồng nhất giữa nguồn dữ liệu:** Wikipedia tiếng Việt, DBpedia tiếng Việt và Wikidata có điểm mạnh khác nhau; không có nguồn đơn lẻ vừa đủ rộng vừa nhất quán theo ontology DBpedia.
2. **Chi phí xử lý và hạ tầng:** nạp toàn bộ dump đầy đủ tốn dung lượng, RAM, thời gian build; nghiên cứu thực nghiệm cần tập con ổn định, có thể tái tạo nhanh.
3. **Mục tiêu luận văn gồm cả truy vấn nội bộ và liên kết ngoài:** cần vừa có dữ liệu kiểu DBpedia/viwiki để trình diễn tra cứu tiếng Việt, vừa có liên kết `owl:sameAs` và ánh xạ sang `dbo:` để tăng khả năng liên thông.

Do đó, hệ thống chia thành ba nhánh chính (A/B/C) và một nhánh tùy chọn quy mô đầy đủ (Databus full), thay vì ép tất cả vào một quy trình duy nhất.

### 3.2. Tổng quan luồng dữ liệu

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

### 3.3. Ma trận lựa chọn pipeline (nên dùng khi nào?)

| Hướng | Mục tiêu chính | Ưu điểm | Nhược điểm | Nên dùng khi |
|------|-----------------|---------|------------|--------------|
| **Pipeline A** (viwiki/DBpedia) | Có bộ dữ liệu tiếng Việt tổng quát để truy vấn và demo | Dễ tái lập, gần ngữ cảnh Wikipedia tiếng Việt, phù hợp demo search/label | Nhiều thuộc tính `dbp:*` không đồng nhất, chưa chuẩn hóa mạnh theo `dbo:*` | Cần bản chạy ổn định nhanh cho thực nghiệm và trình diễn hệ thống |
| **Pipeline B** (Wikidata-first clone) | Chuẩn hóa dữ liệu theo `dbo:*` từ nguồn Wikidata | Tính nhất quán thuộc tính/lớp tốt hơn ở miền đã map, thuận lợi cho truy vấn học thuật | Phụ thuộc chất lượng file map, có thể mất thông tin ở thuộc tính chưa map, cần mạng khi trích xuất | Cần đánh giá chất lượng mapping, làm bài toán chuẩn hóa ontology |
| **Pipeline C** (`sameAs` overlay) | Tăng liên kết ngoài mà không build lại toàn bộ file lớn | Chi phí thấp, không sửa trực tiếp file nền, dễ bật/tắt | Chỉ bổ sung liên kết danh tính, không cải thiện toàn bộ chất lượng schema | Cần tăng mức 5-Star nhanh, giữ nguyên dataset hiện có |
| **Databus full (tùy chọn)** | Độ phủ tối đa gần nguồn DBpedia chính thức | Dữ liệu phong phú, có thể khai thác sâu | Dung lượng/chi phí xử lý rất lớn, khó tái lập nhanh trong môi trường luận văn | Bài toán cần độ phủ lớn và có đủ hạ tầng lưu trữ/tính toán |

### 3.4. Vì sao triển khai thực tế thường là “mix” A + B + C?

Trong môi trường chạy thật, thư mục `data_final/` thường chứa đồng thời nhiều tệp TTL và `import_fuseki.py` nạp toàn bộ các tệp này vào cùng một dataset. Vì vậy hệ thống thường ở trạng thái **kết hợp nhiều pipeline**, không phải chỉ một pipeline đơn lẻ.

**Lý do phải mix:**

1. **A cung cấp nền dữ liệu tiếng Việt dễ khai thác** (label, liên kết trang, ngữ cảnh Wikipedia), phù hợp cho tìm kiếm và demo giao diện.
2. **B bổ sung lớp dữ liệu chuẩn hóa theo `dbo:`** ở các miền trọng tâm, giúp truy vấn học thuật ổn định hơn về schema.
3. **C nâng mức liên kết ngoài với chi phí thấp** bằng `owl:sameAs` mà không cần build lại toàn bộ tệp nền.

Nói cách khác, A giải bài toán **độ phủ tiếng Việt vận hành**, B giải bài toán **nhất quán ontology cục bộ**, C giải bài toán **liên thông LOD**. Ba mục tiêu này bổ sung cho nhau nên việc mix là lựa chọn thực dụng.

**Rủi ro khi mix và cách kiểm soát:**

- Có thể xuất hiện song song nhiều kiểu biểu diễn (`dbp:`, `dbo:`, đôi khi `wdt:`) -> cần mô tả rõ phạm vi query cho từng thí nghiệm.
- Có thể trùng thông tin giữa nguồn A và B -> nên ưu tiên query theo namespace chuẩn (`dbo:`) khi đánh giá học thuật.
- Có thể tăng độ phức tạp diễn giải kết quả -> cần chụp “manifest dữ liệu” (danh sách tệp TTL đã nạp) cho từng lần chạy.

**Khuyến nghị sử dụng theo mục tiêu nghiên cứu:**

- **Demo ứng dụng/tra cứu tiếng Việt:** bắt đầu từ A, thêm C khi cần liên kết ngoài.
- **Đánh giá chất lượng ánh xạ ontology:** dùng B (có thể cộng ontology), tách riêng với A để giảm nhiễu.
- **Báo cáo tổng hợp hệ thống:** dùng bản mix A+B+C nhưng phải ghi rõ vai trò từng lớp dữ liệu.

### 3.5. Pipeline A — Từ dump Wikipedia + gói DBpedia (khuyến nghị làm baseline)

**Lý do chọn hướng A:**  
Đây là đường cơ sở tốt nhất để dựng hệ thống chạy ổn định sớm: dữ liệu đủ giàu để truy vấn, cấu trúc dễ hiểu, và tương thích tốt với phần web app hiện tại.

**Các bước thực hiện chi tiết:**

1. **Tải dump viwiki**
   - Script: `build_kg_wiki/download_viwiki_dump.py`
   - Đầu vào: Internet, tùy chọn phiên bản dump.
   - Đầu ra: `data/raw/viwiki-latest-pages-articles.xml.bz2`.

2. **Trích xuất RDF từ dump**
   - Script: `build_kg_wiki/extract_viwiki_to_ttl.py`
   - Bộ ba chính sinh ra: `rdfs:label`, `dbo:wikiPageWikiLink`, `dbo:wikiPageRedirects`, `dct:subject`, nhóm `dbp:*` từ infobox.
   - Có thể chạy giới hạn với `--max-pages` để kiểm tra pipeline trước khi chạy full.

3. **Đóng gói tập 100MB giàu ngữ nghĩa**
   - Script: `build_kg_wiki/create_rich_100mb.py --target-mb 100`
   - Kết hợp nhiều mảnh DBpedia VI và bảo đảm có ontology DBpedia ở dạng TTL.
   - Đầu ra điển hình: `data/viwiki_rich_100mb.ttl`, `data/ontology_dbpedia.ttl`.

4. **Chuẩn bị dữ liệu triển khai**
   - Copy sang `data_final/` với tên thống nhất:
     - `viwiki_extracted_100mb.ttl`
     - `ontology_dbpedia.ttl`

**Ưu điểm vận hành:** nhanh, dễ tái lập, phù hợp làm mốc so sánh cho các pipeline khác.  
**Nhược điểm học thuật:** còn phân mảnh giữa `dbp:*` và `dbo:*`, cần pipeline B/C để tăng tính liên thông.

### 3.6. Pipeline B — Wikidata-first, chuẩn hóa theo ontology DBpedia

**Lý do tồn tại hướng B:**  
Wikidata có độ phủ tốt cho nhiều thực thể và thuộc tính chuẩn hóa. Tuy nhiên truy vấn theo ngôn ngữ DBpedia cần ánh xạ `wdt:P*`/`Q*` sang `dbo:*`. Pipeline B giải bài toán này.

**Các bước thực hiện chi tiết:**

1. **Trích xuất tập con từ Wikidata**
   - Script: `build_kg_wiki/extract_wikidata_celebrity_subset.py`
   - Tạo:
     - `data/wikidata_celebrity_subset.ttl` (raw, `wdt`-centric)
     - `data_final/vidbpedia_clone_core.ttl` (clone, `dbo`-centric)

2. **Ánh xạ thuộc tính và lớp (mapping core)**
   - File map thuộc tính: `build_kg_wiki/mappings/wdt_to_dbo.json`
   - File map lớp: `build_kg_wiki/mappings/wdclass_to_dbo.json`
   - Nguyên tắc xử lý map:
     - Nếu có map: chuyển `wdt:P*` sang URI đích (`dbo:`, `foaf:`, `geo:`...).
     - Nếu không có map: giữ biểu diễn gốc hoặc bỏ qua theo logic script để tránh suy diễn sai ngữ nghĩa.
     - Với lớp (`rdf:type`): map QID lớp sang `dbo:Class` để truy vấn theo ontology DBpedia dễ hơn.

3. **Làm giàu liên kết cùng danh tính (mặc định bật)**
   - Script lấy sitelink en/vi từ Wikidata và thêm `owl:sameAs` tới DBpedia en/vi.
   - Có thể tắt bằng `--no-sitelink-sameas` khi chạy offline.

4. **Kiểm thử chất lượng mapping**
   - Script: `build_kg_wiki/validate_clone_core.py`
   - Theo dõi các chỉ số: phủ map thuộc tính phổ biến, điều kiện semantic tối thiểu cho person/place, SPARQL smoke test.

**Ưu điểm:** tăng nhất quán ngữ nghĩa trong miền đã map, thuận lợi xây truy vấn chuẩn.  
**Nhược điểm:** phụ thuộc chất lượng map; map thiếu sẽ làm giảm độ phủ thuộc tính; cần quy trình hiệu chỉnh map lặp.

### 3.7. Pipeline C — Overlay `owl:sameAs` cho tập viwiki

**Lý do chọn cách overlay thay vì sửa file gốc:**  
Tệp nền `viwiki_extracted_100mb.ttl` có kích thước lớn; việc ghi đè toàn bộ sau mỗi lần thêm liên kết là tốn thời gian, dễ phát sinh sai khác không mong muốn. Overlay giúp thay đổi “gia tăng” (incremental), dễ kiểm soát phiên bản.

**Các bước thực hiện chi tiết:**

1. Chạy `build_kg_wiki/enrich_viwiki_sameas_wikidata.py`.
2. Script quét URI `http://vi.dbpedia.org/resource/...` trong tệp nguồn.
3. Truy vấn Wikidata theo lô để tìm QID có sitelink vi.wikipedia tương ứng.
4. Ghi đầu ra `data_final/viwiki_sameas_wikidata_overlay.ttl` (chủ yếu triple `owl:sameAs`).
5. Khi thử nhanh, dùng `--max-unique`; khi chạy thật, bỏ giới hạn và điều chỉnh tốc độ truy vấn để tránh giới hạn API.

**Ưu điểm:** chi phí thấp, không phá vỡ dataset nền, nâng mức liên kết ngoài rõ rệt.  
**Nhược điểm:** không tự động sửa các bất nhất schema/property của dữ liệu gốc.

### 3.8. Pipeline tùy chọn — Tải phân phối DBpedia đầy đủ (Databus)

Thư mục `build_kg/` có `download_data.py` để tải các gói `.ttl.bz2` quy mô lớn từ DBpedia Databus. Có thể dùng `create_subset.py` để rút tập con. Hướng này phù hợp nghiên cứu cần độ phủ rất cao, nhưng chi phí hạ tầng và thời gian xử lý vượt nhu cầu demo/luận văn thông thường.

### 3.9. Nạp dữ liệu vào Fuseki và chiến lược vận hành

`build_kg/import_fuseki.py` đọc mọi `*.ttl` trong `data_final/` (hoặc thư mục chỉ định bởi `DATA_DIR`) rồi nạp vào `/ds/data?default`.

**Cơ chế idempotent theo dataset:** trước khi import, script kiểm tra `COUNT` tổng số bộ ba; nếu `count > 0` thì bỏ qua import tự động để tránh nạp lặp khi container khởi động lại.

**Khuyến nghị vận hành theo tình huống:**

- **Dựng mới từ đầu:** đặt đủ file TTL trong `data_final/`, chạy Docker Compose để `data-loader` import tự động.
- **Bổ sung một file mới khi DB đã có dữ liệu:** dùng `build_kg_wiki/import_viwiki_to_fuseki.py --ttl-path <file>`.
- **Cần nạp lại sạch toàn bộ:** xóa volume Fuseki rồi chạy lại stack để import lại từ `data_final/`.

### 3.10. Quy trình hiệu chỉnh mapping (vòng lặp đề xuất cho luận văn)

Để phần “xử lý map” rõ ràng và có thể kiểm chứng, nên mô tả theo vòng lặp sau:

1. **Chọn miền thực thể ưu tiên** (ví dụ person/place) và bộ thuộc tính trọng yếu.
2. **Khởi tạo map** trong `wdt_to_dbo.json` và `wdclass_to_dbo.json` theo nguyên tắc bảo toàn ngữ nghĩa.
3. **Sinh bản clone** bằng `extract_wikidata_celebrity_subset.py`.
4. **Đo chất lượng** bằng `validate_clone_core.py` (độ phủ + semantic checks + smoke queries).
5. **Phân tích lỗi map**:
   - thiếu map thuộc tính phổ biến,
   - map sai miền/range,
   - kiểu dữ liệu literal chưa tương thích.
6. **Cập nhật file map và chạy lại** cho đến khi chỉ số đạt ngưỡng mục tiêu.
7. **Đóng băng phiên bản map** dùng trong thực nghiệm để bảo đảm reproducibility.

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

### 8.0. Đối chiếu trực tiếp theo 5 yêu cầu Vi-DBpedia

Khi đối chiếu với mục tiêu "xây dựng phiên bản Vi-DBpedia tương tự DBpedia tiếng Anh", triển khai hiện tại đạt mức tốt ở phạm vi luận văn/prototype.

1. **Định nghĩa ontology**
   - **Mức đáp ứng:** Đạt.
   - **Bằng chứng:** Có `ontology_dbpedia.ttl` trong các bộ dữ liệu triển khai; ứng dụng nạp ontology khi khởi động; route ontology hỗ trợ duyệt lớp/thuộc tính.

2. **Thu thập bài viết tiếng Việt từ Wikipedia**
   - **Mức đáp ứng:** Đạt.
   - **Bằng chứng:** Pipeline tải dump `viwiki-latest-pages-articles.xml.bz2`, trích xuất RDF và sinh tệp TTL để nạp vào Fuseki.

3. **Biến đổi dữ liệu theo chuẩn Linked Data mức 4 sao**
   - **Mức đáp ứng:** Đạt (với điều kiện triển khai công khai để đạt đầy đủ tinh thần Web-scale).
   - **Bằng chứng:** Dữ liệu ở dạng RDF/Turtle, dùng URI HTTP cho thực thể và ontology; có chính sách URI riêng.

4. **Thiết lập liên kết tới DBpedia tiếng Anh**
   - **Mức đáp ứng:** Đạt một phần mạnh.
   - **Bằng chứng:** Đã có `owl:sameAs` qua nhánh clone (Wikidata -> DBpedia en/vi theo sitelink) và overlay viwiki -> Wikidata.
   - **Nhận xét:** Độ phủ liên kết trực tiếp tới DBpedia tiếng Anh chưa đồng đều trên toàn bộ thực thể.

5. **Cung cấp giao diện truy vấn qua SPARQL endpoint/terminal**
   - **Mức đáp ứng:** Đạt.
   - **Bằng chứng:** Có endpoint SPARQL trên Fuseki, route web `/sparql` và API `/sparql/api`, hỗ trợ truy vấn và xuất nhiều định dạng kết quả.

**Kết luận ngắn:** Hệ thống đã đáp ứng đầy đủ năng lực cốt lõi của bài toán Vi-DBpedia trong bối cảnh nghiên cứu. Khoảng cách đến mức production tương đương hệ sinh thái DBpedia tiếng Anh nằm chủ yếu ở độ phủ ánh xạ ngữ nghĩa, độ phủ liên kết ngoài, quality gate tự động, và vận hành URI công khai ổn định.

### 8.0.1. Ưu tiên hoàn thiện để tiệm cận production

- Chuẩn hóa mạnh hơn ánh xạ thuộc tính infobox từ `dbp:*` sang `dbo:*` cho các miền thực thể chính.
- Mở rộng coverage liên kết trực tiếp tới `http://dbpedia.org/resource/*` khi có sitelink tiếng Anh tin cậy.
- Bổ sung kiểm định SHACL/ShEx và ngưỡng chất lượng bắt buộc trong CI trước khi phát hành dữ liệu.
- Hoàn thiện triển khai public URI theo chính sách DNS/HTTPS/reverse-proxy để tăng mức dereference thực tế.

### 8.0.2. Lộ trình hardening tăng dần

- **Pha 1 (1-2 tuần):** Rà soát 20-30 thuộc tính infobox xuất hiện nhiều nhất và mở rộng mapping sang `dbo:*`; đo lại tỷ lệ truy vấn semantic thành công.
- **Pha 2 (1 tuần):** Mở rộng linking trực tiếp sang DBpedia tiếng Anh bằng sitelink en.wikipedia; phân loại liên kết theo mức tin cậy để tránh nối nhầm thực thể.
- **Pha 3 (1 tuần):** Tạo bộ luật SHACL cho các lớp lõi (`dbo:Person`, `dbo:Place`, `dbo:City`) và tích hợp kiểm tra tự động vào CI.
- **Pha 4 (1 tuần):** Triển khai public endpoint ổn định (HTTPS + DNS + canonical URI), kiểm tra content negotiation và theo dõi truy vấn SPARQL theo tải thực.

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
