
from datasets import load_dataset
from pathlib import Path


# Load the dataset
ds = load_dataset(
    "sinabis-group/sinabis-10k-synthetic-pdf",
    split="train"
)

# Keep invoice documents only
invoices = ds.filter(
    lambda row: row["theme"] == "invoice"
)

# Keep the fields needed for evaluation
# IMPORTANT: Keep "file" so we can access the original documents.
invoices = invoices.select_columns([
    "idx",
    "file",
    "text",
    "issuer",
    "number",
    "date",
    "currency",
    "total",
    "lang",
    "scanned",
    "pages",
    "issuer_country",
])

# Separate digital and scanned invoices
digital_invoices = invoices.filter(
    lambda row: row["scanned"] is False
)

scanned_invoices = invoices.filter(
    lambda row: row["scanned"] is True
)

# Create evals directory if it doesn't exist
Path("evals").mkdir(exist_ok=True)

# Save prepared datasets
digital_invoices.to_json("evals/digital_invoices.json")
scanned_invoices.to_json("evals/scanned_invoices.json")


# Inspect the first scanned invoice
first_invoice = scanned_invoices[0]

print("\n========== DATASET INSPECTION ==========")
print(f"Total invoices: {len(invoices)}")
print(f"Digital invoices: {len(digital_invoices)}")
print(f"Scanned invoices: {len(scanned_invoices)}")

print("\n--- First Scanned Invoice ---")
print(f"File value: {first_invoice['file']}")
print(f"File type: {type(first_invoice['file'])}")
print(f"Language: {first_invoice['lang']}")
print(f"Pages: {first_invoice['pages']}")
print(f"Text length: {len(first_invoice['text'] or '')}")

print("=======================================")
