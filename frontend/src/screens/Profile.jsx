import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import SkillPicker from "../components/SkillPicker.jsx";

export default function Profile({ activeRole }) {
  const [form, setForm] = useState({ direction: "", skills: [], hours_per_week: 0, portfolio: "" });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let alive = true;
    if (activeRole !== "specialist") {
      setLoading(false);
      return undefined;
    }
    api.getProfile()
      .then((data) => {
        if (alive) setForm({ ...data, portfolio: data.portfolio ?? "" });
      })
      .catch((e) => {
        if (alive && e.body?.code !== "RULE_PROFILE_REQUIRED") setError(e.body ?? { code: "SYS_INTERNAL" });
      })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [activeRole]);

  const update = (field, value) => setForm((current) => ({ ...current, [field]: value }));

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
      setForm({ ...saved, portfolio: saved.portfolio ?? "" });
      setNotice("Профиль сохранён. Данные повторно загружены с сервера.");
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setSaving(false);
    }
  }

  if (activeRole !== "specialist") return <section><h1>Мой профиль</h1><p className="muted">Переключитесь на роль «Специалист», чтобы заполнить профиль.</p></section>;
  if (loading) return <p className="muted">Загрузка профиля…</p>;

  return (
    <section>
      <h1>Мой профиль</h1>
      <p className="muted">Заполните информацию о навыках и доступности для участия в проектах.</p>
      <form className="form" onSubmit={save}>
        <SkillPicker
          direction={form.direction}
          onDirectionChange={(value) => update("direction", value)}
          value={form.skills}
          onChange={(value) => update("skills", value)}
        />
        <label className="field">
          <span>Сколько часов в неделю готовы уделять проекту?</span>
          <input type="number" min="0" max="80" value={form.hours_per_week} onChange={(e) => update("hours_per_week", e.target.value)} required />
        </label>
        <label className="field">
          <span>Портфолио (ссылка или краткое описание)</span>
          <textarea rows="4" maxLength="2000" value={form.portfolio} onChange={(e) => update("portfolio", e.target.value)} placeholder="GitHub, Behance или описание выполненных работ" />
          <small className="muted">{form.portfolio.length}/2000</small>
        </label>
        <ErrorMessage error={error} />
        {notice && <p className="success-message" role="status">{notice}</p>}
        <button className="primary-button" type="submit" disabled={saving || !form.direction || form.skills.length === 0}>
          {saving ? "Сохраняем…" : "Сохранить профиль"}
        </button>
      </form>
    </section>
  );
}
