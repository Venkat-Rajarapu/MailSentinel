

(() => {
    "use strict";

    /* ======================================================
       1. UTILITIES & DOM HELPERS
    ====================================================== */

    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

    const RISK_LEVELS = ["low", "medium", "high", "critical"];
    const RISK_LABELS = { low: "Low", medium: "Medium", high: "High", critical: "Critical" };
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /** Build a DOM element safely (text is always inserted as text nodes). */
    function h(tag, props = {}, ...children) {
        const node = document.createElement(tag);

        for (const [key, value] of Object.entries(props || {})) {
            if (value === null || value === undefined || value === false) continue;
            if (key === "class") node.className = value;
            else if (key.startsWith("on") && typeof value === "function") {
                node.addEventListener(key.slice(2).toLowerCase(), value);
            } else node.setAttribute(key, value === true ? "" : String(value));
        }

        const append = (child) => {
            if (child === null || child === undefined || child === false) return;
            if (Array.isArray(child)) child.forEach(append);
            else if (child instanceof Node) node.appendChild(child);
            else node.appendChild(document.createTextNode(String(child)));
        };
        children.forEach(append);
        return node;
    }

    const icon = (name) => h("i", { "data-lucide": name, "aria-hidden": "true" });

    function refreshIcons() {
        if (window.lucide && typeof window.lucide.createIcons === "function") {
            window.lucide.createIcons();
        }
    }

    function clear(node) {
        while (node.firstChild) node.removeChild(node.firstChild);
    }

    function mount(node, ...children) {
        clear(node);
        children.forEach((child) => child && node.appendChild(child));
        refreshIcons();
    }

    const toNumber = (value) => {
        const n = Number(value);
        return Number.isFinite(n) ? n : null;
    };

    function fmtScore(value) {
        const n = toNumber(value);
        return n === null ? "–" : String(Math.round(n * 100) / 100);
    }

    /** SQLite CURRENT_TIMESTAMP is UTC ("YYYY-MM-DD HH:MM:SS"). */
    function parseDbDate(value) {
        if (!value) return null;
        const text = String(value);
        const iso = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(text) ? text.replace(" ", "T") + "Z" : text;
        const date = new Date(iso);
        return Number.isNaN(date.getTime()) ? null : date;
    }

    function fmtDate(value) {
        const date = parseDbDate(value);
        if (!date) return value ? String(value) : "–";
        return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
    }

    function fmtBytes(bytes) {
        if (bytes < 1024) return `${bytes} B`;
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
        return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
    }

    const riskKey = (level) => {
        const key = String(level || "").toLowerCase();
        return RISK_LEVELS.includes(key) ? key : "unknown";
    };

    const isSuspicious = (prediction) => /suspicious/i.test(String(prediction || ""));
    const isLegitimate = (prediction) => /legitimate/i.test(String(prediction || ""));

    function recordSubject(record) {
        if (record.subject && String(record.subject).trim()) return record.subject;
        return record.source === "eml" ? "(No subject)" : "Pasted email text";
    }

    function cssVar(name) {
        return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    }

    function setLoading(button, loading) {
        button.classList.toggle("is-loading", loading);
        button.disabled = loading;
        button.setAttribute("aria-busy", String(loading));
    }

    /* Shared small components */

    function predictionBadge(prediction) {
        const tone = isSuspicious(prediction) ? "danger" : isLegitimate(prediction) ? "success" : "neutral";
        return h("span", { class: "badge", "data-tone": tone }, prediction || "Unknown");
    }

    function riskBadge(level) {
        const key = riskKey(level);
        return h("span", { class: "badge", "data-level": key }, RISK_LABELS[key] || level || "Unknown");
    }

    function sourceTag(source) {
        const isEml = source === "eml";
        return h("span", { class: "source-tag", title: isEml ? "EML file upload" : "Pasted text" }, icon(isEml ? "file-text" : "type"), isEml ? "EML" : "Text");
    }

    function stateBox({ iconName, title, text, action, error = false }) {
        return h("div", { class: `state-box${error ? " is-error" : ""}` },
            icon(iconName),
            h("strong", {}, title),
            text ? h("p", {}, text) : null,
            action || null
        );
    }

    /* ======================================================
       2. API CLIENT
    ====================================================== */

    class ApiError extends Error {
        constructor(message, status = 0) {
            super(message);
            this.status = status;
        }
    }

    async function api(path, options = {}) {
        let response;
        try {
            response = await fetch(path, options);
        } catch (error) {
            throw new ApiError("Cannot reach the server. Check that the Flask app is running, then try again.");
        }

        let data = null;
        try {
            data = await response.json();
        } catch (error) {
            data = null;
        }

        if (!response.ok || (data && data.status === "error")) {
            throw new ApiError((data && data.message) || `The server returned an error (${response.status}).`, response.status);
        }
        if (data === null) throw new ApiError("The server sent an unreadable response.", response.status);
        return data;
    }

    const Api = {
        analyze: (emailText) => api("/api/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email_text: emailText })
        }),
        uploadEml: (file) => {
            const form = new FormData();
            form.append("file", file);
            return api("/api/upload-eml", { method: "POST", body: form });
        },
        history: () => api("/api/history"),
        record: (id) => api(`/api/history/${encodeURIComponent(id)}`),
        remove: (id) => api(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" })
    };

    /* ======================================================
       3. UI PRIMITIVES: TOASTS & CONFIRM DIALOG
    ====================================================== */

    const toastRegion = $("#toasts");

    function toast(type, title, message) {
        const iconName = type === "success" ? "circle-check" : type === "error" ? "circle-alert" : "info";
        const node = h("div", { class: "toast", "data-type": type, role: type === "error" ? "alert" : "status" },
            icon(iconName),
            h("div", { class: "toast-text" }, h("strong", {}, title), message ? h("span", {}, message) : null),
            h("button", { type: "button", class: "icon-btn", "aria-label": "Dismiss notification", onclick: () => dismiss() }, icon("x"))
        );

        let timer = null;
        function dismiss() {
            clearTimeout(timer);
            node.classList.add("is-leaving");
            setTimeout(() => node.remove(), 220);
        }

        toastRegion.appendChild(node);
        refreshIcons();
        timer = setTimeout(dismiss, type === "error" ? 7000 : 4200);
    }

    const confirmDialog = $("#confirmDialog");

    function confirmAction({ title, text, okLabel }) {
        return new Promise((resolve) => {
            $("#confirmTitle").textContent = title;
            $("#confirmText").textContent = text;
            $("#confirmOk span").textContent = okLabel;

            const done = () => {
                confirmDialog.removeEventListener("close", done);
                resolve(confirmDialog.returnValue === "ok");
            };
            confirmDialog.returnValue = "cancel";
            confirmDialog.addEventListener("close", done);
            confirmDialog.showModal();
            $("#confirmCancel").focus();
        });
    }

    $("#confirmOk").addEventListener("click", () => confirmDialog.close("ok"));
    $("#confirmCancel").addEventListener("click", () => confirmDialog.close("cancel"));

    function wireDialogDismiss(dialog) {
        dialog.addEventListener("click", (event) => {
            if (event.target === dialog) dialog.close();
        });
        $$("[data-close]", dialog).forEach((button) => button.addEventListener("click", () => dialog.close()));
    }
    wireDialogDismiss($("#detailDialog"));
    wireDialogDismiss(confirmDialog);

    /* ======================================================
       4. STATE
    ====================================================== */

    const state = {
        records: [],
        loaded: false,
        loading: false,
        error: null,
        filters: { query: "", prediction: "", risk: "", source: "" },
        sort: { key: "id", dir: "desc" },
        page: 1,
        pageSize: 10,
        detailCache: new Map(),
        overviewToken: 0
    };

    async function loadHistory({ quiet = false } = {}) {
        if (state.loading) return;
        state.loading = true;
        if (!quiet || !state.loaded) {
            state.error = null;
            renderHistory();
            renderRecent();
        }

        try {
            const data = await Api.history();
            state.records = Array.isArray(data.history) ? data.history : [];
            state.loaded = true;
            state.error = null;
            setApiStatus(true);
        } catch (error) {
            state.error = error.message;
            setApiStatus(false);
            if (quiet) toast("error", "Could not refresh history", error.message);
        } finally {
            state.loading = false;
            renderAll();
        }
    }

    function renderAll() {
        renderDashboard();
        renderHistory();
        renderNavCount();
        if (currentView === "overview") renderOverview();
    }

    function setApiStatus(ok) {
        const node = $("#apiStatus");
        node.dataset.state = ok ? "ok" : "error";
        $(".api-status-text", node).textContent = ok ? "API connected" : "API unreachable";
    }

    function renderNavCount() {
        const node = $("#navHistoryCount");
        node.hidden = !state.loaded;
        node.textContent = String(state.records.length);
    }

    /* ======================================================
       5. ROUTER & APP SHELL
    ====================================================== */

    const VIEWS = ["dashboard", "analyzer", "upload", "history", "overview", "about"];
    const app = $("#app");
    const sidebar = $("#sidebar");
    const scrim = $("#scrim");
    const menuBtn = $("#menuBtn");
    const mobileQuery = window.matchMedia("(max-width: 860px)");
    let currentView = null;

    function viewFromHash() {
        const name = window.location.hash.replace("#", "");
        return VIEWS.includes(name) ? name : "dashboard";
    }

    function showView(name, { focus = true } = {}) {
        if (name === currentView) return;
        currentView = name;

        $$(".view").forEach((section) => { section.hidden = section.id !== `view-${name}`; });
        $$(".nav-item").forEach((link) => {
            const active = link.dataset.view === name;
            link.classList.toggle("is-active", active);
            if (active) link.setAttribute("aria-current", "page");
            else link.removeAttribute("aria-current");
        });

        const title = $(`#view-${name}`).dataset.title;
        $("#pageTitle").textContent = title;
        $("#crumbCurrent").textContent = title;
        document.title = `${title} · MailSentinel`;

        closeMobileNav(false);
        window.scrollTo({ top: 0 });
        if (focus) $("#main").focus({ preventScroll: true });

        if (name === "dashboard") {
            Object.values(charts).forEach((chart) => chart && chart.resize());
        }
        if (name === "overview") renderOverview();
    }

    window.addEventListener("hashchange", () => showView(viewFromHash()));

    /* Sidebar: collapse (desktop) and drawer (mobile) */

    const COLLAPSE_KEY = "mailsentinel.sidebar.collapsed";

    function setCollapsed(collapsed, persist = true) {
        app.classList.toggle("is-collapsed", collapsed);
        const button = $("#sidebarCollapse");
        button.setAttribute("aria-pressed", String(collapsed));
        button.setAttribute("aria-label", collapsed ? "Expand sidebar" : "Collapse sidebar");
        button.dataset.tooltip = collapsed ? "Expand sidebar" : "Collapse sidebar";
        if (persist) {
            try { localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0"); } catch (error) { /* storage unavailable */ }
        }
    }

    $("#sidebarCollapse").addEventListener("click", () => setCollapsed(!app.classList.contains("is-collapsed")));

    function openMobileNav() {
        app.classList.add("nav-open");
        scrim.hidden = false;
        menuBtn.setAttribute("aria-expanded", "true");
        sidebar.inert = false;
        const first = $(".nav-item", sidebar);
        if (first) first.focus();
    }

    function closeMobileNav(returnFocus = true) {
        if (!app.classList.contains("nav-open") && !mobileQuery.matches) return;
        const wasOpen = app.classList.contains("nav-open");
        app.classList.remove("nav-open");
        scrim.hidden = true;
        menuBtn.setAttribute("aria-expanded", "false");
        syncSidebarInert();
        if (wasOpen && returnFocus) menuBtn.focus();
    }

    function syncSidebarInert() {
        sidebar.inert = mobileQuery.matches && !app.classList.contains("nav-open");
    }

    /* Tapping any nav item closes the drawer, even when it is the page already open */
    $$(".nav-item").forEach((link) => link.addEventListener("click", () => closeMobileNav(false)));

    menuBtn.addEventListener("click", openMobileNav);
    scrim.addEventListener("click", () => closeMobileNav());
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && app.classList.contains("nav-open")) closeMobileNav();
    });
    mobileQuery.addEventListener("change", () => {
        app.classList.remove("nav-open");
        scrim.hidden = true;
        menuBtn.setAttribute("aria-expanded", "false");
        syncSidebarInert();
    });

    /* Global search jumps to History with the query applied */
    $("#globalSearch").addEventListener("submit", (event) => {
        event.preventDefault();
        const query = $("#globalSearchInput").value.trim();
        $("#historySearch").value = query;
        state.filters.query = query;
        state.page = 1;
        renderHistory();
        window.location.hash = "history";
    });

    /* ======================================================
       6. ANALYSIS RENDERER (shared by analyzer, upload, details)
    ====================================================== */

    const SVG_NS = "http://www.w3.org/2000/svg";
    const COMPONENTS = [
        { key: "ml_score", label: "Machine learning model", max: 40, color: "var(--purple)", cls: "seg-ml" },
        { key: "url_score", label: "URL analysis", max: 35, color: "var(--cyan)", cls: "seg-url" },
        { key: "keyword_score", label: "Suspicious keywords", max: 25, color: "var(--primary)", cls: "seg-kw" }
    ];

    function buildGauge(components, score) {
        const radius = 84;
        const circumference = 2 * Math.PI * radius;

        const svg = document.createElementNS(SVG_NS, "svg");
        svg.setAttribute("viewBox", "0 0 200 200");
        svg.setAttribute("aria-hidden", "true");

        const makeCircle = (className) => {
            const circle = document.createElementNS(SVG_NS, "circle");
            circle.setAttribute("cx", "100");
            circle.setAttribute("cy", "100");
            circle.setAttribute("r", String(radius));
            circle.setAttribute("class", className);
            return circle;
        };
        svg.appendChild(makeCircle("track"));

        let start = 0;
        const segments = [];
        COMPONENTS.forEach((component) => {
            const value = Math.max(0, Math.min(100, toNumber(components[component.key]) || 0));
            const length = (value / 100) * circumference;
            const circle = makeCircle(`seg ${component.cls}`);
            circle.style.strokeDasharray = `0 ${circumference}`;
            circle.style.strokeDashoffset = String(-start);
            segments.push({ circle, length });
            svg.appendChild(circle);
            start += length;
        });

        requestAnimationFrame(() => requestAnimationFrame(() => {
            segments.forEach(({ circle, length }) => {
                circle.style.strokeDasharray = `${length} ${circumference - length}`;
            });
        }));

        return h("div", { class: "gauge", role: "img", "aria-label": `Overall risk score ${fmtScore(score)} out of 100` },
            svg,
            h("div", { class: "gauge-center" },
                h("span", { class: "gauge-score" }, fmtScore(score)),
                h("span", { class: "gauge-max" }, "out of 100")
            )
        );
    }

    function panel(title, ...content) {
        return h("section", { class: "panel" }, h("div", { class: "panel-head" }, h("h3", {}, title)), ...content);
    }

    function chipList(items, danger = false) {
        return h("ul", { class: "chips" }, items.map((item) => h("li", { class: `chip${danger ? " chip-danger" : ""}` }, item)));
    }

    function urlText(item) {
        return typeof item === "string" ? item : (item && (item.url || item.href)) || "";
    }

    function renderAnalysis(result, { historyId = null } = {}) {
        const ml = result.machine_learning || {};
        const risk = result.risk_assessment || {};
        const content = result.email_content_analysis || {};
        const stats = content.email_statistics || {};
        const addresses = (content.email_address_analysis || {}).extracted_email_addresses || [];
        const urlResults = (result.url_analysis || {}).results || [];
        const keywordAnalysis = result.keyword_analysis || content.keyword_analysis || {};
        const detected = keywordAnalysis.detected_keywords || risk.detected_keywords || [];
        const categories = keywordAnalysis.categories || {};
        const flaggedUrls = new Set(risk.suspicious_urls || []);
        const components = risk.component_scores || {};

        const suspicious = isSuspicious(ml.result || risk.ml_prediction);
        const tone = suspicious ? "danger" : "success";
        const decision = toNumber(ml.decision_score);

        const fragment = document.createDocumentFragment();

        /* Verdict */
        fragment.appendChild(h("section", { class: "verdict", "data-tone": tone, "aria-label": "Analysis verdict" },
            buildGauge(components, risk.risk_score),
            h("div", { class: "verdict-main" },
                h("div", { class: "verdict-top" },
                    h("h3", { class: "verdict-title", "data-tone": tone }, suspicious ? "Suspicious email detected" : "Classified as legitimate"),
                    riskBadge(risk.risk_level)
                ),
                h("p", { class: "verdict-sub" }, suspicious
                    ? "The classifier flagged this message as likely phishing. Review the evidence below before clicking links or replying."
                    : "The classifier found no phishing pattern in the text. Link and keyword findings can still raise the risk score below."),
                h("dl", { class: "verdict-meta" },
                    h("div", {}, h("dt", {}, "ML prediction"), h("dd", {}, ml.result || risk.ml_prediction || "Unknown")),
                    h("div", {}, h("dt", {}, "Decision score"), h("dd", {}, decision === null ? "–" : decision.toFixed(3))),
                    h("div", {}, h("dt", {}, "Overall risk score"), h("dd", {}, `${fmtScore(risk.risk_score)} / 100`)),
                    historyId ? h("div", {}, h("dt", {}, "Saved to history"), h("dd", {}, `Record #${historyId}`)) : null
                )
            )
        ));

        /* Component scores + explanations */
        const bars = COMPONENTS.map((component) => {
            const value = toNumber(components[component.key]) || 0;
            const fill = h("i", { style: `background:${component.color}` });
            requestAnimationFrame(() => requestAnimationFrame(() => {
                fill.style.width = `${Math.min(100, (value / component.max) * 100)}%`;
            }));
            return h("div", { class: "component" },
                h("div", { class: "component-head" },
                    h("span", {}, h("span", { class: "swatch", style: `background:${component.color}` }), component.label),
                    h("span", {}, `${fmtScore(value)} of ${component.max}`)
                ),
                h("div", { class: "bar", role: "img", "aria-label": `${component.label}: ${fmtScore(value)} of ${component.max}` }, fill)
            );
        });
        const explanations = risk.explanations || [];

        /* Email statistics */
        const statsPanel = panel("Email statistics",
            h("dl", { class: "mini-stats" },
                h("div", { class: "mini-stat" }, h("dt", {}, "Characters"), h("dd", {}, stats.character_count ?? "–")),
                h("div", { class: "mini-stat" }, h("dt", {}, "Words"), h("dd", {}, stats.word_count ?? "–")),
                h("div", { class: "mini-stat" }, h("dt", {}, "URLs found"), h("dd", {}, (result.url_analysis || {}).total_urls ?? urlResults.length)),
                h("div", { class: "mini-stat" }, h("dt", {}, "Contains HTML"), h("dd", {}, stats.contains_html === undefined ? "–" : stats.contains_html ? "Yes" : "No"))
            ),
            addresses.length
                ? h("div", { style: "margin-top:18px" }, h("h4", { class: "section-label" }, "Email addresses found"), chipList(addresses))
                : null
        );

        /* URLs */
        const urlPanel = panel("URL analysis",
            urlResults.length
                ? h("ul", { class: "url-list" }, urlResults.map((item) => {
                    const flagged = flaggedUrls.has(item.url);
                    return h("li", { class: `url-item${flagged ? " is-flagged" : ""}` },
                        h("div", { class: "url-head" },
                            h("span", { class: "url-text" }, item.url),
                            h("span", { class: "url-score" }, riskBadge(item.risk_level), h("b", {}, fmtScore(item.risk_score)))
                        ),
                        (item.indicators || []).length
                            ? h("ul", { class: "url-indicators" }, item.indicators.map((text) => h("li", {}, text)))
                            : null
                    );
                }))
                : h("p", { class: "empty-inline" }, "No URLs were found in this email.")
        );

        /* Keywords */
        const categoryNames = Object.keys(categories);
        const keywordPanel = panel("Detected keywords",
            detected.length
                ? (categoryNames.length
                    ? h("div", { class: "keyword-groups" }, categoryNames.map((name) =>
                        h("div", { class: "keyword-group" }, h("h4", {}, name), chipList(categories[name], true))))
                    : chipList(detected, true))
                : h("p", { class: "empty-inline" }, "No suspicious keywords were detected.")
        );

        fragment.appendChild(h("div", { class: "result-grid" },
            panel("Risk component scores",
                bars,
                explanations.length
                    ? h("ul", { class: "explain", "aria-label": "Risk explanations" }, explanations.map((text) => h("li", {}, icon("circle-check"), h("span", {}, text))))
                    : null
            ),
            statsPanel,
            h("div", { class: "span-2" }, urlPanel),
            h("div", { class: "span-2" }, keywordPanel)
        ));

        return fragment;
    }

    function errorAlert(title, message) {
        return h("div", { class: "alert alert-error", role: "alert" }, icon("circle-alert"), h("div", {}, h("strong", {}, title), h("p", {}, message)));
    }

    function loadingCard(title, text) {
        return h("section", { class: "panel loading-card", role: "status" },
            h("span", { class: "spinner", "aria-hidden": "true" }),
            h("div", {}, h("strong", {}, title), h("p", {}, text))
        );
    }

    /* ======================================================
       7. DASHBOARD & CHARTS
    ====================================================== */

    const charts = { classification: null, risk: null };

    function computeCounts(records) {
        const counts = { total: records.length, suspicious: 0, legitimate: 0, risk: { low: 0, medium: 0, high: 0, critical: 0 } };
        records.forEach((record) => {
            if (isSuspicious(record.ml_prediction)) counts.suspicious += 1;
            else if (isLegitimate(record.ml_prediction)) counts.legitimate += 1;
            const key = riskKey(record.overall_risk_level);
            if (key !== "unknown") counts.risk[key] += 1;
        });
        return counts;
    }

    function animateNumber(node, target) {
        const previous = Number(node.dataset.value);
        node.dataset.value = String(target);
        if (reducedMotion || !Number.isFinite(previous) && target === 0) {
            node.textContent = String(target);
            return;
        }
        const from = Number.isFinite(previous) ? previous : 0;
        if (from === target) { node.textContent = String(target); return; }
        const duration = 450;
        const startTime = performance.now();
        const tick = (now) => {
            const t = Math.min(1, (now - startTime) / duration);
            node.textContent = String(Math.round(from + (target - from) * (1 - Math.pow(1 - t, 3))));
            if (t < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
    }

    function pctNote(part, total) {
        return total ? `${Math.round((part / total) * 100)}% of all analyses` : "No analyses yet";
    }

    function renderStats(counts) {
        const stats = $("#statsGrid");
        const skeleton = !state.loaded && !state.error;
        $$(".stat", stats).forEach((card) => card.classList.toggle("is-skeleton", skeleton));
        if (!state.loaded) {
            if (state.error) {
                ["#statTotal", "#statSuspicious", "#statLegit", "#statCritical"].forEach((id) => { $(id).textContent = "–"; });
                $("#statTotalNote").textContent = "Could not load data";
            }
            return;
        }
        animateNumber($("#statTotal"), counts.total);
        animateNumber($("#statSuspicious"), counts.suspicious);
        animateNumber($("#statLegit"), counts.legitimate);
        animateNumber($("#statCritical"), counts.risk.critical);

        $("#statTotalNote").textContent = counts.total ? "Saved in the database" : "No analyses yet";
        $("#statSuspiciousNote").textContent = pctNote(counts.suspicious, counts.total);
        $("#statLegitNote").textContent = pctNote(counts.legitimate, counts.total);
        $("#statCriticalNote").textContent = pctNote(counts.risk.critical, counts.total);
    }

    function chartColors() {
        return {
            danger: cssVar("--danger"), success: cssVar("--success"),
            low: cssVar("--risk-low"), medium: cssVar("--risk-medium"), high: cssVar("--risk-high"), critical: cssVar("--risk-critical"),
            text: cssVar("--text-muted"), grid: cssVar("--border"), surface: cssVar("--surface"), tooltip: cssVar("--surface-3")
        };
    }

    function tooltipStyle(c) {
        return {
            backgroundColor: c.tooltip, titleColor: cssVar("--text"), bodyColor: cssVar("--text"),
            borderColor: cssVar("--border-strong"), borderWidth: 1, padding: 10, cornerRadius: 8, displayColors: true, boxPadding: 4
        };
    }

    function renderLegend(listNode, items) {
        mount(listNode, ...items.map((item) => h("li", {},
            h("span", { class: "swatch", style: `background:${item.color}` }),
            item.label, " ", h("strong", {}, String(item.value))
        )));
    }

    function renderCharts(counts) {
        const hasData = counts.total > 0;
        $("#classificationEmpty").hidden = hasData;
        $("#riskEmpty").hidden = hasData;

        const c = chartColors();
        const classificationData = [counts.suspicious, counts.legitimate];
        const riskData = RISK_LEVELS.map((key) => counts.risk[key]);

        renderLegend($("#classificationLegend"), [
            { label: "Suspicious", value: counts.suspicious, color: c.danger },
            { label: "Legitimate", value: counts.legitimate, color: c.success }
        ]);
        renderLegend($("#riskLegend"), RISK_LEVELS.map((key) => ({ label: RISK_LABELS[key], value: counts.risk[key], color: c[key] })));

        if (!window.Chart) {
            $("#classificationEmpty").hidden = false;
            $("#riskEmpty").hidden = false;
            $$("#classificationEmpty p, #riskEmpty p").forEach((p) => { p.textContent = "Charts could not load. Check your internet connection."; });
            return;
        }

        Chart.defaults.font.family = cssVar("--font-body");
        Chart.defaults.color = c.text;

        if (!charts.classification) {
            charts.classification = new Chart($("#classificationChart"), {
                type: "doughnut",
                data: {
                    labels: ["Suspicious", "Legitimate"],
                    datasets: [{ data: classificationData, backgroundColor: [c.danger, c.success], borderColor: c.surface, borderWidth: 3, hoverOffset: 6 }]
                },
                options: {
                    responsive: true, maintainAspectRatio: false, cutout: "68%",
                    animation: reducedMotion ? false : { duration: 600 },
                    plugins: { legend: { display: false }, tooltip: tooltipStyle(c) }
                }
            });
        } else {
            charts.classification.data.datasets[0].data = classificationData;
            charts.classification.update();
        }

        if (!charts.risk) {
            charts.risk = new Chart($("#riskChart"), {
                type: "bar",
                data: {
                    labels: RISK_LEVELS.map((key) => RISK_LABELS[key]),
                    datasets: [{ label: "Emails", data: riskData, backgroundColor: RISK_LEVELS.map((key) => c[key]), borderRadius: 8, maxBarThickness: 56 }]
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    animation: reducedMotion ? false : { duration: 600 },
                    plugins: { legend: { display: false }, tooltip: tooltipStyle(c) },
                    scales: {
                        x: { grid: { display: false }, border: { color: c.grid } },
                        y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: c.grid }, border: { display: false } }
                    }
                }
            });
        } else {
            charts.risk.data.datasets[0].data = riskData;
            charts.risk.update();
        }
    }

    function renderRecent() {
        const body = $("#recentBody");

        if (!state.loaded && !state.error) {
            mount(body, ...Array.from({ length: 4 }, () => h("tr", {}, Array.from({ length: 6 }, () => h("td", {}, h("span", { class: "skeleton" }))))));
            return;
        }
        if (state.error && !state.loaded) {
            mount(body, h("tr", { class: "state-row" }, h("td", { colspan: 6 }, stateBox({
                iconName: "cloud-off", title: "Could not load recent analyses", text: state.error, error: true,
                action: h("button", { type: "button", class: "btn btn-ghost btn-sm", onclick: () => loadHistory() }, "Try again")
            }))));
            return;
        }
        if (!state.records.length) {
            mount(body, h("tr", { class: "state-row" }, h("td", { colspan: 6 }, stateBox({
                iconName: "inbox", title: "No analyses yet", text: "Analyze an email or upload an .eml file and it will appear here.",
                action: h("a", { class: "btn btn-primary btn-sm", href: "#analyzer" }, "Analyze an email")
            }))));
            return;
        }

        mount(body, ...state.records.slice(0, 6).map((record) => h("tr", {},
            h("td", { class: "subject", title: recordSubject(record) }, recordSubject(record)),
            h("td", {}, predictionBadge(record.ml_prediction)),
            h("td", { class: "num" }, fmtScore(record.overall_risk_score)),
            h("td", {}, riskBadge(record.overall_risk_level)),
            h("td", { class: "nowrap muted" }, fmtDate(record.created_at)),
            h("td", { class: "actions" }, h("button", { type: "button", class: "btn btn-ghost btn-sm", onclick: () => openDetails(record.id) }, "View details"))
        )));
    }

    function renderDashboard() {
        const counts = computeCounts(state.records);
        renderStats(counts);
        renderCharts(counts);
        renderRecent();
    }

    $("#dashRefresh").addEventListener("click", async (event) => {
        const button = event.currentTarget;
        setLoading(button, true);
        await loadHistory({ quiet: true });
        setLoading(button, false);
    });

    /* ======================================================
       8. EMAIL ANALYZER
    ====================================================== */

    const emailText = $("#emailText");
    const emailError = $("#emailError");
    const analyzeBtn = $("#analyzeBtn");
    const analysisResult = $("#analysisResult");

    function updateCounter() {
        const length = emailText.value.length;
        $("#emailCounter").textContent = `${length.toLocaleString()} character${length === 1 ? "" : "s"}`;
    }

    function setEmailError(message) {
        emailError.hidden = !message;
        emailError.textContent = message || "";
        emailText.setAttribute("aria-invalid", message ? "true" : "false");
    }

    emailText.addEventListener("input", () => {
        updateCounter();
        if (emailText.value.trim()) setEmailError("");
    });

    emailText.addEventListener("keydown", (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
            event.preventDefault();
            $("#analysisForm").requestSubmit();
        }
    });

    $("#clearBtn").addEventListener("click", () => {
        emailText.value = "";
        updateCounter();
        setEmailError("");
        clear(analysisResult);
        emailText.focus();
    });

    $("#analysisForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const text = emailText.value;

        if (!text.trim()) {
            setEmailError("Paste the email content before analyzing.");
            emailText.focus();
            return;
        }
        setEmailError("");
        setLoading(analyzeBtn, true);
        mount(analysisResult, loadingCard("Analyzing email", "Running the classifier, URL checks and keyword scan."));

        try {
            const result = await Api.analyze(text);
            mount(analysisResult, renderAnalysis(result, { historyId: result.history_id }));
            toast("success", "Analysis complete", `Saved to history as record #${result.history_id}.`);
            loadHistory({ quiet: true });
        } catch (error) {
            mount(analysisResult, errorAlert("Analysis failed", error.message));
            toast("error", "Analysis failed", error.message);
        } finally {
            setLoading(analyzeBtn, false);
        }
    });

    /* ======================================================
       9. EML UPLOAD
    ====================================================== */

    const dropzone = $("#dropzone");
    const fileInput = $("#emlFile");
    const uploadBtn = $("#uploadBtn");
    const uploadError = $("#uploadError");
    const uploadResult = $("#uploadResult");
    let selectedFile = null;

    function setUploadError(message) {
        uploadError.hidden = !message;
        uploadError.textContent = message || "";
    }

    function validateEml(file) {
        if (!file.name.toLowerCase().endsWith(".eml")) return "Only .eml files are supported. Export the message from your mail client as .eml.";
        if (file.size === 0) return "This file is empty. Choose a different .eml file.";
        return "";
    }

    function selectFile(file) {
        if (!file) return;
        const problem = validateEml(file);
        if (problem) {
            clearFile();
            setUploadError(problem);
            return;
        }
        selectedFile = file;
        setUploadError("");
        $("#fileName").textContent = file.name;
        $("#fileSize").textContent = fmtBytes(file.size);
        $("#fileChip").hidden = false;
        uploadBtn.disabled = false;
    }

    function clearFile() {
        selectedFile = null;
        fileInput.value = "";
        $("#fileChip").hidden = true;
        uploadBtn.disabled = true;
    }

    $("#browseBtn").addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => selectFile(fileInput.files[0]));
    $("#fileRemove").addEventListener("click", () => { clearFile(); setUploadError(""); $("#browseBtn").focus(); });

    ["dragenter", "dragover"].forEach((name) => dropzone.addEventListener(name, (event) => {
        event.preventDefault();
        dropzone.classList.add("is-over");
    }));
    ["dragleave", "drop"].forEach((name) => dropzone.addEventListener(name, (event) => {
        event.preventDefault();
        if (name === "dragleave" && dropzone.contains(event.relatedTarget)) return;
        dropzone.classList.remove("is-over");
    }));
    dropzone.addEventListener("drop", (event) => {
        const files = event.dataTransfer ? event.dataTransfer.files : [];
        if (files.length > 1) toast("info", "Multiple files dropped", "Only the first file will be analyzed.");
        selectFile(files[0]);
    });
    /* Dropping outside the zone must not make the browser navigate away from the app */
    ["dragover", "drop"].forEach((name) => window.addEventListener(name, (event) => {
        if (!dropzone.contains(event.target)) event.preventDefault();
    }));

    function renderParsedEmail(parsed, analysis) {
        const urls = (parsed.urls || parsed.extracted_urls
            || ((analysis.email_content_analysis || {}).url_analysis || {}).extracted_urls || []).map(urlText).filter(Boolean);
        const field = (label, value) => h("div", {}, h("dt", {}, label),
            value ? h("dd", {}, String(value)) : h("dd", { class: "muted" }, "Not available"));

        return panel("Parsed email",
            h("dl", { class: "kv" },
                field("Sender", parsed.sender),
                field("Receiver", parsed.receiver),
                field("Subject", parsed.subject),
                field("Date", parsed.date)
            ),
            h("div", { style: "margin-top:20px" },
                h("h4", { class: "section-label" }, `Extracted URLs (${urls.length})`),
                urls.length
                    ? h("ul", { class: "chips" }, urls.map((url) => h("li", { class: "chip" }, h("span", { class: "url-text" }, url))))
                    : h("p", { class: "empty-inline" }, "No URLs were extracted from this email.")
            )
        );
    }

    $("#uploadForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!selectedFile) {
            setUploadError("Choose an .eml file first.");
            return;
        }
        setUploadError("");
        setLoading(uploadBtn, true);
        mount(uploadResult, loadingCard("Uploading and analyzing", "Parsing headers and body, then running the full analysis."));

        try {
            const data = await Api.uploadEml(selectedFile);
            const analysis = data.analysis || {};
            const parsed = data.parsed_email || {};

            mount(uploadResult,
                h("div", { class: "alert alert-success", role: "status" }, icon("circle-check"),
                    h("div", {}, h("strong", {}, "Upload complete"), h("p", {}, data.message || "Email uploaded and analyzed successfully."))),
                renderParsedEmail(parsed, analysis),
                renderAnalysis(analysis, { historyId: analysis.history_id })
            );
            toast("success", "EML analyzed", `Saved to history as record #${analysis.history_id}.`);
            loadHistory({ quiet: true });
        } catch (error) {
            mount(uploadResult, errorAlert("Upload failed", error.message));
            toast("error", "Upload failed", error.message);
        } finally {
            setLoading(uploadBtn, false);
            uploadBtn.disabled = !selectedFile;
        }
    });

    /* ======================================================
       10. HISTORY TABLE
    ====================================================== */

    function filteredRecords() {
        const { query, prediction, risk, source } = state.filters;
        const q = query.toLowerCase().replace(/^#/, "");

        const rows = state.records.filter((record) => {
            if (prediction === "suspicious" && !isSuspicious(record.ml_prediction)) return false;
            if (prediction === "legitimate" && !isLegitimate(record.ml_prediction)) return false;
            if (risk && riskKey(record.overall_risk_level) !== risk) return false;
            if (source && record.source !== source) return false;
            if (q) {
                const haystack = [record.id, recordSubject(record), record.sender, record.receiver].join(" ").toLowerCase();
                if (!haystack.includes(q)) return false;
            }
            return true;
        });

        const { key, dir } = state.sort;
        const factor = dir === "asc" ? 1 : -1;
        rows.sort((a, b) => {
            let av = key === "subject" ? recordSubject(a) : a[key];
            let bv = key === "subject" ? recordSubject(b) : b[key];
            if (key === "created_at") { av = (parseDbDate(av) || 0).valueOf(); bv = (parseDbDate(bv) || 0).valueOf(); }
            if (key === "overall_risk_level") { av = RISK_LEVELS.indexOf(riskKey(av)); bv = RISK_LEVELS.indexOf(riskKey(bv)); }
            if (av === null || av === undefined) return 1;
            if (bv === null || bv === undefined) return -1;
            if (typeof av === "number" && typeof bv === "number") return (av - bv) * factor;
            return String(av).localeCompare(String(bv), undefined, { numeric: true, sensitivity: "base" }) * factor;
        });
        return rows;
    }

    function historyStateRow(content) {
        return h("tr", { class: "state-row" }, h("td", { colspan: 9 }, content));
    }

    function renderHistory() {
        const body = $("#historyBody");
        const pager = $("#pager");

        $$("#historyTable th[aria-sort]").forEach((th) => {
            const key = $(".sort", th).dataset.sort;
            th.setAttribute("aria-sort", key === state.sort.key ? (state.sort.dir === "asc" ? "ascending" : "descending") : "none");
        });

        if (!state.loaded && !state.error) {
            pager.hidden = true;
            mount(body, ...Array.from({ length: 6 }, () => h("tr", {}, Array.from({ length: 9 }, () => h("td", {}, h("span", { class: "skeleton" }))))));
            return;
        }
        if (state.error && !state.loaded) {
            pager.hidden = true;
            mount(body, historyStateRow(stateBox({
                iconName: "cloud-off", title: "Could not load history", text: state.error, error: true,
                action: h("button", { type: "button", class: "btn btn-ghost btn-sm", onclick: () => loadHistory() }, "Try again")
            })));
            return;
        }

        const rows = filteredRecords();

        if (!rows.length) {
            pager.hidden = true;
            const filtered = state.records.length > 0;
            mount(body, historyStateRow(filtered
                ? stateBox({
                    iconName: "search-x", title: "No records match your filters", text: "Try a different search term or reset the filters.",
                    action: h("button", { type: "button", class: "btn btn-ghost btn-sm", onclick: resetFilters }, "Reset filters")
                })
                : stateBox({
                    iconName: "inbox", title: "No analyses saved yet", text: "Analyze an email or upload an .eml file to start building history.",
                    action: h("a", { class: "btn btn-primary btn-sm", href: "#analyzer" }, "Analyze an email")
                })));
            return;
        }

        const pages = Math.max(1, Math.ceil(rows.length / state.pageSize));
        state.page = Math.min(Math.max(1, state.page), pages);
        const start = (state.page - 1) * state.pageSize;
        const pageRows = rows.slice(start, start + state.pageSize);

        mount(body, ...pageRows.map((record) => h("tr", {},
            h("td", { class: "nowrap muted" }, `#${record.id}`),
            h("td", { class: "subject", title: recordSubject(record) }, recordSubject(record)),
            h("td", {}, sourceTag(record.source)),
            h("td", {}, predictionBadge(record.ml_prediction)),
            h("td", { class: "num" }, fmtScore(record.url_risk_score)),
            h("td", { class: "num" }, fmtScore(record.overall_risk_score)),
            h("td", {}, riskBadge(record.overall_risk_level)),
            h("td", { class: "nowrap muted" }, fmtDate(record.created_at)),
            h("td", { class: "actions" },
                h("button", { type: "button", class: "icon-btn", "aria-label": `View details for record ${record.id}`, "data-tooltip": "View details", onclick: () => openDetails(record.id) }, icon("eye")),
                h("button", { type: "button", class: "icon-btn danger", "aria-label": `Delete record ${record.id}`, "data-tooltip": "Delete", onclick: () => deleteRecord(record) }, icon("trash-2"))
            )
        )));

        pager.hidden = false;
        const end = start + pageRows.length;
        const suffix = rows.length !== state.records.length ? ` (filtered from ${state.records.length})` : "";
        $("#pagerInfo").textContent = `Showing ${start + 1}–${end} of ${rows.length} record${rows.length === 1 ? "" : "s"}${suffix}`;
        $("#pageLabel").textContent = `Page ${state.page} of ${pages}`;
        $("#pagePrev").disabled = state.page <= 1;
        $("#pageNext").disabled = state.page >= pages;
    }

    function resetFilters() {
        state.filters = { query: "", prediction: "", risk: "", source: "" };
        state.page = 1;
        $("#historySearch").value = "";
        $("#globalSearchInput").value = "";
        $("#filterPrediction").value = "";
        $("#filterRisk").value = "";
        $("#filterSource").value = "";
        renderHistory();
    }

    let searchTimer = null;
    $("#historySearch").addEventListener("input", (event) => {
        clearTimeout(searchTimer);
        const value = event.target.value.trim();
        searchTimer = setTimeout(() => { state.filters.query = value; state.page = 1; renderHistory(); }, 150);
    });
    [["#filterPrediction", "prediction"], ["#filterRisk", "risk"], ["#filterSource", "source"]].forEach(([selector, key]) => {
        $(selector).addEventListener("change", (event) => { state.filters[key] = event.target.value; state.page = 1; renderHistory(); });
    });
    $("#filterReset").addEventListener("click", resetFilters);
    $("#pagePrev").addEventListener("click", () => { state.page -= 1; renderHistory(); });
    $("#pageNext").addEventListener("click", () => { state.page += 1; renderHistory(); });

    $$("#historyTable .sort").forEach((button) => button.addEventListener("click", () => {
        const key = button.dataset.sort;
        if (state.sort.key === key) state.sort.dir = state.sort.dir === "asc" ? "desc" : "asc";
        else state.sort = { key, dir: key === "subject" || key === "source" || key === "ml_prediction" ? "asc" : "desc" };
        state.page = 1;
        renderHistory();
    }));

    $("#historyRefresh").addEventListener("click", async (event) => {
        const button = event.currentTarget;
        setLoading(button, true);
        await loadHistory({ quiet: true });
        setLoading(button, false);
    });

    async function deleteRecord(record) {
        const confirmed = await confirmAction({
            title: "Delete this record?",
            text: `Record #${record.id} (${recordSubject(record)}) will be permanently removed from the analysis history. This cannot be undone.`,
            okLabel: "Delete record"
        });
        if (!confirmed) return;

        try {
            await Api.remove(record.id);
            state.records = state.records.filter((item) => item.id !== record.id);
            state.detailCache.delete(record.id);
            if ($("#detailDialog").open) $("#detailDialog").close();
            renderAll();
            toast("success", "Record deleted", `Record #${record.id} was removed.`);
        } catch (error) {
            toast("error", "Could not delete record", error.message);
            if (error.status === 404) loadHistory({ quiet: true });
        }
    }

    /* ======================================================
       11. RECORD DETAILS
    ====================================================== */

    const detailDialog = $("#detailDialog");
    let detailToken = 0;

    async function openDetails(id) {
        const token = ++detailToken;
        $("#detailTitle").textContent = `Analysis record #${id}`;
        mount($("#detailBody"), loadingCard("Loading record", "Fetching the saved analysis."));
        if (!detailDialog.open) detailDialog.showModal();

        try {
            const record = await fetchRecord(id);
            if (token !== detailToken) return;

            const field = (label, value) => h("div", {}, h("dt", {}, label),
                value ? h("dd", {}, String(value)) : h("dd", { class: "muted" }, "Not available"));

            mount($("#detailBody"),
                panel("Email details",
                    h("dl", { class: "kv" },
                        field("Subject", record.subject || recordSubject(record)),
                        field("Source", record.source === "eml" ? "EML file" : "Pasted text"),
                        field("Sender", record.sender),
                        field("Receiver", record.receiver),
                        field("Analyzed", fmtDate(record.created_at))
                    )
                ),
                renderAnalysis(record.analysis_result || {}, { historyId: record.id }),
                h("section", { class: "panel", style: "margin-top:20px" },
                    h("div", { class: "panel-head" }, h("h3", {}, "Email body")),
                    h("pre", { class: "email-body", tabindex: "0" }, record.email_body || "")
                )
            );
        } catch (error) {
            if (token !== detailToken) return;
            mount($("#detailBody"), errorAlert("Could not load this record", error.message));
            if (error.status === 404) loadHistory({ quiet: true });
        }
    }

    async function fetchRecord(id) {
        if (state.detailCache.has(id)) return state.detailCache.get(id);
        const data = await Api.record(id);
        state.detailCache.set(id, data.history);
        return data.history;
    }

    /* ======================================================
       12. SECURITY OVERVIEW
    ====================================================== */

    const KEYWORD_SAMPLE = 40;

    function renderOverview() {
        const records = state.records;
        const stats = $("#overviewStats");

        if (!state.loaded) {
            mount(stats, ...[0, 1, 2].map(() => h("article", { class: "stat is-skeleton" }, h("div", { class: "stat-body" }, h("p", { class: "stat-value" }, "0")))));
            mount($("#overviewKeywords"), state.error
                ? stateBox({ iconName: "cloud-off", title: "Could not load data", text: state.error, error: true })
                : h("span", { class: "skeleton" }));
            mount($("#overviewTop"));
            return;
        }

        const scores = records.map((r) => toNumber(r.overall_risk_score)).filter((n) => n !== null);
        const average = scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : null;
        const highest = scores.length ? Math.max(...scores) : null;
        const riskyLinks = records.filter((r) => (toNumber(r.url_risk_score) || 0) >= 25).length;

        const card = (tone, iconName, label, value, note) => h("article", { class: "stat", "data-tone": tone },
            h("span", { class: "stat-icon" }, icon(iconName)),
            h("div", { class: "stat-body" }, h("p", { class: "stat-label" }, label), h("p", { class: "stat-value" }, value), h("p", { class: "stat-note" }, note))
        );
        mount(stats,
            card("purple", "gauge", "Average risk score", average === null ? "–" : fmtScore(average), scores.length ? `Across ${scores.length} analyses` : "No analyses yet"),
            card("critical", "triangle-alert", "Highest risk score", highest === null ? "–" : fmtScore(highest), "Out of 100"),
            card("cyan", "link-2", "Emails with risky links", String(riskyLinks), "URL risk score of 25 or more")
        );

        /* Highest-risk emails */
        const top = records.filter((r) => toNumber(r.overall_risk_score) !== null)
            .sort((a, b) => b.overall_risk_score - a.overall_risk_score).slice(0, 5);
        mount($("#overviewTop"), top.length
            ? h("div", { class: "top-list" }, top.map((record) => h("button", { type: "button", class: "top-item", onclick: () => openDetails(record.id) },
                h("span", { style: "min-width:0" },
                    h("span", { class: "top-subject", style: "display:block" }, recordSubject(record)),
                    h("span", { class: "top-sub" }, `#${record.id} · ${fmtDate(record.created_at)}`)),
                riskBadge(record.overall_risk_level),
                h("span", { class: "top-score" }, fmtScore(record.overall_risk_score))
            )))
            : stateBox({ iconName: "inbox", title: "No analyses yet", text: "Highest-risk emails will be listed here." }));

        renderKeywordStats(records);
    }

    async function renderKeywordStats(records) {
        const token = ++state.overviewToken;
        const target = $("#overviewKeywords");
        const note = $("#ovKeywordNote");

        if (!records.length) {
            note.textContent = "";
            mount(target, stateBox({ iconName: "inbox", title: "No keyword data yet", text: "Keyword frequency appears after you analyze some emails." }));
            return;
        }

        const sample = records.slice(0, KEYWORD_SAMPLE);
        note.textContent = records.length > KEYWORD_SAMPLE
            ? `Based on the ${KEYWORD_SAMPLE} most recent of ${records.length} analyses.`
            : `Based on all ${records.length} analyses.`;
        mount(target, ...Array.from({ length: 4 }, () => h("p", {}, h("span", { class: "skeleton" }))));

        const counts = new Map();
        const queue = sample.map((r) => r.id);
        const worker = async () => {
            while (queue.length) {
                const id = queue.shift();
                try {
                    const record = await fetchRecord(id);
                    const words = ((record.analysis_result || {}).keyword_analysis || {}).detected_keywords || [];
                    new Set(words).forEach((word) => counts.set(word, (counts.get(word) || 0) + 1));
                } catch (error) { /* skip records that fail to load */ }
            }
        };
        await Promise.all([worker(), worker(), worker(), worker()]);
        if (token !== state.overviewToken) return;

        const ranked = Array.from(counts.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 8);
        if (!ranked.length) {
            mount(target, stateBox({ iconName: "search-x", title: "No suspicious keywords found", text: "None of the analyzed emails contained flagged keywords." }));
            return;
        }
        const max = ranked[0][1];
        mount(target, h("div", { class: "rank" }, ranked.map(([word, count]) => {
            const fill = h("i", { style: `background:${cssVar("--primary")}` });
            requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = `${(count / max) * 100}%`; }));
            return h("div", { class: "rank-item" },
                h("span", { class: "rank-name" }, word),
                h("span", { class: "rank-val" }, `${count} email${count === 1 ? "" : "s"}`),
                h("div", { class: "bar" }, fill));
        })));
    }

    $("#overviewRefresh").addEventListener("click", async (event) => {
        const button = event.currentTarget;
        setLoading(button, true);
        await loadHistory({ quiet: true });
        setLoading(button, false);
    });

    /* ======================================================
       INIT
    ====================================================== */

    function init() {
        try { setCollapsed(localStorage.getItem(COLLAPSE_KEY) === "1", false); } catch (error) { /* storage unavailable */ }
        syncSidebarInert();
        updateCounter();
        showView(viewFromHash(), { focus: false });
        refreshIcons();
        loadHistory();
    }

    init();
})();