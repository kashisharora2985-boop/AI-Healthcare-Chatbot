/**
 * AI Healthcare Chatbot — frontend
 *
 * Sends POST { "message": "..." } to the Flask backend and shows { "reply": "..." }.
 * Backend: http://localhost:5000/chat (see config.json backendAPIURL)
 *
 * Run backend:
 *   pip install flask pandas flask-cors
 *   python app.py
 * Open UI at: http://localhost:5000 (or http://127.0.0.1:5500 if using Live Server)
 */

(function () {
  "use strict";

  /** Default API URL — will be overridden by config.json if available */
  const CHAT_API_URL = "http://localhost:5000/chat";

  const messagesEl = document.getElementById("messages");
  const formEl = document.getElementById("chatForm");
  const promptEl = document.getElementById("prompt");
  const sendBtn = document.getElementById("sendBtn");
  const clearBtn = document.getElementById("clearBtn");

  /** Resolved URL (config.json can override backendAPIURL if needed) */
  let chatUrl = CHAT_API_URL;

  let configLoaded = false;

  async function loadConfig() {
    try {
      const res = await fetch("./config.json", { cache: "no-store" });
      if (!res.ok) {
        console.warn("config.json not found, using default backend URL");
        chatUrl = CHAT_API_URL;
        return;
      }
      const cfg = await res.json();
      if (cfg.backendAPIURL && typeof cfg.backendAPIURL === "string") {
        const u = cfg.backendAPIURL.trim();
        if (u) {
          chatUrl = u;
          console.log("Backend URL from config:", chatUrl);
        }
      }
    } catch (err) {
      console.warn("Error loading config.json:", err.message);
      chatUrl = CHAT_API_URL;
    } finally {
      configLoaded = true;
    }
  }

  function scrollMessagesToBottom() {
    messagesEl.scrollTo({ top: messagesEl.scrollHeight, behavior: "smooth" });
  }

  function appendMessage(role, text) {
    const wrap = document.createElement("div");
    wrap.className = "message " + (role === "user" ? "user" : "bot");

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;

    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = role === "user" ? "You" : "Assistant";

    wrap.appendChild(bubble);
    wrap.appendChild(meta);
    messagesEl.appendChild(wrap);
    scrollMessagesToBottom();
  }

  function setLoading(loading) {
    sendBtn.disabled = loading;
    promptEl.disabled = loading;
  }

  function appendTyping() {
    const wrap = document.createElement("div");
    wrap.className = "message bot typing";
    wrap.id = "typingIndicator";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = "Thinking…";
    wrap.appendChild(bubble);
    messagesEl.appendChild(wrap);
    scrollMessagesToBottom();
  }

  function removeTyping() {
    const el = document.getElementById("typingIndicator");
    if (el) el.remove();
  }

  /**
   * POST JSON to Flask: { "message": "user symptoms" } → { "reply": "..." }
   */
  async function sendToBackend(message) {
    const url = chatUrl || CHAT_API_URL;
    const res = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ message }),
    });

    const data = await res.json().catch(function () {
      return {};
    });

    if (!res.ok) {
      const errText = data.reply || data.error || res.statusText || "Request failed";
      throw new Error(errText);
    }

    if (typeof data.reply !== "string") {
      throw new Error("Invalid response from server.");
    }

    return data.reply;
  }

  async function onSubmit(e) {
    e.preventDefault();
    const text = (promptEl.value || "").trim();
    if (!text) return;

    if (!configLoaded) {
      await loadConfig();
    }

    appendMessage("user", text);
    promptEl.value = "";
    promptEl.style.height = "auto";

    setLoading(true);
    appendTyping();

    try {
      const reply = await sendToBackend(text);
      removeTyping();
      appendMessage("bot", reply);
    } catch (err) {
      removeTyping();
      appendMessage(
        "bot",
        "Could not reach the server. Make sure backend is running:\n" +
          "  1. pip install flask pandas flask-cors\n" +
          "  2. python app.py\n" +
          "  3. Open http://localhost:5000 in your browser\n" +
          "Details: " + (err && err.message ? err.message : "Network error")
      );
    } finally {
      setLoading(false);
      promptEl.focus();
    }
  }

  function onInputAutoResize() {
    promptEl.style.height = "auto";
    promptEl.style.height = Math.min(promptEl.scrollHeight, 160) + "px";
  }

  function onClear() {
    messagesEl.innerHTML = "";
    appendMessage(
      "bot",
      "Chat cleared. Describe your symptoms (for example fever, cough, fatigue) and I will match them to our reference data."
    );
  }

  promptEl.addEventListener("input", onInputAutoResize);
  promptEl.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      formEl.requestSubmit();
    }
  });

  formEl.addEventListener("submit", onSubmit);
  clearBtn.addEventListener("click", onClear);

  function boot() {
    loadConfig().then(function () {
      console.info("Chat API:", chatUrl || CHAT_API_URL);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
