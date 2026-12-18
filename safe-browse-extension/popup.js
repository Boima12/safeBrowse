const DEFAULT_SETTINGS = {
    blurAllImagesAtStart: true,
    blurLevel: "medium"
};

const LEVEL_THRESHOLDS = {
    light: "> 70%",
    medium: "> 50%",
    strong: "> 30%"
};

const blurAllToggle = document.getElementById("blurAllToggle");
const levelInputs = Array.from(document.querySelectorAll('input[name="blurLevel"]'));
const levelCards = Array.from(document.querySelectorAll(".level-option"));
const thresholdBadge = document.getElementById("thresholdBadge");
const saveToast = document.getElementById("saveToast");
const textApiPill = document.getElementById("textApiPill");
const imageApiPill = document.getElementById("imageApiPill");

let toastTimer;

function showSavedToast() {
    clearTimeout(toastTimer);
    saveToast.textContent = "Đã lưu";
    toastTimer = setTimeout(() => {
        saveToast.textContent = "";
    }, 1500);
}

function renderLevelUI(level) {
    const validLevel = Object.prototype.hasOwnProperty.call(LEVEL_THRESHOLDS, level) ? level : "medium";
    thresholdBadge.textContent = LEVEL_THRESHOLDS[validLevel];
    levelInputs.forEach(input => {
        input.checked = input.value === validLevel;
    });
    levelCards.forEach(card => {
        card.classList.toggle("active", card.dataset.level === validLevel);
    });
}

function saveSettings(partial) {
    chrome.storage.sync.set(partial, () => {
        if (chrome.runtime.lastError) {
            console.error("SafeBrowse failed to save settings:", chrome.runtime.lastError);
            return;
        }
        showSavedToast();
    });
}

function initSettings() {
    chrome.storage.sync.get(DEFAULT_SETTINGS, stored => {
        const blurAll =
            typeof stored.blurAllImagesAtStart === "boolean"
                ? stored.blurAllImagesAtStart
                : DEFAULT_SETTINGS.blurAllImagesAtStart;
        const level =
            typeof stored.blurLevel === "string" && Object.prototype.hasOwnProperty.call(LEVEL_THRESHOLDS, stored.blurLevel)
                ? stored.blurLevel
                : DEFAULT_SETTINGS.blurLevel;

        blurAllToggle.checked = blurAll;
        renderLevelUI(level);
    });

    blurAllToggle.addEventListener("change", () => {
        saveSettings({ blurAllImagesAtStart: blurAllToggle.checked });
    });

    levelInputs.forEach(input => {
        input.addEventListener("change", () => {
            if (input.checked) {
                renderLevelUI(input.value);
                saveSettings({ blurLevel: input.value });
            }
        });
    });
}

function checkHealth() {
    chrome.runtime.sendMessage({ type: "SAFE_BROWSE_HEALTH" }, response => {
        if (chrome.runtime.lastError || !response) {
            textApiPill.classList.add("offline");
            imageApiPill.classList.add("offline");
            return;
        }
        textApiPill.classList.toggle("online", Boolean(response.textOk));
        textApiPill.classList.toggle("offline", !response.textOk);
        imageApiPill.classList.toggle("online", Boolean(response.imageOk));
        imageApiPill.classList.toggle("offline", !response.imageOk);
    });
}

initSettings();
checkHealth();
