import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";

const statusLabels = {
  sent: "Новый",
  viewed: "Просмотрен",
  postponed: "Отложен",
  accepted: "Принят в команду",
  rejected: "Отклонён",
};

export default function ProjectApplications({ projectId }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await api.getProjectApplications(projectId));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => { load(); }, [load]);

  async function decide(application, status) {
    setBusyId(application.id);
    setError(null);
    try {
      const updated = await api.updateApplication(application.id, { status });
      setItems((current) => current.map((item) => item.id === updated.id ? updated : item));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="applications-panel">
      <div className="section-heading">
        <div>
          <h3>Заявки на участие</h3>
          <p className="muted">Рассмотрите профили и выберите участников команды.</p>
        </div>
        <button className="link" type="button" onClick={load}>Обновить</button>
      </div>
      <ErrorMessage error={error} />
      {loading ? <p className="muted">Загружаем заявки…</p> : items.length === 0 ? (
        <div className="empty-state compact-empty">
          <strong>Заявок пока нет</strong>
          <p className="muted">Когда специалисты откликнутся на ваши роли, они появятся здесь.</p>
        </div>
      ) : items.map((application) => (
        <article className="application-card" key={application.id}>
          <div className="application-card-heading">
            <div>
              <h4>{application.candidate_name}</h4>
              <p className="muted">{application.role_title} · {application.candidate_direction || "Направление не указано"}</p>
            </div>
            <span className={`status-chip status-${application.status}`}>{statusLabels[application.status] || application.status}</span>
          </div>
          <p className="application-motivation">{application.motivation || "Сопроводительное сообщение не добавлено."}</p>
          <p className="muted small-meta">Доступность: {application.confirmed_hours} ч/нед. · В профиле: {application.candidate_hours_per_week} ч/нед.</p>
          {application.candidate_skills?.length > 0 && (
            <div className="catalog-role-list">
              {application.candidate_skills.map((skill) => <span className="role-tag" key={skill.skill_id}>{skill.name}</span>)}
            </div>
          )}
          {application.candidate_portfolio && (
            <a className="portfolio-link" href={application.candidate_portfolio} target="_blank" rel="noreferrer">Открыть портфолио ↗</a>
          )}
          {["sent", "viewed", "postponed"].includes(application.status) && (
            <>
              {application.role_status !== "open" && (
                <p className="muted small-meta">Набор на эту роль уже закрыт. Заявку можно отклонить, но принять нового участника нельзя.</p>
              )}
              <div className="application-actions">
                {application.role_status === "open" && (
                  <button className="primary-button" disabled={busyId === application.id} onClick={() => decide(application, "accepted")}>
                    {busyId === application.id ? "Сохраняем…" : "Принять"}
                  </button>
                )}
                <button className="secondary-button" disabled={busyId === application.id} onClick={() => decide(application, "rejected")}>Отклонить</button>
              </div>
            </>
          )}
        </article>
      ))}
    </section>
  );
}
