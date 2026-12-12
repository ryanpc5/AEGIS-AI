"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let analyzedTopic = null;
let refreshing = false;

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

    if (response.status === 401 || response.redirected) {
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
            "Check the server terminal or log in again."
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

function showJSON(id, data) {

    $(id).textContent = JSON.stringify(
        data, null, 2
    );
}

function notify(message) {

    $("notification").textContent = message;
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

    progress.max = maximum;
    progress.value = Math.max(
        0, Math.min(maximum, value)
    );

    row.append(heading, progress);
    container.append(row);
}

function renderReadiness(data) {

    const container = $("readiness");
    container.replaceChildren();

    bar(container, "Reviewed examples",
        data.total_examples, 20);

    bar(container, "Positive examples",
        data.positive_examples, 5);

    bar(container, "Negative examples",
        data.negative_examples, 5);

    bar(container, "Distinct topics",
        data.distinct_topics, 4);
}

async function refreshStatus() {

    if (refreshing) return;

    refreshing = true;

    try {

        const data = await api("/api/hybrid/status");

        const runtime = data.runtime || {};

        if (runtime.running) {

            $("system-status").textContent = "TRAINING";
            $("train").disabled = true;
            return;
        }

        $("architecture").textContent =
            data.architecture.join(" → ");

        $("parameters").textContent =
            data.parameters;

        $("examples").textContent =
            data.training_readiness.total_examples;

        $("system-status").textContent =
            data.shutdown_active ? "STOPPED" : "READY";

        $("model-status").textContent =
            data.model_saved
            ? "Saved hybrid model available."
            : "Collecting examples. Symbolic reasoning active.";

        renderReadiness(data.training_readiness);

        $("train").disabled =
            data.shutdown_active ||
            !data.training_readiness.ready;

        if (runtime.result) {
            showJSON("training-result", runtime.result);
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

function renderAnalysis(data) {

    $("symbolic-score").textContent =
        data.symbolic_priority.toFixed(2);

    $("neural-score").textContent =
        data.neural_score === null
        ? "Untrained"
        : (data.neural_score * 100).toFixed(2);

    $("hybrid-score").textContent =
        data.hybrid_priority.toFixed(2);

    $("neural-influence").textContent =
        `${data.neural_weight * 100}%`;

    const container = $("features");
    container.replaceChildren();

    for (const [name, value] of Object.entries(
        data.features
    )) {

        bar(
            container,
            name.replaceAll("_", " "),
            Math.round(value * 100),
            100
        );
    }

    showJSON("analysis-result", data);
}

bind("analyze", async () => {

    analyzedTopic = null;

    const topic = $("topic").value;

    const data = await api(
        "/api/hybrid/analyze",
        {topic}
    );

    if (data.status !== "ANALYZED") {
        throw new Error(data.status);
    }

    renderAnalysis(data);
    analyzedTopic = topic;
});

$("topic").addEventListener("change", () => {

    analyzedTopic = null;

    $("features").replaceChildren();
    $("analysis-result").textContent = "";

    for (const id of [
        "symbolic-score",
        "neural-score",
        "hybrid-score",
        "neural-influence"
    ]) {
        $(id).textContent = "--";
    }
});

async function feedback(useful) {

    const topic = $("topic").value;

    if (analyzedTopic !== topic) {
        throw new Error(
            "Analyze the selected topic before reviewing it."
        );
    }

    if (!window.confirm(
        `Save your reviewed feedback for ${topic}?`
    )) return;

    const result = await api(
        "/api/hybrid/feedback",
        {
            topic,
            useful,
            confirm: true
        }
    );

    showJSON("feedback-result", result);
    await refreshStatus();
}

bind("positive-feedback", () => feedback(true));

bind("negative-feedback", () => feedback(false));

bind("rank", async () => {

    const data = await api("/api/hybrid/rank");

    if (data.status !== "RANKED") {
        throw new Error(data.status);
    }

    const container = $("rankings");
    container.replaceChildren();

    for (const item of data.recommendations) {

        bar(
            container,
            item.topic + " - Hybrid",
            item.hybrid_priority,
            100
        );

        bar(
            container,
            item.topic + " - Symbolic",
            item.symbolic_priority,
            100
        );
    }
});

bind("train", async () => {

    if (!window.confirm(
        "Authorize hybrid neural training?"
    )) return;

    const data = await api(
        "/api/hybrid/train",
        {
            epochs: Number($("epochs").value),
            confirm: true
        }
    );

    showJSON("training-result", data);
});

bind("shutdown", async () => {

    if (!window.confirm(
        "Activate emergency shutdown?"
    )) return;

    const result = await api("/api/shutdown", {});

    notify(result.status || "Shutdown requested");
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

    notify(result.status || "Resume requested");
    await refreshStatus();
});

function drawNetwork() {

    const canvas = $("network");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const layers = [8, 16, 8, 1];

    const points = layers.map((count, layer) =>

        Array.from({length: count}, (_, index) => ({
            x: 65 + layer * 220,
            y: count === 1
                ? 190
                : 25 + index * 330 / (count - 1)
        }))
    );

    ctx.strokeStyle = "rgba(45,212,191,0.14)";

    for (let layer = 0; layer < 3; layer++) {

        for (const a of points[layer]) {

            for (const b of points[layer + 1]) {

                ctx.beginPath();
                ctx.moveTo(a.x, a.y);
                ctx.lineTo(b.x, b.y);
                ctx.stroke();
            }
        }
    }

    points.forEach((layer, index) => {

        for (const point of layer) {

            ctx.beginPath();

            ctx.arc(
                point.x,
                point.y,
                index === 1 ? 6 : 10,
                0,
                Math.PI * 2
            );

            ctx.fillStyle = "#0d9488";
            ctx.fill();

            ctx.strokeStyle = "#99f6e4";
            ctx.stroke();
        }

        ctx.fillStyle = "#94a3b8";
        ctx.font = "14px Arial";
        ctx.textAlign = "center";

        ctx.fillText(
            ["Input", "Hidden 1", "Hidden 2", "Output"][index],
            65 + index * 220,
            395
        );
    });
}

function drawPerformance(history) {

    const canvas = $("performance-chart");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const valid = history.filter(item =>
        item.validation_metrics &&
        Number.isFinite(item.validation_metrics.accuracy) &&
        Number.isFinite(item.validation_metrics.loss)
    );

    if (!valid.length) {

        ctx.fillStyle = "#94a3b8";
        ctx.font = "18px Arial";
        ctx.textAlign = "center";

        ctx.fillText(
            "Awaiting hybrid training data",
            400, 150
        );

        return;
    }

    const maxLoss = Math.max(
        1,
        ...valid.map(item =>
            item.validation_metrics.loss
        )
    );

    function line(key, scale, color) {

        ctx.strokeStyle = color;
        ctx.fillStyle = color;
        ctx.lineWidth = 2;

        ctx.beginPath();

        valid.forEach((item, index) => {

            const x = 45 + index * 710 /
                Math.max(1, valid.length - 1);

            const y = 260 -
                item.validation_metrics[key] /
                scale * 220;

            if (index === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }
        });

        ctx.stroke();

        valid.forEach((item, index) => {

            const x = 45 + index * 710 /
                Math.max(1, valid.length - 1);

            const y = 260 -
                item.validation_metrics[key] /
                scale * 220;

            ctx.beginPath();
            ctx.arc(x, y, 4, 0, Math.PI * 2);
            ctx.fill();
        });
    }

    line("accuracy", 1, "#2dd4bf");
    line("loss", maxLoss, "#fbbf24");

    ctx.font = "13px Arial";
    ctx.textAlign = "left";
    ctx.fillStyle = "#94a3b8";

    ctx.fillText(
        `Accuracy scale: 0–100% | Loss scale: 0–${maxLoss.toFixed(2)}`,
        45, 285
    );
}

async function refreshHistory() {

    const data = await api("/api/hybrid/history");

    showJSON("history-result", data.history);
    drawPerformance(data.history);
}

bind("history", refreshHistory);

drawNetwork();

refreshStatus();

refreshHistory().catch(
    error => notify(error.message)
);

setInterval(refreshStatus, 5000);
