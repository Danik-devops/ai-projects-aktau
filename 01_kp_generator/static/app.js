const form = document.getElementById("kp-form");
const submitBtn = document.getElementById("submit-btn");
const errorBox = document.getElementById("error-box");
const resultSection = document.getElementById("result-section");
const resultText = document.getElementById("result-text");
const quoteTitleEl = document.getElementById("quote-title");
const modelBadge = document.getElementById("model-badge");
const itemsListEl = document.getElementById("items-list");
const addItemBtn = document.getElementById("add-item-btn");
const subtotalEl = document.getElementById("subtotal-val");
const vatRowEl = document.getElementById("vat-row");
const vatEl = document.getElementById("vat-val");
const totalEl = document.getElementById("total-val");
const includeVatEl = document.getElementById("include-vat");
const copyBtn = document.getElementById("copy-btn");
const pdfBtn = document.getElementById("pdf-btn");
const printSheetEl = document.getElementById("print-sheet");

const companyInput = document.getElementById("company-name");
const binInput = document.getElementById("company-bin");
const phoneInput = document.getElementById("company-phone");
const cityInput = document.getElementById("company-city");
const rawRequestInput = document.getElementById("raw-request");

const STORAGE_KEY = "b2b_kp_supplier_v1";

const state = {
  title: "Коммерческое предложение",
  intro: "",
  items: [],
  terms: [],
  closing: "",
  model: "",
};

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmtKzt(num) {
  const n = Math.round(Number(num) || 0);
  return n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " ₸";
}

function loadSupplier() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    if (saved.company_name) companyInput.value = saved.company_name;
    if (saved.company_bin) binInput.value = saved.company_bin;
    if (saved.company_phone) phoneInput.value = saved.company_phone;
    if (saved.company_city) cityInput.value = saved.company_city;
    if (typeof saved.include_vat === "boolean") includeVatEl.checked = saved.include_vat;
  } catch {}
}

function saveSupplier() {
  localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      company_name: companyInput.value.trim(),
      company_bin: binInput.value.trim(),
      company_phone: phoneInput.value.trim(),
      company_city: cityInput.value.trim(),
      include_vat: includeVatEl.checked,
    })
  );
}

document.querySelectorAll(".chip").forEach((btn) => {
  btn.addEventListener("click", () => {
    rawRequestInput.value = btn.dataset.sample || "";
    rawRequestInput.focus();
  });
});

function getSelectedTone() {
  const checked = form.querySelector('input[name="tone"]:checked');
  return checked ? checked.value : "business";
}

function renderItems() {
  itemsListEl.innerHTML = "";
  state.items.forEach((item, idx) => {
    const rowSum = Math.round((Number(item.qty) || 0) * (Number(item.price) || 0));
    const card = document.createElement("div");
    card.className = "item-card";
    card.innerHTML = `
      <input type="text" data-idx="${idx}" data-field="name" value="${esc(item.name)}" placeholder="Наименование позиции" />
      <div class="item-subgrid">
        <input type="text" data-idx="${idx}" data-field="unit" value="${esc(item.unit)}" placeholder="Ед." />
        <input type="number" step="0.5" min="0" data-idx="${idx}" data-field="qty" value="${esc(item.qty)}" placeholder="Кол-во" />
        <input type="number" step="1000" min="0" data-idx="${idx}" data-field="price" value="${esc(item.price)}" placeholder="Ставка без НДС, ₸" />
        <button type="button" class="btn-del" data-del="${idx}" title="Удалить">✕</button>
      </div>
      <div class="item-sum" id="row-sum-${idx}">Сумма: ${fmtKzt(rowSum)}</div>
    `;
    itemsListEl.appendChild(card);
  });
}

itemsListEl.addEventListener("input", (e) => {
  const target = e.target;
  const idx = Number(target.dataset.idx);
  const field = target.dataset.field;
  if (Number.isNaN(idx) || !field || !state.items[idx]) return;

  if (field === "qty" || field === "price") {
    state.items[idx][field] = Number(target.value) || 0;
  } else {
    state.items[idx][field] = target.value;
  }
  const rowSum = Math.round((Number(state.items[idx].qty) || 0) * (Number(state.items[idx].price) || 0));
  const sumEl = document.getElementById(`row-sum-${idx}`);
  if (sumEl) sumEl.textContent = `Сумма: ${fmtKzt(rowSum)}`;
  recalcAndSync();
});

itemsListEl.addEventListener("click", (e) => {
  const delIdx = e.target.dataset.del;
  if (delIdx === undefined) return;
  state.items.splice(Number(delIdx), 1);
  renderItems();
  recalcAndSync();
});

addItemBtn.addEventListener("click", () => {
  state.items.push({ name: "Дополнительная услуга", unit: "усл.", qty: 1, price: 100000 });
  renderItems();
  recalcAndSync();
});

[companyInput, binInput, phoneInput, cityInput, includeVatEl].forEach((el) => {
  el.addEventListener("input", () => {
    saveSupplier();
    if (!resultSection.classList.contains("hidden")) recalcAndSync();
  });
});

form.querySelectorAll('input[name="tone"]').forEach((el) => {
  el.addEventListener("change", () => {
    if (!resultSection.classList.contains("hidden")) recalcAndSync();
  });
});

function recalcAndSync() {
  const company = companyInput.value.trim() || "Поставщик";
  const bin = binInput.value.trim();
  const phone = phoneInput.value.trim();
  const city = cityInput.value.trim() || "г. Актау";
  const withVat = includeVatEl.checked;
  const tone = getSelectedTone();

  const subtotal = state.items.reduce(
    (acc, it) => acc + Math.round((Number(it.qty) || 0) * (Number(it.price) || 0)),
    0
  );
  const vat = withVat ? Math.round(subtotal * 0.12) : 0;
  const total = subtotal + vat;

  subtotalEl.textContent = fmtKzt(subtotal);
  vatRowEl.style.display = withVat ? "flex" : "none";
  vatEl.textContent = fmtKzt(vat);
  totalEl.textContent = fmtKzt(total);

  const lines = [];
  if (tone === "whatsapp") {
    lines.push(`*${state.title}*`);
    lines.push(`Поставщик: ${company}${city ? " (" + city + ")" : ""}`);
    if (phone) lines.push(`Тел./WhatsApp: ${phone}`);
    lines.push("");
    if (state.intro) lines.push(state.intro + "\n");
    lines.push("*Расчёт стоимости:*");
    state.items.forEach((it, i) => {
      const rSum = Math.round((Number(it.qty) || 0) * (Number(it.price) || 0));
      lines.push(`${i + 1}. ${it.name} — ${it.qty} ${it.unit} × ${fmtKzt(it.price)} = *${fmtKzt(rSum)}*`);
    });
    lines.push("");
    if (withVat) {
      lines.push(`Сумма без НДС: ${fmtKzt(subtotal)}`);
      lines.push(`НДС 12%: ${fmtKzt(vat)}`);
      lines.push(`*ИТОГО с НДС: ${fmtKzt(total)}*`);
    } else {
      lines.push(`*ИТОГО (без НДС): ${fmtKzt(total)}*`);
    }
  } else {
    lines.push(state.title.toUpperCase());
    lines.push(`Поставщик: ${company}${bin ? " | БИН " + bin : ""}${city ? " | " + city : ""}`);
    if (phone) lines.push(`Контакты: ${phone}`);
    lines.push("");
    if (state.intro) lines.push(state.intro + "\n");
    lines.push("Спецификация и расчёт:");
    state.items.forEach((it, i) => {
      const rSum = Math.round((Number(it.qty) || 0) * (Number(it.price) || 0));
      lines.push(`${i + 1}. ${it.name} | ${it.qty} ${it.unit} × ${fmtKzt(it.price)} = ${fmtKzt(rSum)}`);
    });
    lines.push("");
    if (withVat) {
      lines.push(`Итого без НДС: ${fmtKzt(subtotal)}`);
      lines.push(`НДС (12%): ${fmtKzt(vat)}`);
      lines.push(`ВСЕГО К ОПЛАТЕ С НДС: ${fmtKzt(total)}`);
    } else {
      lines.push(`ВСЕГО К ОПЛАТЕ (БЕЗ НДС): ${fmtKzt(total)}`);
    }
  }

  if (state.terms.length) {
    lines.push("\nУсловия:");
    state.terms.forEach((t) => lines.push(`• ${t}`));
  }
  if (state.closing) lines.push("\n" + state.closing);
  resultText.textContent = lines.join("\n");

  const today = new Date().toLocaleDateString("ru-RU");
  const docNum = "КП-" + new Date().toISOString().slice(2, 10).replace(/-/g, "");
  const rowsHtml = state.items
    .map((it, i) => {
      const rSum = Math.round((Number(it.qty) || 0) * (Number(it.price) || 0));
      return `<tr>
        <td>${i + 1}</td>
        <td>${esc(it.name)}</td>
        <td>${esc(it.unit)}</td>
        <td class="p-num">${esc(it.qty)}</td>
        <td class="p-num">${fmtKzt(it.price)}</td>
        <td class="p-num">${fmtKzt(rSum)}</td>
      </tr>`;
    })
    .join("");

  const termsHtml = state.terms.map((t) => `<li>${esc(t)}</li>`).join("");

  printSheetEl.innerHTML = `
    <div class="p-header">
      <div>
        <div class="p-company">${esc(company)}</div>
        <div>${esc(city)}${bin ? " • БИН: " + esc(bin) : ""}</div>
        ${phone ? `<div>Тел. / WhatsApp: ${esc(phone)}</div>` : ""}
      </div>
      <div class="p-meta">
        <div><strong>Исх. № ${docNum}</strong></div>
        <div>Дата: ${today}</div>
      </div>
    </div>
    <div class="p-title">${esc(state.title)}</div>
    <p>${esc(state.intro)}</p>
    <table class="p-table">
      <thead>
        <tr>
          <th>№</th>
          <th>Наименование услуг / работ</th>
          <th>Ед.</th>
          <th class="p-num">Кол-во</th>
          <th class="p-num">Ставка, ₸</th>
          <th class="p-num">Сумма, ₸</th>
        </tr>
      </thead>
      <tbody>${rowsHtml}</tbody>
    </table>
    <div class="p-totals">
      <div><span>Итого без НДС:</span><span>${fmtKzt(subtotal)}</span></div>
      ${withVat ? `<div><span>НДС 12%:</span><span>${fmtKzt(vat)}</span></div>` : ""}
      <div class="p-grand"><span>ВСЕГО ${withVat ? "С НДС" : "БЕЗ НДС"}:</span><span>${fmtKzt(total)}</span></div>
    </div>
    ${termsHtml ? `<p><strong>Условия выполнения и оплаты:</strong></p><ul>${termsHtml}</ul>` : ""}
    <p>${esc(state.closing)}</p>
    <div class="p-sign">
      <div>С уважением,<br/><strong>${esc(company)}</strong></div>
      <div>Подпись / М.П. ______________________</div>
    </div>
  `;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.classList.add("hidden");
  saveSupplier();

  const payload = {
    company_name: companyInput.value.trim(),
    raw_request: rawRequestInput.value.trim(),
    tone: getSelectedTone(),
    include_vat: includeVatEl.checked,
  };

  submitBtn.disabled = true;
  submitBtn.textContent = "Считаем смету и формируем КП...";

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Не удалось сформировать КП");
    }

    state.title = data.title || "Коммерческое предложение";
    state.intro = data.intro || "";
    state.items = Array.isArray(data.items) ? data.items : [];
    state.terms = Array.isArray(data.terms) ? data.terms : [];
    state.closing = data.closing || "";
    state.model = data.model || "";

    quoteTitleEl.textContent = state.title;
    modelBadge.textContent = `Модель: ${state.model}`;
    renderItems();
    recalcAndSync();

    resultSection.classList.remove("hidden");
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    errorBox.textContent = err instanceof Error ? err.message : "Ошибка соединения с сервером";
    errorBox.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Рассчитать смету и сформировать КП";
  }
});

copyBtn.addEventListener("click", async () => {
  const text = resultText.textContent || "";
  if (!text) return;
  await navigator.clipboard.writeText(text);
  const orig = copyBtn.textContent;
  copyBtn.textContent = "Скопировано!";
  setTimeout(() => (copyBtn.textContent = orig), 1800);
});

pdfBtn.addEventListener("click", () => {
  const prevTitle = document.title;
  const cleanCompany = (companyInput.value.trim() || "KP").replace(/[^\wа-яА-ЯёЁ0-9_-]+/g, "_");
  document.title = `КП_${cleanCompany}_${new Date().toISOString().slice(0, 10)}`;
  window.print();
  document.title = prevTitle;
});

loadSupplier();