
import zipfile
from pathlib import Path, PurePosixPath

from datasets import load_dataset
from huggingface_hub import hf_hub_download


# Dataset information
REPO_ID = "sinabis-group/sinabis-10k-synthetic-pdf"
ARCHIVE_NAME = "Sinabis_10k_pdfs.zip"

# Where to save the extracted scanned invoices
OUTPUT_DIR = Path("data/scanned_pdfs")


# 1. Load the dataset metadata
print("Loading dataset...")

ds = load_dataset(REPO_ID, split="train")

# 2. Select scanned invoices only
scanned_invoices = ds.filter(
    lambda row: row["theme"] == "invoice"
    and row["scanned"] is True
)

print(f"Scanned invoices found: {len(scanned_invoices)}")


# 3. Download the original PDF archive
print("\nDownloading original PDF archive...")
print("The archive is approximately 655 MB.")

archive_path = hf_hub_download(
    repo_id=REPO_ID,
    filename=ARCHIVE_NAME,
    repo_type="dataset"
)

print("Archive downloaded successfully.")


# 4. Extract only the scanned invoice PDFs
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

extracted_count = 0
missing_count = 0

print("\nExtracting scanned invoices...")

with zipfile.ZipFile(archive_path, "r") as archive:

    available_files = set(archive.namelist())

    for index, invoice in enumerate(scanned_invoices):

        file_path = invoice["file"]

        if not file_path or file_path not in available_files:
            missing_count += 1
            print(f"Missing PDF: {file_path}")
            continue

        # Preserve the original folder structure
        relative_path = Path(*PurePosixPath(file_path).parts)
        output_path = OUTPUT_DIR / relative_path

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Extract the PDF
        output_path.write_bytes(
            archive.read(file_path)
        )

        extracted_count += 1

        if extracted_count % 50 == 0:
            print(
                f"Extracted {extracted_count}/"
                f"{len(scanned_invoices)} invoices"
            )


# 5. Final summary
print("\n========== DOWNLOAD SUMMARY ==========")
print(f"Total scanned invoices: {len(scanned_invoices)}")
print(f"Successfully extracted: {extracted_count}")
print(f"Missing PDFs: {missing_count}")
print(f"Output directory: {OUTPUT_DIR.resolve()}")
print("======================================")
