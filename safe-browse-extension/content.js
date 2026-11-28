const SELECTOR = "p, span, h1, h2, h3";
const MAX_BATCH_SIZE = 32;
const MAX_TEXT_LENGTH = 2000;
const processedElements = new WeakSet();
const inFlightElements = new WeakSet();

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

async function scanPage() {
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

let scanTimer;
const observer = new MutationObserver(() => {
    clearTimeout(scanTimer);
    scanTimer = setTimeout(() => {
        scanPage().catch(error => console.error("SafeBrowse page scan failed:", error));
    }, 250);
});

observer.observe(document.documentElement, { childList: true, characterData: true, subtree: true });
scanPage().catch(error => console.error("SafeBrowse page scan failed:", error));
