import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";

const projectStatus = { draft: "Черновик", active: "Активен", completed: "Завершён", archived: "В архиве" };
const recruitmentStatus = { draft: "Не опубликован", open: "Идёт набор", closed: "Набор закрыт" };
const levelLabels = { basic: "Базовый", confident: "Уверенный", advanced: "Продвинутый" };

function formatDate(value) {
  if (!value) return "Не подтверждалась";
  return new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

export default function ProjectDetails({ project: initialProject, currentUserId, onBack, onChanged, onEdit }) {
  const [project, setProject] = useState(initialProject);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const isOwner = Number(project.owner_id) === Number(currentUserId);

  useEffect(() => { setProject(initialProject); }, [initialProject]);

  async function confirm() {
    setBusy(true); setError(null);
    try {
      const updated = await api.confirmProject(project.id);
      setProject(updated);
      onChanged?.(updated);
    } catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
    finally { setBusy(false); }
  }

  return (
    <section>
      <button className="link" onClick={onBack}>← К списку проектов</button>
      <h1>{project.title}</h1>
      {isOwner && onEdit && (project.status === "draft" || (project.status === "active" && project.recruitment_status === "open")) && (
        <button className="primary-button" onClick={() => onEdit(project)}>Редактировать проект</button>
      )}
      <div className="status-row">
        <span className="status-chip">{projectStatus[project.status] ?? project.status}</span>
        <span className="status-chip">{recruitmentStatus[project.recruitment_status] ?? project.recruitment_status}</span>
      </div>
      <p className="muted">{project.topic || "Тематика не указана"} · {project.stage || "Стадия не указана"}</p>
      <h3>О проекте</h3>
      <p className="preserve-lines">{project.description || "Описание не добавлено."}</p>
      <h3>Открытые роли</h3>
      {project.roles?.length ? project.roles.map((role) => (
        <article className="role-card" key={role.id}>
          <h4>{role.title}</h4>
          {role.tasks && <p className="preserve-lines">{role.tasks}</p>}
          <p className="muted">{role.hours_per_week} ч/нед. · {role.places} мест · {role.status === "open" ? "Открыта" : "Закрыта"}</p>
          <strong>Требуемые навыки</strong>
          {role.skills?.length ? (
            <ul className="skill-list">
              {role.skills.map((skill) => <li key={skill.skill_id}>{skill.name || `Навык #${skill.skill_id}`} — {levelLabels[skill.required_level] ?? skill.required_level}</li>)}
            </ul>
          ) : <p className="muted">Навыки не указаны.</p>}
        </article>
      )) : <p className="muted">Роли пока не добавлены.</p>}
      <h3>Актуальность проекта</h3>
      <p className="muted">Последнее подтверждение: {formatDate(project.last_activity_confirmation)}</p>
      {isOwner && project.confirmation_required && (
        <button className="primary-button" disabled={busy} onClick={confirm}>
          {busy ? "Подтверждаем…" : "Подтвердить актуальность"}
        </button>
      )}
      {!isOwner && <p className="muted">Вы просматриваете карточку проекта как специалист.</p>}
      {isOwner && <p className="muted">Вы просматриваете карточку проекта как основатель.</p>}
      <ErrorMessage error={error} />
    </section>
  );
}
