const TEXT_API_BASE = "http://127.0.0.1:8000";
const IMAGE_API_BASE = "http://127.0.0.1:8001";
const TEXT_PREDICT_URL = `${TEXT_API_BASE}/predict`;
const IMAGE_PREDICT_URL = `${IMAGE_API_BASE}/predict`;
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const MAX_CACHE_ENTRIES = 500;
const SUPPORTED_IMAGE_MIMES = new Set(["image/jpeg", "image/png", "image/webp", "image/bmp"]);

const DEFAULT_SETTINGS = {
    blurAllImagesAtStart: true,
    blurLevel: "medium"
};

const imagePredictionCache = new Map();

chrome.runtime.onInstalled.addListener(() => {
    chrome.storage.sync.get(DEFAULT_SETTINGS, stored => {
        chrome.storage.sync.set({
            blurAllImagesAtStart:
                typeof stored.blurAllImagesAtStart === "boolean"
                    ? stored.blurAllImagesAtStart
                    : DEFAULT_SETTINGS.blurAllImagesAtStart,
            blurLevel:
                typeof stored.blurLevel === "string"
                    ? stored.blurLevel
                    : DEFAULT_SETTINGS.blurLevel
        });
    });
});

function cacheImagePrediction(url, prediction) {
    if (imagePredictionCache.size >= MAX_CACHE_ENTRIES) {
        const oldestKey = imagePredictionCache.keys().next().value;
        imagePredictionCache.delete(oldestKey);
    }
    imagePredictionCache.set(url, prediction);
}

async function normalizeImageBlob(blob) {
    if (!blob || blob.size === 0 || blob.size > MAX_IMAGE_BYTES) {
        return null;
    }
    const mime = (blob.type || "").toLowerCase().split(";")[0].trim();
    if (mime === "image/svg+xml") {
        return null;
    }
    if (SUPPORTED_IMAGE_MIMES.has(mime)) {
        return blob;
    }
    if (typeof createImageBitmap !== "function" || typeof OffscreenCanvas !== "function") {
        return null;
    }
    try {
        const bitmap = await createImageBitmap(blob);
        const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
        const ctx = canvas.getContext("2d");
        ctx.drawImage(bitmap, 0, 0);
        bitmap.close();
        const converted = await canvas.convertToBlob({ type: "image/jpeg", quality: 0.9 });
        return converted.size > 0 && converted.size <= MAX_IMAGE_BYTES ? converted : null;
    } catch {
        return null;
    }
}

async function predictImage(imageUrl) {
    if (imagePredictionCache.has(imageUrl)) {
        return { prediction: imagePredictionCache.get(imageUrl) };
    }

    const imageResponse = await fetch(imageUrl);
    if (!imageResponse.ok) {
        return { skipped: true };
    }

    const rawBlob = await imageResponse.blob();
    const uploadBlob = await normalizeImageBlob(rawBlob);
    if (!uploadBlob) {
        return { skipped: true };
    }

    const formData = new FormData();
    formData.append("file", uploadBlob, "image.jpg");

    const apiResponse = await fetch(IMAGE_PREDICT_URL, {
        method: "POST",
        body: formData
    });

    const body = await apiResponse.json();
    if (!apiResponse.ok) {
        throw new Error(typeof body.detail === "string" ? body.detail : `Image API returned HTTP ${apiResponse.status}`);
    }
    if (!body.prediction || typeof body.prediction.should_blur !== "boolean") {
        throw new Error("Image API response is missing prediction.should_blur.");
    }

    cacheImagePrediction(imageUrl, body.prediction);
    return { prediction: body.prediction };
}

async function checkApiHealth(baseUrl) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 2500);
    try {
        const res = await fetch(`${baseUrl}/health`, { signal: controller.signal });
        return res.ok;
    } catch {
        return false;
    } finally {
        clearTimeout(timer);
    }
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (!message) {
        return false;
    }

    if (message.type === "SAFE_BROWSE_HEALTH") {
        Promise.all([checkApiHealth(TEXT_API_BASE), checkApiHealth(IMAGE_API_BASE)])
            .then(([textOk, imageOk]) => sendResponse({ textOk, imageOk }))
            .catch(() => sendResponse({ textOk: false, imageOk: false }));
        return true;
    }

    if (message.type === "SAFE_BROWSE_PREDICT") {
        if (!Array.isArray(message.texts) || message.texts.length === 0 || message.texts.length > 32) {
            sendResponse({ error: "Request must contain between 1 and 32 texts." });
            return false;
        }

        fetch(TEXT_PREDICT_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ texts: message.texts })
        })
            .then(async response => {
                const body = await response.json();
                if (!response.ok) {
                    throw new Error(typeof body.detail === "string" ? body.detail : `API returned HTTP ${response.status}`);
                }
                if (!Array.isArray(body.predictions)) {
                    throw new Error("API response is missing the predictions array.");
                }
                sendResponse({ predictions: body.predictions });
            })
            .catch(error => {
                console.error("SafeBrowse text model API request failed:", error);
                sendResponse({ error: error.message });
            });

        return true;
    }

    if (message.type === "SAFE_BROWSE_PREDICT_IMAGE") {
        if (typeof message.imageUrl !== "string" || !message.imageUrl.trim()) {
            sendResponse({ error: "Request must contain a valid imageUrl." });
            return false;
        }

        predictImage(message.imageUrl)
            .then(result => sendResponse(result))
            .catch(error => {
                console.error("SafeBrowse image model API request failed:", error);
                sendResponse({ error: error.message });
            });

        return true;
    }

    return false;
});
