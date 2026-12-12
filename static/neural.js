"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let lastRunning = false;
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

    if (response.status === 401) {
        window.location.href = "/login";
        throw new Error("Login required");
    }

    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            result.error || "Request failed"
        );
    }

    return result;
}

function showJSON(id, value) {
    $(id).textContent = JSON.stringify(
        value, null, 2
    );
}

function notify(message) {
    $("notification").textContent = message;
}

function drawNetwork(model) {
    const canvas = $("network");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(
        0, 0, canvas.width, canvas.height
    );

    const architecture = model.architecture;
    const positions = [];

    architecture.forEach((count, layer) => {
        const x = 65 + layer *
            (canvas.width - 130) /
            (architecture.length - 1);

        const nodes = [];

        for (let i = 0; i < count; i++) {
            const y = count === 1
                ? canvas.height / 2
                : 40 + i *
                  (canvas.height - 100) /
                  (count - 1);

            nodes.push({x, y});
        }

        positions.push(nodes);
    });

    const allWeights = model.weights.flat(2);

    const maximum = Math.max(
        0.000001,
        ...allWeights.map(Math.abs)
    );

    model.weights.forEach((layer, l) => {
        layer.forEach((neuron, j) => {
            neuron.forEach((weight, i) => {
                const start = positions[l][i];
                const end = positions[l + 1][j];

                const magnitude =
                    Math.abs(weight) / maximum;

                ctx.strokeStyle = weight >= 0
                    ? "#2dd4bf"
                    : "#ef4444";

                ctx.globalAlpha =
                    0.08 + magnitude * 0.8;

                ctx.lineWidth =
                    0.5 + magnitude * 2;

                ctx.beginPath();
                ctx.moveTo(start.x, start.y);
                ctx.lineTo(end.x, end.y);
                ctx.stroke();
            });
        });
    });

    ctx.globalAlpha = 1;

    positions.forEach(layer => {
        layer.forEach(node => {
            ctx.beginPath();
            ctx.arc(node.x, node.y, 10, 0, Math.PI * 2);

            ctx.fillStyle = "#123f4a";
            ctx.fill();

            ctx.strokeStyle = "#5eead4";
            ctx.lineWidth = 2;
            ctx.stroke();

            ctx.beginPath();
            ctx.arc(node.x, node.y, 3, 0, Math.PI * 2);
            ctx.fillStyle = "#99f6e4";
            ctx.fill();
        });
    });

    const labels = [
        "Input", "Hidden 1",
        "Hidden 2", "Output"
    ];

    ctx.font = "15px Arial";
    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "center";

    positions.forEach((layer, i) => {
        ctx.fillText(
            labels[i] || `Layer ${i}`,
            layer[0].x,
            canvas.height - 15
        );
    });
}

function drawHistory(history) {
    const canvas = $("history-chart");
    const ctx = canvas.getContext("2d");

    ctx.clearRect(
        0, 0, canvas.width, canvas.height
    );

    const points = history.filter(
        item => Number.isFinite(item.loss)
    );

    ctx.font = "13px Arial";
    ctx.fillStyle = "#94a3b8";

    if (!points.length) {
        ctx.fillText("No training history", 30, 40);
        return;
    }

    const maximum = Math.max(
        ...points.map(item => item.loss),
        0.000001
    );

    const left = 90;
    const right = canvas.width - 25;
    const top = 25;
    const bottom = canvas.height - 40;

    ctx.textAlign = "right";

    for (let i = 0; i <= 4; i++) {
        const y = top + i * (bottom - top) / 4;

        ctx.strokeStyle = "#253c4b";
        ctx.lineWidth = 1;

        ctx.beginPath();
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.stroke();

        ctx.fillText(
            (maximum * (1 - i / 4)).toPrecision(3),
            left - 8,
            y + 4
        );
    }

    ctx.strokeStyle = "#2dd4bf";
    ctx.lineWidth = 2;
    ctx.beginPath();

    points.forEach((point, i) => {
        const x = left + i * (right - left) /
            Math.max(1, points.length - 1);

        const y = bottom -
            point.loss / maximum *
            (bottom - top);

        if (i === 0) {
            ctx.moveTo(x, y);
        } else {
            ctx.lineTo(x, y);
        }
    });

    ctx.stroke();

    ctx.textAlign = "center";

    ctx.fillText(
        "Recorded training checkpoints",
        canvas.width / 2,
        canvas.height - 10
    );
}

async function loadWeights(inspect = false) {
    const model = await api("/api/neural/weights");

    drawNetwork(model);

    if (inspect) {
        showJSON("weights-result", model);
    }
}

async function refreshStatus() {
    if (refreshing) return;

    refreshing = true;

    try {
        const status = await api("/api/neural/status");
        const runtime = status.runtime || {};

        if (runtime.running) {
            $("system-state").textContent =
                "NEURAL TRAINING IN PROGRESS";

            $("train").disabled = true;
            lastRunning = true;
            return;
        }

        if (status.status === "BUSY") {
            $("system-state").textContent =
                "AEGIS IS BUSY";

            $("train").disabled = true;
            return;
        }

        $("architecture").textContent =
            status.architecture.join(" → ");

        $("parameters").textContent =
            status.parameters;

        $("accuracy").textContent =
            (status.metrics.accuracy * 100)
                .toFixed(2) + "%";

        $("loss").textContent =
            status.metrics.loss.toFixed(8);

        $("system-state").textContent =
            status.shutdown_active
                ? "EMERGENCY SHUTDOWN ACTIVE"
                : "NEURAL SYSTEM READY";

        $("train").disabled =
            status.shutdown_active;

        $("predict").disabled =
            status.shutdown_active;

        if (runtime.result) {
            showJSON(
                "training-result",
                runtime.result
            );
        }

        if (runtime.error) {
            notify(runtime.error);
        }

        drawHistory(status.history || []);

        if (lastRunning) {
            lastRunning = false;
            await loadWeights();
        }

    } catch (error) {
        notify(error.message);

    } finally {
        refreshing = false;
    }
}

function bind(id, handler) {
    $(id).addEventListener("click", async () => {
        try {
            await handler();
        } catch (error) {
            notify(error.message);
        }
    });
}

bind("train", async () => {
    const epochs = Number($("epochs").value);

    if (!confirm(
        `Authorize ${epochs} training epochs?`
    )) return;

    const result = await api(
        "/api/neural/train",
        {epochs, confirm: true}
    );

    showJSON("training-result", result);
    lastRunning = true;
    $("train").disabled = true;

    await refreshStatus();
});

bind("predict", async () => {
    const a = Number($("input-a").value);
    const b = Number($("input-b").value);

    const result = await api(
        "/api/neural/predict",
        {inputs: [a,b,0,0,0,0,0,0]}
    );

    showJSON("prediction-result", result);
});

bind("inspect", () => loadWeights(true));

bind("refresh-weights", () => loadWeights());

bind("shutdown", async () => {
    if (!confirm("Stop AEGIS operations?")) return;

    const result = await api("/api/shutdown", {});

    showJSON("training-result", result);
    await refreshStatus();
});

bind("resume", async () => {
    if (!confirm("Authorize AEGIS to resume?")) return;

    await api("/api/resume", {confirm: true});
    await refreshStatus();
});

refreshStatus();

loadWeights().catch(
    error => notify(error.message)
);

setInterval(refreshStatus, 3000);
