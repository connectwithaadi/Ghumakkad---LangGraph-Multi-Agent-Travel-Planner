
"use strict";

// ============================================================
// GLOBAL STATE
// ============================================================

let currentThreadId = localStorage.getItem("travel_thread_id") || null;
let latestAnswerMarkdown = "";
let latestTwinResult = null;


// ============================================================
// COMMON HELPERS
// ============================================================

function getElement(id) {
    return document.getElementById(id);
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

async function copyText(text) {
    if (!text) {
        throw new Error("Nothing to copy.");
    }

    if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        return;
    }

    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";

    document.body.appendChild(textarea);
    textarea.select();

    const copied = document.execCommand("copy");
    textarea.remove();

    if (!copied) {
        throw new Error("Copy operation failed.");
    }
}


// ============================================================
// FEATURE SWITCHING
// ============================================================

function switchFeature(feature) {

    const travelFeature = getElement("travelFeature");
    const twinFeature = getElement("twinFeature");

    const travelTab = getElement("travelTab");
    const twinTab = getElement("twinTab");

    if (!travelFeature || !twinFeature || !travelTab || !twinTab) {
        console.error("Feature selector elements are missing.");
        return;
    }

    hideError();

    if (feature === "travel") {

        travelFeature.classList.remove("hidden");
        twinFeature.classList.add("hidden");

        travelTab.classList.add("active");
        twinTab.classList.remove("active");

    } else if (feature === "twin") {

        twinFeature.classList.remove("hidden");
        travelFeature.classList.add("hidden");

        twinTab.classList.add("active");
        travelTab.classList.remove("active");

    }
}


// Explicit global bindings for HTML inline onclick handlers.
window.switchFeature = switchFeature;


// ============================================================
// ERROR HANDLING
// ============================================================

function showError(message) {

    const errorBox = getElement("errorBox");

    if (!errorBox) return;

    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}

function hideError() {

    const errorBox = getElement("errorBox");

    if (!errorBox) return;

    errorBox.classList.add("hidden");
    errorBox.textContent = "";
}


// ============================================================
// TRAVEL PLANNER
// ============================================================

function setPrompt(text) {

    getElement("userInput").value = text;

    switchFeature("travel");
}

window.setPrompt = setPrompt;


function setLoading(isLoading) {

    const sendBtn = getElement("sendBtn");
    const btnText = getElement("btnText");
    const btnLoader = getElement("btnLoader");

    if (!sendBtn || !btnText || !btnLoader) return;

    sendBtn.disabled = isLoading;

    btnText.classList.toggle("hidden", isLoading);
    btnLoader.classList.toggle("hidden", !isLoading);
}


function showResult(answer, threadId) {

    latestAnswerMarkdown = answer;

    const resultSection = getElement("resultSection");
    const resultBox = getElement("resultBox");
    const threadInfo = getElement("threadInfo");

    if (typeof marked !== "undefined") {
        resultBox.innerHTML = marked.parse(answer);
    } else {
        resultBox.textContent = answer;
    }

    threadInfo.textContent = `Thread ID: ${threadId}`;

    resultSection.classList.remove("hidden");

    resultSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}


async function sendMessage() {

    hideError();

    const message = getElement("userInput").value.trim();

    if (!message) {
        showError("Please enter your travel request first.");
        return;
    }

    setLoading(true);

    try {

        const response = await fetch("/api/travel", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                thread_id: currentThreadId
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Something went wrong.");
        }

        currentThreadId = data.thread_id;

        localStorage.setItem(
            "travel_thread_id",
            currentThreadId
        );

        showResult(data.answer, data.thread_id);

    } catch (error) {

        console.error("Travel Planner error:", error);
        showError(error.message || "Travel request failed.");

    } finally {

        setLoading(false);
    }
}

window.sendMessage = sendMessage;


// ============================================================
// TRAVEL COPY
// ============================================================

async function copyResult() {

    const resultBox = getElement("resultBox");
    const text = resultBox?.innerText || "";

    if (!text) return;

    try {

        await copyText(text);

        const copyBtn = document.querySelector(
            "#resultSection .copy-btn"
        );

        const oldText = copyBtn.textContent;
        copyBtn.textContent = "Copied!";

        setTimeout(() => {
            copyBtn.textContent = oldText;
        }, 1400);

    } catch (error) {

        showError("Could not copy travel result.");
    }
}

window.copyResult = copyResult;


// ============================================================
// TRAVEL PDF DOWNLOAD
// ============================================================

async function downloadPDF() {

    const pdfContent = getElement("pdfContent");

    if (!latestAnswerMarkdown || !pdfContent) {
        showError("No travel plan available to download.");
        return;
    }

    if (typeof html2pdf === "undefined") {
        showError("PDF library could not be loaded.");
        return;
    }

    const downloadBtn = document.querySelector(".download-btn");

    const oldText = downloadBtn.textContent;

    downloadBtn.textContent = "Preparing PDF...";
    downloadBtn.disabled = true;

    const options = {
        margin: 0.5,
        filename: "ai-travel-plan.pdf",

        image: {
            type: "jpeg",
            quality: 0.98
        },

        html2canvas: {
            scale: 2,
            useCORS: true,
            backgroundColor: "#ffffff"
        },

        jsPDF: {
            unit: "in",
            format: "a4",
            orientation: "portrait"
        },

        pagebreak: {
            mode: ["avoid-all", "css", "legacy"]
        }
    };

    try {

        await html2pdf()
            .set(options)
            .from(pdfContent)
            .save();

    } catch (error) {

        console.error("PDF download error:", error);
        showError("Could not download PDF.");

    } finally {

        downloadBtn.textContent = oldText;
        downloadBtn.disabled = false;
    }
}

window.downloadPDF = downloadPDF;


// ============================================================
// DESTINATION TWIN - QUICK PROMPTS
// ============================================================

function setTwinPrompt(destination) {

    getElement("twinDestination").value = destination;

    switchFeature("twin");
}

window.setTwinPrompt = setTwinPrompt;


// ============================================================
// DESTINATION TWIN - LOADING
// ============================================================

function setTwinLoading(isLoading) {

    const button = getElement("twinBtn");
    const buttonText = getElement("twinBtnText");
    const loader = getElement("twinBtnLoader");

    if (!button || !buttonText || !loader) return;

    button.disabled = isLoading;

    buttonText.classList.toggle("hidden", isLoading);
    loader.classList.toggle("hidden", !isLoading);
}


// ============================================================
// DESTINATION TWIN - SCORE HELPERS
// ============================================================

function formatTag(tag) {

    return escapeHTML(
        String(tag || "").replaceAll("_", " ")
    );
}


function renderScoreRow(label, value) {

    const score = Math.max(
        0,
        Math.min(100, Number(value) || 0)
    );

    return `
        <div class="twin-score-row">

            <div class="twin-score-label">
                <span>${label}</span>
                <strong>${score}%</strong>
            </div>

            <div
                class="twin-progress"
                role="progressbar"
                aria-valuenow="${score}"
                aria-valuemin="0"
                aria-valuemax="100"
                aria-label="${label} similarity"
            >
                <div style="width: ${score}%"></div>
            </div>

        </div>
    `;
}


// ============================================================
// DESTINATION TWIN - RESULT CARD
// ============================================================

function renderDestinationCard(place, index) {

    const scores = place.scores || {};

    const tags = [
        ...(place.climate || []),
        ...(place.landscape || [])
    ].slice(0, 5);

    return `
        <article class="twin-card">

            <div class="twin-card-top">

                <div class="twin-card-heading">

                    <span class="twin-rank">
                        DESTINATION #${index + 1}
                    </span>

                    <h3>${escapeHTML(place.name)}</h3>

                    <p class="twin-location">
                        📍 ${escapeHTML(place.state)}
                    </p>

                </div>

                <div class="twin-score">

                    ${Number(scores.overall || 0).toFixed(1)}%

                    <small>Overall match</small>

                </div>

            </div>

            <p class="twin-description">
                ${escapeHTML(place.description)}
            </p>

            <div class="twin-score-list">

                ${renderScoreRow("Climate", scores.climate)}

                ${renderScoreRow("Landscape", scores.landscape)}

                ${renderScoreRow("Nature", scores.nature)}

                ${renderScoreRow("Experience", scores.experience)}

                ${renderScoreRow("Season", scores.season)}

            </div>

            <div class="twin-tags">

                ${tags.map(tag => `
                    <span>${formatTag(tag)}</span>
                `).join("")}

            </div>

        </article>
    `;
}


// ============================================================
// DESTINATION TWIN - MAIN RESULT RENDERER
// ============================================================

function showTwinResult(result) {

    latestTwinResult = result;

    const resultSection = getElement("twinResultSection");
    const resultBox = getElement("twinResultBox");

    if (!result || !Array.isArray(result.recommendations)) {
        throw new Error("Invalid destination recommendation response.");
    }

    const recommendations = result.recommendations;

    let html = `
        <div class="twin-summary">

            <span class="twin-summary-label">
                YOUR INTERNATIONAL DESTINATION
            </span>

            <h2>
                ${escapeHTML(result.destination_twin)}
            </h2>

            <p>
                ${escapeHTML(result.analysis)}
            </p>

            <div class="twin-meta">

                <span>
                    🌍 ${escapeHTML(result.country)}
                </span>

                <span>
                    📅 ${escapeHTML(result.travel_month)}
                </span>

                <span>
                    🌤️ ${escapeHTML(result.season)}
                </span>

            </div>

        </div>

        <div class="twin-section-heading">

            <div>
                <h2>Your Destination Twins</h2>

                <p>
                    Discover similar experiences within India.
                </p>
            </div>

            <span class="twin-count">
                ${recommendations.length} Matches
            </span>

        </div>

        <div class="twin-cards">

            ${
                recommendations.length
                    ? recommendations.map((place, index) =>
                        renderDestinationCard(place, index)
                    ).join("")
                    : "<p>No matching Indian destinations found.</p>"
            }

        </div>

        <div class="twin-disclaimer">
            <strong>How matching works:</strong>
            ${escapeHTML(result.matching_method)}
        </div>
    `;

    resultBox.innerHTML = html;

    resultSection.classList.remove("hidden");

    resultSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}


// ============================================================
// DESTINATION TWIN - API REQUEST
// ============================================================

async function findDestinationTwin() {

    hideError();

    const destination = getElement("twinDestination")
        .value.trim();

    const priority = getElement("twinPriority").value;

    const month = getElement("twinMonth").value;

    if (!destination) {

        showError(
            "Please enter an international destination first."
        );

        return;
    }

    setTwinLoading(true);

    getElement("twinResultSection")
        .classList.add("hidden");

    try {

        const response = await fetch(
            "/api/destination-twin",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    destination: destination,
                    priority: priority,
                    month: month || null
                })
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {

            throw new Error(
                data.error || "Destination matching failed."
            );
        }

        showTwinResult(data.result);

    } catch (error) {

        console.error("Destination Twin error:", error);

        showError(
            error.message || "Could not find matching destinations."
        );

    } finally {

        setTwinLoading(false);
    }
}

window.findDestinationTwin = findDestinationTwin;


// ============================================================
// DESTINATION TWIN - COPY
// ============================================================

async function copyTwinResult() {

    if (!latestTwinResult) return;

    const resultBox = getElement("twinResultBox");

    const text = resultBox?.innerText || "";

    try {

        await copyText(text);

        const copyBtn = document.querySelector(
            "#twinResultSection .copy-btn"
        );

        const oldText = copyBtn.textContent;

        copyBtn.textContent = "Copied!";

        setTimeout(() => {
            copyBtn.textContent = oldText;
        }, 1400);

    } catch (error) {

        showError("Could not copy destination results.");
    }
}

window.copyTwinResult = copyTwinResult;


// ============================================================
// KEYBOARD SHORTCUT
// Ctrl + Enter
// ============================================================

document.addEventListener("keydown", function(event) {

    if (event.ctrlKey && event.key === "Enter") {

        const twinFeature = getElement("twinFeature");

        if (
            twinFeature &&
            !twinFeature.classList.contains("hidden")
        ) {

            findDestinationTwin();

        } else {

            sendMessage();
        }
    }
});


// ============================================================
// INITIALIZATION
// ============================================================

document.addEventListener("DOMContentLoaded", function() {

    // Ensure Travel Planner is the initial active feature.
    switchFeature("travel");

    console.log("Ghumakkad AI frontend initialized successfully.");
});
