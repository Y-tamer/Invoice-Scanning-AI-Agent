from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from app.router import documents, invoices, reviews, auth_router, analytics


app = FastAPI(
    title="Invoice Intelligence Agent",
    description="AI-powered invoice extraction and validation system.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(documents.router)
app.include_router(invoices.router)
app.include_router(reviews.router)
app.include_router(auth_router.router)
app.include_router(analytics.router)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Invoice Intelligence Agent API is running.",
    }
