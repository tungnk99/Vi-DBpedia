import argparse
import os
from pathlib import Path

import requests

BASE_URL = "https://dumps.wikimedia.org/viwiki"
DEFAULT_FILE_NAME = "viwiki-latest-pages-articles.xml.bz2"


def download_file(url: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[INFO] Downloading: {url}")

    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        downloaded = 0

        with output_path.open("wb") as file_handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                file_handle.write(chunk)
                downloaded += len(chunk)
                if total > 0:
                    percent = downloaded * 100 / total
                    print(
                        f"\r[INFO] Progress: {percent:6.2f}% "
                        f"({downloaded // (1024 * 1024)} MB)",
                        end="",
                    )
    if total > 0:
        print()
    print(f"[INFO] Saved to: {output_path}")


def resolve_dump_url(version: str, file_name: str) -> str:
    if version.lower() == "latest":
        return f"{BASE_URL}/latest/{file_name}"
    return f"{BASE_URL}/{version}/{file_name}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download Vietnamese Wikipedia dump (pages-articles)."
    )
    parser.add_argument(
        "--version",
        default="latest",
        help="Dump version folder (e.g. 20260401) or 'latest'. Default: latest.",
    )
    parser.add_argument(
        "--file-name",
        default=DEFAULT_FILE_NAME,
        help=f"File name inside dump folder. Default: {DEFAULT_FILE_NAME}",
    )
    parser.add_argument(
        "--output-dir",
        default=os.path.join("data", "raw"),
        help="Directory to store downloaded file. Default: data/raw",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_path = output_dir / args.file_name
    dump_url = resolve_dump_url(args.version, args.file_name)

    download_file(dump_url, output_path)


if __name__ == "__main__":
    main()
