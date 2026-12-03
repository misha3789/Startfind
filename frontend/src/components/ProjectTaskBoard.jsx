import { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "./ErrorMessage.jsx";
import Icon from "./Icon.jsx";

const columns = [
  { id: "todo", title: "К выполнению" },
  { id: "in_progress", title: "В работе" },
  { id: "done", title: "Готово" },
];

export default function ProjectTaskBoard({ projectId, canManage = false, teamMemberId = null }) {
  const [tasks, setTasks] = useState([]);
  const [team, setTeam] = useState([]);
  const [expanded, setExpanded] = useState(canManage);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState(null);
  const [draft, setDraft] = useState({ title: "", description: "", due_date: "", assigned_member_id: "" });

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [items, members] = await Promise.all([
        api.getProjectTasks(projectId),
        canManage ? api.getProjectTeam(projectId) : Promise.resolve([]),
      ]);
      setTasks(items);
      setTeam(members);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { if (expanded) load(); }, [expanded, projectId]);

  const counts = useMemo(() => ({
    total: tasks.length,
    done: tasks.filter((task) => task.status === "done").length,
  }), [tasks]);

  async function createTask(event) {
    event.preventDefault();
    if (!draft.title.trim() || saving) return;
    setSaving(true);
    setError(null);
    try {
      const created = await api.createProjectTask(projectId, {
        title: draft.title.trim(),
        description: draft.description.trim() || null,
        due_date: draft.due_date || null,
        assigned_member_id: draft.assigned_member_id ? Number(draft.assigned_member_id) : null,
      });
      setTasks((items) => [created, ...items]);
      setDraft({ title: "", description: "", due_date: "", assigned_member_id: "" });
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setSaving(false);
    }
  }

  async function changeStatus(task, status) {
    setBusyId(task.id);
    setError(null);
    try {
      const updated = await api.updateProjectTask(projectId, task.id, { status });
      setTasks((items) => items.map((item) => item.id === task.id ? updated : item));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyId(null);
    }
  }

  async function removeTask(task) {
    setBusyId(task.id);
    setError(null);
    try {
      await api.deleteProjectTask(projectId, task.id);
      setTasks((items) => items.filter((item) => item.id !== task.id));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className={expanded ? "project-task-board expanded" : "project-task-board"}>
      <button className="project-chat-toggle task-board-toggle" onClick={() => setExpanded((value) => !value)} aria-expanded={expanded}>
        <span className="project-chat-icon"><Icon name="kanban-square" size={18} /></span>
        <span className="project-chat-toggle-copy"><strong>Доска задач</strong><small>{expanded ? "Распределяйте работу и отмечайте прогресс" : "Общие задачи и прогресс команды"}</small></span>
        <span className="chat-live-indicator">{counts.done}/{counts.total} готово</span>
        <Icon name="arrow" size={17} className={expanded ? "chat-chevron open" : "chat-chevron"} />
      </button>
      {expanded && (
        <div className="task-board-content">
          <ErrorMessage error={error} />
          {canManage && (
            <form className="task-create-form" onSubmit={createTask}>
              <label className="field"><span>Новая задача</span><input value={draft.title} maxLength="160" onChange={(e) => setDraft((v) => ({ ...v, title: e.target.value }))} placeholder="Например, подготовить прототип" required /></label>
              <label className="field"><span>Описание</span><input value={draft.description} maxLength="1500" onChange={(e) => setDraft((v) => ({ ...v, description: e.target.value }))} placeholder="Что нужно сделать?" /></label>
              <div className="task-create-meta">
                <label className="field"><span>Исполнитель</span><select value={draft.assigned_member_id} onChange={(e) => setDraft((v) => ({ ...v, assigned_member_id: e.target.value }))}><option value="">Не назначен</option>{team.map((member) => <option value={member.id} key={member.id}>{member.member_name} · {member.role_title}</option>)}</select></label>
                <label className="field"><span>Срок</span><input type="date" value={draft.due_date} onChange={(e) => setDraft((v) => ({ ...v, due_date: e.target.value }))} /></label>
                <button className="primary-button" disabled={saving || !draft.title.trim()}>{saving ? "Добавляем…" : "Добавить"} <Icon name="plus" size={15} /></button>
              </div>
            </form>
          )}
          {loading ? <p className="muted">Загружаем задачи…</p> : tasks.length === 0 ? (
            <div className="task-board-empty"><Icon name="check-square" size={21} /><span>Задач пока нет. {canManage ? "Добавьте первую задачу для команды." : "Основатель сможет добавить задачи на доску."}</span></div>
          ) : (
            <div className="task-board-columns">
              {columns.map((column) => {
                const columnTasks = tasks.filter((task) => task.status === column.id);
                return (
                  <section className="task-board-column" key={column.id}>
                    <div className="task-column-heading"><strong>{column.title}</strong><span>{columnTasks.length}</span></div>
                    {columnTasks.map((task) => {
                      const canUpdate = canManage || task.assigned_member_id === teamMemberId;
                      return (
                        <article className="task-board-card" key={task.id}>
                          <strong>{task.title}</strong>
                          {task.description && <p>{task.description}</p>}
                          <div className="task-board-card-meta">
                            <span><Icon name="user" size={12} />{task.assigned_name || "Без исполнителя"}</span>
                            {task.due_date && <span><Icon name="calendar" size={12} />{new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short" }).format(new Date(`${task.due_date}T00:00:00`))}</span>}
                          </div>
                          <div className="task-board-card-actions">
                            <select aria-label="Статус задачи" value={task.status} disabled={!canUpdate || busyId === task.id} onChange={(e) => changeStatus(task, e.target.value)}>
                              <option value="todo">К выполнению</option><option value="in_progress">В работе</option><option value="done">Готово</option>
                            </select>
                            {canManage && <button type="button" className="task-delete-button" disabled={busyId === task.id} onClick={() => removeTask(task)} aria-label="Удалить задачу"><Icon name="trash-2" size={14} /></button>}
                          </div>
                        </article>
                      );
                    })}
                  </section>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
