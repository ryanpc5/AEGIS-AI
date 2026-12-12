"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

const SVG = "http://www.w3.org/2000/svg";

let graphData = {
    nodes: [],
    edges: []
};

let selected = null;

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
            `Invalid server response: HTTP ${response.status}`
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

function element(tag, text) {

    const item = document.createElement(tag);

    item.textContent = text;

    return item;
}

function svgElement(tag, attributes) {

    const item = document.createElementNS(
        SVG,
        tag
    );

    for (const [key, value] of Object.entries(
        attributes
    )) {

        item.setAttribute(key, String(value));
    }

    return item;
}

function showJSON(id, value) {

    $(id).textContent = JSON.stringify(
        value,
        null,
        2
    );
}

function renderRecords(
    id,
    records,
    editable=false
) {

    const container = $(id);

    container.replaceChildren();

    if (!records || !records.length) {

        container.textContent =
            "No matching records found.";

        return;
    }

    for (const record of records) {

        const item = document.createElement("div");

        item.className = "record";

        const relation = String(
            record.relation
        ).replaceAll("_", " ");

        item.append(
            element(
                "strong",
                `${record.subject} ` +
                `${record.negative ? "NOT " : ""}` +
                `${relation} ${record.object}`
            )
        );

        if (record.confidence !== undefined) {

            item.append(
                element(
                    "p",
                    "Assigned confidence: " +
                    (record.confidence * 100)
                        .toFixed(1) + "%"
                )
            );
        }

        if (record.priority !== undefined) {

            item.append(
                element(
                    "p",
                    "Hypothesis priority: " +
                    (record.priority * 100)
                        .toFixed(1) + "%"
                )
            );
        }

        if (record.source) {

            item.append(
                element(
                    "p",
                    "Source: " + record.source
                )
            );
        }

        if (record.status) {

            item.append(
                element(
                    "p",
                    "Status: " + record.status
                )
            );
        }

        if (record.evidence) {

            item.append(
                element(
                    "p",
                    "Evidence IDs: " +
                    record.evidence.join(", ")
                )
            );
        }

        if (record.id !== undefined) {

            item.append(
                element(
                    "p",
                    "Relationship ID: " + record.id
                )
            );
        }

        if (editable && record.id !== undefined) {

            const remove = element(
                "button",
                "Delete Relationship"
            );

            remove.className = "danger";

            remove.addEventListener(
                "click",
                async () => {

                    if (!window.confirm(
                        "Delete this relationship?"
                    )) return;

                    try {

                        const result = await api(
                            "/api/graph/delete",
                            {
                                id: record.id,
                                confirm: true
                            }
                        );

                        notify(result.status);

                        item.remove();

                        await refresh();

                    } catch (error) {

                        notify(error.message);
                    }
                }
            );

            item.append(remove);
        }

        container.append(item);
    }
}

function drawGraph() {

    const svg = $("network");

    svg.replaceChildren();

    const nodes = graphData.nodes;
    const edges = graphData.edges;

    if (!nodes.length) {

        const text = svgElement("text", {
            x: 450,
            y: 300,
            fill: "#94a3b8",
            "text-anchor": "middle"
        });

        text.textContent =
            "Add reviewed relationships to grow the graph.";

        svg.append(text);

        return;
    }

    const positions = new Map();

    const count = nodes.length;

    nodes.forEach((node, index) => {

        const angle = (
            Math.PI * 2 * index / count
            - Math.PI / 2
        );

        const radius = count === 1 ? 0 : 235;

        positions.set(node.id, {
            x: 450 + radius * 1.5 * Math.cos(angle),
            y: 300 + radius * Math.sin(angle)
        });
    });

    const defs = svgElement("defs", {});

    const marker = svgElement("marker", {
        id: "arrow",
        viewBox: "0 0 10 10",
        refX: 9,
        refY: 5,
        markerWidth: 6,
        markerHeight: 6,
        orient: "auto"
    });

    marker.append(
        svgElement("path", {
            d: "M 0 0 L 10 5 L 0 10 z",
            fill: "#5eead4"
        })
    );

    defs.append(marker);
    svg.append(defs);

    for (const edge of edges) {

        const a = positions.get(edge.subject);
        const b = positions.get(edge.object);

        if (!a || !b) continue;

        const active = (
            selected === edge.subject ||
            selected === edge.object
        );

        const distance = Math.hypot(
            b.x - a.x,
            b.y - a.y
        ) || 1;

        const endX = b.x -
            (b.x - a.x) / distance * 22;

        const endY = b.y -
            (b.y - a.y) / distance * 22;

        const line = svgElement("line", {
            x1: a.x,
            y1: a.y,
            x2: endX,
            y2: endY,
            stroke: edge.negative
                ? "#f87171"
                : active
                    ? "#5eead4"
                    : "#2a6870",
            "stroke-width": active ? 3 : 1.5,
            opacity: active ? 1 : 0.55,
            "marker-end": "url(#arrow)"
        });

        if (edge.negative) {

            line.setAttribute(
                "stroke-dasharray",
                "5 4"
            );
        }

        const title = svgElement("title", {});

        title.textContent =
            edge.relation + " | " + edge.source;

        line.append(title);

        svg.append(line);

        if (count <= 15 || active) {

            const text = svgElement("text", {
                x: (a.x + b.x) / 2,
                y: (a.y + b.y) / 2 - 5,
                fill: "#94a3b8",
                "font-size": 11,
                "text-anchor": "middle"
            });

            text.textContent =
                edge.relation.replaceAll("_", " ");

            svg.append(text);
        }
    }

    for (const node of nodes) {

        const point = positions.get(node.id);

        const active = selected === node.id;

        const circle = svgElement("circle", {
            cx: point.x,
            cy: point.y,
            r: active ? 22 : 17,
            fill: active ? "#0f766e" : "#123b46",
            stroke: "#2dd4bf",
            "stroke-width": active ? 3 : 1.5,
            class: "graph-node",
            tabindex: 0,
            role: "button",
            "aria-label": "Explore " + node.label
        });

        const title = svgElement("title", {});

        title.textContent = node.label;

        circle.append(title);

        circle.addEventListener(
            "click",
            () => selectConcept(node.id)
        );

        circle.addEventListener(
            "keydown",
            event => {

                if (
                    event.key === "Enter" ||
                    event.key === " "
                ) {

                    event.preventDefault();

                    selectConcept(node.id);
                }
            }
        );

        svg.append(circle);

        const label = svgElement("text", {
            x: point.x,
            y: point.y + 32,
            fill: "#ccfbf1",
            "font-size": count > 25 ? 9 : 12,
            "text-anchor": "middle"
        });

        label.textContent =
            node.label.length > 24
            ? node.label.slice(0, 21) + "..."
            : node.label;

        svg.append(label);
    }
}

function selectConcept(concept) {

    selected = concept;

    $("concept-select").value = concept;

    drawGraph();

    const records = graphData.edges.filter(
        edge => (
            edge.subject === concept ||
            edge.object === concept
        )
    );

    renderRecords(
        "selected-concept",
        records,
        true
    );
}

async function refresh() {

    const status = await api(
        "/api/graph/status"
    );

    $("concepts").textContent =
        status.concepts;

    $("relationships").textContent =
        status.relationships;

    $("contradictions").textContent =
        status.contradictions;

    $("status").textContent =
        status.shutdown_active
        ? "STOPPED"
        : "READY";

    if (status.shutdown_active) {

        graphData = {nodes: [], edges: []};

        $("network").replaceChildren();
        $("selected-concept").replaceChildren();
        $("concept-select").replaceChildren();

        $("graph-summary").textContent =
            "Intelligence operations stopped.";

        return;
    }

    const query = $("graph-query").value.trim();

    graphData = await api(
        "/api/graph/data?q=" +
        encodeURIComponent(query)
    );

    const select = $("concept-select");

    select.replaceChildren();

    for (const node of graphData.nodes) {

        const option = element(
            "option",
            node.label
        );

        option.value = node.id;

        select.append(option);
    }

    $("graph-summary").textContent =
        `Displaying ${graphData.nodes.length} concepts ` +
        `and ${graphData.edges.length} relationships. ` +
        "Dashed red lines represent opposing claims.";

    if (graphData.nodes.length) {

        if (!graphData.nodes.some(
            node => node.id === selected
        )) {

            selected = graphData.nodes[0].id;
        }

        selectConcept(selected);

    } else {

        selected = null;

        $("selected-concept").replaceChildren();

        drawGraph();
    }
}

$("concept-select").addEventListener(
    "change",
    event => selectConcept(event.target.value)
);

bind("refresh", refresh);

bind("add", async () => {

    if (!window.confirm(
        "Save this reviewed relationship?"
    )) return;

    const result = await api(
        "/api/graph/add",
        {
            subject: $("subject").value.trim(),
            relation: $("relation").value,
            object: $("object").value.trim(),
            source: $("source").value.trim(),
            confidence: Number(
                $("confidence").value
            ),
            negative: $("negative").checked,
            confirm: true
        }
    );

    showJSON("add-result", result);

    notify(result.status);

    await refresh();
});

bind("search", async () => {

    const result = await api(
        "/api/graph/search",
        {
            query: $("search-query").value.trim()
        }
    );

    renderRecords(
        "search-results",
        result.relationships,
        true
    );
});

bind("path", async () => {

    const result = await api(
        "/api/graph/path",
        {
            start: $("start").value.trim(),
            destination:
                $("destination").value.trim()
        }
    );

    showJSON("path-result", result);
});

bind("infer", async () => {

    const result = await api(
        "/api/graph/inferences"
    );

    renderRecords(
        "inference-results",
        result.inferences
    );
});

bind("discover", async () => {

    const result = await api(
        "/api/graph/hypotheses"
    );

    renderRecords(
        "hypothesis-results",
        result.hypotheses
    );
});

bind("detect", async () => {

    const result = await api(
        "/api/graph/contradictions"
    );

    showJSON("conflict-results", result);
});

bind("shutdown", async () => {

    if (!window.confirm(
        "Activate emergency shutdown?"
    )) return;

    const result = await api(
        "/api/shutdown",
        {}
    );

    notify(result.status);

    for (const id of [
        "search-results",
        "inference-results",
        "hypothesis-results",
        "conflict-results",
        "path-result"
    ]) {

        $(id).replaceChildren();
    }

    await refresh();
});

bind("resume", async () => {

    if (!window.confirm(
        "Resume AEGIS operations?"
    )) return;

    const result = await api(
        "/api/resume",
        {confirm: true}
    );

    notify(result.status);

    await refresh();
});

refresh().catch(
    error => notify(error.message)
);
