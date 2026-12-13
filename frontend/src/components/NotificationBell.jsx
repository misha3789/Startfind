import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import Icon from "./Icon.jsx";

const TITLES = {
  application_received: "Новый отклик",
  application_accepted: "Вас приняли в команду",
  application_rejected: "Решение по заявке",
  project_message: "Новое сообщение",
  task_assigned: "Новая задача",
};

function formatTime(value) {
  return new Intl.DateTimeFormat("ru-RU", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function destinationFor(type, role) {
  if (role === "founder") {
    return type === "application_received" ? "inbox" : "projects";
  }
  return type === "project_message" || type === "task_assigned" ? "teams" : "applications";
}

export default function NotificationBell({ userRole, onNavigate }) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const page = await api.getNotifications({ limit: 30 });
      setItems(page.items);
      setUnread(page.unread_count);
      setError("");
    } catch (e) {
      setError(e.body?.message || "Не удалось загрузить уведомления.");
    } finally {
      if (!quiet) setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    const timer = window.setInterval(() => load(true), 25000);
    return () => window.clearInterval(timer);
  }, [load]);

  async function openNotification(item) {
    if (!item.read_at) {
      try {
        const updated = await api.markNotificationRead(item.id);
        setItems((current) => current.map((entry) => entry.id === item.id ? updated : entry));
        setUnread((count) => Math.max(0, count - 1));
      } catch {
        // Navigation is still available if the read-state request fails.
      }
    }
    setOpen(false);
    onNavigate?.(destinationFor(item.type, userRole));
  }

  async function markAllRead() {
    try {
      await api.markAllNotificationsRead();
      const timestamp = new Date().toISOString();
      setItems((current) => current.map((item) => item.read_at ? item : { ...item, read_at: timestamp }));
      setUnread(0);
    } catch (e) {
      setError(e.body?.message || "Не удалось отметить уведомления.");
    }
  }

  return (
    <div className="notification-bell-wrap">
      <button
        type="button"
        className={open ? "notification-bell-button is-open" : "notification-bell-button"}
        aria-label={unread ? `Уведомления, непрочитанных: ${unread}` : "Уведомления"}
        aria-expanded={open}
        onClick={() => {
          setOpen((value) => !value);
          if (!open) load(true);
        }}
      >
        <Icon name="inbox" size={19} />
        {unread > 0 && <span className="notification-badge">{unread > 9 ? "9+" : unread}</span>}
      </button>

      {open && (
        <div className="notification-popover">
          <div className="notification-popover-head">
            <div><strong>Уведомления</strong><small>{unread ? `${unread} непрочитанных` : "Вы ничего не пропустили"}</small></div>
            {unread > 0 && <button className="notification-read-all" onClick={markAllRead}>Прочитать всё</button>}
          </div>
          {error && <p className="notification-error">{error}</p>}
          <div className="notification-list">
            {loading ? (
              <div className="notification-empty"><Icon name="clock" size={19} /><span>Загружаем уведомления…</span></div>
            ) : items.length === 0 ? (
              <div className="notification-empty"><Icon name="spark" size={23} /><strong>Пока тихо</strong><span>Новые отклики, решения и сообщения появятся здесь.</span></div>
            ) : items.map((item) => (
              <button
                type="button"
                key={item.id}
                className={item.read_at ? "notification-item" : "notification-item unread"}
                onClick={() => openNotification(item)}
              >
                <span className={`notification-item-icon notice-${item.type}`}><Icon name={item.type === "project_message" ? "inbox" : item.type === "task_assigned" ? "check-square" : item.type === "application_accepted" ? "check" : item.type === "application_received" ? "users" : "clock"} size={16} /></span>
                <span className="notification-item-copy">
                  <strong>{TITLES[item.type] || "Обновление Startfind"}</strong>
                  <span>{item.message}</span>
                  <small>{item.project_title || "Startfind"} · {formatTime(item.created_at)}</small>
                </span>
                {!item.read_at && <i className="notification-unread-dot" />}
              </button>
            ))}
          </div>
          <div className="notification-popover-foot"><span>Уведомления обновляются автоматически</span><button onClick={() => load()}>Обновить</button></div>
        </div>
      )}
    </div>
  );
}
