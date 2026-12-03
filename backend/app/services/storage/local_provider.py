"""Stores uploaded files on the server's disk (default). Keys are sanitised so they cannot escape the folder."""
import os
from pathlib import Path

from app.core.config import settings
from app.services.storage.base import StorageProvider


class LocalStorageProvider(StorageProvider):
    def __init__(self, root: str | None = None):
        self.root = Path(root or settings.LOCAL_STORAGE_DIR).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, storage_key: str) -> Path:
        p = (self.root / storage_key.lstrip("/")).resolve()
        if self.root not in p.parents:
            raise ValueError("Invalid storage key")
        return p

    async def put(self, storage_key: str, data: bytes, content_type: str) -> str:
        p = self._path(storage_key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        os.chmod(p, 0o600)
        return storage_key

    async def get(self, storage_key: str) -> bytes:
        return self._path(storage_key).read_bytes()

    async def get_signed_url(self, storage_key: str, expires_in_seconds: int = 3600) -> str:
        return ""

    async def delete(self, storage_key: str) -> bool:
        p = self._path(storage_key)
        if p.exists():
            p.unlink()
            return True
        return False
