
/* =========================================================
   GHOST PAPER
   COMPLETE FRONTEND JAVASCRIPT
   Backend: Flask - Port 5001
   ========================================================= */


/* =========================================================
   1. CONFIGURATION
   ========================================================= */

const BACKEND_URL =
    window.GHOST_PAPER_CONFIG?.backendUrl ||
    "http://127.0.0.1:5001";

const LOGIN_EMAIL = "Hackathaon@gmial.com";
const LOGIN_PASSWORD = "mvjce@123$";

const REQUIRED_APPROVALS = 3;
const TOTAL_TRUSTEES = 5;

let currentPaperId = null;


/* =========================================================
   2. DOM HELPERS
   ========================================================= */

function getElement(id) {
    return document.getElementById(id);
}

function getValue(id) {
    return getElement(id)?.value?.trim() || "";
}

function setText(id, value) {
    const element = getElement(id);
    if (element) element.textContent = value;
}

function setResult(id, message) {
    setText(id, message);
}

function setOutput(title, data) {
    const state = getElement("outputState");
    const box = getElement("outputBox");

    if (state) {
        state.textContent = title;
    }

    if (box) {
        box.textContent =
            typeof data === "string"
                ? data
                : JSON.stringify(data, null, 2);
    }
}


/* =========================================================
   3. API HELPER
   ========================================================= */

async function apiRequest(endpoint, options = {}) {

    const response = await fetch(
        `${BACKEND_URL}${endpoint}`,
        {
            ...options,
            headers: {
                ...(options.body
                    ? { "Content-Type": "application/json" }
                    : {}),
                ...options.headers
            },
            cache: "no-store"
        }
    );

    const text = await response.text();

    let data;

    try {
        data = text ? JSON.parse(text) : {};
    } catch {
        throw new Error(
            `Invalid server response. HTTP ${response.status}`
        );
    }

    if (!response.ok || data.ok === false) {
        throw new Error(
            data.error || `Server error: ${response.status}`
        );
    }

    return data;
}


/* =========================================================
   4. LOGIN
   ========================================================= */

function initializeLogin() {

    const loginScreen = getElement("loginScreen");
    const dashboard = getElement("dashboardApp");
    const loginForm = getElement("loginForm");

    if (dashboard) dashboard.style.display = "none";
    if (loginScreen) loginScreen.style.display = "flex";

    const toggle = getElement("togglePassword");
    const passwordInput = getElement("loginPassword");

    if (toggle && passwordInput) {

        toggle.addEventListener("click", () => {

            const visible =
                passwordInput.type === "password";

            passwordInput.type =
                visible ? "text" : "password";

            toggle.textContent =
                visible ? "Hide" : "Show";
        });
    }

    if (!loginForm) return;

    loginForm.addEventListener("submit", event => {

        event.preventDefault();

        const email = getValue("loginEmail");
        const password = passwordInput.value;

        const error = getElement("loginError");

        if (error) {
            error.textContent = "";
            error.style.display = "none";
        }

        if (
            email === LOGIN_EMAIL &&
            password === LOGIN_PASSWORD
        ) {

            sessionStorage.setItem(
                "ghostPaperLoggedIn",
                "true"
            );

            if (loginScreen) {
                loginScreen.style.display = "none";
            }

            if (dashboard) {
                dashboard.style.display = "flex";
            }

            initializeAfterLogin();

            showToast(
                "Login successful!",
                "success"
            );

            window.scrollTo(0, 0);

        } else {

            if (error) {
                error.textContent =
                    "Invalid email or password.";

                error.style.display = "block";
            }

            passwordInput.focus();
        }
    });
}


/* =========================================================
   5. INITIALIZE DASHBOARD
   ========================================================= */

function initializeDashboard() {

    const actions = [
        ["generateBtn", generatePaper],
        ["approveBtn", submitApproval],
        ["releaseBtn", secureRelease],
        ["leakBtn", analyzeLeak],
        ["generatePdfBtn", generatePDFs],
        ["verifyPdfBtn", verifyPDFs],
        ["refreshTop", refreshDashboard],
        ["auditBtn", loadAuditLog],
        ["clearOutput", clearOutput]
    ];

    actions.forEach(([id, callback]) => {

        const element = getElement(id);

        if (element) {
            element.addEventListener("click", callback);
        }
    });

    getElement("downloadQuestionBtn")
        ?.addEventListener("click", event => {
            event.preventDefault();
            downloadPaper("question");
        });

    getElement("downloadAnswerBtn")
        ?.addEventListener("click", event => {
            event.preventDefault();
            downloadPaper("answer");
        });
}


/* =========================================================
   6. AFTER LOGIN
   ========================================================= */

function initializeAfterLogin() {

    initializeDashboard();

    loadDashboardStatus();

    loadAuditLog();
}


/* =========================================================
   7. DASHBOARD STATUS
   ========================================================= */

async function loadDashboardStatus() {

    try {

        const data = await apiRequest("/api/status");

        setText(
            "statQuestions",
            Number(
                data.question_count ??
                data.total_questions ??
                3000
            ).toLocaleString()
        );

        setText(
            "statPapers",
            Number(
                data.generated_papers ??
                data.paper_count ??
                500
            ).toLocaleString()
        );

        const approvals = Number(
            data.trustee_approvals ?? 0
        );

        updateApprovalProgress(approvals);

    } catch (error) {

        console.error("Status error:", error);

        // Display the declared dataset values.
        setText("statQuestions", "3,000");
        setText("statPapers", "500");
    }
}


async function refreshDashboard() {

    await loadDashboardStatus();

    await loadAuditLog();

    showToast(
        "Dashboard refreshed.",
        "success"
    );
}


/* =========================================================
   8. GENERATE QUESTION PAPER
   ========================================================= */

async function generatePaper() {

    const paperId = getValue("paperId");

    if (!paperId) {

        setResult(
            "generationResult",
            "Enter a paper reference ID."
        );

        return;
    }

    setResult(
        "generationResult",
        "Generating 90-question paper..."
    );

    try {

        const data = await apiRequest(
            "/api/generate",
            {
                method: "POST",

                body: JSON.stringify({
                    paper_id: paperId
                })
            }
        );

        currentPaperId =
            data.paper_id || paperId;

        const count =
            data.count ??
            data.question_count ??
            90;

        setResult(
            "generationResult",
            `Paper generated successfully! ${count} questions.`
        );

        setOutput(
            "Question paper generated successfully.",
            data
        );

        showToast(
            "Question paper generated!",
            "success"
        );

        await loadDashboardStatus();

        await loadAuditLog();

    } catch (error) {

        console.error(error);

        setResult(
            "generationResult",
            `Generation failed: ${error.message}`
        );

        setOutput(
            "Paper generation failed.",
            { error: error.message }
        );

        showToast(
            error.message,
            "error"
        );
    }
}


/* =========================================================
   9. TRUSTEE APPROVAL
   ========================================================= */

async function submitApproval() {

    const trusteeId = getValue("trusteeId");

    const password = getValue("trusteePassword");

    if (!trusteeId || !password) {

        setResult(
            "trusteeResult",
            "Select a trustee and enter the password."
        );

        showToast(
            "Enter trustee credentials.",
            "error"
        );

        return;
    }

    if (!["T1", "T2", "T3", "T4", "T5"].includes(trusteeId)) {

        showToast(
            "Invalid trustee ID.",
            "error"
        );

        return;
    }

    try {

        const data = await apiRequest(
            "/api/approve",
            {
                method: "POST",

                body: JSON.stringify({
                    trustee_id: trusteeId,
                    password: password
                })
            }
        );

        const count = Number(
            data.approval_count ??
            data.trustee_approvals ??
            0
        );

        updateApprovalProgress(count);

        getElement("trusteePassword").value = "";

        setResult(
            "trusteeResult",
            data.message ||
            `Trustee ${trusteeId} approval recorded.`
        );

        setOutput(
            "Trustee approval successful.",
            data
        );

        showToast(
            `Trustee ${trusteeId} approved.`,
            "success"
        );

        await loadDashboardStatus();

        await loadAuditLog();

    } catch (error) {

        console.error(error);

        setResult(
            "trusteeResult",
            `Approval failed: ${error.message}`
        );

        showToast(
            error.message,
            "error"
        );
    }
}


/* =========================================================
   10. APPROVAL PROGRESS
   ========================================================= */

function updateApprovalProgress(count) {

    count = Math.max(
        0,
        Math.min(Number(count) || 0, TOTAL_TRUSTEES)
    );

    setText("statApprovals", count);

    setText(
        "approvalText",
        `${count} / ${REQUIRED_APPROVALS} required`
    );

    const bar = getElement("approvalBar");

    if (bar) {

        bar.style.width =
            `${Math.min(
                count / REQUIRED_APPROVALS * 100,
                100
            )}%`;
    }
}


/* =========================================================
   11. SECURE PAPER RELEASE
   ========================================================= */

async function secureRelease() {

    const centreId = Number(
        getValue("centreId")
    );

    const centrePassword =
        getValue("centrePassword");

    const paperId =
        currentPaperId || getValue("paperId");

    // Centre IDs must be numeric.
    // Valid range: 101 to 600.

    if (
        !Number.isInteger(centreId) ||
        centreId < 101 ||
        centreId > 600
    ) {

        setResult(
            "releaseResult",
            "Enter a valid numeric centre ID (101–600)."
        );

        showToast(
            "Invalid centre ID.",
            "error"
        );

        return;
    }

    if (!centrePassword) {

        showToast(
            "Enter centre password.",
            "error"
        );

        return;
    }

    if (!paperId) {

        showToast(
            "Generate a paper first.",
            "error"
        );

        return;
    }

    setResult(
        "releaseResult",
        "Verifying centre credentials..."
    );

    try {

        const data = await apiRequest(
            "/api/release",
            {
                method: "POST",

                body: JSON.stringify({
                    paper_id: paperId,
                    centre_id: centreId,
                    centre_password: centrePassword
                })
            }
        );

        setResult(
            "releaseResult",
            "Secure paper release authorized."
        );

        setOutput(
            "Secure release successful.",
            data
        );

        showToast(
            "Paper securely released!",
            "success"
        );

        await loadAuditLog();

    } catch (error) {

        console.error(error);

        setResult(
            "releaseResult",
            `Release failed: ${error.message}`
        );

        setOutput(
            "Secure release failed.",
            { error: error.message }
        );

        showToast(
            error.message,
            "error"
        );
    }
}


/* =========================================================
   12. LEAK DETECTION
   ========================================================= */

async function analyzeLeak() {

    const text = getValue("leakText");

    if (!text) {

        showToast(
            "Enter suspected leaked questions.",
            "error"
        );

        return;
    }

    try {

        const data = await apiRequest(
            "/api/leak-check",
            {
                method: "POST",

                body: JSON.stringify({
                    text: text
                })
            }
        );

        displayLeakResults(data);

        setOutput(
            "Leak analysis completed.",
            data
        );

        showToast(
            "Leak analysis completed.",
            "success"
        );

    } catch (error) {

        console.error(error);

        showToast(
            error.message,
            "error"
        );

    }
}


/* =========================================================
   13. DISPLAY LEAK RESULTS
   ========================================================= */

function displayLeakResults(data) {

    const container = getElement("leakResults");

    if (!container) return;

    container.classList.remove("hidden");

    const ratio = Number(
        data.match_ratio ??
        data.similarity ??
        0
    );

    const percentage = Math.round(
        ratio <= 1 ? ratio * 100 : ratio
    );

    setText(
        "leakPercentage",
        `${percentage}%`
    );

    const donut = getElement("leakDonut");

    if (donut) {
        donut.style.setProperty(
            "--percentage",
            `${percentage}%`
        );
    }

    const badge = getElement("leakRiskBadge");

    const title = getElement("leakScoreTitle");

    const description =
        getElement("leakScoreDescription");

    if (percentage >= 70) {

        setText("leakRiskBadge", "HIGH MATCH");

        setText(
            "leakScoreTitle",
            "Strong similarity detected"
        );

        setText(
            "leakScoreDescription",
            "Strong similarity with stored questions."
        );

    } else if (percentage >= 40) {

        setText("leakRiskBadge", "MEDIUM MATCH");

        setText(
            "leakScoreTitle",
            "Moderate similarity detected"
        );

        setText(
            "leakScoreDescription",
            "Some questions show similarity."
        );

    } else {

        setText("leakRiskBadge", "LOW MATCH");

        setText(
            "leakScoreTitle",
            "Limited similarity"
        );

        setText(
            "leakScoreDescription",
            "No strong similarity detected."
        );
    }

    const matches = Array.isArray(data.matches)
        ? data.matches
        : [];

    setText(
        "leakResultMessage",
        `${data.matched_questions ?? matches.length} matching question(s) found.`
    );

    const details = getElement("leakMatchDetails");

    if (!details) return;

    details.replaceChildren();

    if (matches.length === 0) {

        const empty = document.createElement("div");

        empty.className = "empty-state";

        empty.textContent =
            "No matching questions found.";

        details.appendChild(empty);

        return;
    }

    matches.forEach(match => {

        const item = document.createElement("div");

        item.className = "leak-match-item";

        const content = document.createElement("div");

        const question = document.createElement("strong");

        question.textContent =
            match.question_text || "Question";

        const info = document.createElement("small");

        info.textContent =
            `Topic: ${match.topic || "-"} | ` +
            `Difficulty: ${match.difficulty || "-"} | ` +
            `Setter: ${match.setter_id || "-"}`;

        content.append(question, info);

        const score = document.createElement("b");

        const similarity = Number(
            match.similarity || 0
        );

        score.textContent =
            `${Math.round(
                similarity <= 1
                    ? similarity * 100
                    : similarity
            )}%`;

        item.append(content, score);

        details.appendChild(item);
    });
}


/* =========================================================
   14. GENERATE AND SIGN PDFs
   ========================================================= */

async function generatePDFs() {

    setResult(
        "pdfResult",
        "Generating and digitally signing PDFs..."
    );

    try {

        const data = await apiRequest(
            "/api/generate-pdfs",
            {
                method: "POST"
            }
        );

        setResult(
            "pdfResult",
            data.message ||
            "PDF generation and signing completed."
        );

        setOutput(
            "PDF generation successful.",
            data
        );

        showToast(
            "PDFs generated successfully.",
            "success"
        );

        await loadAuditLog();

    } catch (error) {

        console.error(error);

        setResult(
            "pdfResult",
            `PDF generation failed: ${error.message}`
        );

        showToast(
            error.message,
            "error"
        );
    }
}


/* =========================================================
   PDF VERIFICATION
   ========================================================= */

async function verifyPDFs() {

    const result = document.getElementById("pdfResult");

    showResult(result, "Verifying PDF signatures...");

    try {

        const response = await fetch(
            `${BACKEND_URL}/verify-papers`,
            {
                method: "GET",
                headers: {
                    "Accept": "application/json"
                },
                cache: "no-store"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.error || `HTTP Error: ${response.status}`
            );
        }

        showResult(
            result,
            "PDF signature verification completed successfully."
        );

        setOutput(
            "PDF signature verification completed.",
            data
        );

        showToast(
            "PDF verification completed.",
            "success"
        );

    } catch (error) {

        console.error("PDF verification error:", error);

        showResult(
            result,
            `Verification failed: ${error.message}`
        );

        setOutput(
            "PDF verification failed.",
            {
                error: error.message
            }
        );

        showToast(
            error.message,
            "error"
        );
    }
}

/* =========================================================
   15. VERIFY PDF SIGNATURES
   ========================================================= */

async function verifyPDFs() {

    setResult(
        "pdfResult",
        "Verifying PDF digital signatures..."
    );

    try {

        const data = await apiRequest(
            "/api/verify-pdfs",
            {
                method: "POST"
            }
        );

        setResult(
            "pdfResult",
            data.message ||
            "PDF verification completed."
        );

        setOutput(
            "PDF verification results.",
            data
        );

        showToast(
            "PDF verification completed.",
            "success"
        );

    } catch (error) {

        console.error(error);

        setResult(
            "pdfResult",
            `Verification failed: ${error.message}`
        );

        showToast(
            error.message,
            "error"
        );
    }
}


/* =========================================================
   16. DOWNLOAD PAPERS
   ========================================================= */



function downloadPaper(type) {

    const centreId = Number(
        getValue("downloadCentreId")
    );

    if (
        !Number.isInteger(centreId) ||
        centreId < 101 ||
        centreId > 600
    ) {

        showToast(
            "Enter a valid centre ID between 101 and 600.",
            "error"
        );

        return;
    }

    const endpoint =
        type === "question"
            ? `/download/question-paper?centre_id=${centreId}`
            : `/download/answer-key?centre_id=${centreId}`;

    window.location.href =
        `${BACKEND_URL}${endpoint}`;
}


/* =========================================================
   17. AUDIT LOG
   ========================================================= */

async function loadAuditLog() {

    const auditList = getElement("auditList");

    if (!auditList) return;

    try {

        const data = await apiRequest("/api/audit");

        const rows = Array.isArray(data)
            ? data
            : data.logs || data.audit_logs || [];

        auditList.replaceChildren();

        if (rows.length === 0) {

            const empty = document.createElement("div");

            empty.className = "empty-state";

            empty.textContent =
                "No audit events recorded.";

            auditList.appendChild(empty);

            return;
        }

        rows.slice().reverse().forEach(row => {

            const item = document.createElement("div");

            item.className = "audit-item";

            const content = document.createElement("div");

            const heading = document.createElement("strong");

            heading.textContent =
                row.event || row.action || "EVENT";

            const time = document.createElement("small");

            time.textContent =
                row.time ||
                row.timestamp ||
                "";

            const details = document.createElement("span");

            details.textContent =
                typeof row.details === "string"
                    ? row.details
                    : JSON.stringify(row.details || {});

            content.append(heading, time);

            item.append(content, details);

            auditList.appendChild(item);
        });

    } catch (error) {

        console.error("Audit error:", error);

        auditList.textContent =
            "Unable to load audit log: " + error.message;
    }
}


/* =========================================================
   18. CLEAR OUTPUT
   ========================================================= */

function clearOutput() {

    setText(
        "outputState",
        "Ready."
    );

    setText(
        "outputBox",
        "Your operation results will appear here."
    );
}


/* =========================================================
   19. TOAST NOTIFICATIONS
   ========================================================= */

function showToast(message, type = "success") {

    const toast = getElement("toast");

    if (!toast) return;

    toast.textContent = message;

    toast.classList.remove(
        "success",
        "error",
        "show"
    );

    toast.classList.add(type, "show");

    window.clearTimeout(showToast.timeout);

    showToast.timeout = window.setTimeout(() => {

        toast.classList.remove("show");

    }, 3500);
}


/* =========================================================
   20. INITIAL APPLICATION STARTUP
   ========================================================= */

document.addEventListener(
    "DOMContentLoaded",
    function () {

        console.log(
            "GHOST PAPER application initialized."
        );

        initializeLogin();

        if (
            sessionStorage.getItem(
                "ghostPaperLoggedIn"
            ) === "true"
        ) {

            const loginScreen =
                getElement("loginScreen");

            const dashboard =
                getElement("dashboardApp");

            if (loginScreen) {
                loginScreen.style.display = "none";
            }

            if (dashboard) {
                dashboard.style.display = "flex";
            }

            initializeAfterLogin();
        }
    }
);
