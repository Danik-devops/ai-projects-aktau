const form = document.getElementById("kp-form");
const submitBtn = document.getElementById("submit-btn");
const errorBox = document.getElementById("error-box");
const resultSection = document.getElementById("result-section");
const resultText = document.getElementById("result-text");
const modelBadge = document.getElementById("model-badge");
const copyBtn = document.getElementById("copy-btn");

function showError(message) {
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
}

function hideError() {
  errorBox.textContent = "";
  errorBox.classList.add("hidden");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError();

  const formData = new FormData(form);
  const payload = {
    company_name: String(formData.get("company_name") || "").trim(),
    raw_request: String(formData.get("raw_request") || "").trim(),
    tone: String(formData.get("tone") || "business"),
  };

  submitBtn.disabled = true;
  submitBtn.textContent = "Формируем КП...";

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

    resultText.textContent = data.proposal;
    modelBadge.textContent = `Модель: ${data.model}`;
    resultSection.classList.remove("hidden");
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    showError(err instanceof Error ? err.message : "Ошибка соединения с сервером");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Сформировать КП";
  }
});

copyBtn.addEventListener("click", async () => {
  const text = resultText.textContent || "";
  if (!text) return;

  try {
    await navigator.clipboard.writeText(text);
    const original = copyBtn.textContent;
    copyBtn.textContent = "Скопировано!";
    setTimeout(() => {
      copyBtn.textContent = original;
    }, 1800);
  } catch {
    showError("Не удалось скопировать текст. Выделите и скопируйте его вручную.");
  }
});
