
from app.AI.LLM import LLM
from app.AI.prompt import invoice_extraction_prompt
from app.schemas.schemas import InvoiceExtraction


# One structured extraction chain.
# include_raw=True gives us both the parsed result and Gemini usage metadata.
structured_llm = LLM.with_structured_output(
    InvoiceExtraction,
    include_raw=True
)

extraction_chain = invoice_extraction_prompt | structured_llm


def _run_extraction(
    invoice_text: str,
    validation_errors: list[str] | None = None
) -> dict:

    if not invoice_text.strip():
        raise ValueError("Invoice text cannot be empty")

    try:
        response = extraction_chain.invoke({
            "invoice_text": invoice_text,
            "validation_errors": validation_errors or []
        })

        # Check whether structured output parsing failed.
        if response["parsing_error"] is not None:
            raise ValueError(
                f"Structured output parsing failed: "
                f"{response['parsing_error']}"
            )

        if response["parsed"] is None:
            raise ValueError(
                "Gemini returned no parsed invoice data."
            )

        return response

    except Exception as e:
        raise ValueError(
            f"Invoice extraction failed: {str(e)}"
        ) from e


def extract_invoice_data(
    invoice_text: str,
    validation_errors: list[str] | None = None
) -> InvoiceExtraction:

    response = _run_extraction(
        invoice_text,
        validation_errors
    )

    return response["parsed"]


def extract_invoice_data_with_usage(
    invoice_text: str,
    validation_errors: list[str] | None = None
) -> dict:

    response = _run_extraction(
        invoice_text,
        validation_errors
    )

    raw_response = response["raw"]
    extracted_data = response["parsed"]

    usage = raw_response.usage_metadata or {}

    return {
        "result": extracted_data,
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0)
    }
