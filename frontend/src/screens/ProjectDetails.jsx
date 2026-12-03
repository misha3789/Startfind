import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import ApplicationForm from "./ApplicationForm.jsx";
import ProjectApplications from "./ProjectApplications.jsx";

const projectStatus = { draft: "Черновик", active: "Активен", completed: "Завершён", archived: "В архиве" };
const recruitmentStatus = { draft: "Не опубликован", open: "Идёт набор", closed: "Набор закрыт" };
const levelLabels = { basic: "Базовый", confident: "Уверенный", advanced: "Продвинутый" };

function formatDate(value) {
  if (!value) return "Не подтверждалась";
  return new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

export default function ProjectDetails({
  project: initialProject,
  currentUserId,
  activeRole = "founder",
  onBack,
  onChanged,
  onEdit,
}) {
  const [project, setProject] = useState(initialProject);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const isOwner = Number(project.owner_id) === Number(currentUserId);
  const canManage = isOwner && activeRole === "founder";
  const canApply = !isOwner && activeRole === "specialist";

  useEffect(() => { setProject(initialProject); }, [initialProject]);

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.confirmProject(project.id);
      setProject(updated);
      onChanged?.(updated);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="project-details">
      <button className="link back-link" onClick={onBack}>← Назад к списку</button>
      <div className="details-heading">
        <div>
          <span className="eyebrow">{project.topic || "Стартап"} · {project.stage || "Стадия не указана"}</span>
          <h1>{project.title}</h1>
        </div>
        {canManage && onEdit && (project.status === "draft" || (project.status === "active" && project.recruitment_status === "open")) && (
          <button className="secondary-button" onClick={() => onEdit(project)}>Редактировать</button>
        )}
      </div>
      <div className="status-row">
        <span className="status-chip">{projectStatus[project.status] ?? project.status}</span>
        <span className="status-chip">{recruitmentStatus[project.recruitment_status] ?? project.recruitment_status}</span>
      </div>
      <section className="details-section">
        <h3>О проекте</h3>
        <p className="preserve-lines">{project.description || "Описание не добавлено."}</p>
      </section>
      <section className="details-section">
        <h3>Роли в команде</h3>
        {project.roles?.length ? project.roles.map((role) => (
          <article className="role-card" key={role.id}>
            <div className="catalog-card-top">
              <h4>{role.title}</h4>
              <span className={role.status === "open" ? "status-chip status-open" : "status-chip"}>{role.status === "open" ? "Открыта" : "Закрыта"}</span>
            </div>
            {role.tasks && <p className="preserve-lines">{role.tasks}</p>}
            <p className="muted small-meta">{role.hours_per_week} ч/нед. · {role.places} мест</p>
            <strong>Навыки</strong>
            {role.skills?.length ? (
              <div className="catalog-role-list">
                {role.skills.map((skill) => (
                  <span className="role-tag" key={skill.skill_id}>{skill.name || `Навык #${skill.skill_id}`} · {levelLabels[skill.required_level] ?? skill.required_level}</span>
                ))}
              </div>
            ) : <p className="muted">Навыки не указаны.</p>}
            {canApply && project.recruitment_status === "open" && role.status === "open" && (
              <ApplicationForm role={role} userId={currentUserId} />
            )}
            {canApply && role.status !== "open" && <p className="muted">Набор на эту роль закрыт.</p>}
          </article>
        )) : <p className="muted">Роли пока не добавлены.</p>}
      </section>
      {canManage && (
        <section className="details-section">
          <h3>Актуальность проекта</h3>
          <p className="muted">Последнее подтверждение: {formatDate(project.last_activity_confirmation)}</p>
          {project.confirmation_required && (
            <button className="secondary-button" disabled={busy} onClick={confirm}>
              {busy ? "Подтверждаем…" : "Подтвердить актуальность"}
            </button>
          )}
        </section>
      )}
      <ErrorMessage error={error} />
      {canManage && <ProjectApplications projectId={project.id} />}
      {!isOwner && activeRole !== "specialist" && (
        <p className="muted helper">Переключитесь на роль «Специалист», чтобы отправить отклик на открытую роль.</p>
      )}
    </section>
  );
}
