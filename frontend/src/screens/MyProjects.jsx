import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import ProjectForm from "./ProjectForm.jsx";
import ProjectDetails from "./ProjectDetails.jsx";
import { readDraft } from "../drafts.js";

const statusLabels = { draft: "Черновик", active: "Активен", completed: "Завершён", archived: "В архиве" };
const recruitmentLabels = { draft: "Не опубликован", open: "Идёт набор", closed: "Набор закрыт" };
const dateLabel = (value) => value ? new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium" }).format(new Date(value)) : "—";

export default function MyProjects({ user }) {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [creating, setCreating] = useState(false);
  const [editingProject, setEditingProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [savedDraft, setSavedDraft] = useState(() => Boolean(readDraft(`project:${user.id}:new`, null)));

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

  useEffect(() => { load(); }, [load]);

  if (selected) {
    return (
      <ProjectDetails
        project={selected}
        currentUserId={user.id}
        activeRole="founder"
        onBack={() => { setSelected(null); load(); }}
        onChanged={(project) => { setSelected(project); load(); }}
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
        onCancel={() => setCreating(false)}
        onCreated={(project) => { setCreating(false); setSavedDraft(false); setSelected(project); load(); }}
      />
    );
  }

  return (
    <section>
      <div className="section-heading">
        <div>
          <h1>Мои проекты</h1>
          <p className="muted">Управляйте стартапами и заявками от специалистов.</p>
        </div>
        <button className="primary-button" onClick={() => setCreating(true)}>Создать проект</button>
      </div>
      <ErrorMessage error={error} />
      {savedDraft && !creating && (
        <div className="resume-draft-banner">
          <span className="draft-banner-icon"><span>✦</span></span>
          <div><strong>У вас есть незавершённый проект</strong><small>Черновик сохранён на этом устройстве. Продолжите с того места, где остановились.</small></div>
          <button className="secondary-button" onClick={() => setCreating(true)}>Продолжить <span aria-hidden="true">→</span></button>
        </div>
      )}
      {loading ? <p className="muted">Загружаем проекты…</p> : projects.length === 0 ? (
        <div className="empty-state">
          <h3>Пока нет проектов</h3>
          <p className="muted">Создайте первый стартап и опубликуйте роли, чтобы найти участников в команду.</p>
          <button className="primary-button" onClick={() => setCreating(true)}>Создать первый проект</button>
        </div>
      ) : projects.map((project) => (
        <article className="project-card" key={project.id}>
          <button className="project-card-open" onClick={() => setSelected(project)}>
            <div className="catalog-card-top">
              <strong>{project.title}</strong>
              <span className="status-chip">{statusLabels[project.status] ?? project.status}</span>
            </div>
            <span className="muted">{project.topic || "Без тематики"} · {project.stage || "Стадия не указана"}</span>
            <span>{recruitmentLabels[project.recruitment_status] ?? project.recruitment_status}</span>
            <small className="muted">Последнее подтверждение: {dateLabel(project.last_activity_confirmation)}</small>
            <small className="muted">Ролей: {project.roles?.length ?? 0}</small>
          </button>
          {project.confirmation_required && (
            <button className="secondary-button project-confirm" onClick={async () => {
              try {
                const updated = await api.confirmProject(project.id);
                setProjects((items) => items.map((item) => item.id === updated.id ? updated : item));
              } catch (e) {
                setError(e.body ?? { code: "SYS_INTERNAL" });
              }
            }}>Подтвердить актуальность</button>
          )}
        </article>
      ))}
    </section>
  );
}
