"""
Chính sách URI công khai (cool URI / canonical) cho tài nguyên thực thể.

Khi triển khai công khai, đặt PUBLIC_BASE_URL (ví dụ https://vidbpedia.example.edu.vn).
Ứng dụng sẽ phát header Link rel=canonical trỏ tới /resource/{name} trên máy chủ đó.

Chi tiết triển khai DNS, HTTPS và reverse proxy: docs/URI_POLICY.md
"""
from __future__ import annotations

import os
from urllib.parse import quote


def public_base_url() -> str | None:
    raw = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    return raw or None


def canonical_resource_url(entity_local_name: str) -> str | None:
    """
    URL tuyệt đối của tài nguyên trên máy chủ công khai (không có dấu / cuối base).
    entity_local_name: phần đường dẫn sau /resource/ (đã hoặc chưa URL-decode).
    """
    base = public_base_url()
    if not base:
        return None
    safe = ":@%()+',;=~*!$&"
    return f"{base}/resource/{quote(entity_local_name.strip(), safe=safe)}"


def link_canonical_header(entity_local_name: str) -> str | None:
    """Giá trị header HTTP Link (một dòng), hoặc None nếu chưa cấu hình."""
    url = canonical_resource_url(entity_local_name)
    if not url:
        return None
    return f"<{url}>; rel=\"canonical\""
