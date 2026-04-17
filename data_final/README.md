# data_final

Thư mục này dùng để chứa bộ dữ liệu final (`.ttl`) cho Docker import tự động.

Khi chạy:

```bash
docker compose up -d
```

service `data-loader` sẽ quét toàn bộ file `.ttl` trong `data_final/` và nạp vào Fuseki (nếu DB đang trống).

Repo đã kèm sẵn:
- `viwiki_extracted_100mb.ttl`
- `ontology_dbpedia.ttl`
- `vidbpedia_clone_core.ttl` (bộ clone Wikidata-first)

Tuỳ chọn — liên kết Wikidata cho bản VI-DBpedia 100MB: chạy `python build_kg_wiki/enrich_viwiki_sameas_wikidata.py` (cần mạng). Script sinh `viwiki_sameas_wikidata_overlay.ttl` (chỉ các triple `owl:sameAs`); Docker/Fuseki nạp mọi `*.ttl` trong thư mục này. Thử nhanh: thêm `--max-unique 2000`.
