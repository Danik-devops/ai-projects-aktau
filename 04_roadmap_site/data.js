window.ROADMAP_DATA = {
  profile: {
    name: "Daniyar Iskakov",
    role: "Applied AI Engineer & B2B AI Integrator",
    location: "Aktau, Kazakhstan",
    credentials: [
      "Google Cloud Certified — Associate Google Workspace Administrator (2025–2028)",
      "IELTS Academic 6.5 (CEFR B2)"
    ],
    links: [
      {
        label: "Витрина 1992ai.com",
        url: "https://1992ai.com",
        variant: "primary"
      },
      {
        label: "GitHub репозиторий",
        url: "https://github.com/Danik-devops/ai-projects-aktau",
        variant: "secondary"
      }
    ]
  },
  stages: [
    {
      id: "stage-1",
      number: "Этап 1",
      title: "Инженерная среда и диагностика API",
      baseStatus: "done",
      summary: "Настроен рабочий контур разработки, стандарты репозитория и диагностика подключения к моделям Gemini.",
      tags: ["Git", "Python 3.12", "AGENTS.md", ".env", "Google GenAI SDK"],
      tasks: [
        {
          id: "s1-env-standards",
          title: "Git, Python 3.12, модульный стандарт AGENTS.md и изоляция ключей .env",
          detail: "Разделение кода на небольшие модули, секреты вынесены в .env, адаптивный подход к веб-интерфейсам.",
          done: true
        },
        {
          id: "s1-setup-check",
          title: "Проект 00_setup_check — проверка Gemini API",
          detail: "Google GenAI SDK, динамический выбор актуальных моделей серии Gemini 3 через ListModels.",
          done: true
        },
        {
          id: "s1-tokenization",
          title: "Замер токенизации RU/EN через count_tokens",
          detail: "Сравнение расхода токенов для русского и английского текста перед проектированием промптов.",
          done: true
        }
      ]
    },
    {
      id: "stage-2",
      number: "Этап 2",
      title: "Прикладные B2B-сервисы и агент с БД",
      baseStatus: "done",
      summary: "Реализованы три прикладных сервиса на FastAPI и Google Gemini API с детерминированной бизнес-логикой и автотестами.",
      tags: ["FastAPI", "RAG", "Tool Calling", "SQLite", "PDF/DOCX"],
      tasks: [
        {
          id: "s2-kp-generator",
          title: "Проект 01_kp_generator — ИИ-калькулятор КП и смет",
          detail: "FastAPI, строгий JSON по прайсу, детерминированный расчёт НДС 12% в тенге и печатный PDF (А4).",
          done: true
        },
        {
          id: "s2-contract-rag",
          title: "Проект 02_contract_rag — аудитор и RAG-поиск по договорам",
          detail: "Парсинг PDF/DOCX с таблицами и пунктами, гибридный RAG-поиск, карточки рисков с прямыми цитатами.",
          done: true
        },
        {
          id: "s2-b2b-agent",
          title: "Проект 03_b2b_agent — диалоговый агент отдела продаж",
          detail: "Gemini Tool Calling из 4 Python-инструментов, журнал вызовов и сохранение подтверждённых лидов в SQLite.",
          done: true
        }
      ]
    },
    {
      id: "stage-3",
      number: "Этап 3",
      title: "Облачный деплой, DNS и Docker",
      baseStatus: "in_progress",
      summary: "Публикация портфолио на Cloudflare Pages и подготовка контейнерного деплоя Python-бэкенда.",
      tags: ["Cloudflare Pages", "DNS / CNAME", "Docker", "HTTPS"],
      tasks: [
        {
          id: "s3-roadmap-ui",
          title: "Проект 04_roadmap_site — интерактивная статика без сборки",
          detail: "Чистые HTML5, CSS3 и Vanilla JS с mobile-first вёрсткой и локальным сохранением отметок.",
          done: true
        },
        {
          id: "s3-cloudflare-dns",
          title: "Публикация на roadmap.1992ai.com через Cloudflare Pages",
          detail: "Настройка CNAME без затрагивания существующих MX-записей Google Workspace.",
          done: true
        },
        {
          id: "s3-docker-agent",
          title: "Контейнеризация Docker и деплой 03_b2b_agent",
          detail: "Сборка образа и вывод Python-бэкенда на HTTPS-поддомен agent.1992ai.com.",
          done: false
        }
      ]
    },
    {
      id: "stage-4",
      number: "Этап 4",
      title: "Серверные БД и мессенджер-каналы",
      baseStatus: "planned",
      summary: "Переход от локального хранилища к облачной базе с векторным поиском и интеграция с Telegram.",
      tags: ["PostgreSQL", "Supabase", "pgvector", "aiogram 3", "Telegram Bot"],
      tasks: [
        {
          id: "s4-postgres-pgvector",
          title: "Миграция с SQLite на облачный PostgreSQL (Supabase)",
          detail: "Подключение векторного индекса pgvector для масштабируемого семантического поиска.",
          done: false
        },
        {
          id: "s4-telegram-bot",
          title: "Подключение асинхронного Telegram-бота (aiogram 3)",
          detail: "Интеграция бота с ядром B2B-агента и модулем фильтрации вакансий.",
          done: false
        }
      ]
    },
    {
      id: "stage-5",
      number: "Этап 5",
      title: "Оркестрация, MCP и контроль качества (Evals)",
      baseStatus: "planned",
      summary: "Стандартизация интеграций, многошаговые графовые агенты и инженерный контроль безопасности и стоимости.",
      tags: ["MCP", "Google ADK", "LangGraph", "Evals", "Security"],
      tasks: [
        {
          id: "s5-mcp",
          title: "Подключение внешних систем по стандарту Model Context Protocol (MCP)",
          detail: "Унифицированный интерфейс доступа агентов к CRM, документам и внутренним API.",
          done: false
        },
        {
          id: "s5-graph-agents",
          title: "Графовые агенты (Google ADK / LangGraph)",
          detail: "Детерминированные сценарии с ветвлением, памятью состояний и контролем переходов.",
          done: false
        },
        {
          id: "s5-evals-security",
          title: "Автотесты качества ответов (Evals), защита и контроль токенов",
          detail: "Регрессионные проверки ответов, защита от prompt injection и мониторинг стоимости токенов.",
          done: false
        }
      ]
    }
  ]
};
