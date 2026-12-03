const API_URL = "http://localhost:5000/chat";

function getTime() {
  return new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
}

async function sendMessage() {
  const input   = document.getElementById("userInput");
  const sendBtn = document.getElementById("sendBtn");
  const message = input.value.trim();
  if (!message) return;

  addUserMessage(message);
  input.value   = "";
  sendBtn.disabled = true;
  addLoadingMessage();

  try {
    const res  = await fetch(API_URL, {
      method:  "POST",
      headers: {"Content-Type": "application/json"},
      body:    JSON.stringify({message})
    });
    const data = await res.json();
    removeLoading();
    addBotMessage(data.reply);
  } catch (err) {
    removeLoading();
    addBotMessage("Cannot connect to server!\n\nMake sure:\n1. Flask is running (python backend/app.py)\n2. Ollama is running (ollama serve)");
  }

  sendBtn.disabled = false;
  scrollBottom();
}

function addUserMessage(text) {
  const div = document.createElement("div");
  div.className = "message user";
  div.innerHTML = `
    <div class="user-avatar">U</div>
    <div class="message-bubble">
      <div class="message-text">${escapeHtml(text)}</div>
      <div class="message-time">${getTime()}</div>
    </div>`;
  document.getElementById("messages").appendChild(div);
  scrollBottom();
}

function addBotMessage(rawText) {
  const div = document.createElement("div");
  div.className = "message bot";
  div.innerHTML = `
    <div class="bot-avatar">⚡</div>
    <div class="message-bubble">
      <div class="message-text">${formatBotReply(rawText)}</div>
      <div class="message-time">${getTime()}</div>
    </div>`;
  document.getElementById("messages").appendChild(div);
  scrollBottom();
}

function formatBotReply(text) {
  const lines  = text.split("\n");
  let html     = "";
  let inCard   = false;
  let cardHTML = "";

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (!line) {
      if (inCard && cardHTML) {
        html    += `<div class="hack-card">${cardHTML}</div>`;
        cardHTML = "";
        inCard   = false;
      }
      continue;
    }

    // Hackathon card start — line starts with number and trophy
    if (/^\d+\.\s*🏆/.test(line)) {
      if (inCard && cardHTML) {
        html    += `<div class="hack-card">${cardHTML}</div>`;
        cardHTML = "";
      }
      inCard   = true;
      const name = line.replace(/^\d+\.\s*🏆\s*/, "").trim();
      cardHTML = `<div class="hack-name">🏆 ${escapeHtml(name)}</div>`;
      continue;
    }

    // Card detail lines
    if (inCard) {
      if (line.startsWith("📅")) {
        cardHTML += `<div class="hack-detail"><span>📅</span><span>${escapeHtml(line.replace("📅", "").trim())}</span></div>`;
      } else if (line.startsWith("📍")) {
        cardHTML += `<div class="hack-detail"><span>📍</span><span>${escapeHtml(line.replace("📍", "").trim())}</span></div>`;
      } else if (line.startsWith("🔗")) {
        const url = line.replace("🔗", "").trim();
        cardHTML += `<div class="hack-detail"><span>🔗</span><a href="${url}" target="_blank" class="hack-link">Register Here →</a></div>`;
      } else if (line.startsWith("📝")) {
        cardHTML += `<div class="hack-detail"><span>📝</span><span style="color:#666;font-size:12px;">${escapeHtml(line.replace("📝", "").trim())}</span></div>`;
      } else {
        // End of card
        html    += `<div class="hack-card">${cardHTML}</div>`;
        cardHTML = "";
        inCard   = false;
        html    += renderNormalLine(line);
      }
      continue;
    }

    // Section headers (📍 In-person, 🌐 Online)
    if (line.startsWith("📍 In") || line.startsWith("🌐 Online") ||
        line.startsWith("📍 ") && line.endsWith(":")) {
      html += `<div class="hack-section">${escapeHtml(line)}</div>`;
      continue;
    }

    // Tip/reminder lines
    if (line.startsWith("💡") || line.startsWith("📌")) {
      html += `<div class="bot-tip">${escapeHtml(line)}</div>`;
      continue;
    }

    // Ending lines (Good luck, All the best etc)
    if (line.includes("💪") || line.includes("🔥") && line.length < 60) {
      html += `<div class="bot-ending">${escapeHtml(line)}</div>`;
      continue;
    }

    // Normal line
    html += renderNormalLine(line);
  }

  // Close any open card
  if (inCard && cardHTML) {
    html += `<div class="hack-card">${cardHTML}</div>`;
  }

  return html || `<div class="bot-line">${escapeHtml(text)}</div>`;
}

function renderNormalLine(line) {
  // Bold text **...**
  line = line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  // Bullet points
  if (line.startsWith("•") || line.startsWith("-")) {
    return `<div class="bot-line" style="padding-left:12px;">${escapeHtml(line)}</div>`;
  }
  return `<div class="bot-line">${escapeHtml(line)}</div>`;
}

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function addLoadingMessage() {
  const div = document.createElement("div");
  div.className = "message bot loading";
  div.id        = "loading-msg";
  div.innerHTML = `
    <div class="bot-avatar">⚡</div>
    <div class="message-bubble">
      <div class="message-text">
        <div class="typing"><span></span><span></span><span></span></div>
        <div style="font-size:12px;color:#444;margin-top:6px;">Searching...</div>
      </div>
    </div>`;
  document.getElementById("messages").appendChild(div);
  scrollBottom();
}

function removeLoading() {
  const el = document.getElementById("loading-msg");
  if (el) el.remove();
}

function scrollBottom() {
  const m = document.getElementById("messages");
  m.scrollTop = m.scrollHeight;
}

function handleKey(e) {
  if (e.key === "Enter") sendMessage();
}

function quickSearch(text) {
  document.getElementById("userInput").value = text;
  sendMessage();
}