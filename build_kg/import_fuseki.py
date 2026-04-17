import os
import glob
import requests
import time

# Đọc từ env var để chạy được trong cả local lẫn Docker
FUSEKI_URL  = os.getenv("FUSEKI_URL",  "http://localhost:3030/ds/data?default")
FUSEKI_PING = os.getenv("FUSEKI_PING", "http://localhost:3030/$/ping")
# Tính SPARQL query endpoint từ data endpoint (bỏ "data?default", thêm "sparql")
_base       = FUSEKI_URL.split("/data")[0]   # vd: http://fuseki:3030/ds
COUNT_URL   = _base + "/sparql"              # vd: http://fuseki:3030/ds/sparql
DATA_DIR    = os.getenv("DATA_DIR",    "data_final")
AUTH        = ("admin", "admin")

def import_to_fuseki():
    print(f"Starting import to Fuseki at: {FUSEKI_URL}")
    print(f"  Data dir : {DATA_DIR}")
    
    # Chờ Fuseki sẵn sàng
    retries = 30
    while retries > 0:
        try:
            resp = requests.get(FUSEKI_PING, timeout=5)
            if resp.status_code == 200:
                print("✅ Fuseki is up and running.")
                break
        except Exception:
            pass
        print(f"⏳ Waiting for Fuseki... ({retries} retries left)")
        time.sleep(5)
        retries -= 1
    else:
        print("❌ Fuseki did not start in time. Aborting.")
        return

    # Kiểm tra nếu Fuseki đã có dữ liệu rồi (idempotent)
    try:
        count_resp = requests.post(
            COUNT_URL,
            data={"query": "SELECT (COUNT(*) as ?c) WHERE { ?s ?p ?o }"},
            headers={"Accept": "application/sparql-results+json"},
            auth=AUTH,
            timeout=10,
        )
        if count_resp.status_code == 200:
            count = int(count_resp.json()["results"]["bindings"][0]["c"]["value"])
            if count > 0:
                print(f"ℹ️  Fuseki đã có {count} triples. Bỏ qua import.")
                return
    except Exception as e:
        print(f"⚠️  Không kiểm tra được số triples hiện tại: {e}")

    files = glob.glob(os.path.join(DATA_DIR, "*.ttl"))
    if not files:
        print(f"No .ttl files found in {DATA_DIR}")
        return

    for filepath in files:
        print(f"Uploading {filepath}...")
        try:
            with open(filepath, "rb") as f:
                headers = {"Content-Type": "text/turtle"}
                response = requests.post(
                    FUSEKI_URL,
                    data=f,
                    headers=headers,
                    auth=AUTH
                )
                if response.status_code in [200, 201, 204]:
                    print(f" Success: {filepath}")
                else:
                    print(f" Failed: {filepath} (Status: {response.status_code})")
                    print(response.text)
        except Exception as e:
            print(f" Error uploading {filepath}: {e}")

    print("\nImport process completed!")

if __name__ == "__main__":
    import_to_fuseki()
