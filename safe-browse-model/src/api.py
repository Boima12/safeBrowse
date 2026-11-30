"""Local HTTP API for browser-extension inference."""

from pathlib import Path

import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "toxicTextFilter_clf.joblib"
MAX_BATCH_SIZE = 32
MAX_TEXT_LENGTH = 2000

if not MODEL_PATH.is_file():
    raise FileNotFoundError(f"Model artifact not found: {MODEL_PATH}")

classifier = joblib.load(MODEL_PATH)
app = FastAPI(title="SafeBrowse model API")


class PredictRequest(BaseModel):
    texts: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
def predict(request: PredictRequest) -> dict[str, list[dict]]:
    if not request.texts:
        raise HTTPException(status_code=422, detail="texts must contain at least one item")
    if len(request.texts) > MAX_BATCH_SIZE:
        raise HTTPException(status_code=422, detail=f"texts cannot contain more than {MAX_BATCH_SIZE} items")
    if any(not text.strip() for text in request.texts):
        raise HTTPException(status_code=422, detail="texts cannot contain empty items")
    if any(len(text) > MAX_TEXT_LENGTH for text in request.texts):
        raise HTTPException(status_code=422, detail=f"each text must be at most {MAX_TEXT_LENGTH} characters")
    return {"predictions": [classifier.predict(text) for text in request.texts]}
