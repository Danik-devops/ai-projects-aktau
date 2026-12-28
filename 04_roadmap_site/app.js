(() => {
  "use strict";

  const STORAGE_KEY = "roadmap_1992ai_tasks_v1";
  const STATUS_LABELS = {
    done: "Готово",
    in_progress: "В работе",
    planned: "План"
  };

  const data = window.ROADMAP_DATA;
  if (!data || !Array.isArray(data.stages)) {
    return;
  }

  let activeFilter = "all";
  let overrides = loadOverrides();
  let statusNoteTimer = null;

  const elements = {
    profileName: document.getElementById("profile-name"),
    profileRole: document.getElementById("profile-role"),
    profileLocation: document.getElementById("profile-location"),
    credentialsList: document.getElementById("credentials-list"),
    profileLinks: document.getElementById("profile-links"),
    progressSummary: document.getElementById("progress-summary"),
    progressPercent: document.getElementById("progress-percent"),
    progressBarWrap: document.getElementById("progress-bar-wrap"),
    progressFill: document.getElementById("progress-fill"),
    statTotal: document.getElementById("stat-total"),
    statDone: document.getElementById("stat-done"),
    statProgress: document.getElementById("stat-progress"),
    statPlanned: document.getElementById("stat-planned"),
    filterGroup: document.getElementById("filter-group"),
    resetBtn: document.getElementById("reset-btn"),
    statusNote: document.getElementById("status-note"),
    roadmapList: document.getElementById("roadmap-list")
  };

  function loadOverrides() {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return {};
      }
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch (_err) {
      return {};
    }
  }

  function saveOverrides(nextOverrides) {
    try {
      if (Object.keys(nextOverrides).length === 0) {
        window.localStorage.removeItem(STORAGE_KEY);
      } else {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(nextOverrides));
      }
    } catch (_err) {
      showNote("Не удалось сохранить изменения в localStorage.");
    }
  }

  function showNote(message) {
    if (!elements.statusNote) {
      return;
    }
    elements.statusNote.textContent = message;
    if (statusNoteTimer) {
      window.clearTimeout(statusNoteTimer);
    }
    if (message) {
      statusNoteTimer = window.setTimeout(() => {
        elements.statusNote.textContent = "";
      }, 3200);
    }
  }

  function isTaskDone(task) {
    if (Object.prototype.hasOwnProperty.call(overrides, task.id)) {
      return Boolean(overrides[task.id]);
    }
    return Boolean(task.done);
  }

  function getStageStatus(stage) {
    const tasks = stage.tasks || [];
    if (tasks.length === 0) {
      return stage.baseStatus || "planned";
    }
    const doneCount = tasks.filter(isTaskDone).length;
    if (doneCount === tasks.length) {
      return "done";
    }
    if (doneCount > 0) {
      return "in_progress";
    }
    return "planned";
  }

  function renderProfile() {
    const profile = data.profile;
    if (!profile) {
      return;
    }

    if (elements.profileName) {
      elements.profileName.textContent = profile.name;
    }
    if (elements.profileRole) {
      elements.profileRole.textContent = profile.role;
    }
    if (elements.profileLocation) {
      elements.profileLocation.textContent = profile.location;
    }

    if (elements.credentialsList && Array.isArray(profile.credentials)) {
      elements.credentialsList.replaceChildren();
      profile.credentials.forEach((item) => {
        const li = document.createElement("li");
        li.className = "credential-chip";

        const dot = document.createElement("span");
        dot.className = "credential-dot";
        dot.setAttribute("aria-hidden", "true");

        const text = document.createElement("span");
        text.textContent = item;

        li.append(dot, text);
        elements.credentialsList.appendChild(li);
      });
    }

    if (elements.profileLinks && Array.isArray(profile.links)) {
      elements.profileLinks.replaceChildren();
      profile.links.forEach((link) => {
        const a = document.createElement("a");
        a.className = link.variant === "primary" ? "btn btn-primary" : "btn btn-secondary";
        a.href = link.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = link.label;
        elements.profileLinks.appendChild(a);
      });
    }
  }

  function updateSummary() {
    let totalTasks = 0;
    let doneTasks = 0;
    const stageStats = {
      total: data.stages.length,
      done: 0,
      in_progress: 0,
      planned: 0
    };

    data.stages.forEach((stage) => {
      const status = getStageStatus(stage);
      stageStats[status] = (stageStats[status] || 0) + 1;

      (stage.tasks || []).forEach((task) => {
        totalTasks += 1;
        if (isTaskDone(task)) {
          doneTasks += 1;
        }
      });
    });

    const percent = totalTasks > 0 ? Math.round((doneTasks / totalTasks) * 100) : 0;

    elements.progressSummary.textContent = `${doneTasks} из ${totalTasks} задач выполнено`;
    elements.progressPercent.textContent = `${percent}%`;
    elements.progressFill.style.width = `${percent}%`;
    elements.progressBarWrap.setAttribute("aria-valuenow", String(percent));

    elements.statTotal.textContent = String(stageStats.total);
    elements.statDone.textContent = String(stageStats.done);
    elements.statProgress.textContent = String(stageStats.in_progress);
    elements.statPlanned.textContent = String(stageStats.planned);
  }

  function createStageCard(stage) {
    const status = getStageStatus(stage);
    const tasks = stage.tasks || [];
    const doneCount = tasks.filter(isTaskDone).length;
    const stagePercent = tasks.length > 0 ? Math.round((doneCount / tasks.length) * 100) : 0;

    const card = document.createElement("article");
    card.className = "stage-card";
    card.dataset.status = status;

    const header = document.createElement("div");
    header.className = "stage-header";

    const meta = document.createElement("div");
    meta.className = "stage-meta";

    const num = document.createElement("span");
    num.className = "stage-number";
    num.textContent = stage.number;

    const count = document.createElement("span");
    count.className = "stage-count";
    count.textContent = `${doneCount}/${tasks.length} выполнено`;

    meta.append(num, count);

    const badge = document.createElement("span");
    badge.className = `status-badge status-${status}`;
    badge.textContent = STATUS_LABELS[status] || status;

    header.append(meta, badge);

    const title = document.createElement("h3");
    title.className = "stage-title";
    title.textContent = stage.title;

    const summary = document.createElement("p");
    summary.className = "stage-summary";
    summary.textContent = stage.summary;

    card.append(header, title, summary);

    if (Array.isArray(stage.tags) && stage.tags.length > 0) {
      const tagsList = document.createElement("div");
      tagsList.className = "tags-list";
      stage.tags.forEach((tag) => {
        const chip = document.createElement("span");
        chip.className = "tag";
        chip.textContent = tag;
        tagsList.appendChild(chip);
      });
      card.appendChild(tagsList);
    }

    const miniProgress = document.createElement("div");
    miniProgress.className = "stage-mini-progress";
    const miniFill = document.createElement("div");
    miniFill.className = "stage-mini-fill";
    miniFill.style.width = `${stagePercent}%`;
    miniProgress.appendChild(miniFill);
    card.appendChild(miniProgress);

    const taskList = document.createElement("ul");
    taskList.className = "task-list";

    tasks.forEach((task) => {
      const checked = isTaskDone(task);
      const li = document.createElement("li");
      li.className = checked ? "task-item is-done" : "task-item";

      const label = document.createElement("label");
      label.className = "task-label";

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.className = "task-checkbox";
      checkbox.checked = checked;
      checkbox.dataset.taskId = task.id;
      checkbox.dataset.baseDone = String(Boolean(task.done));

      const content = document.createElement("span");
      content.className = "task-content";

      const taskTitle = document.createElement("span");
      taskTitle.className = "task-title";
      taskTitle.textContent = task.title;

      content.appendChild(taskTitle);

      if (task.detail) {
        const taskDetail = document.createElement("span");
        taskDetail.className = "task-detail";
        taskDetail.textContent = task.detail;
        content.appendChild(taskDetail);
      }

      label.append(checkbox, content);
      li.appendChild(label);
      taskList.appendChild(li);
    });

    card.appendChild(taskList);
    return card;
  }

  function renderRoadmap() {
    elements.roadmapList.replaceChildren();

    const filteredStages = data.stages.filter((stage) => {
      if (activeFilter === "all") {
        return true;
      }
      return getStageStatus(stage) === activeFilter;
    });

    if (filteredStages.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "Нет этапов с выбранным статусом.";
      elements.roadmapList.appendChild(empty);
      return;
    }

    filteredStages.forEach((stage) => {
      elements.roadmapList.appendChild(createStageCard(stage));
    });
  }

  function renderAll() {
    updateSummary();
    renderRoadmap();
  }

  function bindEvents() {
    elements.filterGroup.addEventListener("click", (event) => {
      const btn = event.target.closest(".filter-btn");
      if (!btn) {
        return;
      }
      const nextFilter = btn.dataset.filter || "all";
      if (nextFilter === activeFilter) {
        return;
      }
      activeFilter = nextFilter;

      elements.filterGroup.querySelectorAll(".filter-btn").forEach((item) => {
        const isActive = item.dataset.filter === activeFilter;
        item.classList.toggle("active", isActive);
        item.setAttribute("aria-pressed", String(isActive));
      });

      renderRoadmap();
    });

    elements.roadmapList.addEventListener("change", (event) => {
      const checkbox = event.target.closest(".task-checkbox");
      if (!checkbox) {
        return;
      }
      const taskId = checkbox.dataset.taskId;
      const baseDone = checkbox.dataset.baseDone === "true";
      const nextValue = checkbox.checked;

      if (nextValue === baseDone) {
        delete overrides[taskId];
      } else {
        overrides[taskId] = nextValue;
      }

      saveOverrides(overrides);
      renderAll();
    });

    elements.resetBtn.addEventListener("click", () => {
      if (Object.keys(overrides).length === 0) {
        showNote("Локальных отметок нет — показаны базовые статусы.");
        return;
      }

      const confirmed = window.confirm(
        "Сбросить все локальные отметки и вернуть базовые статусы из data.js?"
      );
      if (!confirmed) {
        return;
      }

      overrides = {};
      saveOverrides(overrides);
      renderAll();
      showNote("Локальные отметки сброшены к базовым статусам.");
    });
  }

  renderProfile();
  bindEvents();
  renderAll();
})();
