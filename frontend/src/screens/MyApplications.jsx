import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";

const statusLabels = {
  sent: "Ожидает ответа",
  viewed: "Основатель просмотрел",
  postponed: "Рассмотрение отложено",
  accepted: "Вы приняты в команду",
  rejected: "Отклонён",
};

export default function MyApplications() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await api.getMyApplications());
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <section>
      <div className="section-heading">
        <div>
          <h1>Мои заявки</h1>
          <p className="muted">Следите за ответами основателей по вашим откликам.</p>
        </div>
        <button className="link" type="button" onClick={load}>Обновить</button>
      </div>
      <ErrorMessage error={error} />
      {loading ? <p className="muted">Загружаем ваши заявки…</p> : items.length === 0 ? (
        <div className="empty-state">
          <h3>Вы ещё не отправляли отклики</h3>
          <p className="muted">Откройте каталог стартапов, выберите подходящую роль и отправьте заявку.</p>
        </div>
      ) : items.map((item) => (
        <article className="application-card" key={item.id}>
          <div className="application-card-heading">
            <div>
              <h3>{item.project_title}</h3>
              <p className="muted">{item.role_title}</p>
            </div>
            <span className={`status-chip status-${item.status}`}>{statusLabels[item.status] || item.status}</span>
          </div>
          <p>{item.motivation}</p>
          <div className="my-application-meta">
            <span className="muted small-meta"><Icon name="clock" size={13} /> {item.confirmed_hours} ч/нед.</span>
            <span className="muted small-meta">Отправлен {new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium" }).format(new Date(item.created_at))}</span>
          </div>
          {item.status === "rejected" && item.rejection_reason && <p className="muted">Комментарий основателя: {item.rejection_reason}</p>}
          {item.status === "accepted" && <p className="success-message">Основатель принял вашу заявку. Вы добавлены в команду проекта.</p>}
        </article>
      ))}
    </section>
  );
}
