# AI Projects — Applied B2B AI Engineering

Репозиторий прикладных B2B ИИ-сервисов и агентов на Python и Google Gemini API.

## Проекты

### 1. `01_kp_generator` — ИИ-калькулятор КП и смет для B2B
Веб-сервис для расчёта коммерческих предложений по сырым заявкам из мессенджеров (логистика, аренда спецтехники, сервис).
- **Стек:** Python 3.12, FastAPI, Uvicorn, Google GenAI SDK (`gemini-3.0-flash` / `ListModels`), Vanilla JS, Mobile-First CSS.
- **Архитектура:** LLM извлекает структуру запроса в JSON по справочнику `price_list.json`, расчёт сумм, НДС 12% в тенге и печатный PDF выполняет детерминированный код.

### 2. `02_contract_rag` — ИИ-аудитор и RAG-поиск по B2B-договорам
Прикладной RAG-сервис для проверки рисков и поиска условий по многостраничным договорам (`PDF`, `DOCX`, `TXT`).
- **Стек:** Python 3.12, FastAPI, `pypdf`, `python-docx`, Google GenAI SDK (модели серии Gemini 3), локальный гибридный поиск, автотесты.
- **Архитектура:** парсер извлекает абзацы и таблицы с привязкой к пунктам, поисковый модуль ранжирует фрагменты с учётом словоформ и B2B-синонимов, модель формирует карточки рисков с цитатами.

### 3. `03_b2b_agent` — Автономный B2B ИИ-агент с Tool Calling и SQLite
Диалоговый агент приёма заявок и расчёта смет с вызовом Python-инструментов и записью лидов в локальную БД.
- **Стек:** Python 3.12, FastAPI, SQLite, Google GenAI SDK (`Tool Calling` / `Function Calling`), Vanilla JS.
- **Архитектура:** модель автономно выбирает между 4 инструментами (`get_price_catalog`, `calculate_quote`, `save_lead`, `get_recent_leads`), считает НДС 12% кодом и фиксирует заявки в `SQLite`.

### 4. `04_roadmap_site` — Интерактивный Roadmap & Portfolio (`roadmap.1992ai.com`)
Публичная инженерная карта компетенций и витрина модулей репозитория для размещения на `Cloudflare Pages`: https://roadmap.1992ai.com.
- **Стек:** HTML5, CSS3 (Mobile-First), Vanilla JS (`localStorage`), Cloudflare Pages (`CI/CD`).

### 0. `00_setup_check` — Проверка окружения и токенизации
Диагностический модуль проверки соединения с Gemini API и сравнения расхода токенов (`count_tokens`) для русского и английского языков.