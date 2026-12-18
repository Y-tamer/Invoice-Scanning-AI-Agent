
from pathlib import Path

from app.services import storage_service

test_file = Path("storage_test.txt")
download_path = Path("storage_test_download.txt")
object_key = "uploads/storage_test.txt"

try:
    # Create a test file automatically
    test_file.write_text("Supabase storage test", encoding="utf-8")

    # Upload
    storage_service.upload_file(
        file_content=test_file.read_bytes(),
        object_key=object_key,
        content_type="text/plain"
    )
    print("1. Upload successful")

    # Download
    storage_service.download_file(
        object_key=object_key,
        destination_path=str(download_path)
    )
    print("2. Download successful")

    # Verify
    assert download_path.read_bytes() == test_file.read_bytes()
    print("3. File verification successful")

    # Delete from Supabase
    storage_service.delete_file(object_key)
    print("4. Delete successful")

finally:
    test_file.unlink(missing_ok=True)
    download_path.unlink(missing_ok=True)

