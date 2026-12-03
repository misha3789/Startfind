import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import SkillPicker from "../components/SkillPicker.jsx";
import { clearDraft, readDraft, writeDraft } from "../drafts.js";

const emptyProfile = { direction: "", skills: [], hours_per_week: 0, portfolio: "" };

export default function Profile({ activeRole, userId, user, onNavigate }) {
  const draftKey = `profile:${userId ?? "local"}`;
  const savedDraft = readDraft(draftKey, null);
  const [form, setForm] = useState(savedDraft ?? emptyProfile);
  const [dirty, setDirty] = useState(Boolean(savedDraft));
  const dirtyRef = useRef(Boolean(savedDraft));
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const [founderProjects, setFounderProjects] = useState([]);

  useEffect(() => {
    let alive = true;
    if (activeRole !== "specialist") {
      api.getMyProjects()
        .then((items) => { if (alive) setFounderProjects(items); })
        .catch((e) => { if (alive) setError(e.body ?? { code: "SYS_INTERNAL" }); })
        .finally(() => { if (alive) setLoading(false); });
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

  const completion = useMemo(() => {
    const checks = [
      Boolean(form.direction),
      form.skills.length > 0,
      Number(form.hours_per_week) > 0,
      Boolean(form.portfolio.trim()),
    ];
    return Math.round((checks.filter(Boolean).length / checks.length) * 100);
  }, [form]);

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

  if (loading) return <p className="muted">Загружаем профиль…</p>;

  if (activeRole === "founder") {
    const active = founderProjects.filter((item) => item.status === "active").length;
    const recruiting = founderProjects.filter((item) => item.recruitment_status === "open").length;
    return (
      <section className="account-screen">
        <div className="screen-heading"><div><span className="eyebrow">ВАШ АККАУНТ</span><h1>Профиль основателя</h1><p className="muted">Личное пространство для управления вашими стартапами.</p></div></div>
        <article className="account-profile-card">
          <div className="account-profile-cover" />
          <div className="account-profile-main">
            <span className="large-avatar">{(user?.name || "S").slice(0, 1).toUpperCase()}</span>
            <div><span className="eyebrow">ОСНОВАТЕЛЬ STARTFIND</span><h2>{user?.name || "Основатель"}</h2><p className="muted">Вы создаёте проекты и собираете команды.</p></div>
          </div>
          <div className="account-profile-stats">
            <div><strong>{founderProjects.length}</strong><span>проектов</span></div>
            <div><strong>{active}</strong><span>активных</span></div>
            <div><strong>{recruiting}</strong><span>набор открыт</span></div>
          </div>
        </article>
        <div className="account-quick-actions">
          <button className="account-action-card" onClick={() => onNavigate?.("projects")}><span><Icon name="building" size={19} /></span><strong>Мои проекты</strong><small>Управление стартапами и ролями</small><Icon name="arrow" size={16} /></button>
          <button className="account-action-card" onClick={() => onNavigate?.("specialists")}><span><Icon name="users" size={19} /></span><strong>Специалисты</strong><small>Поиск участников для команды</small><Icon name="arrow" size={16} /></button>
          <button className="account-action-card" onClick={() => onNavigate?.("inbox")}><span><Icon name="inbox" size={19} /></span><strong>Входящие заявки</strong><small>Ответы и решения по кандидатам</small><Icon name="arrow" size={16} /></button>
        </div>
        <div className="info-note"><Icon name="spark" size={18} /><span>Вы можете добавить роль специалиста, чтобы также находить проекты и откликаться на интересные команды.</span></div>
      </section>
    );
  }

  return (
    <section className="profile-screen">
      <div className="screen-heading"><div><span className="eyebrow">ВАШИ НАВЫКИ И ОПЫТ</span><h1>Профиль специалиста</h1><p className="muted">Покажите основателям, чем вы можете усилить их команду.</p></div><span className="heading-count"><Icon name="user" size={17} /> Профиль</span></div>
      <article className="specialist-profile-summary">
        <div className="specialist-summary-top">
          <span className="large-avatar">{(user?.name || "S").slice(0, 1).toUpperCase()}</span>
          <div><span className="eyebrow">ПРОФИЛЬ В КАТАЛОГЕ СПЕЦИАЛИСТОВ</span><h2>{user?.name || "Специалист"}</h2><p className="muted">{form.direction || "Направление пока не выбрано"}</p></div>
          <span className={completion === 100 ? "profile-completion-badge complete" : "profile-completion-badge"}>{completion}% заполнено</span>
        </div>
        <div className="profile-completion-track"><span style={{ width: `${completion}%` }} /></div>
        <div className="profile-summary-metrics">
          <div><strong>{form.skills.length}</strong><span>навыков</span></div>
          <div><strong>{Number(form.hours_per_week) || 0}</strong><span>часов в неделю</span></div>
          <div><strong>{form.portfolio.trim() ? "Есть" : "—"}</strong><span>портфолио</span></div>
        </div>
      </article>
      <div className="profile-editor-heading"><div><span className="eyebrow">РЕДАКТИРОВАНИЕ</span><h3>Информация о вас</h3></div><span className="muted small-meta">Сохраняйте изменения</span></div>
      <form className="form profile-form-card" onSubmit={save}>
        <section className="profile-form-section">
          <div className="profile-form-section-title"><span className="profile-step-number">01</span><div><strong>Направление и навыки</strong><small>Выберите область и укажите, что умеете делать.</small></div></div>
          <SkillPicker
            direction={form.direction}
            onDirectionChange={(value) => update("direction", value)}
            value={form.skills}
            onChange={(value) => update("skills", value)}
          />
        </section>
        <section className="profile-form-section">
          <div className="profile-form-section-title"><span className="profile-step-number">02</span><div><strong>Доступность</strong><small>Сколько времени вы готовы уделять проектам?</small></div></div>
          <label className="field">
            <span>Часов в неделю</span>
            <input type="number" min="0" max="40" step="1" value={form.hours_per_week} onChange={(e) => update("hours_per_week", e.target.value)} required />
          </label>
        </section>
        <section className="profile-form-section">
          <div className="profile-form-section-title"><span className="profile-step-number">03</span><div><strong>Портфолио</strong><small>Добавьте ссылку на GitHub, Behance или ваш сайт.</small></div></div>
          <label className="field">
            <span>Портфолио (HTTPS-ссылка, необязательно)</span>
            <input type="url" maxLength="2048" pattern="[hH][tT][tT][pP][sS]://.+" value={form.portfolio} onChange={(e) => update("portfolio", e.target.value)} placeholder="https://github.com/username" />
            <small>{form.portfolio.length}/2048 символов. Только HTTPS-ссылка.</small>
          </label>
        </section>
        {dirty && <p className="muted helper">Есть несохранённые изменения. Черновик хранится на этом устройстве.</p>}
        <ErrorMessage error={error} />
        {notice && <p className="success-message" role="status">{notice}</p>}
        <button className="primary-button profile-save-button" type="submit" disabled={saving || !form.direction || form.skills.length === 0}>
          {saving ? "Сохраняем профиль…" : "Сохранить профиль"} <Icon name="arrow" size={16} />
        </button>
      </form>
      <div className="info-note"><Icon name="spark" size={18} /><span>Ваш профиль видят основатели, которые ищут участников в каталог. Telegram ID и личные данные им не показываются.</span></div>
    </section>
  );
}
