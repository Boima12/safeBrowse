"""Local HTTP API for SafeBrowse image classification."""

from io import BytesIO
from pathlib import Path
import warnings

from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from src.toxic_image import ToxicImageClassifier

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "toxicImageFilter.pth"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "BMP"}

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
if not MODEL_PATH.is_file():
    raise FileNotFoundError(
        f"Image model checkpoint not found: {MODEL_PATH}. "
        "Run imageFilterModel.ipynb to train the image model before starting this API."
    )

classifier = ToxicImageClassifier(MODEL_PATH)
app = FastAPI(title="SafeBrowse toxic image API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": "toxicImageFilter"}


@app.post("/predict")
async def predict(file: UploadFile = File(...)) -> dict:
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    await file.close()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"Image must be at most {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(contents)) as image:
                if image.format not in ALLOWED_FORMATS:
                    raise HTTPException(status_code=415, detail="Supported image formats are JPEG, PNG, WebP, and BMP.")
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise HTTPException(status_code=413, detail="Image dimensions exceed the supported pixel limit.")
                image.load()
                prediction = classifier.predict(image)
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning, ValueError) as error:
        raise HTTPException(status_code=422, detail=f"Invalid image: {error}") from error

    return {"prediction": prediction}
