import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import { clearDraft, readDraft, writeDraft } from "../drafts.js";

function normalizeIntegerInput(value) {
  if (value === "" || value === null || value === undefined) return "";
  const number = Number(value);
  return Number.isFinite(number) ? String(number) : "";
}

const STATUS = {
  sent: "Отклик отправлен",
  viewed: "Основатель просмотрел отклик",
  postponed: "Отклик отложен",
  accepted: "Вы приняты в команду",
};

export default function ApplicationForm({ role, userId, onApplied }) {
  const draftKey = `application:${userId}:${role.id}`;
  const draft = readDraft(draftKey, null);
  const [motivation, setMotivation] = useState(draft?.motivation ?? "");
  const [hours, setHours] = useState(() => normalizeIntegerInput(draft?.hours ?? role.hours_per_week));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [existing, setExisting] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let alive = true;
    api.getMyApplications()
      .then((items) => {
        if (!alive) return;
        const current = items.find((item) => item.role_id === role.id && item.status !== "rejected");
        setExisting(current ?? null);
      })
      .catch(() => {
        // The application form remains usable; the API still protects against duplicates.
      })
      .finally(() => { if (alive) setChecking(false); });
    return () => { alive = false; };
  }, [role.id]);

  function updateMotivation(value) {
    setMotivation(value);
    writeDraft(draftKey, { motivation: value, hours });
  }

  function updateHours(value) {
    const normalized = normalizeIntegerInput(value);
    setHours(normalized);
    writeDraft(draftKey, { motivation, hours: normalized });
  }

  async function submit(event) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const result = await api.applyToRole(role.id, {
        motivation: motivation.trim(),
        confirmed_hours: Number(hours),
      });
      clearDraft(draftKey);
      setExisting(result);
      onApplied?.(result);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setSaving(false);
    }
  }

  if (checking) return <div className="application-checking muted"><Icon name="clock" size={14} /> Проверяем ваши отклики…</div>;
  if (existing) {
    return (
      <div className={existing.status === "accepted" ? "application-existing accepted-existing" : "application-existing"}>
        <span className="existing-status-icon"><Icon name={existing.status === "accepted" ? "check" : "clock"} size={17} /></span>
        <div><strong>{STATUS[existing.status] || "Вы уже откликнулись"}</strong><small>{existing.status === "accepted" ? "Основатель добавил вас в команду." : "Ответ основателя появится в разделе «Отклики»."}</small></div>
        <span className={`status-chip status-${existing.status}`}>{existing.status === "accepted" ? "Принят" : "На рассмотрении"}</span>
      </div>
    );
  }

  return (
    <form className="application-form" onSubmit={submit}>
      <div className="application-form-heading"><h4>Откликнуться на роль</h4><span className="eyebrow">ВАША ЗАЯВКА</span></div>
      <label className="field">
        <span>Почему вам интересен этот проект?</span>
        <textarea rows="3" maxLength="500" required value={motivation} onChange={(event) => updateMotivation(event.target.value)} placeholder="Расскажите о своём опыте и о том, чем хотите помочь команде." />
        <small>{motivation.length}/500 символов · черновик сохраняется автоматически</small>
      </label>
      <label className="field">
        <span>Сколько часов в неделю вы подтверждаете?</span>
        <input type="number" min="0" max="40" step="1" required value={hours ?? ""} onChange={(event) => updateHours(event.target.value)} />
      </label>
      <ErrorMessage error={error} />
      <button className="primary-button" disabled={saving || !motivation.trim() || Number(hours) < 0 || Number(hours) > 40}>
        {saving ? "Отправляем…" : "Отправить отклик"} <Icon name="arrow" size={15} />
      </button>
    </form>
  );
}
