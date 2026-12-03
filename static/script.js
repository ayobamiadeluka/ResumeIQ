
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("analysisForm");
  const fileInput = document.getElementById("resume");
  const fileLabel = document.getElementById("fileLabel");
  const statusBox = document.getElementById("status");
  const loading = document.getElementById("loading");
  const submitButton = document.getElementById("analyzeButton");
  const results = document.getElementById("results");
  const uploadZone = document.querySelector(".upload-zone");
  const downloadButton = document.getElementById("downloadButton");
  const themeButton = document.getElementById("themeButton");

  let activeReportId = null;

  // Stop clearly if the expected HTML elements are missing.
  if (!form || !fileInput || !statusBox || !submitButton) {
    console.error("ResumeIQ: Required form elements were not found.");
    return;
  }

  function setStatus(message, kind = "info") {
    statusBox.textContent = message;
    statusBox.className = `status ${kind}`;
  }

  function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value ?? "";
  }

  function renderTags(id, values, emptyMessage = "None detected") {
    const box = document.getElementById(id);
    if (!box) return;

    box.replaceChildren();

    if (!Array.isArray(values) || values.length === 0) {
      const note = document.createElement("span");
      note.className = "empty-state";
      note.textContent = emptyMessage;
      box.append(note);
      return;
    }

    values.forEach(value => {
      const tag = document.createElement("span");
      tag.className = "skill-tag";
      tag.textContent = String(value);
      box.append(tag);
    });
  }

  function renderList(id, values, emptyMessage = "No items available.") {
    const list = document.getElementById(id);
    if (!list) return;

    list.replaceChildren();

    const items = Array.isArray(values) && values.length
      ? values
      : [emptyMessage];

    items.forEach(value => {
      const item = document.createElement("li");
      item.textContent = String(value);
      list.append(item);
    });
  }

  function renderResults(data) {
    if (!results) return;

    results.hidden = false;

    setText("score", data.score);
    setText("rating", data.rating);
    setText("summary", data.summary);

    const score = Math.max(0, Math.min(100, Number(data.score) || 0));
    document.getElementById("scoreRing")
      ?.style.setProperty("--score", `${score}%`);

    setText(
      "match",
      data.match == null ? "—" : `${data.match}%`
    );

    setText(
      "matchNote",
      data.match == null
        ? "Add a job description to compare listed skills."
        : `${(data.matched || []).length} of ${(data.job_skills || []).length} catalogued job skills found in the resume.`
    );

    setText("skillCount", (data.skills || []).length);
    setText("words", data.word_count);
    setText("pages", data.page_count);

    renderTags("skills", data.skills);
    renderTags("matched", data.matched);
    renderTags("missing", data.missing, "No catalogued job skills missing");
    renderList("recommendations", data.recommendations);

    const barBox = document.getElementById("qualityBars");

    if (barBox) {
      barBox.replaceChildren();

      const names = {
        skills: "Skills",
        structure: "Sections",
        impact: "Evidence of impact",
        length: "Length",
        contact: "Contact details"
      };

      Object.entries(data.quality_breakdown || {}).forEach(([key, value]) => {
        const row = document.createElement("div");
        row.className = "quality-row";

        const label = document.createElement("span");
        label.textContent = names[key] || key;

        const track = document.createElement("span");
        track.className = "quality-track";

        const fill = document.createElement("span");
        fill.className = "quality-fill";
        const percentage = Math.max(0, Math.min(100, Number(value) || 0));
        fill.style.width = `${percentage}%`;

        track.append(fill);
        row.append(label, track);
        barBox.append(row);
      });
    }

    const ai = data.ai || {};
    const aiSection = document.getElementById("aiAnalysis");
    const aiUnavailable = document.getElementById("aiUnavailable");
    const hasAI = Boolean(ai.available && ai.analysis);

    if (aiSection) aiSection.hidden = !hasAI;
    if (aiUnavailable) {
      aiUnavailable.hidden = hasAI;
    }

    if (hasAI) {
      const analysis = ai.analysis;

      setText("aiSummary", analysis.summary);
      renderList("aiStrengths", analysis.strengths);
      renderList("aiWeaknesses", analysis.weaknesses, "No specific weaknesses were identified.");
      renderList("aiImprovements", analysis.improvements);
      renderList("aiQuestions", analysis.interview_questions);
      renderList(
        "aiBullets",
        analysis.rewritten_bullets ||
          (analysis.rewritten_bullet ? [analysis.rewritten_bullet] : [])
      );
    } else if (aiUnavailable) {
      aiUnavailable.textContent =
        ai.message ||
        "AI feedback is unavailable. Your resume metrics and recommendations are still shown.";
    }
  }

  // File selection
  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];

    if (fileLabel) {
      fileLabel.textContent = file?.name || "Choose a PDF or drop it here";
    }

    uploadZone?.classList.toggle("has-file", Boolean(file));
  });

  // Drag and drop
  if (uploadZone) {
    uploadZone.addEventListener("dragover", event => {
      event.preventDefault();
      uploadZone.classList.add("dragging");
    });

    uploadZone.addEventListener("dragleave", () => {
      uploadZone.classList.remove("dragging");
    });

    uploadZone.addEventListener("drop", event => {
      event.preventDefault();
      uploadZone.classList.remove("dragging");

      const file = event.dataTransfer?.files?.[0];
      if (!file) return;

      try {
        const transfer = new DataTransfer();
        transfer.items.add(file);
        fileInput.files = transfer.files;
        fileInput.dispatchEvent(new Event("change", { bubbles: true }));
      } catch {
        setStatus("Please use the Choose a PDF button to select your file.", "error");
      }
    });
  }

  // Resume analysis
  form.addEventListener("submit", async event => {
    event.preventDefault();

    const file = fileInput.files?.[0];

    if (!file) {
      setStatus("Choose a PDF resume to continue.", "error");
      return;
    }

    // Check extension, but don't reject a PDF because of its browser MIME type.
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setStatus("Please choose a PDF file.", "error");
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setStatus("Your PDF is larger than the 10 MB limit.", "error");
      return;
    }

    const payload = new FormData();
    payload.append("file", file);
    payload.append(
      "job_description",
      document.getElementById("jobDescription")?.value || ""
    );

    submitButton.disabled = true;
    if (loading) loading.hidden = false;
    if (results) results.hidden = true;

    setStatus("Connecting to ResumeIQ and reviewing your resume...", "info");

    try {
      console.info("ResumeIQ: Sending resume for analysis.");

      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 90000);

      let response;

      try {
        response = await fetch("/analyze", {
          method: "POST",
          body: payload,
          headers: { "Accept": "application/json" },
          cache: "no-store",
          signal: controller.signal
        });
      } finally {
        clearTimeout(timeout);
      }

      const responseText = await response.text();
      let data = {};

      try {
        data = responseText ? JSON.parse(responseText) : {};
      } catch {
        throw new Error("The server returned an invalid response. Please try again.");
      }

      if (!response.ok) {
        throw new Error(
          data.detail || data.error ||
          `Analysis failed (HTTP ${response.status}). Please try again.`
        );
      }

      if (
        !data ||
        typeof data.score !== "number" ||
        !Array.isArray(data.skills) ||
        !Array.isArray(data.recommendations)
      ) {
        throw new Error("The server response is missing required analysis data.");
      }

      activeReportId = data.report_id || null;

      renderResults(data);
      setStatus("Your resume review is ready.", "success");

      results?.scrollIntoView({
        behavior: "smooth",
        block: "start"
      });

      console.info("ResumeIQ: Analysis completed successfully.");

    } catch (error) {
      console.error("ResumeIQ analysis error:", error);

      if (error.name === "AbortError") {
        setStatus("The request took too long. Please try again.", "error");
      } else {
        setStatus(
          error.message || "We could not analyze this resume. Please try again.",
          "error"
        );
      }
    } finally {
      submitButton.disabled = false;
      if (loading) loading.hidden = true;
    }
  });

  // Download report
  downloadButton?.addEventListener("click", () => {
    if (!activeReportId) {
      setStatus("Run an analysis before downloading a report.", "error");
      return;
    }

    window.location.href =
      `/download-report/${encodeURIComponent(activeReportId)}`;
  });

  // Theme
  if (themeButton) {
    themeButton.addEventListener("click", () => {
      document.body.classList.toggle("dark");

      try {
        localStorage.setItem(
          "resumeiq-theme",
          document.body.classList.contains("dark") ? "dark" : "light"
        );
      } catch (error) {
        console.warn("ResumeIQ: Theme preference could not be saved.");
      }
    });
  }

  try {
    if (localStorage.getItem("resumeiq-theme") === "dark") {
      document.body.classList.add("dark");
    }
  } catch (error) {
    console.warn("ResumeIQ: Saved theme preference is unavailable.");
  }

  console.info("ResumeIQ: Frontend JavaScript loaded successfully.");
});
