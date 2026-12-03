import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";

const FILTERS = [
  { value: "all", label: "Все заявки" },
  { value: "sent", label: "Новые" },
  { value: "viewed", label: "Просмотрены" },
  { value: "postponed", label: "Отложены" },
  { value: "accepted", label: "Приняты" },
  { value: "rejected", label: "Отклонены" },
];
const STATUS = {
  sent: "Новая",
  viewed: "Просмотрена",
  postponed: "Отложена",
  accepted: "Принят в команду",
  rejected: "Отклонена",
};

export default function FounderInbox() {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [rejecting, setRejecting] = useState(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await api.getFounderInbox());
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const counts = useMemo(() => ({
    total: items.length,
    pending: items.filter((item) => ["sent", "viewed", "postponed"].includes(item.status)).length,
    accepted: items.filter((item) => item.status === "accepted").length,
  }), [items]);

  const visible = useMemo(() => items.filter((item) => {
    const matchesStatus = filter === "all" || item.status === filter;
    const term = search.trim().toLowerCase();
    const matchesSearch = !term || [item.candidate_name, item.project_title, item.role_title, item.candidate_direction]
      .some((value) => (value || "").toLowerCase().includes(term));
    return matchesStatus && matchesSearch;
  }), [items, filter, search]);

  async function decide(application, status) {
    setBusyId(application.id);
    setError(null);
    try {
      const updated = await api.updateApplication(application.id, {
        status,
        rejection_reason: status === "rejected" ? (reason.trim() || null) : null,
      });
      setItems((current) => current.map((item) => item.id === updated.id ? updated : item));
      setRejecting(null);
      setReason("");
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="inbox-screen">
      <div className="screen-heading">
        <div><span className="eyebrow">УПРАВЛЕНИЕ КОМАНДОЙ</span><h1>Входящие заявки</h1><p className="muted">Все отклики на ваши проекты — в одном рабочем пространстве.</p></div>
        <button className="icon-button" onClick={load} aria-label="Обновить заявки"><Icon name="clock" /></button>
      </div>
      <div className="inbox-overview">
        <div><span>Всего заявок</span><strong>{loading ? "—" : counts.total}</strong></div>
        <div><span>Ждут решения</span><strong>{loading ? "—" : counts.pending}</strong></div>
        <div><span>В команде</span><strong>{loading ? "—" : counts.accepted}</strong></div>
      </div>
      <div className="inbox-tools">
        <label className="search-field"><Icon name="search" size={18} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Поиск по кандидату, проекту или роли" /></label>
        <div className="filter-pills">
          {FILTERS.map((item) => <button key={item.value} className={filter === item.value ? "filter-pill active" : "filter-pill"} onClick={() => setFilter(item.value)}>{item.label}</button>)}
        </div>
      </div>
      <ErrorMessage error={error} />
      {loading ? (
        <div className="inbox-list">{[1, 2, 3].map((item) => <div className="application-skeleton" key={item} />)}</div>
      ) : visible.length === 0 ? (
        <div className="empty-state inbox-empty"><span className="empty-icon"><Icon name="inbox" size={26} /></span><h3>{items.length ? "По этим параметрам ничего нет" : "Пока нет входящих заявок"}</h3><p>{items.length ? "Измени фильтр или поисковый запрос." : "Опубликуйте роли в каталоге — и специалисты смогут отправлять заявки."}</p></div>
      ) : (
        <div className="inbox-list">
          {visible.map((item) => (
            <article className="inbox-card" key={item.id}>
              <div className="inbox-card-top">
                <div className="candidate-heading">
                  <span className="candidate-avatar">{(item.candidate_name || "S").slice(0, 1).toUpperCase()}</span>
                  <div><strong>{item.candidate_name}</strong><small>{item.candidate_direction || "Направление не указано"} · {item.candidate_hours_per_week} ч/нед. в профиле</small></div>
                </div>
                <span className={`status-chip status-${item.status}`}>{STATUS[item.status] || item.status}</span>
              </div>
              <div className="inbox-target"><span>{item.project_title}</span><b>→</b><strong>{item.role_title}</strong></div>
              <p className="inbox-motivation">{item.motivation || "Сопроводительное сообщение не добавлено."}</p>
              <div className="candidate-skill-row">
                {(item.candidate_skills || []).slice(0, 8).map((skill) => <span className="role-tag" key={skill.skill_id}>{skill.name}</span>)}
              </div>
              <div className="inbox-card-footer">
                <span className="muted small-meta">Готов уделять: <b>{item.confirmed_hours} ч/нед.</b></span>
                {item.candidate_portfolio && <a className="portfolio-link" href={item.candidate_portfolio} target="_blank" rel="noreferrer">Портфолио <Icon name="arrow" size={13} /></a>}
              </div>
              {["sent", "viewed", "postponed"].includes(item.status) && (
                <div className="decision-area">
                  {rejecting === item.id && (
                    <label className="field reject-reason">
                      <span>Комментарий кандидату (необязательно)</span>
                      <textarea rows="2" maxLength="500" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Спасибо за интерес к проекту…" />
                    </label>
                  )}
                  <div className="application-actions">
                    {item.role_status === "open" && <button className="primary-button" disabled={busyId === item.id} onClick={() => decide(item, "accepted")}>{busyId === item.id ? "Сохраняем…" : "Принять в команду"}</button>}
                    {item.role_status !== "open" && <span className="muted helper">Набор на эту роль закрыт.</span>}
                    {rejecting === item.id ? (
                      <button className="secondary-button" disabled={busyId === item.id} onClick={() => decide(item, "rejected")}>Подтвердить отказ</button>
                    ) : (
                      <button className="secondary-button" disabled={busyId === item.id} onClick={() => { setRejecting(item.id); setReason(""); }}>Отклонить</button>
                    )}
                  </div>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
