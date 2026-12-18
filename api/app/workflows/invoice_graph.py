
import tempfile
from pathlib import Path
from typing import TypedDict

from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from app.database.models import Document

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.invoice_extractor import extract_invoice_data
from app.services.validation_service import validate_invoice

from app.services import (
    invoice_service,
    document_service,
    review_service,
    storage_service
)

from app.schemas.schemas import InvoiceExtraction


# -------------------------
# Graph State
# -------------------------

class InvoiceState(TypedDict):
    document_id: int
    file_path: str
    invoice_text: str
    invoice_data: dict
    validation_result: dict
    retry_count: int
    error: str
    final_status: str


# -------------------------
# Runtime Context
# -------------------------

class InvoiceContext(TypedDict):
    db: Session
    user_id: int


# -------------------------
# Nodes
# -------------------------

def load_document(state: InvoiceState, runtime):
    db = runtime.context["db"]
    user_id = runtime.context["user_id"]

    document = db.query(Document).filter(
        Document.id == state["document_id"],
        Document.user_id == user_id
    ).first()

    if document is None:
        raise ValueError("Document not found")

    return {
        "file_path": document.file_path
    }


def extract_text(state: InvoiceState):
    object_key = state["file_path"]

    with tempfile.TemporaryDirectory() as temp_dir:
        local_path = Path(temp_dir) / Path(object_key).name

        storage_service.download_file(
            object_key=object_key,
            destination_path=str(local_path)
        )

        invoice_text = extract_text_from_pdf(str(local_path))

    return {
        "invoice_text": invoice_text
    }


def extract_invoice(state: InvoiceState):
    invoice_data = extract_invoice_data(state["invoice_text"])

    return {
        "invoice_data": invoice_data.model_dump()
    }


def validate_invoice_node(state: InvoiceState):
    invoice = InvoiceExtraction(**state["invoice_data"])

    validation_result = validate_invoice(invoice)

    return {
        "validation_result": validation_result
    }


def check_validation(state: InvoiceState):
    if state["validation_result"]["is_valid"]:
        return "save_invoice"

    if state["retry_count"] < 1:
        return "retry_extraction"

    return "create_review"


def retry_extraction(state: InvoiceState):
    retry_count = state["retry_count"] + 1

    invoice_data = extract_invoice_data(
        invoice_text=state["invoice_text"],
        validation_errors=state["validation_result"]["errors"]
    )

    return {
        "invoice_data": invoice_data.model_dump(),
        "retry_count": retry_count
    }


def save_invoice(state: InvoiceState, runtime):
    db = runtime.context["db"]
    user_id = runtime.context["user_id"]

    invoice_data = state["invoice_data"].copy()
    invoice_data["document_id"] = state["document_id"]

    invoice_service.create_invoice(
        db=db,
        invoice_data=invoice_data,
        user_id=user_id
    )

    document = document_service.get_document(
        db=db,
        document_id=state["document_id"],
        user_id=user_id
    )

    document_service.update_document(
        db=db,
        document=document,
        status="approved"
    )

    return {
        "final_status": "approved"
    }


def create_review(state: InvoiceState, runtime):
    db = runtime.context["db"]

    reason = "; ".join(
        state["validation_result"]["errors"]
    )

    review_service.create_review(
        db=db,
        document_id=state["document_id"],
        reason=reason
    )

    return {
        "final_status": "needs_review"
    }


# -------------------------
# Build Graph
# -------------------------

graph_builder = StateGraph(
    InvoiceState,
    context_schema=InvoiceContext
)

graph_builder.add_node("load_document", load_document)
graph_builder.add_node("extract_text", extract_text)
graph_builder.add_node("extract_invoice", extract_invoice)
graph_builder.add_node("validate_invoice", validate_invoice_node)
graph_builder.add_node("retry_extraction", retry_extraction)
graph_builder.add_node("save_invoice", save_invoice)
graph_builder.add_node("create_review", create_review)

graph_builder.add_edge(START, "load_document")
graph_builder.add_edge("load_document", "extract_text")
graph_builder.add_edge("extract_text", "extract_invoice")
graph_builder.add_edge("extract_invoice", "validate_invoice")

graph_builder.add_conditional_edges(
    "validate_invoice",
    check_validation,
    {
        "save_invoice": "save_invoice",
        "retry_extraction": "retry_extraction",
        "create_review": "create_review"
    }
)

graph_builder.add_edge("retry_extraction", "validate_invoice")
graph_builder.add_edge("save_invoice", END)
graph_builder.add_edge("create_review", END)

graph = graph_builder.compile()


# -------------------------
# Public Function
# -------------------------

def run_invoice_graph(
    document_id: int,
    user_id: int,
    db: Session
):
    result = graph.invoke(
        {
            "document_id": document_id,
            "retry_count": 0
        },
        context={
            "db": db,
            "user_id": user_id
        }
    )

    return result

