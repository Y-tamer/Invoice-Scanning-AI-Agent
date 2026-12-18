
from deepeval.models import GeminiModel

from app.config import settings


judge_model = GeminiModel(
    model="gemini-3.5-flash-lite",
    api_key=settings.GEMINI_API_KEY
)

