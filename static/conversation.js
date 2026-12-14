"use strict";

const $ = id => document.getElementById(id);

const csrf = document.querySelector(
    'meta[name="csrf-token"]'
).content;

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

function addMessage(role, content) {

    const item = document.createElement("div");

    item.className = "message " + role;

    item.append(
        element(
            "strong",
            role === "user" ? "YOU" : "AEGIS"
        ),
        element("div", content)
    );

    const history = $("chat-history");

    history.append(item);

    while (history.children.length > 100) {

        history.firstElementChild.remove();
    }

    history.scrollTop = history.scrollHeight;
}

function renderMemories(id, memories, editable=false) {

    const container = $(id);

    container.replaceChildren();

    if (!memories || !memories.length) {

        container.textContent = "No memories found.";

        return;
    }

    for (const memory of memories) {

        const item = document.createElement("div");

        item.className = "evidence-item";

        item.append(
            element(
                "strong",
                `${memory.category} — ${memory.topic}`
            ),
            element("p", memory.content),
            element(
                "p",
                `ID: ${memory.id} | Importance: ` +
                `${Math.round(memory.importance * 100)}%`
            ),
            element(
                "p",
                `Updated: ${memory.updated_at}`
            )
        );

        if (memory.score !== undefined) {

            item.append(
                element(
                    "p",
                    `Retrieval score: ` +
                    `${(memory.score * 100).toFixed(1)}%`
                )
            );

            const progress = document.createElement(
                "progress"
            );

            progress.max = 1;
            progress.value = memory.score;

            item.append(progress);
        }

        if (editable) {

            const edit = element(
                "button",
                "Correct Memory"
            );

            edit.addEventListener("click", async () => {

                const content = window.prompt(
                    "Correct this memory:",
                    memory.content
                );

                if (content === null) return;

                try {

                    const result = await api(
                        "/api/conversation/correct",
                        {
                            id: memory.id,
                            content,
                            confirm: true
                        }
                    );

                    notify(result.status);

                    await refresh();

                } catch (error) {

                    notify(error.message);
                }
            });

            const remove = element(
                "button",
                "Delete Memory"
            );

            remove.className = "danger";

            remove.addEventListener("click", async () => {

                if (!window.confirm(
                    "Delete this saved memory?"
                )) return;

                try {

                    const result = await api(
                        "/api/conversation/delete",
                        {
                            id: memory.id,
                            confirm: true
                        }
                    );

                    notify(result.status);

                    await refresh();

                } catch (error) {

                    notify(error.message);
                }
            });

            item.append(edit, remove);
        }

        container.append(item);
    }
}

async function refresh() {

    const status = await api(
        "/api/conversation/status"
    );

    $("total").textContent =
        status.total_memories;

    for (const category of [
        "episodic",
        "semantic",
        "preference"
    ]) {

        $(category).textContent =
            status.categories[category];
    }

    const result = await api(
        "/api/conversation/list"
    );

    renderMemories(
        "memory-list",
        result.memories,
        true
    );
}

$("chat-form").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        const message = $("message").value.trim();

        if (!message) return;

        $("send").disabled = true;

        try {

            const result = await api(
                "/api/conversation/chat",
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

            renderMemories(
                "recalled",
                Array.isArray(result.recalled_memories)
                    ? result.recalled_memories
                    : []
            );

            $("message").value = "";

        } catch (error) {

            notify(error.message);

        } finally {

            $("send").disabled = false;
        }
    }
);

bind("save", async () => {

    if (!window.confirm(
        "Save this reviewed information permanently?"
    )) return;

    const result = await api(
        "/api/conversation/save",
        {
            category: $("category").value,
            topic: $("topic").value.trim(),
            content: $("content").value.trim(),
            importance: Number(
                $("importance").value
            ),
            confirm: true
        }
    );

    $("save-result").textContent =
        JSON.stringify(result, null, 2);

    if (result.status === "REMEMBERED") {

        $("content").value = "";
    }

    await refresh();
});

bind("search", async () => {

    const result = await api(
        "/api/conversation/recall",
        {
            query: $("query").value.trim()
        }
    );

    renderMemories(
        "search-results",
        result.memories
    );
});

bind("refresh", refresh);

bind("clear", async () => {

    const confirmation = window.prompt(
        "Type DELETE ALL MEMORIES to confirm:"
    );

    if (
        confirmation !== "DELETE ALL MEMORIES"
    ) return;

    const result = await api(
        "/api/conversation/clear",
        {
            confirmation,
            confirm: true
        }
    );

    $("chat-history").replaceChildren();
    $("recalled").replaceChildren();
    $("search-results").replaceChildren();
    $("save-result").textContent = "";

    notify(
        `${result.deleted || 0} memories deleted.`
    );

    await refresh();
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
});

refresh().catch(
    error => notify(error.message)
);
