# data

Thư mục dành cho **dữ liệu pipeline** (tải về, file trung gian), không phải bản nạp Docker.

- `build_kg/download_data.py` giải nén các `.ttl` vào đây.
- `build_kg/create_subset.py` ghi tập con vào `data/subset/`.
- `build_kg_wiki/extract_wikidata_celebrity_subset.py` mặc định ghi raw subset vào `data/wikidata_celebrity_subset.ttl` (sau khi chạy script).

**Bản final để chạy `docker compose`** nằm trong `data_final/`.
