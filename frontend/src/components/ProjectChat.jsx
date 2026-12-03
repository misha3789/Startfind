import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";

function timeLabel(value) {
  return new Intl.DateTimeFormat("ru-RU", { hour: "2-digit", minute: "2-digit", day: "numeric", month: "short" })
    .format(new Date(value));
}

export default function ProjectChat({ projectId, projectTitle }) {
  const [expanded, setExpanded] = useState(false);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);

  const load = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const items = await api.getProjectMessages(projectId, { limit: 50 });
      setMessages(items);
      if (!quiet) setError(null);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      if (!quiet) setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    if (!expanded) return undefined;
    let active = true;
    const refresh = async () => {
      if (!active) return;
      try {
        const items = await api.getProjectMessages(projectId, { limit: 50 });
        if (active) setMessages(items);
      } catch (e) {
        if (active) setError(e.body ?? { code: "SYS_INTERNAL" });
      }
    };
    setLoading(true);
    refresh().finally(() => { if (active) setLoading(false); });
    const timer = window.setInterval(refresh, 7000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [expanded, projectId]);

  async function send(event) {
    event.preventDefault();
    const body = text.trim();
    if (!body || sending) return;
    setSending(true);
    setError(null);
    try {
      await api.sendProjectMessage(projectId, body);
      setText("");
      await load(true);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setSending(false);
    }
  }

  return (
    <section className={expanded ? "project-chat expanded" : "project-chat"}>
      <button className="project-chat-toggle" onClick={() => setExpanded((value) => !value)} aria-expanded={expanded}>
        <span className="project-chat-icon"><Icon name="inbox" size={18} /></span>
        <span className="project-chat-toggle-copy"><strong>Чат команды</strong><small>{expanded ? "Обсуждайте задачи и делитесь обновлениями" : "Общение с основателем и участниками проекта"}</small></span>
        <span className="chat-live-indicator"><i /> {expanded ? "Открыт" : "Команда"}</span>
        <Icon name="arrow" size={17} className={expanded ? "chat-chevron open" : "chat-chevron"} />
      </button>
      {expanded && (
        <div className="project-chat-content">
          <div className="chat-history" aria-live="polite">
            {loading && messages.length === 0 ? (
              <div className="chat-empty"><Icon name="clock" size={20} /><span>Загружаем переписку…</span></div>
            ) : messages.length === 0 ? (
              <div className="chat-empty"><Icon name="spark" size={22} /><strong>Начните общение</strong><span>Напишите первое сообщение команде проекта.</span></div>
            ) : messages.map((message) => (
              <article className={message.is_mine ? "chat-message mine" : "chat-message"} key={message.id}>
                <span className="chat-message-avatar">{(message.sender_name || "S").slice(0, 1).toUpperCase()}</span>
                <div className="chat-message-body">
                  <div className="chat-message-meta"><strong>{message.is_mine ? "Вы" : message.sender_name}</strong><time>{timeLabel(message.created_at)}</time></div>
                  <p>{message.body}</p>
                </div>
              </article>
            ))}
          </div>
          <ErrorMessage error={error} />
          <form className="chat-compose" onSubmit={send}>
            <textarea rows="2" maxLength="2000" value={text} onChange={(e) => setText(e.target.value)} placeholder="Напишите сообщение команде…" />
            <button className="primary-button" disabled={sending || !text.trim()} aria-label="Отправить сообщение">
              {sending ? "…" : <Icon name="arrow" size={17} />}
            </button>
          </form>
          <small className="chat-footnote">Сообщения видны только основателю и действующим участникам команды.</small>
        </div>
      )}
    </section>
  );
}
