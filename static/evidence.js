"use strict";

const byId = (id) => document.getElementById(id);

const csrfToken = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let busy = false;
let operational = false;

function setText(id, value) {
    byId(id).textContent = String(value ?? "");
}

function updateButton() {
    byId("analyze-button").disabled =
        busy || !operational;

    byId("clear-button").disabled = busy;
}

function setStatus(message, style = "") {
    const element = byId("request-status");
    element.textContent = message;
    element.className = style;
}

async function api(path, payload = null) {

    const options = {
        credentials: "same-origin",
        cache: "no-store",
        headers: {
            "Accept": "application/json"
        }
    };

    if (payload !== null) {
        options.method = "POST";

        options.headers["Content-Type"] =
            "application/json";

        options.headers["X-CSRF-Token"] =
            csrfToken;

        options.body = JSON.stringify(payload);
    }

    const response = await fetch(path, options);

    if (response.status === 401) {
        window.location.assign("/login");
        throw new Error("Authentication required.");
    }

    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            result.message || result.error ||
            result.status ||
            "Request failed."
        );
    }

    return result;
}

function addRow(container, label, value, style = "") {

    const row = document.createElement("div");
    row.className = "data-row";

    const left = document.createElement("span");
    left.textContent = String(label);

    const right = document.createElement("span");
    right.textContent = String(value);
    right.className = style;

    row.append(left, right);
    container.appendChild(row);
}

async function refreshStatus() {

    try {

        const status = await api(
            "/api/evidence/status"
        );

        operational =
            status.shutdown_active === false;

        const indicator = byId("system-status");

        indicator.textContent = operational
            ? "OPERATIONAL"
            : "STOPPED";

        indicator.className = operational
            ? "success"
            : "danger";

        setText(
            "module-count",
            status.module_count
        );

        if (!operational) {
            clearResult();
            setText("library-status", "System stopped.");
            setText("knowledge-count", "--");
            setText("reviewed-count", "--");
            byId("library-categories").replaceChildren();
            return;
        }

        const library = await api(
            "/api/evidence/library"
        );

        setText(
            "knowledge-count",
            library.total_entries
        );

        setText(
            "reviewed-count",
            library.review_status?.REVIEWED ?? 0
        );

        setText(
            "library-status",
            "Pending review: " +
            (library.review_status?.PENDING_REVIEW ?? 0)
        );

        const categories = byId("library-categories");
        categories.replaceChildren();

        for (const [name, count] of Object.entries(
            library.categories || {}
        )) {
            addRow(categories, name, count);
        }

    } catch (error) {

        operational = false;

        clearResult();

        setText("system-status", "UNAVAILABLE");

        setStatus(error.message, "danger");

    } finally {

        updateButton();
    }
}

function clearResult() {

    setText("answer", "Awaiting a question.");
    setText("validation-count", "--");
    setText("processing-time", "");
    setText("uncertainty", "No answer evaluated.");
    setText("validation-status", "Awaiting validation.");
    setText("pipeline", "No completed intelligence operation.");
    setText("claims", "No claims available.");
    setText("references", "No references available.");

    byId("validation-checks").replaceChildren();
}

function renderResult(result) {

    if (
        result.status !== "COMPLETED" ||
        result.validation_passed !== true ||
        result.response_release_allowed !== true
    ) {
        throw new Error("Answer release blocked.");
    }

    setText("answer", result.answer);

    setText(
        "validation-count",
        result.validation_checks_passed +
        "/" +
        result.validation_checks_total
    );

    setText(
        "processing-time",
        "Processing time: " +
        result.processing_time_ms +
        " ms"
    );

    setText(
        "uncertainty",
        result.uncertainty ||
        "Independent verification not performed."
    );

    const pipeline = byId("pipeline");
    pipeline.replaceChildren();

    for (const stage of result.pipeline || []) {

        addRow(
            pipeline,
            stage.stage.replaceAll("_", " "),
            stage.status + " | " +
            stage.processing_time_ms + " ms",
            stage.completed ? "success" : "danger"
        );
    }

    const claims = byId("claims");
    claims.replaceChildren();

    for (const claim of result.claims || []) {

        const item = document.createElement("div");

        item.className = "evidence-item";

        item.textContent =
            claim.text +
            " | References: " +
            (claim.reference_numbers || []).join(", ");

        claims.appendChild(item);
    }

    if (!claims.childElementCount) {
        claims.textContent =
            "No eligible scientific claims.";
    }

    const references = byId("references");
    references.replaceChildren();

    for (const reference of result.references || []) {

        const item = document.createElement("div");

        item.className = "evidence-item";

        item.textContent =
            "[" + reference.number + "] " +
            reference.title + " — " +
            reference.url;

        references.appendChild(item);
    }

    if (!references.childElementCount) {
        references.textContent =
            "No eligible scientific references.";
    }

    const checks = byId("validation-checks");
    checks.replaceChildren();

    for (const [name, passed] of Object.entries(
        result.validation_checks || {}
    )) {

        addRow(
            checks,
            name.replaceAll("_", " "),
            passed === true ? "PASSED" : "FAILED",
            passed === true ? "success" : "danger"
        );
    }

    setText(
        "validation-status",
        "Answer consistency validation passed."
    );

    setStatus(
        result.scientific_answer_available
            ? "Reviewed scientific answer available."
            : "Insufficient evidence or further review required.",
        result.scientific_answer_available
            ? "success"
            : "warning"
    );
}

byId("question").addEventListener("input", () => {

    setText(
        "character-count",
        byId("question").value.length + " / 500"
    );
});

byId("question-form").addEventListener(
    "submit",
    async (event) => {

        event.preventDefault();

        if (busy || !operational) {
            return;
        }

        const question = byId("question").value.trim();

        if (!question || question.length > 500) {
            setStatus("Enter 1-500 characters.", "warning");
            return;
        }

        busy = true;

        updateButton();
        clearResult();

        setStatus("Analyzing scientific evidence...");

        try {

            const result = await api(
                "/api/evidence/answer",
                { question }
            );

            renderResult(result);

        } catch (error) {

            clearResult();
            setStatus(error.message, "danger");

        } finally {

            busy = false;
            updateButton();
        }
    }
);

byId("clear-button").addEventListener("click", () => {

    byId("question").value = "";

    setText("character-count", "0 / 500");

    clearResult();
    setStatus("");
});

byId("refresh-button").addEventListener(
    "click",
    refreshStatus
);

updateButton();
refreshStatus();
