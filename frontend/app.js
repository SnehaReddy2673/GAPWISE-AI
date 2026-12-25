const API = "";

let lastExamDetails = [];
let currentQuestions = [];

let conceptSession = {
    topic: "",
    assessmentQuestion: "",
    applicationQuestion: ""
};


// ==================================================
// API CONNECTION
// ==================================================

async function apiRequest(url, options = {}) {
    const response = await fetch(API + url, {
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        },
        ...options
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Something went wrong.");
    }

    return data;
}

async function runAgent(agent, payload) {
    return apiRequest("/api/agent/execute", {
        method: "POST",
        body: JSON.stringify({ agent, payload })
    });
}


// ==================================================
// GENERAL HELPERS
// ==================================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function formatText(value) {
    return escapeHTML(value)
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/\n/g, "<br>");
}

function showResult(elementId, data) {
    const element = document.getElementById(elementId);
    if (!element) return;

    element.innerHTML = `
        <div class="result-card">
            <pre>${escapeHTML(JSON.stringify(data, null, 2))}</pre>
        </div>
    `;
}

function showToast(message) {
    const toast = document.getElementById("toast");
    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");

    setTimeout(() => toast.classList.remove("show"), 2500);
}

function setLoading(button, loading, originalText) {
    if (!button) return;

    button.disabled = loading;
    button.textContent = loading ? "Please wait..." : originalText;
}


// ==================================================
// AI STATUS LABEL
// ==================================================

function renderAIPoweredLabel(powered) {
    return `
        <div class="concept-ai-status ${powered ? "ai-success" : "ai-fallback"}">
            ${powered
                ? "✓ AI-powered explanation"
                : "⚠ Built-in fallback explanation"}
        </div>
    `;
}


// ==================================================
// CONCEPT MASTER - RICH CONTENT RENDERER
// ==================================================

function renderConceptText(value) {
    if (Array.isArray(value)) {
        return value.map(item => `<li>${formatText(item)}</li>`).join("");
    }

    if (typeof value === "object" && value !== null) {
        return Object.entries(value).map(([key, val]) => `
            <p>
                <strong>${escapeHTML(key)}:</strong>
                ${formatText(val)}
            </p>
        `).join("");
    }

    return formatText(value);
}

function renderConceptSection(section, index) {
    const kind = section.kind || "text";
    const heading = section.heading || `Section ${index + 1}`;
    const content = section.content || section.text || "";

    const icons = {
        text: "📘",
        formula: "🧮",
        example: "💡",
        important: "⭐",
        warning: "⚠️",
        analogy: "🌍",
        steps: "🪜"
    };

    const classes = {
        text: "concept-section",
        formula: "concept-formula",
        example: "concept-example",
        important: "concept-important",
        warning: "concept-warning",
        analogy: "concept-analogy",
        steps: "concept-steps"
    };

    let body = "";

    if (kind === "steps" && Array.isArray(section.items)) {
        body = `
            <ol class="concept-step-list">
                ${section.items.map(item => `
                    <li>${renderConceptText(item)}</li>
                `).join("")}
            </ol>
        `;
    } else if (Array.isArray(section.items)) {
        body = `
            <ul>
                ${section.items.map(item => `
                    <li>${renderConceptText(item)}</li>
                `).join("")}
            </ul>
        `;
    } else {
        body = `
            <div class="concept-section-content">
                ${renderConceptText(content)}
            </div>
        `;
    }

    return `
        <section class="${classes[kind] || "concept-section"}">
            <h4>${icons[kind] || "📘"} ${escapeHTML(heading)}</h4>
            ${body}
        </section>
    `;
}

function renderConceptTable(table) {
    if (!table || !Array.isArray(table.headers) ||
        !Array.isArray(table.rows)) return "";

    return `
        <section class="concept-table-card">
            <h3>📊 ${escapeHTML(table.title || "Comparison Table")}</h3>

            <div class="concept-table-scroll">
                <table class="concept-table">
                    <thead>
                        <tr>
                            ${table.headers.map(header => `
                                <th>${escapeHTML(header)}</th>
                            `).join("")}
                        </tr>
                    </thead>
                    <tbody>
                        ${table.rows.map(row => `
                            <tr>
                                ${(Array.isArray(row) ? row : [row]).map(cell => `
                                    <td>${renderConceptText(cell)}</td>
                                `).join("")}
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        </section>
    `;
}

function renderConceptFlowchart(flowchart) {
    if (!flowchart || !Array.isArray(flowchart.steps) ||
        !flowchart.steps.length) return "";

    return `
        <section class="concept-flowchart-card">
            <h3>🔄 ${escapeHTML(flowchart.title || "Concept Flowchart")}</h3>

            <div class="concept-flowchart">
                ${flowchart.steps.map((step, index) => `
                    <div class="concept-flow-step">
                        ${escapeHTML(
                            typeof step === "object"
                                ? step.label || step.text || ""
                                : step
                        )}
                    </div>

                    ${index !== flowchart.steps.length - 1
                        ? `<div class="concept-flow-arrow">↓</div>`
                        : ""}
                `).join("")}
            </div>
        </section>
    `;
}

function renderConceptDiagram(diagram) {
    if (!diagram) return "";

    return `
        <section class="concept-diagram-card">
            <h3>🖼️ ${escapeHTML(diagram.title || "Visual Explanation")}</h3>
            <p>${formatText(diagram.description || "")}</p>

            <div class="concept-diagram-placeholder">
                <span>◇</span>
                <span class="diagram-arrow">→</span>
                <span>◇</span>
                <span class="diagram-arrow">→</span>
                <span>◇</span>
            </div>
        </section>
    `;
}

function renderConceptThinkQuestion(question) {
    if (!question) return "";

    return `
        <section class="concept-think-card">
            <span>🤔 THINK ABOUT IT</span>
            <p>${formatText(question)}</p>
        </section>
    `;
}

function renderConceptLesson(data) {
    const area = document.getElementById("concept-result");
    if (!area) return;

    const lesson = data.lesson;

    if (typeof lesson === "string") {
        area.innerHTML = `
            <div class="result-card concept-lesson-card">
                <div class="concept-lesson-header">
                    <span>📘 CONCEPT MASTER</span>
                    <h2>${escapeHTML(data.topic || "Your lesson")}</h2>
                </div>

                <div class="concept-plain-lesson">
                    ${formatText(lesson)}
                </div>

                ${renderConceptThinkQuestion(data.question)}
                ${renderAIPoweredLabel(data.ai_powered)}
            </div>
        `;
        return;
    }

    const structuredLesson =
        lesson && typeof lesson === "object" ? lesson : data;

    const sections = Array.isArray(structuredLesson.sections)
        ? structuredLesson.sections : [];

    area.innerHTML = `
        <div class="result-card concept-lesson-card">

            <div class="concept-lesson-header">
                <span>📘 CONCEPT MASTER</span>
                <h2>${escapeHTML(data.topic || "Your lesson")}</h2>
                <p>Understand the concept, not just memorise it.</p>
            </div>

            ${structuredLesson.introduction
                ? `
                    <section class="concept-introduction">
                        <h3>🌟 Introduction</h3>
                        <p>${renderConceptText(structuredLesson.introduction)}</p>
                    </section>
                ` : ""}

            ${sections.map(renderConceptSection).join("")}

            ${renderConceptTable(structuredLesson.table)}
            ${renderConceptFlowchart(structuredLesson.flowchart)}
            ${renderConceptDiagram(structuredLesson.diagram)}

            ${renderConceptThinkQuestion(
                structuredLesson.question || data.question
            )}

            ${renderAIPoweredLabel(data.ai_powered)}
        </div>
    `;
}

function renderConceptFeedback(title, feedback, task = "") {
    return `
        <div class="result-card concept-feedback-card">
            <h3>${escapeHTML(title)}</h3>
            <div class="concept-feedback">
                ${formatText(feedback || "No feedback returned.")}
            </div>

            ${task ? `
                <div class="concept-improvement-task">
                    <strong>🎯 Improvement task</strong>
                    <p>${formatText(task)}</p>
                </div>
            ` : ""}
        </div>
    `;
}


// ==================================================
// GAP DETECTIVE - VISUAL DIAGNOSIS
// ==================================================

function getSeverityClass(severity) {
    const value = String(severity || "Review").toLowerCase();

    if (value.includes("high")) return "gap-high";
    if (value.includes("medium")) return "gap-medium";
    if (value.includes("low")) return "gap-low";

    return "gap-review";
}

function renderGapMap(gaps) {
    if (!gaps.length) return "";

    const node = (topic, type) => `
        <button type="button" class="map-node ${type}"
            data-gap-action="concept"
            data-topic="${escapeHTML(topic)}">
            ${escapeHTML(topic)}
        </button>
    `;

    return `
        <section class="gap-map">
            <h3>Gap map</h3>
            <p>Check the basics on the right first. Select any box to learn it.</p>

            ${gaps.map(gap => {
                const basics = Array.isArray(gap.missing_prerequisites)
                    ? gap.missing_prerequisites
                    : [];

                return `
                    <div class="map-row">
                        ${node(gap.topic || "Topic", "map-weak")}
                        <div class="map-children">
                            ${basics.length
                                ? basics.map(item => node(item, "map-basic")).join("")
                                : `<span class="map-none">No prerequisite identified yet</span>`}
                        </div>
                    </div>
                `;
            }).join("")}
        </section>
    `;
}

function renderGapReport(data) {
    const area = document.getElementById("gap-results");
    if (!area) return;

    const gaps = Array.isArray(data.gaps) ? data.gaps : [];
    const strengths = Array.isArray(data.strengths) ? data.strengths : [];
    const nextSteps = Array.isArray(data.next_steps) ? data.next_steps : [];

    if (!gaps.length && !strengths.length) {
        area.innerHTML = `
            <div class="gap-empty-card">
                <div class="gap-empty-icon">🔍</div>
                <h3>No learning gaps detected yet</h3>
                <p>${formatText(data.message || "Complete a mock test to receive your learning diagnosis.")}</p>
            </div>
        `;
        return;
    }

    const highCount = gaps.filter(g =>
        String(g.severity || g.priority || "").toLowerCase().includes("high")
    ).length;

    const mediumCount = gaps.filter(g =>
        String(g.severity || g.priority || "").toLowerCase().includes("medium")
    ).length;

    area.innerHTML = `
        <div class="gap-report">

            <div class="gap-report-header">
                <div>
                    <span class="gap-eyebrow">PERSONAL LEARNING ANALYSIS</span>
                    <h2>🧠 Your Learning Diagnosis</h2>
                    <p>${formatText(data.overall_summary || data.message || "Your performance analysis is ready.")}</p>
                </div>
                <div class="gap-report-icon">🔬</div>
            </div>

            <div class="gap-overview-grid">
                <div class="gap-stat-card">
                    <span>Identified gaps</span>
                    <strong>${gaps.length}</strong>
                    <small>Topics to investigate</small>
                </div>

                <div class="gap-stat-card">
                    <span>High priority</span>
                    <strong>${highCount}</strong>
                    <small>Need focused attention</small>
                </div>

                <div class="gap-stat-card">
                    <span>Medium priority</span>
                    <strong>${mediumCount}</strong>
                    <small>Recommended review</small>
                </div>
            </div>

            ${strengths.length ? `
                <section class="gap-strength-section">
                    <h3>🌟 Your strengths</h3>
                    <p class="gap-section-subtitle">
                        Concepts where your answers show understanding.
                    </p>

                    <div class="gap-strength-list">
                        ${strengths.map(strength => `
                            <div class="gap-strength-item">
                                <span>✓</span>
                                <p>${formatText(strength)}</p>
                            </div>
                        `).join("")}
                    </div>
                </section>
            ` : ""}

            ${renderGapMap(gaps)}

            <section class="gap-list-section">
                <div class="gap-section-heading">
                    <div>
                        <h3>🎯 Learning gaps identified</h3>
                        <p class="gap-section-subtitle">
                            Each gap is supported by evidence from your answers.
                        </p>
                    </div>
                    <span class="gap-count">${gaps.length} detected</span>
                </div>

                ${gaps.length ? gaps.map((gap, index) => `
                    <article class="gap-detail-card">

                        <div class="gap-card-top">
                            <div class="gap-topic-number">
                                ${String(index + 1).padStart(2, "0")}
                            </div>

                            <div class="gap-topic-title">
                                <h4>${escapeHTML(gap.topic || "Unnamed topic")}</h4>
                                <span>${escapeHTML(gap.gap_type || "Learning gap")}</span>
                            </div>

                            <span class="gap-severity ${getSeverityClass(
                                gap.severity || gap.priority
                            )}">
                                ${escapeHTML(gap.severity || gap.priority || "Review")}
                            </span>
                        </div>

                        ${gap.confidence !== undefined ? `
                            <div class="gap-confidence">
                                <div class="gap-confidence-label">
                                    <span>Diagnosis confidence</span>
                                    <strong>${escapeHTML(gap.confidence)}%</strong>
                                </div>
                                <div class="gap-confidence-track">
                                    <div style="width:${Math.max(0, Math.min(100, Number(gap.confidence) || 0))}%"></div>
                                </div>
                            </div>
                        ` : ""}

                        ${gap.evidence ? `
                            <div class="gap-information gap-evidence">
                                <strong>🔎 Evidence</strong>
                                <p>${formatText(gap.evidence)}</p>
                            </div>
                        ` : ""}

                        ${gap.possible_root_cause ? `
                            <div class="gap-information gap-root">
                                <strong>🧩 Possible root cause</strong>
                                <p>${formatText(gap.possible_root_cause)}</p>
                            </div>
                        ` : ""}

                        ${Array.isArray(gap.missing_prerequisites) &&
                            gap.missing_prerequisites.length ? `
                            <div class="gap-information gap-prerequisites">
                                <strong>📚 Missing prerequisites to check</strong>
                                <ul>
                                    ${gap.missing_prerequisites.map(item => `
                                        <li>${formatText(item)}</li>
                                    `).join("")}
                                </ul>
                            </div>
                        ` : ""}

                        ${gap.recommended_action ? `
                            <div class="gap-recommendation">
                                <strong>💡 Recommended action</strong>
                                <p>${formatText(gap.recommended_action)}</p>
                            </div>
                        ` : ""}

                        <div class="gap-action-buttons">
                            <button class="primary gap-action-button"
                                data-gap-action="concept"
                                data-topic="${escapeHTML(gap.topic || "")}">
                                📘 Learn this concept
                            </button>

                            <button class="secondary gap-action-button"
                                data-gap-action="revision"
                                data-topic="${escapeHTML(gap.topic || "")}">
                                🔄 Revise this topic
                            </button>
                        </div>

                    </article>
                `).join("") : `
                    <div class="gap-no-issues">
                        🎉 No specific learning gaps were identified.
                    </div>
                `}
            </section>

            ${nextSteps.length ? `
                <section class="gap-next-steps">
                    <h3>🚀 Your next steps</h3>
                    <ol>
                        ${nextSteps.map(step => `
                            <li>${formatText(step)}</li>
                        `).join("")}
                    </ol>
                </section>
            ` : ""}

            ${data.message ? `
                <div class="gap-final-message">
                    ${formatText(data.message)}
                </div>
            ` : ""}

            ${renderAIPoweredLabel(data.ai_powered)}
        </div>
    `;
}


// Gap action buttons

const gapResultsArea = document.getElementById("gap-results");

if (gapResultsArea) {
    gapResultsArea.addEventListener("click", event => {
        const button = event.target.closest("[data-gap-action]");
        if (!button) return;

        const topic = button.dataset.topic;
        const action = button.dataset.gapAction;

        if (!topic) return;

        if (action === "concept") {
            openPage("concept");
            document.getElementById("concept-topic").value = topic;
            showToast("Topic sent to Concept Master!");
        }

        if (action === "revision") {
            openPage("revision");
            document.getElementById("revision-topic").value = topic;
            showToast("Topic sent to Revision Coach!");
        }
    });
}


// ==================================================
// NAVIGATION
// ==================================================

function openPage(pageName) {
    document.querySelectorAll(".page").forEach(page => {
        page.classList.remove("show");
    });

    const selectedPage = document.getElementById(pageName);

    if (selectedPage) selectedPage.classList.add("show");

    document.querySelectorAll(".nav").forEach(button => {
        button.classList.toggle(
            "active",
            button.dataset.page === pageName
        );
    });

    const titles = {
        dashboard: "Good afternoon, learner ✨",
        exam: "Exam Arena",
        gaps: "Gap Detective",
        concept: "Concept Master",
        revision: "Revision Coach",
        doubt: "Doubt Solver",
        strategy: "Study Strategist"
    };

    const title = document.getElementById("page-title");
    if (title) title.textContent = titles[pageName] || "GAPWISE AI";
}

document.querySelectorAll(".nav").forEach(button => {
    button.addEventListener("click", () => openPage(button.dataset.page));
});

document.querySelectorAll("[data-go]").forEach(button => {
    button.addEventListener("click", () => openPage(button.dataset.go));
});


// ==================================================
// STUDENT PROFILE
// ==================================================



async function loadProfile() {
    try {
        const profile = await apiRequest("/api/profile");

        const profileName = document.getElementById("profile-name");
        const studentName = document.getElementById("student-name");
        const studentLanguage = document.getElementById("student-language");

        if (profileName) {
            profileName.textContent = profile.name || "Student";
        }

        if (studentName) {
            studentName.value = profile.name || "";
        }

        if (studentLanguage) {
            studentLanguage.value = profile.preferred_language || "English";
        }

    } catch (error) {
        console.error("Profile loading:", error);
    }
}



const saveProfileButton = document.getElementById("save-profile");

if (saveProfileButton) {
    saveProfileButton.addEventListener("click", async () => {
        const name = document.getElementById("student-name").value.trim();
        const language = document.getElementById("student-language").value.trim();

        if (!name) {
            showToast("Please enter your name.");
            return;
        }

        try {
            const result = await apiRequest("/api/profile", {
                method: "PUT",
                body: JSON.stringify({
                    name,
                    preferred_language: language || "English"
                })
            });

            document.getElementById("profile-name").textContent =
                result.name || name;

            showToast("Profile saved successfully!");

        } catch (error) {
            showToast(error.message);
        }
    });
}

// ==================================================
// STUDENT BRAIN - RENDERING
// ==================================================

function renderBrainTopicList(items, targetId, emptyMessage, isWeak = false) {
    const target = document.getElementById(targetId);
    if (!target) return;

    if (!items || items.length === 0) {
        target.innerHTML = `<p>${escapeHTML(emptyMessage)}</p>`;
        return;
    }

    target.innerHTML = items.slice(0, 6).map(item => {
        const accuracy = Math.max(0, Math.min(100, Number(item.accuracy) || 0));

        return `
            <div class="brain-topic-item">
                <div class="brain-topic-top">
                    <strong>${escapeHTML(item.topic)}</strong>
                    <span>${accuracy.toFixed(1)}%</span>
                </div>

                <div class="brain-progress-track">
                    <div class="brain-progress-fill ${isWeak ? "weak" : "strong"}"
                         style="width:${accuracy}%"></div>
                </div>

                <small>${Number(item.attempts) || 0} attempts</small>
            </div>
        `;
    }).join("");
}


function renderBrainActivity(events) {
    const target = document.getElementById("brain-activity-list");
    if (!target) return;

    if (!events || events.length === 0) {
        target.innerHTML = `
            <p>No learning activity recorded yet. Start using your learning agents!</p>
        `;
        return;
    }

    const icons = {
        exam: "📝",
        gap: "🔍",
        concept: "📘",
        revision: "🔄",
        doubt: "💡",
        strategy: "🗓️"
    };

    target.innerHTML = events.slice(0, 8).map(event => {
        const agent = String(event.agent || "learning").toLowerCase();
        const date = event.created_at
            ? new Date(event.created_at).toLocaleString("en-IN")
            : "Date unavailable";

        const payload = event.payload || {};
        const topic = payload.topic || payload.subject || "";

        return `
            <div class="brain-activity-item">
                <span class="brain-activity-icon">${icons[agent] || "✦"}</span>

                <div class="brain-activity-copy">
                    <strong>${escapeHTML(agent)} · ${escapeHTML(event.event_type || "activity")}</strong>
                    ${topic ? `<small>${escapeHTML(topic)}</small>` : ""}
                    <small>${escapeHTML(date)}</small>
                </div>
            </div>
        `;
    }).join("");
}


function renderStudentBrain(brain) {
    const stats = brain.learning_statistics || {};
    const revision = brain.revision_summary || {};

    const weakTopics = brain.weak_topics || [];
    const masteredTopics = brain.mastered_topics || [];
    const events = brain.recent_events || [];

    const accuracy = Number(stats.overall_accuracy) || 0;
    const completed = Number(revision.completed_sessions) || 0;
    const pending = Number(revision.pending_sessions) || 0;

    const totalSessions = completed + pending;

    const progress = totalSessions
        ? Math.round((completed / totalSessions) * 100)
        : 0;

    const setText = (id, value) => {
        const element = document.getElementById(id);
        if (element) element.textContent = value;
    };

    setText("topic-count", stats.topics_tracked || 0);
    setText("attempt-count", stats.total_attempts || 0);

    setText("brain-accuracy", `${accuracy.toFixed(1)}%`);
    setText("brain-weak-count", weakTopics.length);
    setText("brain-mastered-count", masteredTopics.length);
    setText("brain-revision-progress", `${progress}%`);

    setText("brain-revision-caption",
        `${completed} completed · ${pending} pending`);

    setText("brain-weak-label", `${weakTopics.length} topics`);
    setText("brain-mastered-label", `${masteredTopics.length} topics`);

    renderBrainTopicList(
        weakTopics,
        "brain-weak-list",
        "No weak topics detected yet.",
        true
    );

    renderBrainTopicList(
        masteredTopics,
        "brain-mastered-list",
        "No mastered topics recorded yet.",
        false
    );

    renderBrainActivity(events);

    const masteryList = document.getElementById("mastery-list");

    if (masteryList) {
        const mastery = brain.mastery || [];

        masteryList.innerHTML = mastery.length
            ? mastery.map(item => `
                <div class="mastery-item">
                    <strong>${escapeHTML(item.topic)}</strong>
                    <span>
                        ${Number(item.accuracy || 0).toFixed(1)}% accuracy
                        · ${Number(item.attempts || 0)} attempts
                    </span>
                </div>
            `).join("")
            : "Complete a mock test to start building your learner profile.";
    }

    setText(
        "brain-updated",
        `Updated at ${new Date().toLocaleTimeString("en-IN")}`
    );
}
// ==================================================
// DASHBOARD
// ==================================================

async function loadDashboard() {
    try {
        const brain = await apiRequest("/api/student-brain");
        renderStudentBrain(brain);

    } catch (error) {
        console.error("Student Brain loading:", error);

        // Fallback to the original dashboard APIs
        try {
            const [mastery, events] = await Promise.all([
                apiRequest("/api/mastery"),
                apiRequest("/api/events")
            ]);

            document.getElementById("topic-count").textContent =
                Array.isArray(mastery) ? mastery.length : 0;

            document.getElementById("attempt-count").textContent =
                Array.isArray(events) ? events.length : 0;

            const list = document.getElementById("mastery-list");

            if (list) {
                list.innerHTML = Array.isArray(mastery) && mastery.length
                    ? mastery.map(item => `
                        <div class="mastery-item">
                            <strong>${escapeHTML(item.topic || "Topic")}</strong>
                            <span>${Number(item.accuracy || 0).toFixed(1)}% accuracy</span>
                        </div>
                    `).join("")
                    : "Complete a mock test to start building your learner profile.";
            }

        } catch (fallbackError) {
            console.error("Dashboard fallback:", fallbackError);
        }
    }
}
const refreshBrainButton = document.getElementById("refresh-brain");

if (refreshBrainButton) {
    refreshBrainButton.addEventListener("click", async () => {
        refreshBrainButton.disabled = true;
        refreshBrainButton.textContent = "Refreshing...";

        await loadDashboard();

        refreshBrainButton.disabled = false;
        refreshBrainButton.textContent = "↻ Refresh";

        showToast("Student Brain refreshed!");
    });
}

// ==================================================
// EXAM ARENA
// ==================================================

const loadQuizButton = document.getElementById("load-quiz");

if (loadQuizButton) {
    loadQuizButton.addEventListener("click", loadQuiz);
}

async function loadQuiz() {
    const area = document.getElementById("quiz-area");
    area.innerHTML = "Loading your questions...";

    try {
        const result = await runAgent("exam", {
            action: "questions",
            topic: document.getElementById("exam-topic").value.trim(),
            difficulty: document.getElementById("exam-difficulty").value,
            count: Number(document.getElementById("exam-count").value) || 5
        });

        currentQuestions = result.result.questions || [];

        if (!currentQuestions.length) {
            area.textContent = "No questions available.";
            return;
        }

        area.innerHTML = `
            <form id="quiz-form">
                <p class="muted">${escapeHTML(result.result.notice || "")}</p>
                ${currentQuestions.map((q, index) => `
                    <div class="question-card">
                        <p class="eyebrow">
                            ${escapeHTML(q.subject)} · ${escapeHTML(q.difficulty)}
                        </p>

                        <h3>Q${index + 1}. ${escapeHTML(q.question)}</h3>

                        ${q.options.map((option, optionIndex) => `
                            <label class="option">
                                <input type="radio"
                                    name="question-${q.id}"
                                    value="${optionIndex}"
                                    required>
                                ${escapeHTML(option)}
                            </label>
                        `).join("")}

                        <select id="conf-${q.id}" required>
                            <option value="">How sure are you?</option>
                            <option>Sure</option>
                            <option>Not sure</option>
                            <option>Guessing</option>
                        </select>
                    </div>
                `).join("")}

                <button type="submit" class="primary">Submit test</button>
            </form>
        `;

        document.getElementById("quiz-form").addEventListener(
            "submit",
            submitQuiz
        );

    } catch (error) {
        area.textContent = error.message;
    }
}

async function submitQuiz(event) {
    event.preventDefault();

    const answers = {};

    currentQuestions.forEach(q => {
        const selected = document.querySelector(
            `input[name="question-${q.id}"]:checked`
        );

        if (selected) answers[String(q.id)] = Number(selected.value);
    });

    const confidence = {};

    currentQuestions.forEach(q => {
        confidence[String(q.id)] = document.getElementById(`conf-${q.id}`).value;
    });

    const area = document.getElementById("quiz-area");
    area.innerHTML = "Evaluating your answers...";

    try {
        const result = await runAgent("exam", {
            action: "submit",
            answers,
            confidence
        });

        const exam = result.result;
        lastExamDetails = exam.details || [];

        area.innerHTML = `
            <div class="result-card">
                <h2>Test completed!</h2>
                <h1>${escapeHTML(exam.score)}/${escapeHTML(exam.total)}</h1>
                <h3>${escapeHTML(exam.percentage)}%</h3>
                <p>Your performance report</p>

                ${(exam.details || []).map((item, index) => `
                    <div class="question-result">
                        <h3>Question ${index + 1}</h3>
                        <p>${escapeHTML(item.question)}</p>
                        <p>${item.is_correct ? "✓ Correct" : "✗ Incorrect"}</p>

                        <p>
                            Correct answer:
                            ${escapeHTML(
                                currentQuestions[index]?.options?.[item.correct_answer] ?? "Unavailable"
                            )}
                        </p>

                        <p>${escapeHTML(item.explanation)}</p>
                    </div>
                `).join("")}

                <button class="primary" id="retry-quiz">
                    Try another test
                </button>
            </div>
        `;

        document.getElementById("retry-quiz").addEventListener(
            "click",
            loadQuiz
        );

        await loadDashboard();

    } catch (error) {
        area.textContent = error.message;
    }
}


// ==================================================
// GAP DETECTIVE
// ==================================================

const analyzeGapsButton = document.getElementById("analyze-gaps");

if (analyzeGapsButton) {
    analyzeGapsButton.addEventListener("click", async () => {
        const area = document.getElementById("gap-results");

        if (!lastExamDetails.length) {
            area.innerHTML = `
                <div class="gap-empty-card">
                    <div class="gap-empty-icon">📝</div>
                    <h3>Take a mock test first</h3>
                    <p>Gap Detective uses your answers as evidence to identify learning gaps.</p>
                    <button class="primary" id="gap-go-exam">
                        Go to Exam Arena
                    </button>
                </div>
            `;

            document.getElementById("gap-go-exam").addEventListener(
                "click",
                () => openPage("exam")
            );

            return;
        }

        area.innerHTML = `
            <div class="gap-loading">
                <div class="gap-loading-icon">🔍</div>
                <h3>Investigating your learning patterns...</h3>
                <p>Examining your answers, strengths and possible misconceptions.</p>
            </div>
        `;

        try {
            const result = await runAgent("gap", {
                details: lastExamDetails
            });

            renderGapReport(result.result);

        } catch (error) {
            area.textContent = error.message;
        }
    });
}


// ==================================================
// CONCEPT MASTER - PROGRESS
// ==================================================

function setConceptStage(activeStage) {
    for (let i = 1; i <= 4; i++) {
        const stage = document.getElementById(`stage-${i}`);
        if (!stage) continue;

        stage.classList.toggle("active", i <= activeStage);
        stage.classList.toggle("completed", i < activeStage);
    }
}


// ==================================================
// CONCEPT MASTER - RESET
// ==================================================

function resetConcept() {
    conceptSession = {
        topic: "",
        assessmentQuestion: "",
        applicationQuestion: ""
    };

    document.getElementById("concept-topic").value = "";
    document.getElementById("student-explanation").value = "";
    document.getElementById("concept-result").innerHTML = "";
    document.getElementById("concept-assessment").innerHTML = "";
    document.getElementById("concept-application").innerHTML = "";
    document.getElementById("reset-concept").hidden = true;

    setConceptStage(1);
}

const resetConceptButton = document.getElementById("reset-concept");

if (resetConceptButton) {
    resetConceptButton.addEventListener("click", resetConcept);
}


// ==================================================
// CONCEPT MASTER - TEACH TOPIC
// ==================================================

const teachTopicButton = document.getElementById("teach-topic");

if (teachTopicButton) {
    teachTopicButton.addEventListener("click", async () => {
        const topic = document.getElementById("concept-topic").value.trim();

        if (!topic) {
            showToast("Enter a topic first.");
            return;
        }

        conceptSession = {
            topic,
            assessmentQuestion: "",
            applicationQuestion: ""
        };

        document.getElementById("concept-result").innerHTML =
            "Preparing your lesson...";

        document.getElementById("concept-assessment").innerHTML = "";
        document.getElementById("concept-application").innerHTML = "";
        document.getElementById("reset-concept").hidden = false;

        setConceptStage(1);

        try {
            const result = await runAgent("concept", {
                topic,
                mode: "teach"
            });

            renderConceptLesson(result.result);

        } catch (error) {
            document.getElementById("concept-result").textContent =
                error.message;
        }
    });
}


// ==================================================
// CONCEPT MASTER - TEACH BACK
// ==================================================

const teachBackButton = document.getElementById("teach-back");

if (teachBackButton) {
    teachBackButton.addEventListener("click", async () => {
        const topic = document.getElementById("concept-topic").value.trim();
        const explanation = document.getElementById("student-explanation").value.trim();

        if (!topic || !explanation) {
            showToast("Enter a topic and your explanation.");
            return;
        }

        conceptSession.topic = topic;

        const area = document.getElementById("concept-result");
        const assessmentArea = document.getElementById("concept-assessment");
        const applicationArea = document.getElementById("concept-application");

        area.textContent = "Evaluating your explanation...";
        assessmentArea.innerHTML = "";
        applicationArea.innerHTML = "";

        setConceptStage(2);

        try {
            const result = await runAgent("concept", {
                topic,
                mode: "teach_back",
                student_explanation: explanation
            });

            const data = result.result;

            area.innerHTML =
                renderConceptFeedback(
                    "🧠 Your learning feedback",
                    data.feedback,
                    data.improvement_task
                ) + renderAIPoweredLabel(data.ai_powered);

            if (data.assessment_question && data.ai_powered) {
                conceptSession.assessmentQuestion = data.assessment_question;
                renderAssessmentQuestion(data.assessment_question);
                setConceptStage(3);
            } else {
                assessmentArea.innerHTML = `
                    <div class="result-card">
                        <p>An assessment question could not be generated. Please try again.</p>
                    </div>
                `;
            }

        } catch (error) {
            area.textContent = error.message;
        }
    });
}


// ==================================================
// CONCEPT MASTER - FIRST ASSESSMENT
// ==================================================

function renderAssessmentQuestion(question) {
    const area = document.getElementById("concept-assessment");

    area.innerHTML = `
        <div class="result-card concept-question-card">
            <span class="concept-stage-label">STAGE 3</span>
            <h3>✍️ Test your understanding</h3>
            <p class="concept-question">${formatText(question)}</p>

            <form id="assessment-form">
                <label>
                    Your answer
                    <textarea id="assessment-answer" rows="4"
                        placeholder="Write your answer here..." required></textarea>
                </label>

                <button type="submit" class="primary">Submit answer</button>
            </form>
        </div>
    `;

    document.getElementById("assessment-form").addEventListener(
        "submit",
        submitAssessmentAnswer
    );
}

async function submitAssessmentAnswer(event) {
    event.preventDefault();

    const answer = document.getElementById("assessment-answer").value.trim();

    if (!answer) {
        showToast("Write your answer first.");
        return;
    }

    const area = document.getElementById("concept-assessment");
    area.innerHTML = "Evaluating your answer...";

    try {
        const result = await runAgent("concept", {
            topic: conceptSession.topic,
            mode: "assess_answer",
            assessment_question: conceptSession.assessmentQuestion,
            student_answer: answer
        });

        const data = result.result;

        area.innerHTML =
            renderConceptFeedback("📝 Assessment feedback", data.feedback) +
            renderAIPoweredLabel(data.ai_powered);

        if (data.application_question && data.ai_powered) {
            conceptSession.applicationQuestion = data.application_question;
            renderApplicationQuestion(data.application_question);
            setConceptStage(4);
        } else {
            area.innerHTML += `
                <div class="result-card">
                    <p>We could not generate the application question. Please try again.</p>
                </div>
            `;
        }

    } catch (error) {
        area.textContent = error.message;
    }
}


// ==================================================
// CONCEPT MASTER - APPLICATION QUESTION
// ==================================================

function renderApplicationQuestion(question) {
    const area = document.getElementById("concept-application");

    area.innerHTML = `
        <div class="result-card concept-question-card">
            <span class="concept-stage-label">STAGE 4</span>
            <h3>🚀 Apply your knowledge</h3>
            <p class="concept-question">${formatText(question)}</p>

            <form id="application-form">
                <label>
                    Your application answer
                    <textarea id="application-answer" rows="4"
                        placeholder="Solve or explain your answer..." required></textarea>
                </label>

                <button type="submit" class="primary">
                    Verify my understanding
                </button>
            </form>
        </div>
    `;

    document.getElementById("application-form").addEventListener(
        "submit",
        submitApplicationAnswer
    );
}

async function submitApplicationAnswer(event) {
    event.preventDefault();

    const answer = document.getElementById("application-answer").value.trim();

    if (!answer) {
        showToast("Write your application answer first.");
        return;
    }

    const area = document.getElementById("concept-application");
    area.innerHTML = "Verifying your understanding...";

    try {
        const result = await runAgent("concept", {
            topic: conceptSession.topic,
            mode: "assess_application",
            application_question: conceptSession.applicationQuestion,
            student_answer: answer
        });

        const data = result.result;
        const mastered = data.mastery_verified === true;

        area.innerHTML = `
            <div class="result-card concept-final-result">
                <h2>
                    ${mastered ? "🎉 Concept mastered!" : "📚 More practice needed"}
                </h2>

                <div class="concept-score">
                    ${escapeHTML(data.score ?? "Unavailable")}
                    <span>/5</span>
                </div>

                <div class="concept-feedback">
                    ${formatText(data.feedback || "")}
                </div>

                <div class="concept-mastery-status ${mastered ? "mastery-success" : "mastery-pending"}">
                    <strong>Mastery status:</strong>
                    ${mastered ? "Verified by the current assessment" : "Not yet verified"}
                </div>

                ${data.next_step ? `<p>${formatText(data.next_step)}</p>` : ""}
                ${renderAIPoweredLabel(data.ai_powered)}
            </div>
        `;

        document.getElementById("reset-concept").hidden = false;

    } catch (error) {
        area.textContent = error.message;
    }
}


// ==================================================
// REVISION COACH - DATE HELPERS
// ==================================================

function getRevisionDateLabel(dateString) {
    if (!dateString) return "Date unavailable";

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const target = new Date(dateString + "T00:00:00");
    target.setHours(0, 0, 0, 0);

    const difference = Math.round(
        (target - today) / (1000 * 60 * 60 * 24)
    );

    if (difference < 0) return "Overdue";
    if (difference === 0) return "Due today";
    if (difference === 1) return "Tomorrow";

    return `In ${difference} days`;
}

function formatRevisionDate(dateString) {
    if (!dateString) return "Date unavailable";

    const date = new Date(dateString + "T00:00:00");

    return date.toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric"
    });
}


// ==================================================
// REVISION COACH - RENDER PLAN
// ==================================================

function renderRevisionPlan(plan) {
    const area = document.getElementById("revision-result");

    if (!plan || !Array.isArray(plan.schedule)) {
        area.innerHTML = `
            <div class="revision-empty">
                <h3>Unable to display revision plan</h3>
                <p>Please generate the plan again.</p>
            </div>
        `;
        return;
    }

    const sessions = plan.schedule;

    const completed = sessions.filter(
        session => session.status === "completed"
    ).length;

    const total = sessions.length;

    const progress = total
        ? Math.round((completed / total) * 100)
        : 0;

    area.innerHTML = `
        <div class="revision-dashboard">

            <div class="revision-plan-header">
                <div>
                    <span class="revision-eyebrow">
                        YOUR PERSONAL REVISION PLAN
                    </span>

                    <h2>${escapeHTML(plan.topic)}</h2>

                    <p>
                        ${escapeHTML(
                            plan.overall_feedback ||
                            "Your revision journey starts here."
                        )}
                    </p>
                </div>

                <span class="revision-ai-label">
                    ${plan.ai_powered ? "✦ AI Powered" : "Standard Plan"}
                </span>
            </div>

            <div class="revision-strategy">
                <h3>Revision Strategy</h3>

                <p>
                    ${escapeHTML(
                        plan.revision_strategy ||
                        "Follow each session and test your recall."
                    )}
                </p>

                ${plan.recommendation ? `
                    <div class="revision-recommendation">
                        <strong>Coach's Recommendation</strong>
                        <p>${escapeHTML(plan.recommendation)}</p>
                    </div>
                ` : ""}
            </div>

            <div class="revision-progress-card">
                <div class="revision-progress-top">
                    <div>
                        <span>Overall Progress</span>
                        <h3>${completed} of ${total} sessions completed</h3>
                    </div>

                    <strong>${progress}%</strong>
                </div>

                <div class="revision-progress-track">
                    <div class="revision-progress-fill"
                        style="width:${progress}%"></div>
                </div>
            </div>

            <div class="revision-section-heading">
                <div>
                    <h3>Your Revision Timeline</h3>
                    <p>Small revision sessions, stronger long-term memory.</p>
                </div>
            </div>

            <div class="revision-session-list">
                ${sessions.map((session, index) => {

                    const isCompleted = session.status === "completed";

                    const dateLabel = getRevisionDateLabel(
                        session.scheduled_date
                    );

                    const statusClass = isCompleted
                        ? "completed"
                        : dateLabel === "Overdue"
                        ? "overdue"
                        : "pending";

                    return `
                        <div class="revision-session-card ${statusClass}">

                            <div class="revision-session-number">
                                ${isCompleted ? "✓" : index + 1}
                            </div>

                            <div class="revision-session-content">

                                <div class="revision-session-top">
                                    <div>
                                        <span class="revision-session-day">
                                            REVISION ${index + 1}
                                        </span>

                                        <h4>
                                            ${escapeHTML(
                                                session.activity_type ||
                                                "Revision Session"
                                            )}
                                        </h4>
                                    </div>

                                    <span class="revision-status ${statusClass}">
                                        ${isCompleted ? "Completed" : dateLabel}
                                    </span>
                                </div>

                                <p class="revision-task">
                                    ${escapeHTML(session.task)}
                                </p>

                                ${session.objective ? `
                                    <div class="revision-objective">
                                        <strong>Goal:</strong>
                                        ${escapeHTML(session.objective)}
                                    </div>
                                ` : ""}

                                ${session.recall_question ? `
                                    <div class="revision-recall">
                                        <strong>Think about:</strong>
                                        <p>${escapeHTML(session.recall_question)}</p>
                                    </div>
                                ` : ""}

                                <div class="revision-session-meta">
                                    <span>📅 ${formatRevisionDate(session.scheduled_date)}</span>
                                    <span>⏱ ${session.duration_minutes || 15} minutes</span>

                                    ${isCompleted ? `
                                        <span>🎯 Accuracy: ${session.accuracy}%</span>
                                    ` : ""}
                                </div>

                                ${isCompleted ? `
                                    <div class="revision-completed-note">
                                        ✓ This session is completed.
                                    </div>
                                ` : `
                                    <button class="revision-complete-btn"
                                        data-session-id="${escapeHTML(session.id)}"
                                        data-plan-id="${escapeHTML(plan.id)}">
                                        Mark Session Complete →
                                    </button>
                                `}
                            </div>
                        </div>
                    `;
                }).join("")}
            </div>

            <div class="revision-history-section">
                <h3>Previous Revision Plans</h3>
                <div id="revision-history">Loading revision history...</div>
            </div>
        </div>
    `;

    loadRevisionHistory();
}


// ==================================================
// REVISION COACH - HISTORY
// ==================================================

async function loadRevisionHistory() {
    const historyArea = document.getElementById("revision-history");

    if (!historyArea) return;

    try {
        const plans = await apiRequest("/api/revisions");

        if (!plans.length) {
            historyArea.innerHTML = `
                <p class="revision-history-empty">
                    Your previous plans will appear here.
                </p>
            `;
            return;
        }

        historyArea.innerHTML = plans.map(plan => {

            const completed = plan.schedule.filter(
                session => session.status === "completed"
            ).length;

            return `
                <button class="revision-history-item"
                    data-history-plan="${escapeHTML(plan.id)}">
                    <span>
                        <strong>${escapeHTML(plan.topic)}</strong>
                        <small>
                            ${completed}/${plan.schedule.length} sessions completed
                        </small>
                    </span>
                    <span>View →</span>
                </button>
            `;

        }).join("");

    } catch (error) {
        historyArea.innerHTML = `
            <p class="revision-history-empty">
                Unable to load revision history.
            </p>
        `;
    }
}


// ==================================================
// REVISION COACH - LOAD SAVED PLAN
// ==================================================

async function loadSavedRevisionPlan(planId) {
    const plan = await apiRequest(
        `/api/revisions/${encodeURIComponent(planId)}`
    );

    renderRevisionPlan(plan);
}


// ==================================================
// REVISION COACH - COMPLETE SESSION
// ==================================================

async function completeRevisionSession(planId, sessionId) {

    const accuracyInput = prompt(
        "How accurately could you recall or solve this topic? Enter a score from 0 to 100."
    );

    if (accuracyInput === null) return;

    const accuracy = Number(accuracyInput);

    if (
        !Number.isInteger(accuracy) ||
        accuracy < 0 ||
        accuracy > 100
    ) {
        showToast("Please enter a whole number between 0 and 100.");
        return;
    }

    const feedback = prompt(
        "Any notes about this revision session? (Optional)"
    ) || "";

    try {
        const result = await apiRequest(
            `/api/revisions/${encodeURIComponent(planId)}/sessions/${encodeURIComponent(sessionId)}/complete`,
            {
                method: "POST",
                body: JSON.stringify({ accuracy, feedback })
            }
        );

        await loadSavedRevisionPlan(planId);

        showToast(result.adaptation || "Revision session completed!");

    } catch (error) {
        showToast(error.message || "Unable to complete session.");
    }
}


// ==================================================
// REVISION COACH - CLICK EVENTS
// ==================================================

const revisionResultArea = document.getElementById("revision-result");

if (revisionResultArea) {
    revisionResultArea.addEventListener("click", async event => {

        const completeButton = event.target.closest(
            ".revision-complete-btn"
        );

        if (completeButton) {
            const planId = completeButton.dataset.planId;
            const sessionId = completeButton.dataset.sessionId;

            if (!planId || !sessionId) {
                showToast("Session information is missing.");
                return;
            }

            await completeRevisionSession(planId, sessionId);
            return;
        }

        const historyButton = event.target.closest(
            ".revision-history-item"
        );

        if (historyButton) {
            const planId = historyButton.dataset.historyPlan;

            try {
                await loadSavedRevisionPlan(planId);
            } catch (error) {
                showToast("Unable to open this revision plan.");
            }
        }
    });
}


// ==================================================
// REVISION COACH - GENERATE PLAN
// ==================================================

const makeRevisionButton = document.getElementById("make-revision");

if (makeRevisionButton) {
    makeRevisionButton.addEventListener("click", async () => {

        const topic = document
            .getElementById("revision-topic")
            .value.trim();

        if (!topic) {
            showToast("Enter a topic to revise.");
            return;
        }

        const area = document.getElementById("revision-result");

        area.innerHTML = `
            <div class="revision-loading">
                <div class="revision-loader"></div>
                <h3>Creating your revision strategy...</h3>
                <p>Your Revision Coach is preparing your sessions.</p>
            </div>
        `;

        setLoading(makeRevisionButton, true, "Create revision schedule");

        try {
            const response = await runAgent("revision", { topic });

            const generatedPlan = response.result;
            const planId = generatedPlan.plan_id;

            if (!planId) {
                throw new Error(
                    "The plan was generated but its saved ID was not returned. Check the backend revision integration."
                );
            }

            await loadSavedRevisionPlan(planId);

            showToast("Your revision plan is ready!");

        } catch (error) {
            area.innerHTML = `
                <div class="revision-empty">
                    <h3>Something went wrong</h3>
                    <p>${escapeHTML(error.message)}</p>
                </div>
            `;
        } finally {
            setLoading(makeRevisionButton, false, "Create revision schedule");
        }
    });
}


// ==================================================
// DOUBT SOLVER - STRUCTURED EXPLANATION
// ==================================================

function renderDoubtSolver(data) {
    const area = document.getElementById("doubt-result");

    if (!area) return;

    const steps = Array.isArray(data.solution_steps)
        ? data.solution_steps
        : [];

    const isHint = data.mode === "hint";

    area.innerHTML = `
        <div class="result-card doubt-report">

            <div class="doubt-report-header">
                <span class="doubt-eyebrow">
                    YOUR PERSONAL DOUBT ASSISTANT
                </span>

                <h2>💡 Let's understand this</h2>

                <div class="doubt-tags">
                    ${data.detected_subject ? `
                        <span>${escapeHTML(data.detected_subject)}</span>
                    ` : ""}

                    ${data.detected_topic ? `
                        <span>${escapeHTML(data.detected_topic)}</span>
                    ` : ""}
                </div>
            </div>

            ${data.core_concept ? `
                <section class="doubt-concept">
                    <h3>🧠 Core Concept</h3>
                    <p>${formatText(data.core_concept)}</p>
                </section>
            ` : ""}

            ${data.understanding ? `
                <section class="doubt-understanding">
                    <h3>📖 Understanding the Question</h3>
                    <p>${formatText(data.understanding)}</p>
                </section>
            ` : ""}

            ${data.hint ? `
                <section class="doubt-hint">
                    <h3>💭 Hint</h3>
                    <p>${formatText(data.hint)}</p>
                </section>
            ` : ""}

            ${!isHint && steps.length ? `
                <section class="doubt-steps">
                    <h3>🪜 Step-by-Step Explanation</h3>

                    ${steps.map((step, index) => `
                        <article class="doubt-step">
                            <div class="doubt-step-number">
                                ${escapeHTML(step.step || index + 1)}
                            </div>

                            <div class="doubt-step-content">
                                <h4>
                                    ${escapeHTML(step.heading || `Step ${index + 1}`)}
                                </h4>

                                <p>${formatText(step.explanation || "")}</p>
                            </div>
                        </article>
                    `).join("")}
                </section>
            ` : ""}

            ${!isHint && data.final_answer ? `
                <section class="doubt-final-answer">
                    <h3>✅ Final Answer</h3>
                    <p>${formatText(data.final_answer)}</p>
                </section>
            ` : ""}

            ${data.common_mistake ? `
                <section class="doubt-mistake">
                    <h3>⚠️ Common Mistake</h3>
                    <p>${formatText(data.common_mistake)}</p>
                </section>
            ` : ""}

            ${data.possible_learning_gap ? `
                <section class="doubt-gap">
                    <h3>🔍 Possible Learning Gap</h3>
                    <p>${formatText(data.possible_learning_gap)}</p>
                </section>
            ` : ""}

            ${data.check_question ? `
                <section class="doubt-check">
                    <span>🎯 TEST YOUR UNDERSTANDING</span>
                    <h3>Can you solve this?</h3>
                    <p>${formatText(data.check_question)}</p>
                </section>
            ` : ""}

            ${renderAIPoweredLabel(data.ai_powered)}

        </div>
    `;
}


// Doubt Solver event

const solveDoubtButton = document.getElementById("solve-doubt");

if (solveDoubtButton) {
    solveDoubtButton.addEventListener("click", async () => {

        const doubt = document.getElementById("doubt-text").value.trim();

        if (!doubt) {
            showToast("Type your doubt first.");
            return;
        }

        const area = document.getElementById("doubt-result");

        area.innerHTML = `
            <div class="doubt-loading">
                <div class="doubt-loader"></div>
                <h3>Understanding your question...</h3>
                <p>Your Doubt Solver is preparing a clear explanation.</p>
            </div>
        `;

        setLoading(solveDoubtButton, true, "Help me solve it");

        try {
            const response = await runAgent("doubt", {
                doubt,
                mode: "explain"
            });

            renderDoubtSolver(response.result);

        } catch (error) {
            area.innerHTML = `
                <div class="result-card">
                    <h3>Unable to solve this doubt</h3>
                    <p>${escapeHTML(error.message)}</p>
                </div>
            `;
        } finally {
            setLoading(solveDoubtButton, false, "Help me solve it");
        }
    });
}


// ==================================================
// STUDY STRATEGIST - HELPER FUNCTIONS
// ==================================================

function formatStudyDuration(minutes) {
    const value = Number(minutes) || 0;

    if (value < 60) {
        return `${value} min`;
    }

    const hours = Math.floor(value / 60);
    const remainingMinutes = value % 60;

    return remainingMinutes
        ? `${hours} hr ${remainingMinutes} min`
        : `${hours} hr`;
}

function getStrategySessionColor(index) {
    const colors = [
        "strategy-purple",
        "strategy-blue",
        "strategy-pink",
        "strategy-green",
        "strategy-orange"
    ];

    return colors[index % colors.length];
}

function renderStrategyList(items) {
    if (!Array.isArray(items) || !items.length) return "";

    return items.map(item => `
        <li>${formatText(item)}</li>
    `).join("");
}


// ==================================================
// STUDY STRATEGIST - VISUAL RESULT RENDERER
// ==================================================

function renderStrategyResult(data) {
    const container = document.getElementById("strategy-result");

    if (!container) return;

    if (!data || typeof data !== "object") {
        container.innerHTML = `
            <div class="result-card">
                <h3>Unable to display your study plan</h3>
                <p>Please generate your plan again.</p>
            </div>
        `;
        return;
    }

    const schedule = Array.isArray(data.schedule)
        ? data.schedule
        : [];

    const priorityTopics = Array.isArray(data.priority_topics)
        ? data.priority_topics
        : [];

    const studyTips = Array.isArray(data.study_tips)
        ? data.study_tips
        : [];

    const totalMinutes = Number(
        data.total_study_minutes ||
        schedule.reduce((sum, session) => {
            return sum + Number(session.minutes || session.duration_minutes || 0);
        }, 0)
    );

    const availableMinutes = Number(data.available_hours || 0) * 60;

    const progress = availableMinutes > 0
        ? Math.min(100, Math.round((totalMinutes / availableMinutes) * 100))
        : 0;

    if (!schedule.length) {
        container.innerHTML = `
            <div class="result-card">
                <h3>No study sessions were returned</h3>
                <p>Please try generating the plan again.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="strategy-dashboard">

            <!-- HEADER -->

            <div class="strategy-result-header">
                <div>
                    <span class="strategy-eyebrow">
                        YOUR PERSONAL STUDY BLUEPRINT
                    </span>

                    <h2>✨ Your Study Plan</h2>

                    <p>
                        A focused plan built around your subjects,
                        topics and available study time.
                    </p>
                </div>

                <span class="strategy-ai-label">
                    ${data.ai_powered ? "✦ AI Powered" : "Standard Plan"}
                </span>
            </div>


            <!-- DAILY GOAL -->

            <section class="strategy-goal-card">
                <div class="strategy-goal-icon">🎯</div>

                <div>
                    <span>TODAY'S LEARNING GOAL</span>
                    <h3>${formatText(data.daily_goal || "Make steady progress on your selected topics.")}</h3>
                </div>
            </section>


            <!-- OVERVIEW -->

            <div class="strategy-overview-grid">

                <div class="strategy-stat-card">
                    <span>Available time</span>
                    <strong>${escapeHTML(data.available_hours || 0)}</strong>
                    <small>Hours per day</small>
                </div>

                <div class="strategy-stat-card">
                    <span>Study duration</span>
                    <strong>${formatStudyDuration(totalMinutes)}</strong>
                    <small>Total planned study</small>
                </div>

                <div class="strategy-stat-card">
                    <span>Study sessions</span>
                    <strong>${schedule.length}</strong>
                    <small>Focused sessions</small>
                </div>

            </div>


            <!-- TIME ALLOCATION -->

            <section class="strategy-allocation-card">
                <div class="strategy-section-heading">
                    <div>
                        <h3>⏱ Time Allocation</h3>
                        <p>How your available time is being used.</p>
                    </div>

                    <strong>${progress}%</strong>
                </div>

                <div class="strategy-progress-track">
                    <div class="strategy-progress-fill"
                        style="width:${progress}%"></div>
                </div>

                <div class="strategy-progress-caption">
                    <span>${formatStudyDuration(totalMinutes)} planned</span>
                    <span>${formatStudyDuration(Math.max(0, availableMinutes - totalMinutes))} remaining</span>
                </div>
            </section>


            <!-- PRIORITY TOPICS -->

            ${priorityTopics.length ? `
                <section class="strategy-priority-card">
                    <div class="strategy-section-heading">
                        <div>
                            <h3>📌 Priority Topics</h3>
                            <p>Topics your plan will focus on.</p>
                        </div>
                    </div>

                    <div class="strategy-topic-list">
                        ${priorityTopics.map(topic => `
                            <span class="strategy-topic-chip">
                                ${escapeHTML(topic)}
                            </span>
                        `).join("")}
                    </div>
                </section>
            ` : ""}


            <!-- STUDY TIMELINE -->

            <section class="strategy-timeline-section">

                <div class="strategy-section-heading">
                    <div>
                        <h3>📚 Your Study Schedule</h3>
                        <p>Follow each session at a comfortable pace.</p>
                    </div>
                </div>

                <div class="strategy-session-list">

                    ${schedule.map((session, index) => {

                        const color = getStrategySessionColor(index);

                        const duration = Number(
                            session.minutes ||
                            session.duration_minutes ||
                            0
                        );

                        const activity = session.activity ||
                            session.activity_type ||
                            "Study Session";

                        const topic = session.topic ||
                            session.topics ||
                            "Selected topics";

                        const time = session.time ||
                            `Session ${index + 1}`;

                        const reason = session.reason ||
                            session.objective ||
                            session.description ||
                            "";

                        return `
                            <article class="strategy-session ${color}">

                                <div class="strategy-session-number">
                                    ${String(index + 1).padStart(2, "0")}
                                </div>

                                <div class="strategy-session-content">

                                    <div class="strategy-session-top">
                                        <span class="strategy-session-time">
                                            🕒 ${escapeHTML(time)}
                                        </span>

                                        <span class="strategy-session-duration">
                                            ${formatStudyDuration(duration)}
                                        </span>
                                    </div>

                                    <h4>${escapeHTML(activity)}</h4>

                                    <div class="strategy-session-topic">
                                        📖 ${formatText(topic)}
                                    </div>

                                    ${reason ? `
                                        <p class="strategy-session-reason">
                                            ${formatText(reason)}
                                        </p>
                                    ` : ""}

                                </div>

                            </article>
                        `;
                    }).join("")}

                </div>
            </section>


            <!-- STUDY TIPS -->

            ${studyTips.length ? `
                <section class="strategy-tips-card">
                    <h3>💡 Your Study Tips</h3>

                    <ul>
                        ${renderStrategyList(studyTips)}
                    </ul>
                </section>
            ` : ""}


            <!-- EXAM STRATEGY -->

            ${data.exam_strategy ? `
                <section class="strategy-exam-card">
                    <h3>🏆 Exam Preparation Strategy</h3>
                    <p>${formatText(data.exam_strategy)}</p>
                </section>
            ` : ""}


            <!-- FOOTER -->

            <div class="strategy-footer">
                <span>🌱 Consistency matters more than perfection.</span>
                <span>${data.ai_powered ? "Generated with AI" : "Generated using the built-in study planner"}</span>
            </div>

        </div>
    `;
}


// ==================================================
// STUDY STRATEGIST - GENERATE PLAN
// ==================================================

const makePlanButton = document.getElementById("make-plan");

if (makePlanButton) {
    makePlanButton.addEventListener("click", async () => {

        const hours = Number(
            document.getElementById("study-hours").value || 3
        );

        const subjects = document.getElementById("study-subjects")
            .value.split(/[,;\n]/)
            .map(item => item.trim())
            .filter(Boolean);

        const topics = document.getElementById("study-topics")
            .value.split(/[,;\n]/)
            .map(item => item.trim())
            .filter(Boolean);

        const weakTopics = document.getElementById("study-weak-topics")
            .value.split(/[,;\n]/)
            .map(item => item.trim())
            .filter(Boolean);

        const examDate = document.getElementById("study-exam-date").value;

        if (hours < 1 || hours > 12) {
            showToast("Please enter study hours between 1 and 12.");
            return;
        }

        if (subjects.length === 0 && topics.length === 0) {
            showToast("Please enter at least one subject or topic.");
            return;
        }

        const area = document.getElementById("strategy-result");

        area.innerHTML = `
            <div class="strategy-loading">
                <div class="strategy-loader"></div>
                <h3>Designing your study plan...</h3>
                <p>Your Study Strategist is organising your topics and available time.</p>
            </div>
        `;

        try {
            setLoading(
                makePlanButton,
                true,
                "✨ Generate Study Plan"
            );

            const response = await runAgent("strategy", {
                hours,
                subjects,
                topics,
                weak_topics: weakTopics,
                exam_date: examDate || "Not specified"
            });

            renderStrategyResult(response.result);

            showToast("Your study plan is ready!");

        } catch (error) {
            console.error("Study Strategist error:", error);

            area.innerHTML = `
                <div class="result-card">
                    <h3>Unable to create your study plan</h3>
                    <p>${escapeHTML(error.message || "Please try again.")}</p>
                </div>
            `;

            showToast(error.message || "Unable to create study plan.");

        } finally {
            setLoading(
                makePlanButton,
                false,
                "✨ Generate Study Plan"
            );
        }
    });
}


// ==================================================
// START APPLICATION
// ==================================================

async function initializeApp() {

    await loadProfile();
    await loadDashboard();

    try {
        await apiRequest("/api/health");

        console.log(
            "GAPWISE AI backend connected successfully."
        );

    } catch (error) {
        console.error("Backend connection failed:", error);
        showToast("Backend connection failed.");
    }
}

initializeApp();