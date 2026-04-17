# Chính sách URI (URI Policy) — VI-DBPedia

Tài liệu này quy định cách định danh và phân giải HTTP các thực thể nhằm tiệm cận mức bốn và năm của mô hình Linked Data (Berners-Lee).

## 1. Không gian tên trong dữ liệu RDF

| Không gian tên | Mục đích |
|----------------|----------|
| `http://vi.dbpedia.org/resource/` | Thực thể kiểu bài Wikipedia tiếng Việt (theo quy ước DBpedia). |
| `http://dbpedia.org/resource/` | Thực thể tương ứng trên DBpedia (thường theo tiêu đề Wikipedia tiếng Anh). |
| `http://www.wikidata.org/entity/` | Định danh Wikidata (QID). |
| `http://dbpedia.org/ontology/` | Lớp và thuộc tính ontology DBpedia (`dbo:`). |

## 2. Phân giải HTTP (dereference) khi triển khai công khai

### 2.1. URI do ứng dụng VI-DBPedia phục vụ

Ứng dụng công bố tài nguyên tại:

```text
{PUBLIC_BASE_URL}/resource/{local-name}
```

Trong đó `{local-name}` là tên thực thể (ví dụ mã `Q1858`, hoặc tiêu đề dạng `Hà_Nội`), tương thích với logic tra cứu trong `GraphService`.

### 2.2. Biến môi trường

| Biến | Ý nghĩa |
|------|---------|
| `PUBLIC_BASE_URL` | URL gốc HTTPS của dịch vụ (không có dấu `/` cuối), ví dụ `https://vidbpedia.hust.edu.vn`. |

Khi biến này được đặt, phản hồi HTML của trang thực thể kèm header:

```http
Link: <https://.../resource/...>; rel="canonical"
```

nhằm thể hiện URI chuẩn mà máy chủ khuyến nghị cho tài nguyên đó.

### 2.3. Hạ tầng khuyến nghị

1. **HTTPS** bắt buộc trong môi trường sản xuất.  
2. **Reverse proxy** (nginx, Traefik, Caddy, …) chuyển tiếp tới tiến trình `uvicorn`.  
3. Nếu sử dụng tên miền riêng cho URI dữ liệu (ví dụ `vi.dbpedia.org`), cần **cấu hình DNS** trỏ về máy chủ triển khai và cùng một ứng dụng (hoặc chuyển hướng 301) để URI trong đồ thị và URI phân giải được thống nhất.  
4. Lưu trữ **bền vững**: tránh thay đổi đường dẫn `/resource/...` sau khi công bố; nếu đổi, cung cấp chuyển hướng HTTP 301.

## 3. Liên kết đồng nhất (`owl:sameAs`)

Đối với tập `viwiki_extracted_100mb.ttl`, có thể sinh thêm tệp overlay `viwiki_sameas_wikidata_overlay.ttl` bằng script `build_kg_wiki/enrich_viwiki_sameas_wikidata.py`: ánh xạ từng URI `http://vi.dbpedia.org/resource/...` tới `http://www.wikidata.org/entity/Q...` khi tồn tại bài vi.wikipedia tương ứng trong Wikidata (truy vấn SPARQL theo lô).

Trong tập `vidbpedia_clone_core.ttl`, các thực thể Wikidata được bổ sung `owl:sameAs` tới:

- `http://dbpedia.org/resource/{tiêu đề_en}` (khi có bài tiếng Anh tương ứng trên Wikipedia),  
- `http://vi.dbpedia.org/resource/{tiêu đề_vi}` (khi có bài tiếng Việt),

với tiêu đề lấy từ sitelink trong Wikidata (truy vấn SPARQL theo lô khi chạy `extract_wikidata_celebrity_subset.py`, trừ khi tắt bằng `--no-sitelink-sameas`).

Mục tiêu: tăng **mức năm sao** bằng cách neo rõ ràng thực thể cục bộ với các định danh đã có trong đám mây Linked Open Data.

## 4. Tham chiếu

- Tim Berners-Lee, *Linked Data* (thiết kế 5 mức).  
- W3C Cool URIs for the Semantic Web.  
- DBpedia URI scheme; Wikidata data model.
