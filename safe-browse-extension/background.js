const PREDICT_URL = "http://127.0.0.1:8000/predict";

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (!message || message.type !== "SAFE_BROWSE_PREDICT") {
        return false;
    }

    if (!Array.isArray(message.texts) || message.texts.length === 0 || message.texts.length > 32) {
        sendResponse({ error: "Request must contain between 1 and 32 texts." });
        return false;
    }

    fetch(PREDICT_URL, {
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
            console.error("SafeBrowse model API request failed:", error);
            sendResponse({ error: error.message });
        });

    return true;
});
