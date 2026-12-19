"use strict";

const composer = document.querySelector("#composer");
const input = document.querySelector("#query");
const send = document.querySelector("#send");
const messages = document.querySelector("#messages");
const progress = document.querySelector("#progress");
const catalog = document.querySelector("#products");
const catalogStatus = document.querySelector("#catalog-status");
const dateFormat = new Intl.DateTimeFormat("es-CO", {
  dateStyle: "medium", timeStyle: "short", timeZone: "America/Bogota"
});
const humanFallback = "No pude verificar el inventario. Consulta a una persona de la farmacia.";
const clarification = {
  unknown: "Si no puedes identificar el producto, solicita ayuda a un asesor.",
  ambiguous: "Si necesitas ayuda para elegir el producto, consulta a un asesor."
};
let pending = false;

function renderMessage(sender, text, result) {
  const item = document.createElement("li");
  item.className = `message ${sender}`;
  const label = document.createElement("strong");
  label.textContent = sender === "user" ? "Tú" : "Asistente";
  const content = document.createElement("p");
  content.textContent = text;
  item.append(label, content);

  if (result?.evidence) {
    const evidence = document.createElement("small");
    const time = new Date(result.checked_at);
    const details = [
      result.sku,
      result.evidence,
      Number.isNaN(time.valueOf()) ? null : `Consulta: ${dateFormat.format(time)} (Bogotá)`
    ];
    evidence.textContent = details.filter(Boolean).join(" · ");
    item.append(evidence);
  }
  messages.append(item);
  messages.scrollTop = messages.scrollHeight;
}

function enterExample(query) {
  input.value = query;
  input.focus();
}

async function loadCatalog() {
  try {
    const response = await fetch("/api/catalogo", {cache: "no-store"});
    if (!response.ok) throw new Error("catalog unavailable");
    const {products} = await response.json();
    for (const product of products) {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = product.name;
      button.addEventListener("click", () => enterExample(`¿Hay ${product.name} disponible?`));
      item.append(button);
      catalog.append(item);
    }
    catalogStatus.textContent = `${products.length} productos`;
  } catch {
    catalogStatus.textContent = "No se pudo cargar el catálogo.";
  }
}

for (const button of document.querySelectorAll("[data-query]")) {
  button.addEventListener("click", () => enterExample(button.dataset.query));
}
composer.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = input.value.trim();
  if (pending) return;
  if (!query) {
    progress.textContent = "Escribe una consulta.";
    return;
  }

  pending = true;
  send.disabled = true;
  input.value = "";
  progress.textContent = "Consultando inventario…";
  renderMessage("user", query);

  const attempt = new AbortController();
  const timeout = setTimeout(() => attempt.abort(), 8000);
  try {
    const response = await fetch("/api/consultar", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({query}),
      signal: attempt.signal
    });
    if (!response.ok) throw new Error("query unavailable");
    const result = await response.json();
    const help = clarification[result.status];
    renderMessage("assistant", help ? `${result.message} ${help}` : result.message, result);
  } catch {
    renderMessage("assistant", humanFallback);
  } finally {
    clearTimeout(timeout);
    pending = false;
    send.disabled = false;
    progress.textContent = "";
  }
});
loadCatalog();