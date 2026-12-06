import { useState } from "react";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import { useSession } from "../session.jsx";

export const ROLE_LABELS = { specialist: "Специалист", founder: "Основатель" };
const ROLE_HINTS = {
  specialist: "Ищу проект, в котором могу применить свои навыки",
  founder: "У меня есть идея и нужна команда",
};

/** Первый вход (ролей нет) или добавление второй роли (FR-02). */
export default function RoleSelect({ onDone, title = "Кто вы в Startfind?", exclude = [] }) {
  const { addRole } = useSession();
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);

  async function choose(role) {
    setBusy(role);
    setError(null);
    try {
      await addRole(role);
      onDone?.();
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="role-select-screen">
      <div className="role-select-heading">
        <span className="eyebrow">STARTFIND · ВАШ СЛЕДУЮЩИЙ ШАГ</span>
        <h1>{title}</h1>
        <p className="muted">Выберите, как хотите пользоваться платформой. Позже можно добавить вторую роль — новый аккаунт не понадобится.</p>
      </div>
      <div className="role-option-list">
        {Object.keys(ROLE_LABELS)
          .filter((role) => !exclude.includes(role))
          .map((role) => (
            <button
              key={role}
              type="button"
              className={`role-option role-option-${role}`}
              disabled={busy !== null}
              aria-busy={busy === role}
              onClick={() => choose(role)}
            >
              <span className="role-option-icon">
                <Icon name={role === "specialist" ? "user" : "rocket"} size={24} />
              </span>
              <span className="role-option-copy">
                <strong>{ROLE_LABELS[role]}</strong>
                <small>{ROLE_HINTS[role]}</small>
                <span className="role-option-action">{busy === role ? "Подключаем…" : "Продолжить"}</span>
              </span>
              <Icon name="arrow" size={18} />
            </button>
          ))}
      </div>
      <ErrorMessage error={error} />
    </section>
  );
}
