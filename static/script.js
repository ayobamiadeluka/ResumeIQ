const form = document.getElementById("analysisForm");
const fileInput = document.getElementById("resume");
const fileLabel = document.getElementById("fileLabel");
const statusBox = document.getElementById("status");
const loading = document.getElementById("loading");
const submitButton = document.getElementById("analyzeButton");
let activeReportId = null;

fileInput.addEventListener("change", () => {
  fileLabel.textContent = fileInput.files?.[0]?.name || "Choose a PDF or drop it here";
  fileInput.closest("form").querySelector(".upload-zone").classList.toggle("has-file", Boolean(fileInput.files?.length));
});

const uploadZone = document.querySelector(".upload-zone");
uploadZone.addEventListener("dragover", (event) => { event.preventDefault(); uploadZone.classList.add("dragging"); });
uploadZone.addEventListener("dragleave", () => uploadZone.classList.remove("dragging"));
uploadZone.addEventListener("drop", (event) => {
  event.preventDefault(); uploadZone.classList.remove("dragging");
  const file = event.dataTransfer.files?.[0];
  if (file) {
    const transfer = new DataTransfer(); transfer.items.add(file); fileInput.files = transfer.files;
    fileInput.dispatchEvent(new Event("change", { bubbles: true }));
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = fileInput.files?.[0];
  statusBox.className = "status";
  if (!file) return setStatus("Choose a PDF resume to continue.", "error");
  if (!file.name.toLowerCase().endsWith(".pdf") || (file.type && file.type !== "application/pdf")) return setStatus("Please choose a PDF file.", "error");
  if (file.size > 10 * 1024 * 1024) return setStatus("Your PDF is larger than the 10 MB limit.", "error");

  const payload = new FormData(form);
  submitButton.disabled = true;
  loading.hidden = false;
  document.getElementById("results").hidden = true;
  setStatus("Your resume is being processed securely for this request.", "info");
  try {
    const response = await fetch("/analyze", { method: "POST", body: payload, headers: { Accept: "application/json" } });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "We could not analyze this resume. Please try again.");
    if (!data || typeof data.score !== "number" || !Array.isArray(data.skills) || !Array.isArray(data.recommendations)) throw new Error("The server returned an unexpected analysis response.");
    activeReportId = data.report_id || null;
    renderResults(data);
    setStatus("Your resume review is ready.", "success");
    document.getElementById("results").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    setStatus(error.message || "Something went wrong. Please try again.", "error");
  } finally {
    submitButton.disabled = false;
    loading.hidden = true;
  }
});

document.getElementById("downloadButton").addEventListener("click", () => {
  if (!activeReportId) return setStatus("Run an analysis before downloading a report.", "error");
  window.location.assign(`/download-report/${encodeURIComponent(activeReportId)}`);
});

document.getElementById("themeButton").addEventListener("click", () => {
  document.body.classList.toggle("dark");
  localStorage.setItem("resumeiq-theme", document.body.classList.contains("dark") ? "dark" : "light");
});
if (localStorage.getItem("resumeiq-theme") === "dark") document.body.classList.add("dark");

function setStatus(message, kind) {
  statusBox.textContent = message;
  statusBox.className = `status ${kind}`;
}

function setText(id, value) { document.getElementById(id).textContent = value ?? ""; }
function renderTags(id, values, empty = "None detected") {
  const box = document.getElementById(id); box.replaceChildren();
  if (!Array.isArray(values) || !values.length) { const note = document.createElement("span"); note.className = "empty-state"; note.textContent = empty; box.append(note); return; }
  values.forEach((value) => { const tag = document.createElement("span"); tag.className = "skill-tag"; tag.textContent = value; box.append(tag); });
}
function renderList(id, values, empty = "No items available.") {
  const list = document.getElementById(id); list.replaceChildren();
  const items = Array.isArray(values) && values.length ? values : [empty];
  items.forEach((value) => { const li = document.createElement("li"); li.textContent = value; list.append(li); });
}
function renderResults(data) {
  const results = document.getElementById("results"); results.hidden = false;
  setText("score", data.score); setText("rating", data.rating); setText("summary", data.summary);
  document.getElementById("scoreRing").style.setProperty("--score", `${Math.max(0, Math.min(100, data.score))}%`);
  setText("match", data.match === null ? "—" : `${data.match}%`);
  setText("matchNote", data.match === null ? "Add a job description to compare listed skills." : `${(data.matched || []).length} of ${(data.job_skills || []).length} catalogued job skills found in the resume.`);
  setText("skillCount", (data.skills || []).length); setText("words", data.word_count); setText("pages", data.page_count);
  renderTags("skills", data.skills); renderTags("matched", data.matched); renderTags("missing", data.missing, "No catalogued job skills missing");
  renderList("recommendations", data.recommendations);
  const barBox = document.getElementById("qualityBars"); barBox.replaceChildren();
  const names = { skills: "Skills", structure: "Sections", impact: "Evidence of impact", length: "Length", contact: "Contact details" };
  Object.entries(data.quality_breakdown || {}).forEach(([key, score]) => {
    const row = document.createElement("div"); row.className = "quality-row";
    const label = document.createElement("span"); label.textContent = names[key] || key;
    const track = document.createElement("span"); track.className = "quality-track";
    const fill = document.createElement("span"); fill.className = "quality-fill"; fill.style.width = `${Math.max(0, Math.min(100, score))}%`;
    track.append(fill); row.append(label, track); barBox.append(row);
  });
  const ai = data.ai || {}; const aiSection = document.getElementById("aiAnalysis"); const aiUnavailable = document.getElementById("aiUnavailable");
  aiSection.hidden = !(ai.available && ai.analysis);
  aiUnavailable.hidden = Boolean(ai.available && ai.analysis);
  if (ai.available && ai.analysis) {
    const analysis = ai.analysis; setText("aiSummary", analysis.summary);
    renderList("aiStrengths", analysis.strengths); renderList("aiWeaknesses", analysis.weaknesses, "No specific weaknesses were identified.");
    renderList("aiImprovements", analysis.improvements); renderList("aiQuestions", analysis.interview_questions);
    renderList("aiBullets", analysis.rewritten_bullets || (analysis.rewritten_bullet ? [analysis.rewritten_bullet] : []));
  } else {
    aiUnavailable.textContent = ai.message || "AI feedback is not available for this review. Resume metrics and recommendations are still shown.";
  }
}
