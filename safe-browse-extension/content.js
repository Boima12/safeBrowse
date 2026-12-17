const SELECTOR = "p, span, h1, h2, h3";
const MAX_BATCH_SIZE = 32;
const MAX_TEXT_LENGTH = 2000;
const MIN_IMAGE_DIMENSION = 48;
const MAX_IMAGE_CONCURRENCY = 4;

const processedElements = new WeakSet();
const inFlightElements = new WeakSet();
const processedImages = new WeakMap();
const inFlightImages = new WeakSet();
const pendingLoadImages = new WeakSet();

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
            if (typeof prediction.should_blur !== "boolean") {
                throw new Error("SafeBrowse API response is missing should_blur.");
            }

            const element = elements[index];
            processedElements.add(element);
            if (prediction.should_blur) {
                element.style.filter = "blur(6px)";
                element.style.transition = "filter 0.3s ease";
            }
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
        if (response.skipped || !response.prediction) {
            return;
        }
        if (getImageUrl(img) !== imageUrl) {
            return;
        }

        if (response.prediction.should_blur) {
            img.style.filter = "blur(18px)";
            img.style.transition = "filter 0.3s ease";
            img.dataset.safeBrowseBlurred = response.prediction.label || "unsafe";
        } else if (img.dataset.safeBrowseBlurred) {
            img.style.filter = "";
            delete img.dataset.safeBrowseBlurred;
        }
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
        if (!imageUrl || inFlightImages.has(img) || processedImages.get(img) === imageUrl) {
            continue;
        }
        if (!img.complete) {
            if (!pendingLoadImages.has(img)) {
                pendingLoadImages.add(img);
                img.addEventListener("load", () => {
                    pendingLoadImages.delete(img);
                    scheduleScan();
                }, { once: true });
            }
            continue;
        }
        if (!isClassifiableImage(img)) {
            processedImages.set(img, imageUrl);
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

const observer = new MutationObserver(scheduleScan);

observer.observe(document.documentElement, {
    childList: true,
    characterData: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["src", "srcset"]
});
scanPage().catch(error => console.error("SafeBrowse page scan failed:", error));
