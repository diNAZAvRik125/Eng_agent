"use strict";

// Простой клиент чата. Токен хранится в localStorage и шлётся как Bearer.
// Весь текст выводим через textContent — это защита от XSS (никакого innerHTML
// для данных, пришедших с сервера/от модели).

const $ = (id) => document.getElementById(id);
const messagesEl = $("messages");
const tokenInput = $("token");
const userLabel = $("user-label");

let token = localStorage.getItem("access_token") || "";

function authHeaders() {
  const h = { "Content-Type": "application/json" };
  if (token) h["Authorization"] = "Bearer " + token;
  return h;
}

function addMessage(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text; // безопасно: не интерпретируем как HTML
  messagesEl.appendChild(div);
  div.scrollIntoView({ behavior: "smooth", block: "end" });
  return div;
}

function addSources(container, sources) {
  if (!sources || !sources.length) return;
  const box = document.createElement("div");
  box.className = "sources";
  const title = document.createElement("b");
  title.textContent = "Источники";
  box.appendChild(title);
  const ul = document.createElement("ul");
  const seen = new Set();
  for (const s of sources) {
    const label = s.section ? `${s.source_file} / ${s.section}` : s.source_file;
    if (seen.has(label)) continue;
    seen.add(label);
    const li = document.createElement("li");
    li.textContent = label;
    ul.appendChild(li);
  }
  box.appendChild(ul);
  container.appendChild(box);
}

async function verifyToken() {
  if (!token) { userLabel.textContent = "не авторизован"; return; }
  try {
    const r = await fetch("/api/me", { headers: authHeaders() });
    if (r.ok) {
      const data = await r.json();
      userLabel.textContent = "вы вошли как: " + data.user;
    } else {
      userLabel.textContent = "токен отклонён";
    }
  } catch (e) {
    userLabel.textContent = "сервер недоступен";
  }
}

$("login-btn").addEventListener("click", () => {
  token = tokenInput.value.trim();
  localStorage.setItem("access_token", token);
  tokenInput.value = "";
  verifyToken();
});

$("ask-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const qEl = $("question");
  const question = qEl.value.trim();
  if (question.length < 2) return;

  addMessage("user", question);
  qEl.value = "";
  const sendBtn = $("send-btn");
  sendBtn.disabled = true;
  const pending = addMessage("assistant", "…");

  try {
    const r = await fetch("/chat", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ question }),
    });

    if (r.status === 401) {
      pending.className = "msg error";
      pending.textContent = "Нужен корректный токен доступа. Введите его сверху и нажмите «Войти».";
      return;
    }
    if (r.status === 429) {
      pending.className = "msg error";
      pending.textContent = "Слишком много запросов. Подождите минуту.";
      return;
    }
    if (!r.ok) {
      pending.className = "msg error";
      pending.textContent = "Ошибка сервера. Попробуйте позже.";
      return;
    }

    const data = await r.json();
    pending.textContent = data.answer || "(пустой ответ)";
    addSources(pending, data.sources);
  } catch (e) {
    pending.className = "msg error";
    pending.textContent = "Сеть недоступна.";
  } finally {
    sendBtn.disabled = false;
  }
});

verifyToken();
