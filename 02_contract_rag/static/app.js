const el = id => document.getElementById(id);
let documentId = null;

async function request(path, body) {
  const options = {method: 'POST', body};
  if (!(body instanceof FormData)) {
    options.headers = {'Content-Type': 'application/json'};
    options.body = JSON.stringify(body);
  }
  options.signal = AbortSignal.timeout(100000);
  const response = await fetch(path, options);
  let data;
  try { data = await response.json(); }
  catch { throw new Error("Сервер вернул некорректный ответ. Повторите запрос."); }
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Ошибка запроса');
  return data;
}

function card(parent, title, text) {
  const article = document.createElement('article');
  const heading = document.createElement('strong');
  heading.textContent = title;
  const quote = document.createElement('blockquote');
  quote.textContent = text;
  article.append(heading, quote);
  parent.append(article);
}

function sourceTitle(source) {
  return source ? source.section + (source.page ? ' · стр. ' + source.page : '') : 'Пункт не указан';
}

el('upload').onclick = async () => {
  const file = el('file').files[0];
  if (!file) { el('status').textContent = 'Выберите файл.'; return; }
  const form = new FormData();
  form.append('file', file);
  el('status').textContent = 'Загрузка…';
  documentId = null;
  el('audit').disabled = el('ask').disabled = true;
  el('risks').replaceChildren();
  el('answer').replaceChildren();
  try {
    const data = await request('/api/upload', form);
    documentId = data.document_id;
    el('status').textContent = 'Распознано пунктов: ' + data.sections + '. Фрагментов: ' + data.chunks;
    el('audit').disabled = el('ask').disabled = false;
  } catch (error) { el('status').textContent = (error.name === "TimeoutError" ? "Время ожидания истекло. Повторите запрос." : error.message || "Ошибка сервера."); }
};

el('audit').onclick = async () => {
  const out = el('risks');
  out.textContent = 'Проверка…';
  el('audit').disabled = true;
  try {
    const data = await request('/api/audit', {document_id: documentId});
    out.replaceChildren();
    for (const risk of data.risks) {
      card(out, risk.level + ' · ' + sourceTitle(risk.source) + ' — ' + risk.summary, risk.quote);
    }
    if (!data.risks.length) out.textContent = 'Подтверждённых результатов нет.';
  } catch (error) { out.textContent = (error.name === "TimeoutError" ? "Время ожидания истекло. Повторите запрос." : error.message || "Ошибка сервера."); }
  finally { el('audit').disabled = !documentId; }
};

el('ask-form').onsubmit = async event => {
  event.preventDefault();
  const out = el('answer');
  out.textContent = 'Поиск…';
  el('ask').disabled = true;
  try {
    const data = await request('/api/ask', {document_id: documentId, question: el('question').value});
    out.textContent = data.answer;
    for (const source of data.sources) card(out, sourceTitle(source) + ' · ' + source.score, source.text);
  } catch (error) { out.textContent = (error.name === "TimeoutError" ? "Время ожидания истекло. Повторите запрос." : error.message || "Ошибка сервера."); }
  finally { el('ask').disabled = !documentId; }
};

