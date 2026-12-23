from urllib.parse import urlparse

from app.config import get_settings
from app.services.storage import S3Storage


def _storage(monkeypatch, public: str | None) -> S3Storage:
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://minio:9000")
    monkeypatch.setenv("S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("S3_SECRET_KEY", "test-secret")
    if public is None:
        monkeypatch.delenv("S3_PUBLIC_ENDPOINT_URL", raising=False)
    else:
        monkeypatch.setenv("S3_PUBLIC_ENDPOINT_URL", public)
    get_settings.cache_clear()
    try:
        return S3Storage()
    finally:
        get_settings.cache_clear()


def test_signed_links_use_the_public_endpoint(monkeypatch):
    url = _storage(monkeypatch, "http://localhost:9000").signed_get_url("exports/a.md")
    parsed = urlparse(url)
    assert (parsed.scheme, parsed.netloc) == ("http", "localhost:9000")
    assert parsed.path == "/docmind/exports/a.md"
    assert "X-Amz-Signature=" in parsed.query


def test_signed_links_fall_back_to_the_internal_endpoint(monkeypatch):
    url = _storage(monkeypatch, None).signed_get_url("exports/a.md")
    assert urlparse(url).netloc == "minio:9000"
