import os
import requests
import bz2
import logging

# Cấu hình logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_DIR = "data"
URLS = {
    "labels_vi.ttl.bz2": "http://downloads.dbpedia.org/repo/dbpedia/generic/labels/2022.12.01/labels_lang=vi.ttl.bz2",
    "mappingbased-literals_vi.ttl.bz2": "http://downloads.dbpedia.org/repo/dbpedia/mappings/mappingbased-literals/2022.12.01/mappingbased-literals_lang=vi.ttl.bz2",
    "mappingbased-objects_vi.ttl.bz2": "http://downloads.dbpedia.org/repo/dbpedia/mappings/mappingbased-objects/2021.12.01/mappingbased-objects_lang=vi.ttl.bz2",
    "short-abstracts_vi.ttl.bz2": "http://downloads.dbpedia.org/repo/dbpedia/text/short-abstracts/2021.12.01/short-abstracts_lang=vi.ttl.bz2",
    "instance-types_vi.ttl.bz2": "http://downloads.dbpedia.org/repo/dbpedia/mappings/instance-types/2022.12.01/instance-types_lang=vi_specific.ttl.bz2"
}

def download_and_decompress():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        logger.info(f"Đã tạo thư mục: {DATA_DIR}")

    for filename, url in URLS.items():
        compressed_path = os.path.join(DATA_DIR, filename)
        decompressed_path = compressed_path.replace(".bz2", "")

        # 1. Tải về
        if not os.path.exists(decompressed_path):
            logger.info(f"Đang tải: {filename}...")
            try:
                response = requests.get(url, stream=True, timeout=30)
                response.raise_for_status()
                with open(compressed_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                # 2. Giải nén
                logger.info(f"Đang giải nén: {filename}...")
                with bz2.open(compressed_path, "rb") as source, open(decompressed_path, "wb") as dest:
                    for data in iter(lambda: source.read(100 * 1024), b""):
                        dest.write(data)
                
                # 3. Xóa file nén
                os.remove(compressed_path)
                logger.info(f"Hoàn thành: {decompressed_path}")
            except Exception as e:
                logger.error(f"Lỗi khi xử lý {filename}: {e}")
        else:
            logger.info(f"Đã tồn tại: {decompressed_path}, bỏ qua.")

if __name__ == "__main__":
    download_and_decompress()
