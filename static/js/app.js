/**
 * LlamaParse Web Studio — Frontend Application Logic
 */

// Global State
const state = {
  docId: null,
  fileName: "230504-giay-chung-nhan-iso-9001.pdf",
  currentPage: 1,
  totalPages: 2,
  zoom: 100,
  rotation: 0,
  engine: "inhouse",
  format: "markdown",
  mode: "results",
  previewUrls: [],
  parsedResult: null
};

// DOM Elements
const elements = {
  currentDocName: document.getElementById("currentDocName"),
  toolbarDocName: document.getElementById("toolbarDocName"),
  pageInput: document.getElementById("pageInput"),
  totalPages: document.getElementById("totalPages"),
  zoomLevel: document.getElementById("zoomLevel"),
  pdfPageImage: document.getElementById("pdfPageImage"),
  canvasWrap: document.getElementById("canvasWrap"),
  loadingOverlay: document.getElementById("loadingOverlay"),
  markdownOutput: document.getElementById("markdownOutput"),
  textOutput: document.getElementById("textOutput"),
  jsonOutput: document.getElementById("jsonOutput"),
  tablesOutput: document.getElementById("tablesOutput"),
  codeOutput: document.getElementById("codeOutput"),
  engineSelect: document.getElementById("engineSelect"),
  bottomEngineName: document.getElementById("bottomEngineName"),
  parseDuration: document.getElementById("parseDuration"),
  secPerPage: document.getElementById("secPerPage"),
  tableCountBadge: document.getElementById("tableCountBadge"),
  statusBadge: document.getElementById("statusBadge"),
  statusText: document.getElementById("statusText"),
  uploadModal: document.getElementById("uploadModal"),
  samplesModal: document.getElementById("samplesModal"),
  samplesGrid: document.getElementById("samplesGrid"),
  dropzone: document.getElementById("dropzone"),
  fileInput: document.getElementById("fileInput"),
  pageRangeInput: document.getElementById("pageRangeInput")
};

// Initialize Application
document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) lucide.createIcons();
  setupEventListeners();
  loadInitialDefaultSample();
});

// Event Listeners
function setupEventListeners() {
  // Navigation
  document.getElementById("btnPrevPage").addEventListener("click", () => changePage(state.currentPage - 1));
  document.getElementById("btnNextPage").addEventListener("click", () => changePage(state.currentPage + 1));
  elements.pageInput.addEventListener("change", (e) => changePage(parseInt(e.target.value) || 1));

  // Zoom & Transform
  document.getElementById("btnZoomIn").addEventListener("click", () => setZoom(state.zoom + 15));
  document.getElementById("btnZoomOut").addEventListener("click", () => setZoom(state.zoom - 15));
  document.getElementById("btnZoomReset").addEventListener("click", () => setZoom(100));
  document.getElementById("btnRotate").addEventListener("click", () => {
    state.rotation = (state.rotation + 90) % 360;
    applyCanvasTransform();
  });

  // Engine Select
  elements.engineSelect.addEventListener("change", (e) => {
    state.engine = e.target.value;
    elements.bottomEngineName.textContent = state.engine === "inhouse" ? "In-House Agentic OCR v3.0" : "LlamaParse Cloud API";
    runParse();
  });

  // Format Pills Switcher
  document.querySelectorAll(".format-pill").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".format-pill").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      state.format = btn.dataset.format;
      switchResultView(state.format);
    });
  });

  // Mode Tabs
  document.querySelectorAll(".mode-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".mode-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      state.mode = tab.dataset.mode;
      if (state.mode === "code") switchResultView("code");
      else switchResultView(state.format);
    });
  });

  // Modals & Upload
  document.getElementById("btnUploadModal").addEventListener("click", () => openModal(elements.uploadModal));
  document.getElementById("btnCloseUploadModal").addEventListener("click", () => closeModal(elements.uploadModal));
  document.getElementById("btnOpenSamples").addEventListener("click", openSamplesModal);
  document.getElementById("btnCloseSamplesModal").addEventListener("click", () => closeModal(elements.samplesModal));

  // Dropzone
  elements.dropzone.addEventListener("click", () => elements.fileInput.click());
  elements.fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) handleFileUpload(e.target.files[0]);
  });
  elements.dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    elements.dropzone.classList.add("dragover");
  });
  elements.dropzone.addEventListener("dragleave", () => elements.dropzone.classList.remove("dragover"));
  elements.dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    elements.dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) handleFileUpload(e.dataTransfer.files[0]);
  });

  // Actions
  document.getElementById("btnRunAgain").addEventListener("click", runParse);
  document.getElementById("btnStartOver").addEventListener("click", () => openModal(elements.uploadModal));
  document.getElementById("btnCopyResult").addEventListener("click", copyResultToClipboard);
  document.getElementById("btnDownloadMd").addEventListener("click", () => downloadResultFile("md"));
  document.getElementById("btnDownloadJson").addEventListener("click", () => downloadResultFile("json"));
}

// Page Navigation
function changePage(page) {
  if (page < 1 || page > state.totalPages) return;
  state.currentPage = page;
  elements.pageInput.value = page;
  updatePageImage();
  renderCurrentPageMarkdown();
}

// Zoom
function setZoom(val) {
  state.zoom = Math.max(40, Math.min(250, val));
  elements.zoomLevel.textContent = `${state.zoom}%`;
  applyCanvasTransform();
}

function applyCanvasTransform() {
  elements.canvasWrap.style.transform = `scale(${state.zoom / 100}) rotate(${state.rotation}deg)`;
}

function updatePageImage() {
  if (state.previewUrls.length >= state.currentPage) {
    elements.pdfPageImage.src = state.previewUrls[state.currentPage - 1];
  }
  // Highlight active thumbnail
  const thumbs = document.querySelectorAll(".thumb-item");
  thumbs.forEach((t, idx) => {
    t.classList.toggle("active", idx + 1 === state.currentPage);
  });
}

function renderThumbnails() {
  const sidebar = document.getElementById("thumbnailsSidebar");
  if (!sidebar) return;
  sidebar.innerHTML = "";

  state.previewUrls.forEach((url, idx) => {
    const pageNum = idx + 1;
    const item = document.createElement("div");
    item.className = `thumb-item ${pageNum === state.currentPage ? "active" : ""}`;
    item.innerHTML = `
      <img src="${url}" class="thumb-img" alt="Trang ${pageNum}">
      <span class="thumb-num">${pageNum}</span>
    `;
    item.addEventListener("click", () => changePage(pageNum));
    sidebar.appendChild(item);
  });
}

// Initial Sample Loader (ISO 9001 Certificate matching user screenshot)
async function loadInitialDefaultSample() {
  try {
    const res = await fetch("/api/samples");
    const data = await res.json();
    const isoSample = data.samples.find(s => s.file_name.includes("230504-giay-chung-nhan-iso-9001.pdf")) || data.samples[0];
    if (isoSample) {
      await loadSampleDocument(isoSample.relative_path);
    }
  } catch (err) {
    console.error("Lỗi nạp file mẫu ban đầu:", err);
  }
}

// Load Sample
async function loadSampleDocument(relativePath) {
  closeModal(elements.samplesModal);
  showLoading(true, "Đang nạp và render file mẫu...");

  try {
    const formData = new FormData();
    formData.append("relative_path", relativePath);

    const res = await fetch("/api/load-sample", {
      method: "POST",
      body: formData
    });
    const data = await res.json();

    state.docId = data.doc_id;
    state.fileName = data.file_name;
    state.totalPages = data.total_pages;
    state.previewUrls = data.preview_urls;
    state.currentPage = 1;

    updateDocumentHeader();
    updatePageImage();
    renderThumbnails();
    await runParse();
  } catch (err) {
    alert("Lỗi khi nạp file: " + err.message);
  } finally {
    showLoading(false);
  }
}

// Upload File
async function handleFileUpload(file) {
  closeModal(elements.uploadModal);
  showLoading(true, `Đang upload và render ${file.name}...`);

  try {
    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch("/api/upload", {
      method: "POST",
      body: formData
    });
    const data = await res.json();

    state.docId = data.doc_id;
    state.fileName = data.file_name;
    state.totalPages = data.total_pages;
    state.previewUrls = data.preview_urls;
    state.currentPage = 1;

    updateDocumentHeader();
    updatePageImage();
    renderThumbnails();
    await runParse();
  } catch (err) {
    alert("Lỗi upload: " + err.message);
  } finally {
    showLoading(false);
  }
}

// Parse Execution
async function runParse() {
  if (!state.docId) return;
  showLoading(true, `Tác tử OCR Agent đang bóc tách ${state.fileName}...`);

  try {
    const formData = new FormData();
    formData.append("doc_id", state.docId);
    formData.append("engine", state.engine);
    formData.append("page_range", elements.pageRangeInput.value || "1-2");

    const res = await fetch("/api/parse", {
      method: "POST",
      body: formData
    });
    const data = await res.json();

    state.parsedResult = data;
    elements.parseDuration.textContent = `${data.duration_seconds}s`;
    elements.secPerPage.textContent = `${data.seconds_per_page}s/trang`;
    elements.tableCountBadge.textContent = data.tables_count;

    renderAllViews(data);
    switchResultView(state.format);
  } catch (err) {
    alert("Lỗi bóc tách: " + err.message);
  } finally {
    showLoading(false);
  }
}

function updateDocumentHeader() {
  elements.currentDocName.textContent = state.fileName;
  elements.toolbarDocName.textContent = state.fileName;
  elements.totalPages.textContent = state.totalPages;
  elements.pageInput.value = state.currentPage;
}

// Render Results across all Views
function renderAllViews(data) {
  // 1. Markdown
  elements.markdownOutput.innerHTML = marked.parse(data.markdown_content);

  // 2. Text
  elements.textOutput.textContent = data.markdown_content.replace(/[#\*`_~|]/g, "");

  // 3. JSON
  elements.jsonOutput.textContent = JSON.stringify(data, null, 2);
  if (window.hljs) hljs.highlightElement(elements.jsonOutput);

  // 4. Code
  elements.codeOutput.textContent = data.markdown_content;
  if (window.hljs) hljs.highlightElement(elements.codeOutput);

  // 5. Tables only
  renderExtractedTables(data.markdown_content);
}

function renderCurrentPageMarkdown() {
  if (!state.parsedResult || !state.parsedResult.pages_markdown) return;
  const pageIdx = state.currentPage - 1;
  const pageMd = state.parsedResult.pages_markdown[pageIdx] || state.parsedResult.markdown_content;
  elements.markdownOutput.innerHTML = marked.parse(pageMd);
}

function renderExtractedTables(markdown) {
  const lines = markdown.splitlines ? markdown.splitlines() : markdown.split("\n");
  const tableLines = lines.filter(l => l.trim().startsWith("|"));
  if (tableLines.length >= 2) {
    elements.tablesOutput.innerHTML = marked.parse(tableLines.join("\n"));
  } else {
    elements.tablesOutput.innerHTML = "<p style='color:#6B7280; font-style:italic;'>Không tìm thấy bảng biểu riêng lẻ trong trang này.</p>";
  }
}

// View Switcher
function switchResultView(format) {
  document.querySelectorAll(".result-view").forEach(v => v.classList.remove("active"));
  if (format === "markdown") elements.markdownOutput.parentElement.classList.add("active");
  else if (format === "text") elements.textOutput.parentElement.classList.add("active");
  else if (format === "json") elements.jsonOutput.parentElement.classList.add("active");
  else if (format === "tables") elements.tablesOutput.parentElement.classList.add("active");
  else if (format === "code") elements.codeOutput.parentElement.classList.add("active");
}

// Copy & Download
function copyResultToClipboard() {
  if (!state.parsedResult) return;
  navigator.clipboard.writeText(state.parsedResult.markdown_content).then(() => {
    alert("✓ Đã copy toàn bộ nội dung Markdown vào clipboard!");
  });
}

function downloadResultFile(format) {
  if (!state.docId) return;
  window.open(`/api/download/${state.docId}/${format}`, "_blank");
}

// Samples Modal
async function openSamplesModal() {
  openModal(elements.samplesModal);
  elements.samplesGrid.innerHTML = "<div style='color:#9CA3AF;'>Đang tải danh sách tài liệu mẫu...</div>";

  try {
    const res = await fetch("/api/samples");
    const data = await res.json();
    elements.samplesGrid.innerHTML = "";

    data.samples.forEach(sample => {
      const card = document.createElement("div");
      card.className = "sample-card";
      card.innerHTML = `
        <span class="sample-group-badge">${sample.group_name}</span>
        <div class="sample-title" title="${sample.file_name}">${sample.file_name}</div>
        <div class="sample-meta">${sample.size_mb} MB • ${sample.relative_path}</div>
      `;
      card.addEventListener("click", () => loadSampleDocument(sample.relative_path));
      elements.samplesGrid.appendChild(card);
    });
  } catch (err) {
    elements.samplesGrid.innerHTML = `<div style='color:#EF4444;'>Lỗi tải mẫu: ${err.message}</div>`;
  }
}

// Modal Helpers
function openModal(modal) { modal.classList.add("active"); }
function closeModal(modal) { modal.classList.remove("active"); }
function showLoading(show, text = "") {
  elements.loadingOverlay.classList.toggle("active", show);
  if (text) elements.loadingOverlay.querySelector("span").textContent = text;
}
