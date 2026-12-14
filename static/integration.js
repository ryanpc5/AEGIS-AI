"use strict";

const $ = (id) => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let running = false;
let shutdownActive = true;
let checkpointAvailable = false;
let operationBusy = false;

async function api(path, data) {

    const options = {
        method: data === undefined ? "GET" : "POST",
        credentials: "same-origin",
        cache: "no-store",
        headers: {
            "Accept": "application/json"
        }
    };

    if (data !== undefined) {
        options.headers["Content-Type"] = "application/json";
        options.headers["X-CSRF-Token"] = csrf;
        options.body = JSON.stringify(data);
    }

    const response = await fetch(path, options);

    if (response.status === 401) {
        window.location.href = "/login";
        throw new Error("Authentication required.");
    }

    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            result.message ||
            result.status ||
            "Request failed."
        );
    }

    return result;
}

function notice(message) {
    $("notice").textContent = message;
}

function show(id, value) {

    if (value === null || value === undefined) {
        $(id).textContent = "Not requested or unavailable.";
        return;
    }

    $(id).textContent =
        typeof value === "string"
            ? value
            : JSON.stringify(value, null, 2);
}

function updateControls() {

    $("analyze-button").disabled =
        running ||
        shutdownActive ||
        !checkpointAvailable ||
        operationBusy;

    $("resume-button").disabled =
        running || operationBusy || !shutdownActive;

    $("shutdown-button").disabled = shutdownActive;
}

async function refreshStatus() {

    try {

        const result = await api(
            "/api/integration/status"
        );

        shutdownActive = result.shutdown_active;

        if (shutdownActive !== false) {
            shutdownActive = true;
            clearResults();
        }
        checkpointAvailable = result.checkpoint_available;
        operationBusy = result.operation_busy;

        const status = $("system-status");

        status.textContent = shutdownActive
            ? "STOPPED"
            : "ONLINE";

        status.className = shutdownActive
            ? "status stopped"
            : "status online";

        $("engine-count").textContent =
            result.intelligence_engines;

        $("checkpoint-status").textContent =
            checkpointAvailable ? "Available" : "Missing";

        updateControls();

    } catch (error) {

        shutdownActive = true;
        checkpointAvailable = false;
        clearResults();

        $("system-status").textContent = "UNAVAILABLE";
        $("system-status").className = "status stopped";

        updateControls();
    }
}

function clearArchitecture() {

    document.querySelectorAll(
        ".engine-grid div"
    ).forEach((node) => {
        node.classList.remove("used");
    });
}


function clearEvidence() {

    [
        "evidence-path",
        "evidence-available",
        "evidence-stage-count",
        "evidence-validation-count"
    ].forEach((id) => show(id, "--"));

    [
        "final-response",
        "evidence-uncertainty",
        "evidence-claims",
        "evidence-references",
        "evidence-pipeline",
        "evidence-validation"
    ].forEach((id) => show(id, "Awaiting analysis."));
}

function validateEvidenceReport(result) {

    const evidence = result.unified_evidence;

    if (
        !evidence ||
        evidence.status !== "COORDINATED" ||
        evidence.response_release_allowed !== true ||
        typeof evidence.answer !== "string" ||
        !evidence.answer.trim() ||
        result.final_response !== evidence.answer ||
        result.language_response !== evidence.answer
    ) {
        throw new Error(
            "Coordinated response failed display checks."
        );
    }

    if (
        evidence.independently_verified !== false ||
        evidence.human_review_required !== true
    ) {
        throw new Error(
            "Evidence review status is inconsistent."
        );
    }

    const restrictedFlags = [
        "external_ai_used",
        "network_access_performed",
        "automatic_training",
        "automatic_storage"
    ];

    for (const flag of restrictedFlags) {

        if (evidence[flag] !== false) {
            throw new Error(
                "Unexpected evidence operation flag."
            );
        }
    }

    if (
        !Array.isArray(evidence.claims) ||
        !Array.isArray(evidence.references) ||
        typeof evidence.scientific_answer_available !== "boolean"
    ) {
        throw new Error("Invalid evidence structure.");
    }

    if (evidence.communication_path === "SCIENTIFIC") {

        if (
            evidence.evidence_pipeline_used !== true ||
            evidence.validation_passed !== true ||
            evidence.evidence_response_locked !== true ||
            evidence.stages_completed !== 5 ||
            evidence.validation_checks_total !== 17 ||
            evidence.validation_checks_passed !== 17 ||
            evidence.validation_checks_failed !== 0
        ) {
            throw new Error(
                "Scientific response did not pass display checks."
            );
        }

        if (
            evidence.scientific_answer_available &&
            (!evidence.claims.length ||
             !evidence.references.length)
        ) {
            throw new Error(
                "Scientific claims or references are missing."
            );
        }

    } else if (
        evidence.communication_path !== "GENERAL" ||
        evidence.evidence_pipeline_used !== false ||
        evidence.scientific_answer_available !== false
    ) {
        throw new Error(
            "Invalid communication path."
        );
    }

    if (
        !evidence.scientific_answer_available &&
        (evidence.claims.length ||
         evidence.references.length)
    ) {
        throw new Error(
            "Unexpected scientific evidence."
        );
    }

    return evidence;
}

function renderEvidence(evidence) {

    const scientific =
        evidence.communication_path === "SCIENTIFIC";

    show("final-response", evidence.answer);

    show(
        "evidence-path",
        evidence.communication_path
    );

    show(
        "evidence-available",
        evidence.scientific_answer_available
            ? "Reviewed evidence"
            : scientific
                ? "Insufficient or disputed evidence"
                : "Not applicable"
    );

    show(
        "evidence-stage-count",
        scientific
            ? `${evidence.stages_completed}/5`
            : "Not required"
    );

    show(
        "evidence-validation-count",
        scientific
            ? `${evidence.validation_checks_passed}/17`
            : "Not required"
    );

    show(
        "evidence-uncertainty",
        {
            readiness:
                evidence.readiness || "Not applicable",
            uncertainty:
                evidence.uncertainty || "Unverified",
            independently_verified: false,
            human_review_required: true
        }
    );

    show(
        "evidence-claims",
        evidence.claims.length
            ? evidence.claims
            : "No scientific claims released."
    );

    show(
        "evidence-references",
        evidence.references.length
            ? evidence.references
            : "No scientific references released."
    );

    show(
        "evidence-pipeline",
        scientific
            ? evidence.pipeline
            : "Scientific processing was not required."
    );

    show(
        "evidence-validation",
        scientific
            ? {
                passed: evidence.validation_checks_passed,
                failed: evidence.validation_checks_failed,
                total: evidence.validation_checks_total,
                checks: evidence.validation_checks
            }
            : "Scientific consistency validation was not required."
    );
}

function clearResults() {

    clearEvidence();

    [
        "neural-output",
        "language-output",
        "memory-output",
        "graph-output",
        "reasoning-output",
        "problem-output",
        "integration-output",
        "limitations-output",
        "raw-output"
    ].forEach((id) => {
        show(id, "Awaiting analysis.");
    });

    clearArchitecture();
}

function renderReport(result) {

    const evidence = validateEvidenceReport(result);

    renderEvidence(evidence);

    show(
        "neural-output",
        result.neural_generation?.text
    );

    show(
        "language-output",
        result.language_response
    );

    show(
        "memory-output",
        result.conversational_memories?.length
            ? result.conversational_memories
            : "No relevant memories retrieved."
    );

    show(
        "graph-output",
        result.knowledge_graph?.length
            ? result.knowledge_graph
            : "No related graph claims retrieved."
    );

    show(
        "reasoning-output",
        result.symbolic_reasoning
    );

    show(
        "problem-output",
        result.problem_solving ||
        "Advanced problem solving was not requested."
    );

    show("integration-output", result.integration);
    show("limitations-output", result.limitations);
    show("raw-output", result);

    const flags = result.integration || {};

    const nodes = {
        "node-evidence":
            evidence.evidence_pipeline_used === true,
        "node-neural": flags.neural_generation_used,
        "node-language": flags.language_intelligence_used,
        "node-memory":
            Boolean(result.conversational_memories?.length),
        "node-graph": flags.knowledge_graph_searched,
        "node-reasoning": flags.symbolic_reasoning_used,
        "node-problem":
            result.problem_solving?.status === "ANALYZED"
    };

    clearArchitecture();

    Object.entries(nodes).forEach(([id, used]) => {

        if (used) {
            $(id).classList.add("used");
        }
    });
}

$("integration-form").addEventListener(
    "submit",
    async (event) => {

        event.preventDefault();

        if (
            running ||
            shutdownActive ||
            !checkpointAvailable ||
            operationBusy
        ) {
            return;
        }

        const prompt = $("prompt").value.trim();

        if (!prompt) {
            notice("Enter a question first.");
            return;
        }

        running = true;

        clearResults();
        updateControls();

        notice(
            "AEGIS is coordinating its intelligence engines..."
        );

        try {

            const result = await api(
                "/api/integration/respond",
                {
                    prompt: prompt,
                    count: Number(
                        $("token-count").value
                    ),
                    temperature: Number(
                        $("temperature").value
                    ),
                    include_problem_solving:
                        $("include-problem").checked
                }
            );

            if (result.status !== "INTEGRATED") {
                throw new Error(
                    result.status || "Analysis incomplete."
                );
            }

            if (shutdownActive) {
                throw new Error("System stopped.");
            }

            renderReport(result);

            notice(
                "Integrated analysis completed. Human review required."
            );

        } catch (error) {

            clearResults();
            notice(error.message);

        } finally {

            running = false;

            await refreshStatus();
        }
    }
);

$("shutdown-button").addEventListener(
    "click",
    async () => {

        if (!window.confirm(
            "Activate emergency shutdown?"
        )) {
            return;
        }

        try {

            await api("/api/shutdown", {});

            shutdownActive = true;

            clearResults();
            updateControls();

            notice("Emergency shutdown activated.");

        } catch (error) {

            notice(error.message);

        } finally {

            await refreshStatus();
        }
    }
);

$("resume-button").addEventListener(
    "click",
    async () => {

        if (!window.confirm(
            "Resume AEGIS intelligence operations?"
        )) {
            return;
        }

        try {

            await api(
                "/api/resume",
                {confirm: true}
            );

            notice("Resume request completed.");

        } catch (error) {

            notice(error.message);

        } finally {

            await refreshStatus();
        }
    }
);

refreshStatus();

setInterval(refreshStatus, 5000);
