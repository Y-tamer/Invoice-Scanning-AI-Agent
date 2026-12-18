
from pathlib import Path

from api.app.services.pdf_extractor import extract_text_from_pdf


# Replace these paths with actual PDF paths.
digital_pdf = Path(
    r"C:\Users\tamer\Downloads\mock_invoice_workflow_test_03.pdf"
)

scanned_pdf = Path(
    "data/scanned_pdfs/pdf/invoice/0000/0000015_-00885.pdf"
)


def check_pdf(pdf_path):

    print("\n" + "=" * 60)
    print(f"Testing: {pdf_path.name}")
    print("=" * 60)

    if not pdf_path.exists():
        print("PDF file not found!")
        return

    try:

        extracted_text = extract_text_from_pdf(
            str(pdf_path)
        )

        print("\nExtracted text:\n")
        print(extracted_text[:2000])

        print("\n--- Summary ---")
        print(f"Text length: {len(extracted_text)}")

        if "(PDF TEXT)" in extracted_text:
            print("Embedded PDF text extraction was used.")

        if "(OCR)" in extracted_text:
            print("Tesseract OCR was used.")

    except Exception as error:
        print(f"Test failed: {error}")


if __name__ == "__main__":
    check_pdf(digital_pdf)
    check_pdf(scanned_pdf)
