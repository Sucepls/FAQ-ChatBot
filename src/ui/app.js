const chatEl = document.getElementById("chat");
const formEl = document.getElementById("chat-form");
const inputEl = document.getElementById("question");
const sendBtnEl = document.getElementById("send-btn");
const thinkingEl = document.getElementById("thinking-indicator");
const statusPillEl = document.getElementById("status-pill");
const statusTooltipEl = document.getElementById("status-tooltip");
const openFaqsEl = document.getElementById("open-faqs");
const closeFaqsEl = document.getElementById("close-faqs");
const faqModalEl = document.getElementById("faq-modal");
const faqModalBackdropEl = document.getElementById("faq-modal-backdrop");
const faqListEl = document.getElementById("faq-list");
const faqSearchEl = document.getElementById("faq-search");
const baseUrlEl = document.getElementById("base-url");
const modelEl = document.getElementById("model-name");
const apiKeyEl = document.getElementById("api-key");
const useOverrideEl = document.getElementById("use-override");
const presetEl = document.getElementById("override-preset");
const testConnectionEl = document.getElementById("test-connection");
const testConnectionResultEl = document.getElementById("test-connection-result");
const overrideStateEl = document.getElementById("override-state");
const toggleApiKeyEl = document.getElementById("toggle-api-key");
const tpl = document.getElementById("message-template");

const SETTINGS_KEY = "faq_chatbot_ui_settings_v2";

let isSending = false;
let faqItems = [];
let serverDefaultModel = "qwen2.5:1.5b";
let serverDefaultBaseUrl = "http://localhost:11434/v1";

function sourceLabel(source) {
  switch (source) {
    case "llm":
      return "LLM";
    case "llm_unavailable":
      return "LLM Unavailable";
    case "llm_config_error":
      return "LLM Config Error";
    case "fallback_policy":
      return "Policy Fallback";
    case "api_guard_fallback":
      return "API Guard Fallback";
    default:
      return source || "Unknown";
  }
}

function languageLabel(lang) {
  if (!lang) return "EN";
  return String(lang).toUpperCase();
}

function highestRetrievalScore(retrieval) {
  if (!Array.isArray(retrieval) || !retrieval.length) return null;
  const scores = retrieval
    .map((item) => Number(item?.score))
    .filter((score) => Number.isFinite(score));
  if (!scores.length) return null;
  return Math.max(...scores);
}

function createChip({ label, value, copyValue, tooltip }) {
  const chip = document.createElement("button");
  chip.type = "button";
  chip.className = "meta-chip";
  chip.textContent = `${label}: ${value}`;
  chip.dataset.copy = copyValue ?? value;
  chip.title = tooltip || `${label} ${value}`;
  return chip;
}

function setMessageMeta(node, meta) {
  const metaEl = node.querySelector(".meta");
  metaEl.innerHTML = "";

  if (!meta) return;

  if (meta.roleLabel) {
    metaEl.appendChild(
      createChip({
        label: "Role",
        value: meta.roleLabel,
        copyValue: meta.roleLabel,
        tooltip: `Message role: ${meta.roleLabel}`,
      })
    );
  }

  if (meta.language) {
    metaEl.appendChild(
      createChip({
        label: "Lang",
        value: languageLabel(meta.language),
        copyValue: meta.language,
        tooltip: `Detected language: ${meta.language}`,
      })
    );
  }

  if (meta.model) {
    metaEl.appendChild(
      createChip({
        label: "Model",
        value: meta.model,
        copyValue: meta.model,
        tooltip: "Model reported by backend",
      })
    );
  }

  if (meta.source) {
    metaEl.appendChild(
      createChip({
        label: "Source",
        value: sourceLabel(meta.source),
        copyValue: meta.source,
        tooltip: "Answer source from backend",
      })
    );
  }

  if (meta.score !== null && meta.score !== undefined) {
    const scoreText = Number(meta.score).toFixed(3);
    metaEl.appendChild(
      createChip({
        label: "Score",
        value: scoreText,
        copyValue: scoreText,
        tooltip: "Top retrieval score",
      })
    );
  }

  if (meta.note) {
    metaEl.appendChild(
      createChip({
        label: "State",
        value: meta.note,
        copyValue: meta.note,
        tooltip: meta.note,
      })
    );
  }
}

function addMessage({ role, text, lang = "en", fallback = false, meta = null, loading = false, prompt = "" }) {
  const node = tpl.content.firstElementChild.cloneNode(true);
  node.classList.add(role);
  if (lang === "fa") node.classList.add("rtl");
  if (fallback) node.classList.add("fallback");
  if (loading) node.classList.add("loading");

  const bubbleEl = node.querySelector(".bubble");
  bubbleEl.textContent = text;
  setMessageMeta(node, meta);

  const actionsEl = node.querySelector(".msg-actions");
  if (role !== "assistant") {
    actionsEl.remove();
  } else {
    node.dataset.prompt = prompt;
  }

  chatEl.appendChild(node);
  chatEl.scrollTop = chatEl.scrollHeight;
  return node;
}

function updateMessageNode(
  node,
  {
    textAppend = "",
    textReplace = null,
    meta = null,
    lang = null,
    fallback = null,
    loading = null,
  }
) {
  if (lang) {
    if (lang === "fa") node.classList.add("rtl");
    else node.classList.remove("rtl");
  }

  if (fallback === true) node.classList.add("fallback");
  if (fallback === false) node.classList.remove("fallback");

  if (loading === true) node.classList.add("loading");
  if (loading === false) node.classList.remove("loading");

  if (meta !== null) setMessageMeta(node, meta);

  const bubble = node.querySelector(".bubble");
  if (textReplace !== null) bubble.textContent = textReplace;
  if (textAppend) bubble.textContent += textAppend;

  chatEl.scrollTop = chatEl.scrollHeight;
}

function setSendingState(sending) {
  isSending = sending;
  sendBtnEl.disabled = sending;
  sendBtnEl.textContent = sending ? "Sending..." : "Send";
  thinkingEl.classList.toggle("hidden", !sending);
}

function autoGrowTextarea() {
  inputEl.style.height = "auto";
  inputEl.style.height = `${Math.min(inputEl.scrollHeight, 180)}px`;
}

function setStatus(status, text) {
  statusPillEl.classList.remove("online", "degraded", "offline");
  statusPillEl.classList.add(status);
  statusPillEl.textContent = text;
}

function renderHealthTooltip(details) {
  const checks = details?.checks || {};
  const llmOk = Boolean(checks.chatbot_initialized && checks.llm_auth_satisfied_for_default_endpoint);
  const vectorOk = Boolean(checks.vector_dir_exists && checks.vector_index_exists);
  const kbOk = Boolean(checks.vector_meta_exists);
  const model = details?.config?.chat_model || "Unknown";
  const baseUrl = details?.config?.openai_base_url || serverDefaultBaseUrl;
  if (details?.config?.chat_model) serverDefaultModel = details.config.chat_model;
  if (details?.config?.openai_base_url) serverDefaultBaseUrl = details.config.openai_base_url;

  statusTooltipEl.textContent = [
    `LLM: ${llmOk ? "Ready" : "Issue"}`,
    `Vector: ${vectorOk ? "Ready" : "Issue"}`,
    `Knowledge Base: ${kbOk ? "Ready" : "Issue"}`,
    `Default model: ${model}`,
    `Default endpoint: ${baseUrl}`,
  ].join("\n");
}

async function checkHealth() {
  try {
    const detailResp = await fetch("/health/details");
    if (!detailResp.ok) throw new Error(`HTTP ${detailResp.status}`);

    const details = await detailResp.json();
    renderHealthTooltip(details);

    if (details.ready) {
      setStatus("online", "Ready");
      return;
    }

    setStatus("degraded", "Degraded");
  } catch (_) {
    setStatus("offline", "Offline");
    statusTooltipEl.textContent = "Health check unavailable.\nService may be offline.";
  }
}

function readSettings() {
  return {
    use_override: useOverrideEl.checked,
    preset: presetEl.value,
    base_url: baseUrlEl.value.trim(),
    model: modelEl.value.trim(),
    api_key: apiKeyEl.value.trim(),
  };
}

function readLlmPayload() {
  const settings = readSettings();
  if (!settings.use_override) {
    return { base_url: "", model: "", api_key: "" };
  }

  return {
    base_url: settings.base_url,
    model: settings.model,
    api_key: settings.api_key,
  };
}

function saveSettings() {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(readSettings()));
}

function applyPreset(preset, { force = false } = {}) {
  if (!force && preset === "custom") return;

  if (preset === "local_ollama") {
    baseUrlEl.value = serverDefaultBaseUrl;
    if (!modelEl.value || force) modelEl.value = serverDefaultModel;
    return;
  }

  if (preset === "external_api") {
    baseUrlEl.value = "https://api.openai.com/v1";
    if (!modelEl.value || force) modelEl.value = "gpt-4o-mini";
  }
}

function syncOverrideUI() {
  const enabled = useOverrideEl.checked;
  const controlledEls = [presetEl, baseUrlEl, modelEl, apiKeyEl, testConnectionEl, toggleApiKeyEl];

  controlledEls.forEach((el) => {
    el.disabled = !enabled;
  });

  overrideStateEl.textContent = enabled ? "Override On" : "Override Off";
  testConnectionResultEl.textContent = enabled ? "Idle" : "Override disabled";
  testConnectionResultEl.className = "test-result";
}

function loadSettings() {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    if (!raw) {
      useOverrideEl.checked = false;
      presetEl.value = "local_ollama";
      applyPreset("local_ollama", { force: true });
      syncOverrideUI();
      return;
    }

    const settings = JSON.parse(raw);
    // Always boot in safe default mode and require explicit re-enable for override.
    useOverrideEl.checked = false;
    presetEl.value = settings.preset || "local_ollama";
    baseUrlEl.value = settings.base_url || "";
    modelEl.value = settings.model || "";
    apiKeyEl.value = settings.api_key || "";

    if (!baseUrlEl.value && !modelEl.value) {
      applyPreset(presetEl.value, { force: true });
    }

    syncOverrideUI();
  } catch (_) {
    localStorage.removeItem(SETTINGS_KEY);
    useOverrideEl.checked = false;
    presetEl.value = "local_ollama";
    applyPreset("local_ollama", { force: true });
    syncOverrideUI();
  }
}

async function askStream(question, llmSettings, onEvent) {
  const payload = { question, ...llmSettings };
  const resp = await fetch("/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`);

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() || "";

    for (const frame of frames) {
      const lines = frame
        .split("\n")
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim());
      if (!lines.length) continue;

      try {
        onEvent(JSON.parse(lines.join("\n")));
      } catch (_) {
        // Skip malformed frames to keep stream resilient.
      }
    }
  }

  if (buffer.trim()) {
    const lines = buffer
      .split("\n")
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trim());
    if (lines.length) onEvent(JSON.parse(lines.join("\n")));
  }
}

function buildAssistantMeta({ language, model, source, score, note }) {
  return {
    language,
    model,
    source,
    score,
    note,
  };
}

async function sendQuestion(question) {
  const cleaned = question.trim();
  if (!cleaned || isSending) return;

  addMessage({
    role: "user",
    text: cleaned,
    lang: /[\u0600-\u06FF]/.test(cleaned) ? "fa" : "en",
    meta: { roleLabel: "You" },
  });

  inputEl.value = "";
  autoGrowTextarea();
  setSendingState(true);

  const llmSettings = readLlmPayload();
  saveSettings();

  const assistantNode = addMessage({
    role: "assistant",
    text: "",
    lang: "en",
    prompt: cleaned,
    loading: true,
    meta: buildAssistantMeta({ language: "en", source: "llm", note: "Thinking" }),
  });

  try {
    let streamLanguage = "en";
    let streamModel = null;
    let streamSource = "llm";
    let streamFallback = false;
    let streamScore = null;

    await askStream(cleaned, llmSettings, (event) => {
      if (event.type === "meta") {
        streamLanguage = event.language || "en";
        streamModel = event.model_used || null;

        updateMessageNode(assistantNode, {
          loading: true,
          lang: streamLanguage,
          meta: buildAssistantMeta({
            language: streamLanguage,
            model: streamModel,
            source: streamSource,
            note: "Streaming",
          }),
        });
        return;
      }

      if (event.type === "token") {
        updateMessageNode(assistantNode, {
          loading: false,
          textAppend: event.text || "",
        });
        return;
      }

      if (event.type === "replace") {
        updateMessageNode(assistantNode, {
          loading: false,
          textReplace: event.text || "",
        });
        return;
      }

      if (event.type === "done") {
        streamSource = event.answer_source || streamSource;
        streamFallback = Boolean(event.fallback_triggered);
        streamScore = highestRetrievalScore(event.retrieval);

        updateMessageNode(assistantNode, {
          loading: false,
          fallback: streamFallback,
          meta: buildAssistantMeta({
            language: streamLanguage,
            model: streamModel,
            source: streamSource,
            score: streamScore,
          }),
        });
      }
    });
  } catch (_) {
    updateMessageNode(assistantNode, {
      loading: false,
      textReplace: "Service error. Please try again.",
      lang: "en",
      fallback: true,
      meta: buildAssistantMeta({ language: "en", source: "api_guard_fallback", note: "Error" }),
    });
  } finally {
    setSendingState(false);
    inputEl.focus();
  }
}

function setFaqModal(open) {
  faqModalEl.setAttribute("aria-hidden", open ? "false" : "true");
  document.body.classList.toggle("modal-open", open);

  if (open) {
    faqSearchEl.value = "";
    renderFaqList("");
    faqSearchEl.focus();
  }
}

function renderFaqList(searchText) {
  const query = searchText.trim().toLowerCase();
  const visibleItems = faqItems.filter((item) => {
    if (!query) return true;
    return [item.question_en, item.question_fa, item.category].some((val) =>
      String(val || "")
        .toLowerCase()
        .includes(query)
    );
  });

  faqListEl.innerHTML = "";

  if (!visibleItems.length) {
    const empty = document.createElement("div");
    empty.className = "faq-empty";
    empty.textContent = "No matching questions found.";
    faqListEl.appendChild(empty);
    return;
  }

  visibleItems.forEach((item) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "faq-item-btn";
    btn.textContent = item.question_en;

    const hint = document.createElement("small");
    hint.textContent = `${item.category} | ${item.question_fa}`;
    btn.appendChild(hint);

    btn.addEventListener("click", () => {
      inputEl.value = item.question_en;
      autoGrowTextarea();
      setFaqModal(false);
      inputEl.focus();
    });

    faqListEl.appendChild(btn);
  });
}

async function loadFaqs() {
  try {
    const resp = await fetch("/faqs");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);

    faqItems = await resp.json();
    renderFaqList(faqSearchEl.value || "");
  } catch (_) {
    faqItems = [];
    faqListEl.innerHTML = "";
    const msg = document.createElement("div");
    msg.className = "faq-empty";
    msg.textContent = "Unable to load frequently asked questions.";
    faqListEl.appendChild(msg);
  }
}

async function copyText(value, chipEl = null) {
  if (!value) return;

  try {
    await navigator.clipboard.writeText(value);
    if (chipEl) {
      chipEl.classList.add("copied");
      setTimeout(() => chipEl.classList.remove("copied"), 900);
    }
  } catch (_) {
    // Ignore clipboard errors in unsupported environments.
  }
}

function runMockConnectionTest() {
  if (!useOverrideEl.checked) return;

  testConnectionEl.disabled = true;
  testConnectionResultEl.className = "test-result";
  testConnectionResultEl.textContent = "Testing...";

  window.setTimeout(() => {
    const hasBaseUrl = baseUrlEl.value.trim().length > 0;
    const hasModel = modelEl.value.trim().length > 0;
    const ok = hasBaseUrl && hasModel;

    testConnectionResultEl.textContent = ok ? "Connection OK (mock)" : "Missing Base URL or model";
    testConnectionResultEl.classList.add(ok ? "ok" : "fail");
    testConnectionEl.disabled = false;
  }, 700);
}

formEl.addEventListener("submit", async (e) => {
  e.preventDefault();
  await sendQuestion(inputEl.value);
});

inputEl.addEventListener("input", autoGrowTextarea);
inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

chatEl.addEventListener("click", async (e) => {
  const chipEl = e.target.closest(".meta-chip");
  if (chipEl?.dataset.copy) {
    await copyText(chipEl.dataset.copy, chipEl);
    return;
  }

  const actionEl = e.target.closest(".msg-action");
  if (!actionEl) return;

  const msgEl = actionEl.closest(".msg");
  if (!msgEl) return;

  const action = actionEl.dataset.action;
  const bubbleText = msgEl.querySelector(".bubble")?.textContent || "";

  if (action === "copy") {
    await copyText(bubbleText, actionEl);
    return;
  }

  if (action === "regenerate") {
    const prompt = msgEl.dataset.prompt || "";
    await sendQuestion(prompt);
    return;
  }

  if (action === "like" || action === "dislike") {
    const isLike = action === "like";
    msgEl.dataset.feedback = isLike ? "like" : "dislike";
    const likeBtn = msgEl.querySelector('[data-action="like"]');
    const dislikeBtn = msgEl.querySelector('[data-action="dislike"]');
    likeBtn?.classList.toggle("active", isLike);
    dislikeBtn?.classList.toggle("active", !isLike);
  }
});

openFaqsEl.addEventListener("click", () => setFaqModal(true));
closeFaqsEl.addEventListener("click", () => setFaqModal(false));
faqModalBackdropEl.addEventListener("click", () => setFaqModal(false));
faqSearchEl.addEventListener("input", (e) => renderFaqList(e.target.value));

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") setFaqModal(false);
});

useOverrideEl.addEventListener("change", () => {
  syncOverrideUI();
  saveSettings();
});

presetEl.addEventListener("change", () => {
  applyPreset(presetEl.value, { force: true });
  saveSettings();
});

[baseUrlEl, modelEl, apiKeyEl].forEach((el) => {
  el.addEventListener("input", saveSettings);
});

testConnectionEl.addEventListener("click", runMockConnectionTest);

toggleApiKeyEl.addEventListener("click", () => {
  const isHidden = apiKeyEl.type === "password";
  apiKeyEl.type = isHidden ? "text" : "password";
  toggleApiKeyEl.textContent = isHidden ? "Hide" : "Show";
});

addMessage({
  role: "assistant",
  text: "Default mode uses your configured backend. Enable override only when you need a temporary model endpoint for testing.",
  lang: "en",
  meta: buildAssistantMeta({ language: "en", source: "llm", note: "System" }),
});

loadSettings();
autoGrowTextarea();
checkHealth();
loadFaqs();
