import { useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import SkillPicker from "../components/SkillPicker.jsx";

const blankRole = () => ({ title: "", tasks: "", hours_per_week: 8, places: 1, skills: [] });

export default function ProjectForm({ initialProject = null, onCreated, onCancel }) {
  const [step, setStep] = useState(1);
  const [project, setProject] = useState(() => initialProject ? {
    title: initialProject.title ?? "",
    description: initialProject.description ?? "",
    topic: initialProject.topic ?? "",
    stage: initialProject.stage ?? "",
  } : { title: "", description: "", topic: "", stage: "" });
  const [roles, setRoles] = useState(() => initialProject?.roles?.length
    ? initialProject.roles.map((role) => ({
      id: role.id,
      title: role.title,
      tasks: role.tasks ?? "",
      hours_per_week: role.hours_per_week,
      places: role.places,
      skills: (role.skills ?? []).map((skill) => ({
        skill_id: skill.skill_id,
        required_level: skill.required_level,
        name: skill.name,
      })),
    }))
    : [blankRole()]);
  const [projectId, setProjectId] = useState(initialProject?.id ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const updateProject = (key, value) => setProject((p) => ({ ...p, [key]: value }));
  const updateRole = (index, key, value) => setRoles((items) => items.map((r, i) => i === index ? { ...r, [key]: value } : r));

  async function next(event) {
    event.preventDefault();
    setBusy(true); setError(null);
    try {
      const saved = projectId
        ? await api.updateProject(projectId, project)
        : await api.createProject(project);
      setProjectId(saved.id);
      setStep(2);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally { setBusy(false); }
  }

  async function publish(event) {
    event.preventDefault();
    setBusy(true); setError(null);
    try {
      const normalizedRoles = roles.map((role) => ({
        ...role,
        tasks: role.tasks?.trim() || null,
      }));
      await api.updateProject(projectId, { roles: normalizedRoles });
      const published = await api.publishProject(projectId);
      onCreated?.(published);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally { setBusy(false); }
  }

  return (
    <section>
      <h2>{initialProject ? "Редактирование проекта" : "Создание проекта"} · шаг {step} из 2</h2>
      {step === 1 ? (
        <form className="form" onSubmit={next}>
          <label className="field"><span>Название проекта</span><input required maxLength="255" value={project.title} onChange={(e) => updateProject("title", e.target.value)} /></label>
          <label className="field"><span>Проблема и идея проекта</span><textarea required rows="5" maxLength="4000" value={project.description} onChange={(e) => updateProject("description", e.target.value)} />
          <small className="muted">{project.description.length}/4000 символов</small></label>
          <label className="field"><span>Тематика</span><input required maxLength="255" value={project.topic} onChange={(e) => updateProject("topic", e.target.value)} placeholder="Например, образование" /></label>
          <label className="field"><span>Стадия проекта</span><input required maxLength="255" value={project.stage} onChange={(e) => updateProject("stage", e.target.value)} placeholder="Например, идея / прототип / MVP" /></label>
          <ErrorMessage error={error} />
          <button className="primary-button" disabled={busy}>{busy ? "Сохраняем…" : "Далее: роли и навыки"}</button>
          <button type="button" className="link" onClick={onCancel} disabled={busy}>Отмена</button>
        </form>
      ) : (
        <form className="form" onSubmit={publish}>
          <p className="muted">Добавьте роли, задачи и требования. Навыки выбираются только из справочника.</p>
          {roles.map((role, index) => (
            <div className="role-editor" key={index}>
              <h3>Роль {index + 1}</h3>
              <label className="field"><span>Название роли</span><input required maxLength="255" value={role.title} onChange={(e) => updateRole(index, "title", e.target.value)} placeholder="Например, Python-разработчик" /></label>
              <label className="field"><span>Задачи участника</span><textarea rows="3" maxLength="2000" value={role.tasks ?? ""} onChange={(e) => updateRole(index, "tasks", e.target.value)} />
              <small className="muted">{(role.tasks ?? "").length}/2000 символов</small></label>
              <label className="field"><span>Часов в неделю</span><input type="number" min="1" max="40" step="1" required value={role.hours_per_week} onChange={(e) => updateRole(index, "hours_per_week", Number(e.target.value))} /></label>
              <label className="field"><span>Количество мест</span><input type="number" min="1" max="100" step="1" required value={role.places} onChange={(e) => updateRole(index, "places", Number(e.target.value))} /></label>
              <SkillPicker direction="" onDirectionChange={() => {}} value={role.skills} onChange={(skills) => updateRole(index, "skills", skills)} levelField="required_level" showDirection={false} />
              {roles.length > 1 && <button type="button" className="link danger-link" onClick={() => setRoles((items) => items.filter((_, i) => i !== index))} disabled={busy}>Удалить роль</button>}
            </div>
          ))}
          <button type="button" className="link" onClick={() => setRoles((items) => [...items, blankRole()])} disabled={busy}>+ Добавить роль</button>
          <ErrorMessage error={error} />
          <button className="primary-button" disabled={busy || roles.some((r) => !r.title.trim() || r.skills.length === 0)}>{busy ? "Сохраняем…" : initialProject?.status === "draft" ? "Сохранить и опубликовать" : initialProject ? "Сохранить изменения" : "Сохранить роли и опубликовать"}</button>
          <button type="button" className="link" onClick={() => setStep(1)} disabled={busy}>Назад к описанию</button>
        </form>
      )}
    </section>
  );
}
