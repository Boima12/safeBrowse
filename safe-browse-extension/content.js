const SELECTOR = "p, span, h1, h2, h3";
const MAX_BATCH_SIZE = 32;
const MAX_TEXT_LENGTH = 2000;
const MIN_IMAGE_DIMENSION = 48;
const MAX_IMAGE_CONCURRENCY = 4;

const PREBLUR_STYLE_ID = "safebrowse-preblur-style";
const LEVEL_THRESHOLDS = {
    light: 0.70,
    medium: 0.50,
    strong: 0.30
};
const DEFAULT_SETTINGS = {
    blurAllImagesAtStart: true,
    blurLevel: "medium"
};

let currentSettings = { ...DEFAULT_SETTINGS };

const processedElements = new WeakSet();
const inFlightElements = new WeakSet();
const textPredictions = new WeakMap();

const processedImages = new WeakMap();
const inFlightImages = new WeakSet();
const pendingLoadImages = new WeakSet();
const imagePredictions = new WeakMap();

function getBlurThreshold() {
    return LEVEL_THRESHOLDS[currentSettings.blurLevel] ?? LEVEL_THRESHOLDS.medium;
}

function getHarmfulScore(prediction) {
    if (!prediction || typeof prediction !== "object") {
        return 0;
    }
    if (typeof prediction.harmful_score === "number" && Number.isFinite(prediction.harmful_score)) {
        return prediction.harmful_score;
    }
    if (prediction.probabilities && typeof prediction.probabilities === "object") {
        if (typeof prediction.probabilities.Safe === "number") {
            return 1 - prediction.probabilities.Safe;
        }
        if (typeof prediction.probabilities.CLEAN === "number") {
            return 1 - prediction.probabilities.CLEAN;
        }
    }
    return prediction.should_blur ? 1 : 0;
}

function shouldBlurBySettings(prediction) {
    return getHarmfulScore(prediction) > getBlurThreshold();
}

function syncPreBlurStyle() {
    const existing = document.getElementById(PREBLUR_STYLE_ID);
    if (currentSettings.blurAllImagesAtStart) {
        if (!existing) {
            const style = document.createElement("style");
            style.id = PREBLUR_STYLE_ID;
            style.textContent = `
                img:not([data-safe-browse-status="safe"]):not([data-safe-browse-status="skip"]) {
                    filter: blur(18px) !important;
                    transition: filter 0.25s ease !important;
                }
            `;
            (document.head || document.documentElement).appendChild(style);
        }
    } else if (existing) {
        existing.remove();
    }
}

function applyTextPrediction(element, prediction) {
    textPredictions.set(element, prediction);
    element.dataset.safeBrowseText = "1";
    if (shouldBlurBySettings(prediction)) {
        element.style.filter = "blur(6px)";
        element.style.transition = "filter 0.3s ease";
        element.dataset.safeBrowseBlurred = prediction.label || "unsafe";
    } else if (element.dataset.safeBrowseBlurred) {
        element.style.filter = "";
        delete element.dataset.safeBrowseBlurred;
    }
}

function applyImagePrediction(img, prediction) {
    imagePredictions.set(img, prediction);
    img.dataset.safeBrowseImg = "1";
    if (shouldBlurBySettings(prediction)) {
        img.dataset.safeBrowseStatus = "unsafe";
        img.dataset.safeBrowseBlurred = prediction.label || "unsafe";
        img.style.filter = "blur(18px)";
        img.style.transition = "filter 0.3s ease";
    } else {
        img.dataset.safeBrowseStatus = "safe";
        delete img.dataset.safeBrowseBlurred;
        img.style.filter = "";
    }
}

function reapplyAllPredictions() {
    document.querySelectorAll('[data-safe-browse-text="1"]').forEach(element => {
        const prediction = textPredictions.get(element);
        if (prediction) {
            applyTextPrediction(element, prediction);
        }
    });
    document.querySelectorAll('img[data-safe-browse-img="1"]').forEach(img => {
        const prediction = imagePredictions.get(img);
        if (prediction) {
            applyImagePrediction(img, prediction);
        }
    });
}

function getText(element) {
    return (element.innerText || element.textContent || "").trim().slice(0, MAX_TEXT_LENGTH);
}

async function predictBatch(elements) {
    const texts = elements.map(getText);

    try {
        const response = await chrome.runtime.sendMessage({
            type: "SAFE_BROWSE_PREDICT",
            texts
        });

        if (!response) {
            throw new Error("No response from SafeBrowse service worker.");
        }
        if (response.error) {
            throw new Error(response.error);
        }
        if (!Array.isArray(response.predictions) || response.predictions.length !== elements.length) {
            throw new Error("SafeBrowse API returned an invalid prediction list.");
        }

        response.predictions.forEach((prediction, index) => {
            const element = elements[index];
            processedElements.add(element);
            applyTextPrediction(element, prediction);
        });
    } catch (error) {
        console.error("SafeBrowse could not classify page text:", error);
    } finally {
        elements.forEach(element => inFlightElements.delete(element));
    }
}

function getImageUrl(img) {
    const url = (img.currentSrc || img.src || "").trim();
    if (!url || url.startsWith("data:image/svg+xml") || url.startsWith("blob:")) {
        return "";
    }
    return url;
}

function isClassifiableImage(img) {
    const width = Math.max(img.naturalWidth || 0, img.clientWidth || 0);
    const height = Math.max(img.naturalHeight || 0, img.clientHeight || 0);
    return width >= MIN_IMAGE_DIMENSION && height >= MIN_IMAGE_DIMENSION;
}

async function predictImageElement(img, imageUrl) {
    try {
        const response = await chrome.runtime.sendMessage({
            type: "SAFE_BROWSE_PREDICT_IMAGE",
            imageUrl
        });

        if (!response) {
            throw new Error("No response from SafeBrowse service worker.");
        }
        if (response.error) {
            throw new Error(response.error);
        }

        processedImages.set(img, imageUrl);
        if (getImageUrl(img) !== imageUrl) {
            return;
        }
        if (response.skipped || !response.prediction) {
            img.dataset.safeBrowseStatus = "skip";
            return;
        }

        applyImagePrediction(img, response.prediction);
    } catch (error) {
        console.error("SafeBrowse could not classify image:", imageUrl, error);
    } finally {
        inFlightImages.delete(img);
    }
}

async function scanText() {
    const candidates = Array.from(document.querySelectorAll(SELECTOR))
        .filter(element => {
            const text = getText(element);
            return text.length > 0 && !processedElements.has(element) && !inFlightElements.has(element);
        });

    for (let index = 0; index < candidates.length; index += MAX_BATCH_SIZE) {
        const batch = candidates.slice(index, index + MAX_BATCH_SIZE);
        batch.forEach(element => inFlightElements.add(element));
        await predictBatch(batch);
    }
}

async function scanImages() {
    const candidates = [];
    for (const img of document.querySelectorAll("img")) {
        const imageUrl = getImageUrl(img);
        if (!imageUrl) {
            if (img.complete) {
                img.dataset.safeBrowseStatus = "skip";
            }
            continue;
        }

        const prevUrl = processedImages.get(img);
        if (prevUrl && prevUrl !== imageUrl) {
            delete img.dataset.safeBrowseStatus;
            delete img.dataset.safeBrowseBlurred;
            img.style.filter = "";
        }

        if (inFlightImages.has(img) || prevUrl === imageUrl) {
            continue;
        }
        if (!img.complete) {
            if (!pendingLoadImages.has(img)) {
                pendingLoadImages.add(img);
                img.addEventListener("load", () => {
                    pendingLoadImages.delete(img);
                    scheduleScan();
                }, { once: true });
                img.addEventListener("error", () => {
                    pendingLoadImages.delete(img);
                    img.dataset.safeBrowseStatus = "skip";
                }, { once: true });
            }
            continue;
        }
        if (!isClassifiableImage(img)) {
            processedImages.set(img, imageUrl);
            img.dataset.safeBrowseStatus = "skip";
            continue;
        }
        inFlightImages.add(img);
        candidates.push({ img, imageUrl });
    }

    for (let index = 0; index < candidates.length; index += MAX_IMAGE_CONCURRENCY) {
        const chunk = candidates.slice(index, index + MAX_IMAGE_CONCURRENCY);
        await Promise.all(chunk.map(({ img, imageUrl }) => predictImageElement(img, imageUrl)));
    }
}

async function scanPage() {
    await Promise.all([scanText(), scanImages()]);
}

let scanTimer;
function scheduleScan() {
    clearTimeout(scanTimer);
    scanTimer = setTimeout(() => {
        scanPage().catch(error => console.error("SafeBrowse page scan failed:", error));
    }, 250);
}

// Áp dụng pre-blur ngay tại document_start để tránh lộ ảnh trước khi tải xong settings
syncPreBlurStyle();

function startScanning() {
    const observer = new MutationObserver(scheduleScan);
    observer.observe(document.documentElement, {
        childList: true,
        characterData: true,
        subtree: true,
        attributes: true,
        attributeFilter: ["src", "srcset"]
    });
    scanPage().catch(error => console.error("SafeBrowse page scan failed:", error));
}

chrome.storage.sync.get(DEFAULT_SETTINGS, stored => {
    currentSettings = {
        blurAllImagesAtStart:
            typeof stored.blurAllImagesAtStart === "boolean"
                ? stored.blurAllImagesAtStart
                : DEFAULT_SETTINGS.blurAllImagesAtStart,
        blurLevel:
            typeof stored.blurLevel === "string" && Object.prototype.hasOwnProperty.call(LEVEL_THRESHOLDS, stored.blurLevel)
                ? stored.blurLevel
                : DEFAULT_SETTINGS.blurLevel
    };
    syncPreBlurStyle();

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", startScanning, { once: true });
    } else {
        startScanning();
    }
});

chrome.storage.onChanged.addListener((changes, areaName) => {
    if (areaName !== "sync") {
        return;
    }
    let changed = false;
    if (changes.blurAllImagesAtStart && typeof changes.blurAllImagesAtStart.newValue === "boolean") {
        currentSettings.blurAllImagesAtStart = changes.blurAllImagesAtStart.newValue;
        syncPreBlurStyle();
        changed = true;
    }
    if (
        changes.blurLevel &&
        typeof changes.blurLevel.newValue === "string" &&
        Object.prototype.hasOwnProperty.call(LEVEL_THRESHOLDS, changes.blurLevel.newValue)
    ) {
        currentSettings.blurLevel = changes.blurLevel.newValue;
        changed = true;
    }
    if (changed) {
        reapplyAllPredictions();
        scheduleScan();
    }
});
