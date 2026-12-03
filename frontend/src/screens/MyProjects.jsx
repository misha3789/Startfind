import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import ProjectForm from "./ProjectForm.jsx";
import ProjectDetails from "./ProjectDetails.jsx";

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

  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try { setProjects(await api.getMyProjects()); }
    catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  if (selected) return <ProjectDetails project={selected} currentUserId={user.id} onBack={() => { setSelected(null); load(); }} onChanged={(p) => { setSelected(p); load(); }} onEdit={(p) => { setSelected(null); setEditingProject(p); }} />;
  if (editingProject) return <ProjectForm initialProject={editingProject} onCancel={() => setEditingProject(null)} onCreated={(p) => { setEditingProject(null); setSelected(p); load(); }} />;
  if (creating) return <ProjectForm onCancel={() => setCreating(false)} onCreated={(p) => { setCreating(false); setSelected(p); load(); }} />;

  return (
    <section>
      <div className="section-heading">
        <div><h1>Мои проекты</h1><p className="muted">Управляйте проектами и актуальностью набора.</p></div>
        <button className="primary-button" onClick={() => setCreating(true)}>Создать проект</button>
      </div>
      <ErrorMessage error={error} />
      {loading ? <p className="muted">Загружаем проекты…</p> : projects.length === 0 ? (
        <div className="empty-state"><h3>Пока нет проектов</h3><p className="muted">Создайте первый проект, чтобы найти участников в команду.</p></div>
      ) : projects.map((project) => (
        <article className="project-card" key={project.id}>
          <button className="project-card-open" onClick={() => setSelected(project)}>
            <strong>{project.title}</strong>
            <span className="muted">{project.topic || "Без тематики"} · {project.stage || "Стадия не указана"}</span>
            <span>{statusLabels[project.status] ?? project.status} · {recruitmentLabels[project.recruitment_status] ?? project.recruitment_status}</span>
            <small className="muted">Последнее подтверждение: {dateLabel(project.last_activity_confirmation)}</small>
            <small className="muted">Ролей: {project.roles?.length ?? 0}</small>
          </button>
          {project.confirmation_required && (
            <button className="primary-button" onClick={async () => {
              try {
                const updated = await api.confirmProject(project.id);
                setProjects((items) => items.map((item) => item.id === updated.id ? updated : item));
              } catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
            }}>Подтвердить актуальность</button>
          )}
        </article>
      ))}
    </section>
  );
}
