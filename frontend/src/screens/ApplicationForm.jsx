import { useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import { clearDraft, readDraft, writeDraft } from "../drafts.js";

export default function ApplicationForm({ role, userId, onApplied }) {
  const draftKey = `application:${userId}:${role.id}`;
  const draft = readDraft(draftKey, null);
  const [motivation, setMotivation] = useState(draft?.motivation ?? "");
  const [hours, setHours] = useState(draft?.hours ?? role.hours_per_week);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [sent, setSent] = useState(false);

  function updateMotivation(value) {
    setMotivation(value);
    writeDraft(draftKey, { motivation: value, hours });
  }

  function updateHours(value) {
    setHours(value);
    writeDraft(draftKey, { motivation, hours: value });
  }

  async function submit(event) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.applyToRole(role.id, {
        motivation: motivation.trim(),
        confirmed_hours: Number(hours),
      });
      clearDraft(draftKey);
      setSent(true);
      onApplied?.();
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setSaving(false);
    }
  }

  if (sent) return <p className="success-message" role="status">Отклик отправлен. Его можно отслеживать во вкладке «Мои заявки».</p>;

  return (
    <form className="application-form" onSubmit={submit}>
      <h4>Откликнуться на роль</h4>
      <label className="field">
        <span>Почему вам интересен этот проект?</span>
        <textarea
          rows="3"
          maxLength="500"
          required
          value={motivation}
          onChange={(event) => updateMotivation(event.target.value)}
          placeholder="Расскажите о своём опыте и о том, чем хотите помочь команде."
        />
        <small className="muted">{motivation.length}/500 символов · черновик сохраняется автоматически</small>
      </label>
      <label className="field">
        <span>Сколько часов в неделю вы подтверждаете?</span>
        <input type="number" min="0" max="40" step="1" required value={hours} onChange={(event) => updateHours(event.target.value)} />
      </label>
      <ErrorMessage error={error} />
      <button className="primary-button" disabled={saving || !motivation.trim() || Number(hours) < 0 || Number(hours) > 40}>
        {saving ? "Отправляем…" : "Отправить отклик"}
      </button>
    </form>
  );
}
