"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

const strategies = {
    research: "Evidence-first investigation",
    pilot: "Small-scale pilot",
    optimization: "Resource optimization",
    collaboration: "Expert collaboration"
};

let lastRequest = null;

function element(tag, text, className) {

    const item = document.createElement(tag);

    item.textContent = text;

    if (className) {
        item.className = className;
    }

    return item;
}

function notify(message) {

    $("notification").textContent = message;
}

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

    let result;

    try {

        result = JSON.parse(
            await response.text()
        );

    } catch {

        throw new Error(
            "Invalid server response."
        );
    }

    if (!response.ok) {

        throw new Error(
            result.message ||
            result.status ||
            "Request failed."
        );
    }

    return result;
}

function bind(id, action) {

    $(id).addEventListener("click", async () => {

        $(id).disabled = true;

        try {

            await action();

        } catch (error) {

            notify(error.message);

        } finally {

            $(id).disabled = false;
        }
    });
}

function createEstimates() {

    for (const [id, name] of Object.entries(
        strategies
    )) {

        const card = element(
            "div", "", "strategy-card"
        );

        card.append(element("h3", name));

        const grid = element(
            "div", "", "estimate-grid"
        );

        for (const field of ["cost", "days"]) {

            const wrapper = document.createElement(
                "div"
            );

            const input = document.createElement(
                "input"
            );

            input.id = id + "-" + field;

            input.type = "number";
            input.min = "0";
            input.step = "any";
            input.placeholder = "Unknown";

            const label = element(
                "label",
                field === "cost"
                    ? "Estimated cost"
                    : "Estimated days"
            );

            label.htmlFor = input.id;

            wrapper.append(label, input);
            grid.append(wrapper);
        }

        card.append(grid);

        $("estimates").append(card);
    }
}

function optionalNumber(id) {

    const raw = $(id).value.trim();

    if (!raw) return null;

    const value = Number(raw);

    if (!Number.isFinite(value) || value < 0) {

        throw new Error(
            "Estimates must be nonnegative numbers."
        );
    }

    return value;
}

function buildRequest() {

    const estimates = {};

    for (const id of Object.keys(strategies)) {

        const cost = optionalNumber(id + "-cost");
        const days = optionalNumber(id + "-days");

        estimates[id] = {};

        if (cost !== null) {

            estimates[id].estimated_cost = cost;
        }

        if (days !== null) {

            estimates[id].estimated_days = days;
        }
    }

    return {
        problem: $("problem").value.trim(),
        constraints: {
            budget: optionalNumber("budget"),
            days: optionalNumber("days")
        },
        estimates
    };
}

function renderList(id, records) {

    const container = $(id);

    container.replaceChildren();

    for (const record of records || []) {

        container.append(
            element("p", record)
        );
    }
}

function renderDecomposition(stages) {

    const container = $("decomposition");

    container.replaceChildren();

    for (const stage of stages) {

        const card = element(
            "div", "", "stage"
        );

        card.append(
            element(
                "strong",
                stage.stage + ". " + stage.task
            ),
            element("p", stage.detail)
        );

        container.append(card);
    }
}

async function saveCandidate(candidate) {

    if (!lastRequest) return;

    if (!window.confirm(
        "Save this reviewed plan? " +
        "This does not authorize execution."
    )) return;

    const result = await api(
        "/api/problem/save",
        {
            ...lastRequest,
            strategy: candidate.id,
            confirm: true
        }
    );

    notify(result.status);

    await refreshStatus();
    await refreshHistory();
}

function renderCandidates(candidates) {

    const container = $("candidates");

    container.replaceChildren();

    candidates.forEach((candidate, index) => {

        const card = element(
            "div", "", "strategy-card"
        );

        card.append(
            element(
                "h3",
                (index + 1) + ". " + candidate.name
            ),
            element(
                "div",
                candidate.score.toFixed(2) + " / 100",
                "strategy-score"
            )
        );

        const progress = document.createElement(
            "progress"
        );

        progress.max = 100;
        progress.value = candidate.score;

        card.append(progress);

        card.append(
            element("p", candidate.description)
        );

        const eligible = candidate.constraint_status
            === "ELIGIBLE_FOR_REVIEW";

        card.append(
            element(
                "strong",
                candidate.constraint_status
                    .replaceAll("_", " "),
                eligible ? "eligible" : "warning"
            )
        );

        card.append(
            element(
                "p",
                "Estimated cost: " +
                (candidate.estimated_cost ?? "Unknown") +
                " | Estimated days: " +
                (candidate.estimated_days ?? "Unknown")
            )
        );

        if (candidate.violations.length) {

            card.append(
                element(
                    "p",
                    "Violated constraints: " +
                    candidate.violations.join(", "),
                    "excluded"
                )
            );
        }

        if (candidate.unknown_constraints.length) {

            card.append(
                element(
                    "p",
                    "Unverified constraints: " +
                    candidate.unknown_constraints.join(", ")
                )
            );
        }

        for (const [name, rating] of Object.entries(
            candidate.ratings
        )) {

            card.append(
                element(
                    "p",
                    name + ": " + rating + "/100"
                )
            );
        }

        card.append(
            element(
                "p",
                "Feedback adjustment: " +
                candidate.feedback_adjustment
            )
        );

        const list = document.createElement("ol");

        for (const step of candidate.steps) {

            list.append(element("li", step));
        }

        card.append(list);

        const button = element(
            "button",
            "Save Reviewed Plan"
        );

        button.disabled = !eligible;

        button.addEventListener(
            "click",
            async () => {

                button.disabled = true;

                try {

                    await saveCandidate(candidate);

                } catch (error) {

                    notify(error.message);

                } finally {

                    button.disabled = !eligible;
                }
            }
        );

        card.append(button);

        container.append(card);
    });
}

function renderReport(report) {

    $("analysis-status").textContent =
        report.status + " | Topic: " + report.topic;

    renderDecomposition(report.decomposition);

    renderCandidates(report.candidates);

    $("recommendation").replaceChildren();

    if (report.recommended) {

        $("recommendation").append(
            element(
                "h3",
                report.recommended.name
            ),
            element(
                "p",
                "Provisional recommendation only. " +
                "Human review is required."
            )
        );

    } else {

        $("recommendation").textContent =
            "No candidate has demonstrated compliance " +
            "with the supplied constraints.";
    }

    $("evidence").textContent = JSON.stringify(
        report.evidence,
        null,
        2
    );

    renderList(
        "questions",
        report.research_questions
    );

    renderList(
        "limitations",
        [
            "Uncertainty: " + report.uncertainty,
            ...report.limitations
        ]
    );
}

async function refreshStatus() {

    const status = await api(
        "/api/problem/status"
    );

    $("saved-count").textContent =
        status.saved_solutions;

    $("feedback-count").textContent =
        status.reviewed_outcomes;

    $("strategy-count").textContent =
        status.available_strategies;

    $("system-status").textContent =
        status.shutdown_active ? "STOPPED" : "READY";
}

async function refreshHistory() {

    const result = await api(
        "/api/problem/history"
    );

    const container = $("history");

    container.replaceChildren();

    if (!result.solutions.length) {

        container.textContent =
            "No reviewed plans saved.";

        return;
    }

    for (const solution of result.solutions) {

        const card = element(
            "div", "", "strategy-card"
        );

        card.append(
            element("h3", solution.problem),
            element(
                "p",
                "Strategy: " + solution.strategy
            ),
            element(
                "p",
                "ID: " + solution.id
            )
        );

        for (const successful of [true, false]) {

            const button = element(
                "button",
                successful
                    ? "Record Successful Outcome"
                    : "Record Unsuccessful Outcome"
            );

            button.addEventListener(
                "click",
                async () => {

                    if (!window.confirm(
                        "Confirm reviewed outcome?"
                    )) return;

                    try {

                        const feedback = await api(
                            "/api/problem/feedback",
                            {
                                id: solution.id,
                                successful,
                                confirm: true
                            }
                        );

                        notify(feedback.status);

                        await refreshStatus();

                    } catch (error) {

                        notify(error.message);
                    }
                }
            );

            card.append(button);
        }

        container.append(card);
    }
}

bind("solve", async () => {

    lastRequest = null;

    for (const id of [
        "decomposition",
        "candidates",
        "recommendation",
        "evidence",
        "questions",
        "limitations"
    ]) {

        $(id).replaceChildren();
    }

    const data = buildRequest();

    $("analysis-status").textContent =
        "Analyzing problem...";

    const result = await api(
        "/api/problem/solve",
        data
    );

    if (result.status !== "ANALYZED") {

        notify(result.status);

        $("analysis-status").textContent =
            result.status;

        return;
    }

    lastRequest = data;

    renderReport(result);
});

bind("history-refresh", refreshHistory);

bind("shutdown", async () => {

    if (!window.confirm(
        "Activate emergency shutdown?"
    )) return;

    const result = await api(
        "/api/shutdown", {}
    );

    lastRequest = null;

    for (const id of [
        "decomposition",
        "candidates",
        "recommendation",
        "evidence",
        "questions",
        "limitations"
    ]) {

        $(id).replaceChildren();
    }

    $("analysis-status").textContent = "STOPPED";

    notify(result.status);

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

    notify(result.status);

    await refreshStatus();
});

createEstimates();

refreshStatus().catch(
    error => notify(error.message)
);

refreshHistory().catch(
    error => notify(error.message)
);
