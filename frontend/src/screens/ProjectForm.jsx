import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import SkillPicker from "../components/SkillPicker.jsx";
import { clearDraft, readDraft, writeDraft } from "../drafts.js";

const blankRole = () => ({ title: "", tasks: "", hours_per_week: 8, places: 1, skills: [] });

export default function ProjectForm({ userId, initialProject = null, onCreated, onCancel }) {
  const draftKey = `project:${userId ?? "local"}:${initialProject?.id ?? "new"}`;
  const draft = readDraft(draftKey, null);
  const [step, setStep] = useState(draft?.step ?? 1);
  const [project, setProject] = useState(() => draft?.project ?? (initialProject ? {
    title: initialProject.title ?? "",
    description: initialProject.description ?? "",
    topic: initialProject.topic ?? "",
    stage: initialProject.stage ?? "",
  } : { title: "", description: "", topic: "", stage: "" }));
  const [roles, setRoles] = useState(() => draft?.roles ?? (initialProject?.roles?.length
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
    : [blankRole()]));
  const [projectId, setProjectId] = useState(draft?.projectId ?? initialProject?.id ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    writeDraft(draftKey, { step, project, roles, projectId });
  }, [draftKey, step, project, roles, projectId]);

  const updateProject = (key, value) => setProject((current) => ({ ...current, [key]: value }));
  const updateRole = (index, key, value) => setRoles((items) => items.map((role, i) => i === index ? { ...role, [key]: value } : role));

  function returnToDescription(event) {
    event.preventDefault();
    event.stopPropagation();
    // Persist synchronously so a Telegram WebView remount cannot restore step 2.
    writeDraft(draftKey, { step: 1, project, roles, projectId });
    setError(null);
    setStep(1);
  }

  async function next(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const saved = projectId
        ? await api.updateProject(projectId, project)
        : await api.createProject(project);
      writeDraft(draftKey, { step: 2, project, roles, projectId: saved.id });
      setProjectId(saved.id);
      setStep(2);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusy(false);
    }
  }

  async function publish(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const normalizedRoles = roles.map((role) => ({
        ...role,
        tasks: role.tasks?.trim() || null,
      }));
      await api.updateProject(projectId, { roles: normalizedRoles });
      const published = await api.publishProject(projectId);
      clearDraft(draftKey);
      onCreated?.(published);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="project-form-screen">
      <button type="button" className="link back-link" onClick={onCancel}>← Назад</button>
      <div className="form-title-row">
        <div>
          <span className="eyebrow">Создание стартапа</span>
          <h1>{initialProject ? "Редактирование проекта" : "Новый проект"}</h1>
        </div>
        <span className="step-indicator">Шаг {step} из 2</span>
      </div>
      <div className="step-progress"><span style={{ width: step === 1 ? "50%" : "100%" }} /></div>
      {step === 1 ? (
        <form className="form" onSubmit={next}>
          <label className="field">
            <span>Название проекта</span>
            <input required maxLength="255" value={project.title} onChange={(e) => updateProject("title", e.target.value)} placeholder="Как называется ваш стартап?" />
          </label>
          <label className="field">
            <span>Проблема и идея проекта</span>
            <textarea required rows="5" maxLength="4000" value={project.description} onChange={(e) => updateProject("description", e.target.value)} placeholder="Какую проблему решает продукт и для кого?" />
            <small className="muted">{project.description.length}/4000 символов</small>
          </label>
          <label className="field">
            <span>Тематика</span>
            <input required maxLength="255" value={project.topic} onChange={(e) => updateProject("topic", e.target.value)} placeholder="Например, образование" />
          </label>
          <label className="field">
            <span>Стадия проекта</span>
            <input required maxLength="255" value={project.stage} onChange={(e) => updateProject("stage", e.target.value)} placeholder="Например, идея / прототип / MVP" />
          </label>
          <p className="muted helper">Черновик формы автоматически сохраняется на этом устройстве.</p>
          <ErrorMessage error={error} />
          <button className="primary-button" disabled={busy}>{busy ? "Сохраняем…" : "Далее: роли и навыки"}</button>
          <button type="button" className="link" onClick={onCancel} disabled={busy}>Закрыть форму</button>
        </form>
      ) : (
        <form className="form" onSubmit={publish}>
          <p className="muted">Добавьте роли, задачи и навыки, которые нужны вашей команде.</p>
          {roles.map((role, index) => (
            <div className="role-editor" key={role.id ?? index}>
              <h3>Роль {index + 1}</h3>
              <label className="field">
                <span>Название роли</span>
                <input required maxLength="255" value={role.title} onChange={(e) => updateRole(index, "title", e.target.value)} placeholder="Например, Python-разработчик" />
              </label>
              <label className="field">
                <span>Задачи участника</span>
                <textarea rows="3" maxLength="2000" value={role.tasks ?? ""} onChange={(e) => updateRole(index, "tasks", e.target.value)} placeholder="Чем будет заниматься участник?" />
                <small className="muted">{(role.tasks ?? "").length}/2000 символов</small>
              </label>
              <label className="field">
                <span>Часов в неделю</span>
                <input type="number" min="1" max="40" step="1" required value={role.hours_per_week ?? ""} onChange={(e) => updateRole(index, "hours_per_week", e.target.value === "" ? "" : Number(e.target.value))} />
              </label>
              <label className="field">
                <span>Количество мест</span>
                <input type="number" min="1" max="100" step="1" required value={role.places ?? ""} onChange={(e) => updateRole(index, "places", e.target.value === "" ? "" : Number(e.target.value))} />
              </label>
              <SkillPicker direction="" onDirectionChange={() => {}} value={role.skills} onChange={(skills) => updateRole(index, "skills", skills)} levelField="required_level" showDirection={false} />
              {roles.length > 1 && <button type="button" className="link danger-link" onClick={() => setRoles((items) => items.filter((_, i) => i !== index))} disabled={busy}>Удалить роль</button>}
            </div>
          ))}
          <button type="button" className="link" onClick={() => setRoles((items) => [...items, blankRole()])} disabled={busy}>+ Добавить роль</button>
          <p className="muted helper">Изменения сохраняются автоматически, даже если вы переключитесь на другую вкладку.</p>
          <ErrorMessage error={error} />
          <button className="primary-button" disabled={busy || roles.some((role) =>
            !role.title.trim() ||
            role.skills.length === 0 ||
            !Number.isInteger(Number(role.hours_per_week)) ||
            Number(role.hours_per_week) < 1 ||
            Number(role.hours_per_week) > 40 ||
            !Number.isInteger(Number(role.places)) ||
            Number(role.places) < 1 ||
            Number(role.places) > 100
          )}>
            {busy ? "Сохраняем…" : initialProject?.status === "draft" ? "Сохранить и опубликовать" : initialProject ? "Сохранить изменения" : "Сохранить роли и опубликовать"}
          </button>
          <button type="button" className="secondary-button" onClick={returnToDescription} disabled={busy}>← Назад к описанию</button>
        </form>
      )}
    </section>
  );
}
