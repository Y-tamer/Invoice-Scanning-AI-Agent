
from pathlib import Path

from supabase import create_client

from app.config import settings


supabase = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_SECRET_KEY
)

BUCKET_NAME = "invoices"


def upload_file(file_content: bytes, object_key: str, content_type: str):
    return supabase.storage.from_(BUCKET_NAME).upload(
        path=object_key,
        file=file_content,
        file_options={
            "content-type": content_type,
            "upsert": "false"
        }
    )


def download_file(object_key: str, destination_path: str):
    file_content = supabase.storage.from_(BUCKET_NAME).download(
        object_key
    )

    destination = Path(destination_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(file_content)

    return str(destination)


def delete_file(object_key: str):
    return supabase.storage.from_(BUCKET_NAME).remove(
        [object_key]
    )
