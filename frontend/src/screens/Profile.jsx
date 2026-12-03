import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import SkillPicker from "../components/SkillPicker.jsx";
import { clearDraft, readDraft, writeDraft } from "../drafts.js";

const emptyProfile = { direction: "", skills: [], hours_per_week: 0, portfolio: "" };

export default function Profile({ activeRole, userId }) {
  const draftKey = `profile:${userId ?? "local"}`;
  const savedDraft = readDraft(draftKey, null);
  const [form, setForm] = useState(savedDraft ?? emptyProfile);
  const [dirty, setDirty] = useState(Boolean(savedDraft));
  const dirtyRef = useRef(Boolean(savedDraft));
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let alive = true;
    if (activeRole !== "specialist") {
      setLoading(false);
      return () => { alive = false; };
    }
    api.getProfile()
      .then((data) => {
        if (alive && !dirtyRef.current) setForm({ ...data, portfolio: data.portfolio ?? "" });
      })
      .catch((e) => {
        if (alive && e.body?.code !== "RULE_PROFILE_REQUIRED") setError(e.body ?? { code: "SYS_INTERNAL" });
      })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [activeRole, userId]);

  useEffect(() => {
    if (dirty) writeDraft(draftKey, form);
  }, [draftKey, form, dirty]);

  const update = (field, value) => {
    dirtyRef.current = true;
    setDirty(true);
    setForm((current) => ({ ...current, [field]: value }));
  };

  async function save(event) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    setNotice("");
    try {
      const saved = await api.saveProfile({
        direction: form.direction,
        skills: form.skills,
        hours_per_week: Number(form.hours_per_week),
        portfolio: form.portfolio.trim() || null,
      });
      const refreshed = { ...saved, portfolio: saved.portfolio ?? "" };
      setForm(refreshed);
      clearDraft(draftKey);
      dirtyRef.current = false;
      setDirty(false);
      setNotice("Профиль успешно сохранён.");
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setSaving(false);
    }
  }

  if (activeRole !== "specialist") {
    return <section><h1>Мой профиль</h1><p className="muted">Переключитесь на роль «Специалист», чтобы заполнить профиль.</p></section>;
  }
  if (loading) return <p className="muted">Загрузка профиля…</p>;

  return (
    <section>
      <h1>Мой профиль</h1>
      <p className="muted">Расскажите о навыках, опыте и времени, которое готовы уделять стартапам.</p>
      <form className="form" onSubmit={save}>
        <SkillPicker
          direction={form.direction}
          onDirectionChange={(value) => update("direction", value)}
          value={form.skills}
          onChange={(value) => update("skills", value)}
        />
        <label className="field">
          <span>Сколько часов в неделю готовы уделять проектам?</span>
          <input type="number" min="0" max="40" step="1" value={form.hours_per_week} onChange={(e) => update("hours_per_week", e.target.value)} required />
        </label>
        <label className="field">
          <span>Портфолио (HTTPS-ссылка, необязательно)</span>
          <input
            type="url"
            maxLength="2048"
            pattern="[hH][tT][tT][pP][sS]://.+"
            value={form.portfolio}
            onChange={(e) => update("portfolio", e.target.value)}
            placeholder="https://github.com/username"
          />
          <small className="muted">{form.portfolio.length}/2048 символов. Только HTTPS-ссылка.</small>
        </label>
        {dirty && <p className="muted helper">Есть несохранённые изменения. Черновик хранится на этом устройстве.</p>}
        <ErrorMessage error={error} />
        {notice && <p className="success-message" role="status">{notice}</p>}
        <button className="primary-button" type="submit" disabled={saving || !form.direction || form.skills.length === 0}>
          {saving ? "Сохраняем…" : "Сохранить профиль"}
        </button>
      </form>
    </section>
  );
}
