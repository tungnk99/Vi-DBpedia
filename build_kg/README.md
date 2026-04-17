# Knowledge Graph Build Pipeline for VI-DBPedia

Thư mục này chứa các công cụ dùng để xây dựng và cập nhật Knowledge Graph cho Vietnamese DBpedia.

## 1. Tải dữ liệu từ DBpedia chính thống
Nếu bạn muốn lấy dữ liệu đã được trích xuất sẵn, hãy sử dụng:

```bash
python build_kg/download_data.py
```
Script này sẽ tải các file `.ttl.bz2` từ DBpedia Databus, giải nén và đưa vào thư mục `data/`.

## 2. Quy trình trích xuất tùy chỉnh (Custom Extraction)
Nếu sau này bạn muốn tự trích xuất từ Wikipedia XML Dump (`viwiki-latest-pages-articles.xml.bz2`), bạn có thể thêm các script trích xuất vào đây.

### Các bước dự kiến:
1. Tải Dump Wikipedia.
2. Chạy script phân tích (Parser) sử dụng `mwparserfromhell`.
3. Ánh xạ dữ liệu sang Ontology (Mapping).
4. Xuất ra file RDF (.ttl).

## 3. Quản lý dữ liệu
- Sau khi tải/giải nén từ DBpedia, file nằm trong `data/`.
- Tập con nhỏ (subset) do script tạo ra nằm trong `data/subset/` (xem `create_subset.py`).
- **Bản final để chạy Docker** cần đặt trong `data_final/` (xem `README.md` gốc project và `docker-compose.yml`).

---
*Lưu ý: Luôn kiểm tra dung lượng RAM trước khi nạp các file dữ liệu lớn (>500MB).*
