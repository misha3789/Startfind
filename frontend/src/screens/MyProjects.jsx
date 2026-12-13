import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import ProjectForm from "./ProjectForm.jsx";
import ProjectDetails from "./ProjectDetails.jsx";
import { clearDraft, readDraft } from "../drafts.js";

const FILTERS = [
  { id: "all", label: "Все" },
  { id: "open", label: "Идёт набор" },
  { id: "draft", label: "Черновики" },
  { id: "paused", label: "Приостановлены" },
  { id: "completed", label: "Завершены" },
];
const statusLabels = { draft: "Черновик", active: "Опубликован", completed: "Завершён", archived: "В архиве" };
const recruitmentLabels = { draft: "Не опубликован", open: "Идёт набор", closed: "Набор приостановлен" };
const dateLabel = (value) => value ? new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium" }).format(new Date(value)) : "—";

function matchesFilter(project, filter) {
  if (filter === "open") return project.status === "active" && project.recruitment_status === "open";
  if (filter === "draft") return project.status === "draft";
  if (filter === "paused") return project.status === "active" && project.recruitment_status === "closed";
  if (filter === "completed") return ["completed", "archived"].includes(project.status);
  return true;
}

export default function MyProjects({ user }) {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [creating, setCreating] = useState(false);
  const [editingProject, setEditingProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [savedDraft, setSavedDraft] = useState(() => Boolean(readDraft(`project:${user.id}:new`, null)));
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [deletingProjectId, setDeletingProjectId] = useState(null);
  const [confirmLocalDraftDelete, setConfirmLocalDraftDelete] = useState(false);
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setProjects(await api.getMyProjects());
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }, []);

  async function deleteProject(project) {
    setDeletingProjectId(project.id);
    setError(null);
    try {
      await api.deleteProject(project.id);
      setProjects((items) => items.filter((item) => item.id !== project.id));
      setConfirmDeleteId(null);
      clearDraft(`project:${user.id}:${project.id}`);
      clearDraft(`project:${user.id}:new`);
      setSavedDraft(Boolean(readDraft(`project:${user.id}:new`, null)));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setDeletingProjectId(null);
    }
  }

  function deleteLocalDraft() {
    clearDraft(`project:${user.id}:new`);
    setSavedDraft(false);
    setConfirmLocalDraftDelete(false);
  }

  useEffect(() => { load(); }, [load]);

  const counts = useMemo(() => ({
    total: projects.length,
    open: projects.filter((item) => item.status === "active" && item.recruitment_status === "open").length,
    drafts: projects.filter((item) => item.status === "draft").length,
    paused: projects.filter((item) => item.status === "active" && item.recruitment_status === "closed").length,
  }), [projects]);

  const visible = useMemo(() => projects.filter((project) => {
    const term = query.trim().toLowerCase();
    const matchesQuery = !term || [project.title, project.topic, project.stage, project.description]
      .some((value) => (value || "").toLowerCase().includes(term));
    return matchesFilter(project, filter) && matchesQuery;
  }), [projects, query, filter]);

  if (selected) {
    return (
      <ProjectDetails
        project={selected}
        currentUserId={user.id}
        activeRole="founder"
        onBack={() => { setSelected(null); load(); }}
        onChanged={(project) => { setSelected(project); load(); }}
        onDeleted={() => {
          clearDraft(`project:${user.id}:${selected.id}`);
          clearDraft(`project:${user.id}:new`);
          setSelected(null);
          setSavedDraft(Boolean(readDraft(`project:${user.id}:new`, null)));
          load();
        }}
        onEdit={(project) => { setSelected(null); setEditingProject(project); }}
      />
    );
  }
  if (editingProject) {
    return (
      <ProjectForm
        userId={user.id}
        initialProject={editingProject}
        onCancel={() => setEditingProject(null)}
        onCreated={(project) => { setEditingProject(null); setSelected(project); load(); }}
      />
    );
  }
  if (creating) {
    return (
      <ProjectForm
        userId={user.id}
        onCancel={() => {
          setCreating(false);
          setSavedDraft(Boolean(readDraft(`project:${user.id}:new`, null)));
          load();
        }}
        onCreated={(project) => { setCreating(false); setSavedDraft(false); setSelected(project); load(); }}
      />
    );
  }

  return (
    <section className="my-projects-screen">
      <div className="screen-heading">
        <div><span className="eyebrow">ВАША СТАРТАП-СТУДИЯ</span><h1>Мои проекты</h1><p className="muted">Управляйте продуктами, вакансиями и движением вашей команды.</p></div>
        <button className="primary-button" onClick={() => setCreating(true)}><Icon name="plus" size={16} /> Новый проект</button>
      </div>

      <div className="project-overview-stats">
        <div><span className="overview-stat-icon"><Icon name="building" size={17} /></span><strong>{loading ? "—" : counts.total}</strong><small>Всего проектов</small></div>
        <div><span className="overview-stat-icon overview-stat-green"><Icon name="users" size={17} /></span><strong>{loading ? "—" : counts.open}</strong><small>Набор открыт</small></div>
        <div><span className="overview-stat-icon overview-stat-orange"><Icon name="clock" size={17} /></span><strong>{loading ? "—" : counts.drafts}</strong><small>Черновики</small></div>
        <div><span className="overview-stat-icon overview-stat-violet"><Icon name="grid" size={17} /></span><strong>{loading ? "—" : counts.paused}</strong><small>Приостановлены</small></div>
      </div>

      <ErrorMessage error={error} />
      {savedDraft && !creating && (
        <div className="resume-draft-banner">
          <span className="draft-banner-icon"><span>✦</span></span>
          <div><strong>У вас есть незавершённый проект</strong><small>Черновик сохранён на этом устройстве. Продолжите с того места, где остановились.</small></div>
          <div className="resume-draft-actions">
            <button className="secondary-button" onClick={() => setCreating(true)}>Продолжить <Icon name="arrow" size={14} /></button>
            {confirmLocalDraftDelete ? (
              <>
                <button type="button" className="draft-delete-confirm" onClick={deleteLocalDraft}>Удалить локальный черновик</button>
                <button type="button" className="link" onClick={() => setConfirmLocalDraftDelete(false)}>Отмена</button>
              </>
            ) : (
              <button type="button" className="draft-delete-button" onClick={() => setConfirmLocalDraftDelete(true)}>Удалить</button>
            )}
          </div>
        </div>
      )}

      <div className="project-list-toolbar">
        <label className="search-field"><Icon name="search" size={18} /><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Найти свой проект…" /></label>
        <div className="my-projects-toolbar-actions">
          <div className="filter-pills project-filter-pills">
            {FILTERS.map((item) => (
              <button key={item.id} className={filter === item.id ? "filter-pill active" : "filter-pill"} onClick={() => setFilter(item.id)}>{item.label}</button>
            ))}
          </div>
          <button type="button" className="secondary-button project-refresh-button" onClick={load} disabled={loading}>
            <Icon name="refresh" size={15} /> Обновить
          </button>
        </div>
      </div>

      {loading ? (
        <div className="project-grid">{[1, 2, 3].map((item) => <div className="project-skeleton" key={item} />)}</div>
      ) : error && projects.length === 0 ? (
        <div className="empty-state" role="alert">
          <span className="empty-icon"><Icon name="refresh" size={24} /></span>
          <h3>Не удалось загрузить ваши проекты</h3>
          <p>Проверьте подключение и повторите загрузку. Сами проекты при этом не удаляются.</p>
          <button type="button" className="secondary-button" onClick={load}>Повторить загрузку</button>
        </div>
      ) : visible.length === 0 ? (
        <div className="empty-state">
          <span className="empty-icon"><Icon name={query || filter !== "all" ? "search" : "rocket"} size={24} /></span>
          <h3>{projects.length ? "Ничего не найдено" : "Ваша первая идея начинается здесь"}</h3>
          <p>{projects.length ? "Попробуйте изменить поисковый запрос или фильтр." : "Черновики, сохранённые после нажатия «Далее», появятся здесь. Текст формы до нажатия «Далее» хранится только на этом устройстве."}</p>
          {projects.length > 0 && (query || filter !== "all") && (
            <button type="button" className="secondary-button" onClick={() => { setQuery(""); setFilter("all"); }}>
              Сбросить фильтры
            </button>
          )}
          {!projects.length && <button className="primary-button" onClick={() => setCreating(true)}><Icon name="plus" size={15} /> Создать первый проект</button>}
        </div>
      ) : (
        <>
          <div className="catalog-results-heading"><strong>Ваши проекты</strong><span className="muted">Показано: {visible.length} из {projects.length}</span></div>
          <div className="project-grid my-project-grid">
            {visible.map((project) => {
              const openRoles = project.roles?.filter((role) => role.status === "open").length ?? 0;
              const closedRoles = (project.roles?.length ?? 0) - openRoles;
              return (
                <article className="owned-project-card" key={project.id}>
                  <button className="owned-project-open" onClick={() => setSelected(project)}>
                    <div className="owned-project-head">
                      <span className="owned-project-mark">{(project.title || "S").slice(0, 1).toUpperCase()}</span>
                      <span className={project.recruitment_status === "open" ? "status-chip status-open" : "status-chip"}>{project.recruitment_status === "open" ? "Набор открыт" : recruitmentLabels[project.recruitment_status] || statusLabels[project.status]}</span>
                    </div>
                    <h3>{project.title}</h3>
                    <p className="muted owned-project-topic">{project.topic || "Без тематики"} · {project.stage || "Стадия не указана"}</p>
                    <p className="owned-project-description">{project.description || "Добавьте описание, чтобы рассказать о своей идее."}</p>
                    <div className="owned-project-metrics">
                      <span><Icon name="briefcase" size={14} /> {project.roles?.length ?? 0} ролей</span>
                      <span><Icon name="users" size={14} /> {openRoles} открыто</span>
                      <span><Icon name="check" size={14} /> {closedRoles} закрыто</span>
                    </div>
                    <div className="owned-project-footer"><span className="muted">Обновлено: {dateLabel(project.last_activity_confirmation || project.updated_at)}</span><strong>Открыть <Icon name="arrow" size={14} /></strong></div>
                  </button>
                  <div className="draft-project-actions">
                    {confirmDeleteId === project.id ? (
                      <>
                        <span>Будут безвозвратно удалены проект, роли, заявки, команда, чат, задачи и избранное.</span>
                        <button
                          type="button"
                          className="draft-delete-confirm"
                          disabled={deletingProjectId === project.id}
                          onClick={() => deleteProject(project)}
                        >
                          {deletingProjectId === project.id ? "Удаляем…" : "Да, удалить проект"}
                        </button>
                        <button type="button" className="link" disabled={deletingProjectId === project.id} onClick={() => setConfirmDeleteId(null)}>Отмена</button>
                      </>
                    ) : (
                      <button type="button" className="draft-delete-button" onClick={() => setConfirmDeleteId(project.id)}>
                        Удалить проект
                      </button>
                    )}
                  </div>
                  {project.confirmation_required && (
                    <button className="confirm-project-action" onClick={async (event) => {
                      event.stopPropagation();
                      try {
                        const updated = await api.confirmProject(project.id);
                        setProjects((items) => items.map((item) => item.id === updated.id ? updated : item));
                      } catch (e) {
                        setError(e.body ?? { code: "SYS_INTERNAL" });
                      }
                    }}><Icon name="check" size={14} /> Подтвердить актуальность</button>
                  )}
                </article>
              );
            })}
          </div>
        </>
      )}
    </section>
  );
}
