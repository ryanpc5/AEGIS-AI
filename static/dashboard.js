"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let activePage = "overview";
let refreshing = false;

function notify(message, isError = false) {

    $("notification").textContent = message;

    $("notification").classList.toggle(
        "error", isError
    );
}

async function api(path, data) {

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

    const response = await fetch(path, options);

    if (response.status === 401) {

        window.location.href = "/login";

        throw new Error("Session expired");
    }

    const result = await response.json();

    if (!response.ok) {

        throw new Error(
            result.error || "Request failed"
        );
    }

    return result;
}

function showJSON(id, data) {

    $(id).textContent = JSON.stringify(
        data, null, 2
    );
}

function element(tag, text, className) {

    const node = document.createElement(tag);

    if (text !== undefined) {
        node.textContent = text;
    }

    if (className) {
        node.className = className;
    }

    return node;
}

function action(id, handler) {

    $(id).addEventListener(
        "click",
        async () => {

            try {
                await handler();
            }

            catch (error) {
                notify(error.message, true);
            }
        }
    );
}


// ==========================================
// NAVIGATION
// ==========================================

document.querySelectorAll(
    "[data-page]"
).forEach(button => {

    button.addEventListener("click", async () => {

        activePage = button.dataset.page;

        document.querySelectorAll(
            ".page"
        ).forEach(page => {

            page.hidden = (
                page.id !== activePage
            );
        });

        document.querySelectorAll(
            "[data-page]"
        ).forEach(item => {

            item.classList.toggle(
                "active", item === button
            );
        });

        try {

            if (activePage === "knowledge") {
                await loadMemory();
            }

            if (activePage === "analytics") {
                await loadLearning();
            }

            if (activePage === "source") {
                await loadSourceList();
            }

            if (activePage === "activity") {
                await loadActivity();
            }

        }

        catch (error) {
            notify(error.message, true);
        }
    });
});


// ==========================================
// LIVE SYSTEM STATUS
// ==========================================

function renderPriorities(id, items) {

    const container = $(id);

    container.replaceChildren();

    for (const item of items) {

        const row = element(
            "div", undefined, "priority-row"
        );

        row.append(
            element(
                "span",
                `${item.topic}: ${item.priority}/100`
            )
        );

        const progress = element("progress");

        progress.max = 100;
        progress.value = item.priority;

        row.append(progress);

        container.append(row);
    }
}

async function refreshStatus() {

    if (refreshing) return;

    refreshing = true;

    try {

        const report = await api("/api/status");

        const performance = report.performance;

        $("memory-count").textContent =
            report.stored_observations;

        $("learning-count").textContent =
            performance.completed_learning_cycles;

        $("cycle-count").textContent =
            `${report.daily_cycles}/${report.daily_cycle_limit}`;

        $("success-rate").textContent =
            performance.review_success_rate === null
            ? "No reviews"
            : `${performance.review_success_rate}%`;

        const stopped = report.shutdown_active;
        const running = report.runtime.running;

        $("system-status").textContent =
            stopped ? "STOPPED"
            : running ? "PROCESSING"
            : "READY";

        $("system-status").classList.toggle(
            "stopped", stopped
        );

        $("start-autonomy").disabled =
            stopped || running;

        $("resume").disabled =
            !stopped || running;

        if (report.runtime.last_result) {

            showJSON(
                "autonomy-result",
                report.runtime.last_result
            );

        } else if (report.runtime.last_error) {

            $("autonomy-result").textContent =
                report.runtime.last_error;

        } else if (running) {

            $("autonomy-result").textContent =
                "Intelligence session running...";
        }

        renderPriorities(
            "objectives", report.objectives
        );

    }

    catch (error) {
        notify(error.message, true);
    }

    finally {
        refreshing = false;
    }
}


// ==========================================
// AUTONOMOUS INTELLIGENCE
// ==========================================

action("start-autonomy", async () => {

    const cycles = Number($("cycles").value);

    if (!confirm(
        `Authorize ${cycles} intelligence cycles?`
    )) return;

    const result = await api(
        "/api/autonomy/start",
        {cycles, confirm: true}
    );

    notify(result.status);

    await refreshStatus();
});

action("emergency-stop", async () => {

    const result = await api(
        "/api/shutdown", {}
    );

    $("research-candidates").replaceChildren();
    $("research-plan").replaceChildren();

    notify(
        "Emergency shutdown: " + result.status
    );

    await refreshStatus();
});

action("resume", async () => {

    if (!confirm(
        "Authorize AEGIS to resume operations?"
    )) return;

    const result = await api(
        "/api/resume",
        {confirm: true}
    );

    notify(result.status);

    await refreshStatus();
});


// ==========================================
// COMMUNICATION
// ==========================================

function addMessage(text, type) {

    const history = $("chat-history");

    history.append(
        element(
            "div",
            text,
            `message ${type}-message`
        )
    );

    history.scrollTop = history.scrollHeight;
}

$("chat-form").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        const message = $("chat-input").value.trim();

        if (!message) return;

        addMessage("You: " + message, "user");

        $("chat-input").value = "";

        try {

            const report = await api(
                "/api/communicate",
                {message}
            );

            addMessage(
                "AEGIS: " + (
                    report.response
                    || report.status
                    || "Analysis unavailable."
                ),
                "aegis"
            );

            if (report.reasoning) {

                showJSON(
                    "reasoning-output",
                    report.reasoning
                );

                renderReasoning(report.reasoning);

            } else {

                $("reasoning-output").textContent =
                    JSON.stringify(report, null, 2);

                renderReasoning({});
            }

        }

        catch (error) {

            addMessage(
                "System: " + error.message,
                "aegis"
            );
        }
    }
);


// ==========================================
// REASONING VISUALIZATION
// ==========================================

function svgNode(tag, attributes) {

    const node = document.createElementNS(
        "http://www.w3.org/2000/svg",
        tag
    );

    for (const [key, value] of Object.entries(
        attributes
    )) {

        node.setAttribute(key, String(value));
    }

    return node;
}

function renderReasoning(report) {
    // Language response compatibility
    if (!report) {
        const graph = document.getElementById(
            "reasoning-graph"
        );
        const output = document.getElementById(
            "reasoning-output"
        );
        const caption = document.getElementById(
            "graph-caption"
        );

        if (graph) graph.replaceChildren();

        if (output) output.textContent =
            "No symbolic reasoning report required.";

        if (caption) caption.textContent =
            "Independent language response.";

        return;
    }


    const svg = $("reasoning-graph");

    svg.replaceChildren();

    const facts = (
        report.conclusions || []
    ).slice(0, 12);

    const names = [...new Set(
        facts.flatMap(
            fact => [fact.subject, fact.object]
        ).filter(Boolean)
    )].slice(0, 12);

    if (!names.length) {

        $("graph-caption").textContent =
            "No derived structured facts available. " +
            "More reviewed structured knowledge is needed.";

        return;
    }

    const positions = {};

    names.forEach((name, index) => {

        const angle =
            index * Math.PI * 2 / names.length;

        positions[name] = {
            x: 300 + 210 * Math.cos(angle),
            y: 150 + 105 * Math.sin(angle)
        };
    });

    for (const fact of facts) {

        const start = positions[fact.subject];
        const end = positions[fact.object];

        if (!start || !end) continue;

        svg.append(
            svgNode("line", {
                x1: start.x,
                y1: start.y,
                x2: end.x,
                y2: end.y,
                stroke: "#36d9c3",
                "stroke-opacity": 0.6
            })
        );

        const relation = svgNode("text", {
            x: (start.x + end.x) / 2,
            y: (start.y + end.y) / 2 - 5,
            fill: "#94a3b8",
            "font-size": 10,
            "text-anchor": "middle"
        });

        relation.textContent = fact.relation || "";

        svg.append(relation);
    }

    for (const name of names) {

        const point = positions[name];

        svg.append(
            svgNode("circle", {
                cx: point.x,
                cy: point.y,
                r: 17,
                fill: "#104d56",
                stroke: "#36d9c3"
            })
        );

        const label = svgNode("text", {
            x: point.x,
            y: point.y + 30,
            fill: "#e2e8f0",
            "font-size": 11,
            "text-anchor": "middle"
        });

        label.textContent = name.slice(0, 24);

        svg.append(label);
    }

    $("graph-caption").textContent =
        "Connections from derived logical conclusions.";
}


// ==========================================
// MEMORY EXPLORER
// ==========================================

async function loadMemory() {

    const query = encodeURIComponent(
        $("memory-search").value
    );

    const report = await api(
        "/api/memory?q=" + query
    );

    $("memory-summary").textContent =
        `${report.matches} matching observations. ` +
        `${report.total} total. Showing up to 200.`;

    const container = $("memory-results");

    container.replaceChildren();

    for (const item of report.entries) {

        const card = element(
            "article", undefined, "entry"
        );

        card.append(
            element("h3", item.topic),
            element("p", item.information),
            element(
                "p",
                "Source: " + item.source,
                "muted"
            ),
            element(
                "p",
                "Confidence score: " +
                item.confidence +
                " | Not independently verified",
                "muted"
            )
        );

        container.append(card);
    }
}

$("memory-form").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        try {
            await loadMemory();
        }

        catch (error) {
            notify(error.message, true);
        }
    }
);


// ==========================================
// LEARNING ANALYTICS
// ==========================================

function drawLearningChart(history) {

    const canvas = $("learning-chart");
    const ctx = canvas.getContext("2d");

    const width = canvas.width;
    const height = canvas.height;

    ctx.clearRect(0, 0, width, height);

    let count = 0;

    const values = [0];

    for (const event of history) {

        if (event.type === "learning_cycle") {
            count++;
        }

        values.push(count);
    }

    const max = Math.max(1, count);

    const left = 45;
    const right = width - 20;
    const top = 20;
    const bottom = height - 40;

    ctx.font = "12px Arial";
    ctx.fillStyle = "#94a3b8";
    ctx.strokeStyle = "#243746";

    for (let i = 0; i <= 4; i++) {

        const y = bottom -
            i * (bottom - top) / 4;

        ctx.beginPath();
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.stroke();

        ctx.fillText(
            (max * i / 4).toFixed(1),
            4, y + 4
        );
    }

    ctx.beginPath();
    ctx.strokeStyle = "#36d9c3";
    ctx.lineWidth = 3;

    values.forEach((value, index) => {

        const x = left + index *
            (right - left) /
            Math.max(1, values.length - 1);

        const y = bottom -
            value / max * (bottom - top);

        if (index === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    });

    ctx.stroke();

    ctx.fillStyle = "#94a3b8";

    ctx.fillText(
        "Recorded learning events",
        left, height - 10
    );
}

async function loadLearning() {

    const report = await api("/api/learning");

    drawLearningChart(report.history);

    showJSON("learning-performance", {
        performance: report.performance,
        trend: report.trend,
        strategy: report.strategy
    });

    renderPriorities(
        "learning-priorities",
        report.priorities
    );
}


// ==========================================
// RESEARCH APPROVAL CENTER
// ==========================================

action("plan-research", async () => {

    const topic = $("research-topic").value;

    const report = await api(
        "/api/research/plan",
        {topic}
    );

    const container = $("research-plan");

    container.replaceChildren();

    container.append(
        element("p", "Status: " + report.status)
    );

    for (const url of report.candidate_urls || []) {

        const card = element(
            "div", undefined, "entry"
        );

        card.append(
            element("p", url)
        );

        const button = element(
            "button", "AUTHORIZE RETRIEVAL"
        );

        button.addEventListener(
            "click",
            async () => {

                if (!confirm(
                    "Authorize retrieval from " + url + "?"
                )) return;

                button.disabled = true;

                try {

                    notify("Retrieving approved website...");

                    const result = await api(
                        "/api/research/fetch",
                        {
                            topic,
                            url,
                            confirm: true
                        }
                    );

                    notify(
                        "Research status: " +
                        result.status
                    );

                    renderCandidates(
                        result.candidates || []
                    );

                }

                catch (error) {
                    notify(error.message, true);
                }

                finally {
                    button.disabled = false;
                }
            }
        );

        card.append(button);

        container.append(card);
    }
});

function renderCandidates(candidates) {

    const container = $("research-candidates");

    container.replaceChildren();

    container.append(
        element(
            "h2",
            `${candidates.length} observations for review`
        )
    );

    for (const candidate of candidates) {

        const card = element(
            "article", undefined, "entry"
        );

        card.append(
            element("h3", "UNVERIFIED OBSERVATION"),
            element("p", candidate.information),
            element(
                "p",
                "Source: " + candidate.source,
                "muted"
            ),
            element(
                "p",
                "Confidence: " + candidate.confidence,
                "muted"
            )
        );

        const approve = element(
            "button", "APPROVE STORAGE"
        );

        const reject = element(
            "button", "Reject", "secondary"
        );

        async function review(decision) {

            approve.disabled = true;
            reject.disabled = true;

            try {

                const result = await api(
                    "/api/research/review",
                    {
                        id: candidate.id,
                        approve: decision
                    }
                );

                card.append(
                    element(
                        "p",
                        "Result: " + result.status
                    )
                );

                approve.remove();
                reject.remove();

                await refreshStatus();

            }

            catch (error) {

                notify(error.message, true);

                approve.disabled = false;
                reject.disabled = false;
            }
        }

        approve.addEventListener(
            "click", () => review(true)
        );

        reject.addEventListener(
            "click", () => review(false)
        );

        card.append(approve, reject);

        container.append(card);
    }
}


// ==========================================
// READ-ONLY SOURCE CODE
// ==========================================

async function loadSourceList() {

    const modules = await api("/api/source");

    const select = $("source-module");

    select.replaceChildren();

    for (const module of modules) {

        const option = element("option", module);

        option.value = module;

        select.append(option);
    }
}

action("load-source", async () => {

    const module = encodeURIComponent(
        $("source-module").value
    );

    const report = await api(
        "/api/source/" + module
    );

    $("source-summary").textContent =
        `${report.file} | ${report.lines} lines | Read only`;

    $("source-output").textContent =
        report.code;
});


// ==========================================
// ACTIVITY MONITOR
// ==========================================

async function loadActivity() {

    const history = await api("/api/activity");

    const container = $("activity-list");

    container.replaceChildren();

    for (const event of history) {

        const card = element(
            "article", undefined, "entry"
        );

        card.append(
            element("h3", event.event),
            element(
                "p", event.timestamp, "muted"
            ),
            element(
                "pre",
                JSON.stringify(
                    event.details, null, 2
                )
            )
        );

        container.append(card);
    }
}

action("refresh-activity", loadActivity);


// ==========================================
// LOGOUT AND INITIALIZATION
// ==========================================

action("logout", async () => {

    await api("/api/logout", {});

    window.location.href = "/login";
});

refreshStatus();

setInterval(refreshStatus, 5000);
