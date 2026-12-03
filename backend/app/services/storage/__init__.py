from app.core.config import settings
from app.services.storage.base import StorageProvider


def get_storage_provider() -> StorageProvider:
    provider = (settings.STORAGE_PROVIDER or "local").lower()
    if provider == "supabase":
        from app.services.storage.supabase_provider import SupabaseStorageProvider
        return SupabaseStorageProvider()
    if provider == "firebase":
        from app.services.storage.firebase_provider import FirebaseStorageProvider
        return FirebaseStorageProvider()
    if provider == "s3":
        from app.services.storage.s3_provider import S3StorageProvider
        return S3StorageProvider()
    from app.services.storage.local_provider import LocalStorageProvider
    return LocalStorageProvider()


__all__ = ["StorageProvider", "get_storage_provider"]
