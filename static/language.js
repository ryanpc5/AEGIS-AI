"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let refreshing = false;
let trainingRequested = false;

async function api(url, data) {

    const options = {
        credentials: "same-origin",
        cache: "no-store"
    };

    if (data !== undefined) {

        options.method = "POST";

        options.headers = {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf
        };

        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);

    if (
        response.status === 401 ||
        response.redirected
    ) {

        window.location.href = "/login";

        throw new Error("Session expired.");
    }

    const raw = await response.text();

    let result;

    try {

        result = JSON.parse(raw);

    } catch {

        throw new Error(
            `Invalid server response: HTTP ${response.status}. ` +
            "Check the Codespaces terminal."
        );
    }

    if (!response.ok) {

        throw new Error(
            result.message ||
            result.status ||
            `HTTP ${response.status}`
        );
    }

    return result;
}

function notify(message) {

    $("notification").textContent = message;
}

function showJSON(id, data) {

    $(id).textContent = JSON.stringify(
        data, null, 2
    );
}

function bind(id, action) {

    $(id).addEventListener("click", async () => {

        const button = $(id);

        button.disabled = true;

        try {

            await action();

        } catch (error) {

            notify(error.message);

        } finally {

            if (id === "train") {

                trainingRequested = false;

                await refreshStatus();

            } else {

                button.disabled = false;
            }
        }
    });
}

function bar(container, label, value, maximum) {

    const row = document.createElement("div");
    row.className = "bar-row";

    const heading = document.createElement("div");
    heading.className = "bar-label";

    const name = document.createElement("span");
    name.textContent = label;

    const amount = document.createElement("span");
    amount.textContent = `${value} / ${maximum}`;

    heading.append(name, amount);

    const progress = document.createElement("progress");

    progress.max = Math.max(1, maximum);

    progress.value = Math.max(
        0,
        Math.min(progress.max, value)
    );

    row.append(heading, progress);

    container.append(row);
}

function addMessage(role, text) {

    const container = $("chat-history");

    const message = document.createElement("div");

    message.className = "message " + role;

    const name = document.createElement("strong");

    name.textContent = (
        role === "user" ? "YOU" : "AEGIS"
    );

    const content = document.createElement("div");

    content.textContent = text;

    message.append(name, content);

    container.append(message);

    while (container.children.length > 100) {

        container.firstElementChild.remove();
    }

    container.scrollTop = container.scrollHeight;
}

function renderAnalysis(data) {

    if (!data) return;

    $("recognized-intent").textContent =
        (data.intent || "Unknown")
        .replaceAll("_", " ");

    $("recognized-topic").textContent =
        data.topic || "Unresolved";

    $("word-count").textContent =
        data.language.word_count;

    $("context-used").textContent =
        data.context_used ? "Yes" : "No";

    const tokens = $("tokens");

    tokens.replaceChildren();

    for (const word of data.language.tokens) {

        const item = document.createElement("span");

        item.className = "token";

        item.textContent = word;

        tokens.append(item);
    }

    const matches = $("semantic-matches");

    matches.replaceChildren();

    const candidates = data.candidate_topics || [];

    const maximum = Math.max(
        1,
        ...candidates.map(item => item.score)
    );

    for (const item of candidates) {

        bar(
            matches,
            item.topic,
            item.score,
            maximum
        );
    }

    if (!candidates.length) {

        matches.textContent =
            "No explicit topic matches.";
    }

    showJSON("analysis-result", data);
}

function renderEvidence(evidence) {

    const container = $("evidence");

    container.replaceChildren();

    if (!evidence || !evidence.length) {

        container.textContent =
            "No stored evidence retrieved.";

        return;
    }

    for (const item of evidence) {

        const entry = document.createElement("div");

        entry.className = "evidence-item";

        const information = document.createElement("p");

        information.textContent = item.information;

        const source = document.createElement("p");

        source.textContent =
            `Source: ${item.source} | ` +
            `Stored confidence: ${item.confidence} | ` +
            "Not independently verified";

        entry.append(information, source);

        container.append(entry);
    }
}

$("chat-form").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        const message = $("chat-input").value.trim();

        if (!message) return;

        $("send-message").disabled = true;

        try {

            const result = await api(
                "/api/language/chat",
                {message}
            );

            if (result.status !== "RESPONDED") {

                throw new Error(
                    result.response || result.status
                );
            }

            addMessage("user", message);

            addMessage(
                "aegis",
                result.response
            );

            $("chat-input").value = "";

            $("context-topic").textContent =
                result.conversation_topic || "None";

            renderAnalysis(result.analysis || {});

            if (result.evidence_pipeline_used === true) {

                // The validated answer already contains
                // its scientific claims and references.

                renderEvidence([]);

            } else {

                renderEvidence(result.evidence || []);

            }

        } catch (error) {

            notify(error.message);

        } finally {

            $("send-message").disabled = false;
        }
    }
);

bind("analyze", async () => {

    const result = await api(
        "/api/language/analyze",
        {
            message: $("sentence").value.trim()
        }
    );

    if (result.status !== "ANALYZED") {

        throw new Error(result.status);
    }

    renderAnalysis(result.analysis);
});

function renderVocabulary(data) {

    const container = $("vocabulary-list");

    container.replaceChildren();

    $("vocabulary-size").textContent =
        data.vocabulary_size;

    const words = data.most_frequent_words || [];

    const maximum = Math.max(
        1,
        ...words.map(item => item.frequency)
    );

    for (const item of words) {

        bar(
            container,
            item.word,
            item.frequency,
            maximum
        );
    }

    if (!words.length) {

        container.textContent =
            "No reviewed vocabulary yet.";
    }
}

bind("refresh-vocabulary", async () => {

    const result = await api(
        "/api/language/vocabulary"
    );

    renderVocabulary(result);
});

bind("learn-vocabulary", async () => {

    const text = $("vocabulary-text").value.trim();

    if (!text) {

        throw new Error("Enter reviewed text.");
    }

    if (!window.confirm(
        "Authorize vocabulary learning?"
    )) return;

    const result = await api(
        "/api/language/vocabulary/learn",
        {
            text,
            confirm: true
        }
    );

    showJSON("vocabulary-result", result);

    await refreshStatus();
});

bind("record-example", async () => {

    const text = $("training-text").value.trim();

    const intent = $("training-intent").value;

    if (!text) {

        throw new Error("Enter a training sentence.");
    }

    if (!window.confirm(
        "Save this reviewed language example?"
    )) return;

    const result = await api(
        "/api/language/example",
        {
            text,
            intent,
            confirm: true
        }
    );

    showJSON("example-result", result);

    await refreshStatus();
});

function renderReadiness(data) {

    const container = $("readiness");

    container.replaceChildren();

    bar(
        container,
        "Reviewed examples",
        data.total_examples,
        30
    );

    bar(
        container,
        "Eligible intentions",
        data.eligible_intents.length,
        3
    );

    for (const [intent, count] of Object.entries(
        data.examples_by_intent
    )) {

        bar(
            container,
            intent.replaceAll("_", " "),
            count,
            5
        );
    }
}

async function refreshStatus() {

    if (refreshing) return;

    refreshing = true;

    try {

        const data = await api(
            "/api/language/status"
        );

        const runtime = data.runtime || {};

        if (runtime.running) {

            $("system-status").textContent =
                "TRAINING";

            $("train").disabled = true;

            return;
        }

        $("parameters").textContent =
            data.parameters.toLocaleString();

        $("intents").textContent =
            data.intent_count;

        $("system-status").textContent =
            data.shutdown_active
            ? "STOPPED"
            : "READY";

        $("context-topic").textContent =
            data.conversation_topic || "None";

        $("model-status").textContent =
            data.model_saved
            ? "Experimental language model saved."
            : "Symbolic language engine active. Neural model untrained.";

        renderVocabulary(data.vocabulary);

        renderReadiness(data.training_readiness);

        $("train").disabled =
            trainingRequested ||
            data.shutdown_active ||
            !data.training_readiness.ready;

        if (runtime.result) {

            showJSON(
                "training-result",
                runtime.result
            );
        }

        if (runtime.error) {

            notify(runtime.error);
        }

    } catch (error) {

        $("train").disabled = true;

        notify(error.message);

    } finally {

        refreshing = false;
    }
}

bind("train", async () => {

    if (!window.confirm(
        "Authorize neural language training?"
    )) return;

    trainingRequested = true;

    const result = await api(
        "/api/language/train",
        {
            epochs: Number($("epochs").value),
            confirm: true
        }
    );

    showJSON("training-result", result);
});

bind("predict", async () => {

    const result = await api(
        "/api/language/predict",
        {
            text: $("prediction-text").value.trim()
        }
    );

    showJSON("prediction-result", result);

    const container = $("predictions");

    container.replaceChildren();

    if (result.status !== "PREDICTED") {

        container.textContent = result.status;

        return;
    }

    for (const item of result.predictions) {

        bar(
            container,
            item.intent.replaceAll("_", " "),
            Math.round(item.score * 100),
            100
        );
    }
});

bind("clear-context", async () => {

    await api(
        "/api/language/context/clear",
        {}
    );

    $("chat-history").replaceChildren();

    $("context-topic").textContent = "None";

    $("tokens").replaceChildren();

    $("semantic-matches").replaceChildren();

    $("analysis-result").textContent = "";

    $("recognized-intent").textContent = "--";

    $("recognized-topic").textContent = "--";

    $("word-count").textContent = "--";

    $("context-used").textContent = "--";

    renderEvidence([]);

    notify("Conversation context cleared.");
});

bind("shutdown", async () => {

    if (!window.confirm(
        "Activate emergency shutdown?"
    )) return;

    const result = await api(
        "/api/shutdown",
        {}
    );

    notify(result.status || "Shutdown requested.");

    await refreshStatus();
});

bind("resume", async () => {

    if (!window.confirm(
        "Resume AEGIS intelligence?"
    )) return;

    const result = await api(
        "/api/resume",
        {confirm: true}
    );

    notify(result.status || "Resume requested.");

    await refreshStatus();
});

refreshStatus();

setInterval(refreshStatus, 5000);
