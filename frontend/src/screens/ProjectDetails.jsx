import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import ApplicationForm from "./ApplicationForm.jsx";
import ProjectApplications from "./ProjectApplications.jsx";
import ProjectChat from "../components/ProjectChat.jsx";
import ProjectTaskBoard from "../components/ProjectTaskBoard.jsx";

const projectStatus = { draft: "Черновик", active: "Активен", completed: "Завершён", archived: "В архиве" };
const recruitmentStatus = { draft: "Не опубликован", open: "Идёт набор", closed: "Набор приостановлен" };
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
  onDeleted,
}) {
  const [project, setProject] = useState(initialProject);
  const [team, setTeam] = useState([]);
  const [busy, setBusy] = useState(false);
  const [deletingProject, setDeletingProject] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busyRole, setBusyRole] = useState(null);
  const [removingMember, setRemovingMember] = useState(null);
  const [busyMember, setBusyMember] = useState(null);
  const [error, setError] = useState(null);
  const isOwner = Number(project.owner_id) === Number(currentUserId);
  const canManage = isOwner && activeRole === "founder";
  const canApply = !isOwner && activeRole === "specialist";

  const loadTeam = useCallback(async () => {
    try {
      setTeam(await api.getProjectTeam(project.id));
    } catch (e) {
      // Roster is an enhancement to the project card; the main project remains usable.
      if (e.status !== 404) setError(e.body ?? { code: "SYS_INTERNAL" });
    }
  }, [project.id]);

  useEffect(() => {
    setProject(initialProject);
  }, [initialProject]);

  useEffect(() => {
    loadTeam();
  }, [loadTeam]);

  async function deleteOwnedProject() {
    setDeletingProject(true);
    setError(null);
    try {
      await api.deleteProject(project.id);
      onDeleted?.();
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setDeletingProject(false);
    }
  }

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

  async function toggleRecruitment() {
    const next = project.recruitment_status === "open" ? "closed" : "open";
    setBusy(true);
    setError(null);
    try {
      await api.updateProjectRecruitment(project.id, next);
      const updated = await api.getProject(project.id);
      setProject(updated);
      onChanged?.(updated);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusy(false);
    }
  }

  async function toggleRole(role) {
    const next = role.status === "open" ? "closed" : "open";
    setBusyRole(role.id);
    setError(null);
    try {
      await api.updateProjectRoleStatus(project.id, role.id, next);
      const updated = { ...project, roles: project.roles.map((item) => item.id === role.id ? { ...item, status: next } : item) };
      setProject(updated);
      onChanged?.(updated);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyRole(null);
    }
  }

  const teamCountForRole = (roleId) => team.filter((member) => member.role_id === roleId).length;

  async function removeMember(member) {
    setBusyMember(member.id);
    setError(null);
    try {
      await api.removeProjectMember(project.id, member.id);
      setTeam((current) => current.filter((item) => item.id !== member.id));
      setRemovingMember(null);
      const refreshed = await api.getProject(project.id);
      setProject(refreshed);
      onChanged?.(refreshed);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyMember(null);
    }
  }

  return (
    <section className="project-details">
      <button className="link back-link" onClick={onBack}><Icon name="arrow" size={15} className="back-arrow" /> Назад к списку</button>
      <div className="project-detail-hero">
        <div className="project-detail-hero-top">
          <span className="eyebrow">{project.topic || "СТАРТАП"} · {project.stage || "Стадия не указана"}</span>
          <div className="status-row">
            <span className="status-chip">{projectStatus[project.status] ?? project.status}</span>
            <span className={project.recruitment_status === "open" ? "status-chip status-open" : "status-chip"}>{recruitmentStatus[project.recruitment_status] ?? project.recruitment_status}</span>
          </div>
        </div>
        <div className="details-heading">
          <div><h1>{project.title}</h1><p>{project.description || "Описание проекта не добавлено."}</p></div>
          {canManage && onEdit && (project.status === "draft" || (project.status === "active" && project.recruitment_status === "open")) && (
            <button className="secondary-button" onClick={() => onEdit(project)}>Редактировать</button>
          )}
        </div>
        <div className="project-hero-meta">
          <span><Icon name="briefcase" size={15} /> {project.roles?.length ?? 0} ролей</span>
          <span><Icon name="users" size={15} /> {team.length} участников</span>
          <span><Icon name="clock" size={15} /> Обновлено {formatDate(project.last_activity_confirmation)}</span>
        </div>
        {canManage && (
          <div className="project-delete-controls">
            {confirmDelete ? (
              <>
                <p>Удаление безвозвратно удалит проект, роли, заявки, участников команды, сообщения, задачи и записи в избранном.</p>
                <button type="button" className="draft-delete-confirm" disabled={deletingProject} onClick={deleteOwnedProject}>
                  {deletingProject ? "Удаляем…" : "Да, удалить проект"}
                </button>
                <button type="button" className="link" disabled={deletingProject} onClick={() => setConfirmDelete(false)}>Отмена</button>
              </>
            ) : (
              <button type="button" className="draft-delete-button" onClick={() => setConfirmDelete(true)}>Удалить проект</button>
            )}
          </div>
        )}
        {canManage && project.status === "active" && (
          <div className="recruitment-controls">
            <div><strong>{project.recruitment_status === "open" ? "Набор открыт" : "Набор приостановлен"}</strong><small>{project.recruitment_status === "open" ? "Специалисты видят проект и могут отправлять заявки." : "Проект скрыт из каталога, но все данные сохранены."}</small></div>
            <button className={project.recruitment_status === "open" ? "secondary-button" : "primary-button"} disabled={busy} onClick={toggleRecruitment}>
              {busy ? "Сохраняем…" : project.recruitment_status === "open" ? "Приостановить набор" : "Возобновить набор"}
            </button>
          </div>
        )}
      </div>

      <section className="details-section">
        <div className="section-title-row"><div><span className="eyebrow">ПОЗИЦИИ В КОМАНДЕ</span><h3>Открытые роли</h3></div><span className="muted small-meta">{project.roles?.filter((role) => role.status === "open").length ?? 0} открыто</span></div>
        {project.roles?.length ? (
          <div className="role-card-grid">
            {project.roles.map((role) => {
              const roleTeamCount = teamCountForRole(role.id);
              return (
                <article className="role-card" key={role.id}>
                  <div className="role-card-heading">
                    <div><span className="role-number">РОЛЬ {String(role.id).padStart(2, "0")}</span><h4>{role.title}</h4></div>
                    <span className={role.status === "open" ? "status-chip status-open" : "status-chip"}>{role.status === "open" ? "Открыта" : "Закрыта"}</span>
                  </div>
                  {role.tasks && <p className="preserve-lines role-description">{role.tasks}</p>}
                  <div className="role-facts"><span><Icon name="clock" size={14} /> {role.hours_per_week} ч/нед.</span><span><Icon name="users" size={14} /> {roleTeamCount} из {role.places} мест</span></div>
                  <strong className="skills-label">Нужные навыки</strong>
                  {role.skills?.length ? <div className="catalog-role-list">{role.skills.map((skill) => <span className="role-tag" key={skill.skill_id}>{skill.name || `Навык #${skill.skill_id}`} · {levelLabels[skill.required_level] ?? skill.required_level}</span>)}</div> : <p className="muted">Навыки не указаны.</p>}
                  {canApply && project.recruitment_status === "open" && role.status === "open" && <ApplicationForm role={role} userId={currentUserId} />}
                  {canApply && role.status !== "open" && <p className="muted role-closed-note">Набор на эту роль закрыт.</p>}
                  {canManage && (
                    <button className="role-management-button" disabled={busyRole === role.id || project.recruitment_status !== "open"} onClick={() => toggleRole(role)}>
                      {busyRole === role.id ? "Сохраняем…" : role.status === "open" ? "Закрыть набор на роль" : "Открыть набор на роль"}
                    </button>
                  )}
                </article>
              );
            })}
          </div>
        ) : <p className="muted">Роли пока не добавлены.</p>}
      </section>

      <section className="details-section team-section">
        <div className="section-title-row"><div><span className="eyebrow">ЛЮДИ И СОВМЕСТНАЯ РАБОТА</span><h3>Команда проекта</h3></div><span className="muted small-meta">{team.length} участников</span></div>
        {team.length ? (
          <div className="team-roster">
            {team.map((member) => (
              <article className="roster-member" key={member.id}>
                <span className="candidate-avatar">{(member.member_name || "S").slice(0, 1).toUpperCase()}</span>
                <div><strong>{member.member_name}</strong><small>{member.role_title} · {member.direction || "Направление не указано"}</small></div>
                {canManage ? (
                  <div className="roster-actions">
                    {removingMember === member.id ? (
                      <>
                        <button className="roster-confirm-remove" disabled={busyMember === member.id} onClick={() => removeMember(member)}>{busyMember === member.id ? "…" : "Убрать"}</button>
                        <button className="roster-cancel-remove" onClick={() => setRemovingMember(null)}>Отмена</button>
                      </>
                    ) : (
                      <button className="roster-remove" onClick={() => setRemovingMember(member.id)}>Убрать</button>
                    )}
                  </div>
                ) : <span className="team-active-dot" title="Активный участник" />}
              </article>
            ))}
          </div>
        ) : <div className="roster-empty"><Icon name="users" size={20} /><span>Первые принятые участники появятся здесь.</span></div>}
      </section>

      {canManage && (
        <section className="details-section freshness-section">
          <div><span className="eyebrow">АКТУАЛЬНОСТЬ</span><h3>Подтверждение проекта</h3><p className="muted">Последнее подтверждение: {formatDate(project.last_activity_confirmation)}</p></div>
          {project.confirmation_required && <button className="secondary-button" disabled={busy} onClick={confirm}>{busy ? "Подтверждаем…" : "Подтвердить актуальность"}</button>}
        </section>
      )}
      <ErrorMessage error={error} />
      {canManage && <ProjectTaskBoard projectId={project.id} canManage />}
      {canManage && <ProjectChat projectId={project.id} projectTitle={project.title} />}
      {canManage && <ProjectApplications projectId={project.id} />}
      {!isOwner && activeRole !== "specialist" && <p className="muted helper">Переключитесь на роль «Специалист», чтобы отправить отклик на открытую роль.</p>}
    </section>
  );
}
