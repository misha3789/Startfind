import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import SkillPicker from "../components/SkillPicker.jsx";
import { clearDraft, readDraft, writeDraft } from "../drafts.js";

const emptyProfile = { direction: "", skills: [], hours_per_week: 0, portfolio: "" };

function normalizeIntegerInput(value) {
  if (value === "" || value === null || value === undefined) return "";
  const number = Number(value);
  return Number.isFinite(number) ? String(number) : "";
}

export default function Profile({ activeRole, userId, user, onNavigate }) {
  const draftKey = `profile:${userId ?? "local"}`;
  const savedDraft = readDraft(draftKey, null);
  const [form, setForm] = useState(() => ({
    ...(savedDraft ?? emptyProfile),
    hours_per_week: normalizeIntegerInput((savedDraft ?? emptyProfile).hours_per_week),
  }));
  const [dirty, setDirty] = useState(Boolean(savedDraft));
  const dirtyRef = useRef(Boolean(savedDraft));
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const [founderProjects, setFounderProjects] = useState([]);
  const [portfolioItems, setPortfolioItems] = useState([]);
  const [portfolioDraft, setPortfolioDraft] = useState({ title: "", description: "", url: "", category: "" });
  const [portfolioSaving, setPortfolioSaving] = useState(false);
  const [portfolioError, setPortfolioError] = useState(null);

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
        api.getMyPortfolioItems().then((items) => { if (alive) setPortfolioItems(items); })
          .catch((e) => { if (alive) setPortfolioError(e.body ?? { code: "SYS_INTERNAL" }); });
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

  async function addPortfolioItem(event) {
    event.preventDefault();
    setPortfolioSaving(true);
    setPortfolioError(null);
    try {
      const created = await api.addPortfolioItem({
        title: portfolioDraft.title.trim(),
        description: portfolioDraft.description.trim() || null,
        url: portfolioDraft.url.trim(),
        category: portfolioDraft.category.trim() || null,
      });
      setPortfolioItems((items) => [created, ...items]);
      setPortfolioDraft({ title: "", description: "", url: "", category: "" });
    } catch (e) {
      setPortfolioError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setPortfolioSaving(false);
    }
  }

  async function removePortfolioItem(itemId) {
    setPortfolioError(null);
    try {
      await api.deletePortfolioItem(itemId);
      setPortfolioItems((items) => items.filter((item) => item.id !== itemId));
    } catch (e) {
      setPortfolioError(e.body ?? { code: "SYS_INTERNAL" });
    }
  }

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
            <input type="number" min="0" max="40" step="1" value={form.hours_per_week ?? ""} onChange={(e) => update("hours_per_week", normalizeIntegerInput(e.target.value))} required />
          </label>
        </section>
        <section className="profile-form-section">
          <div className="profile-form-section-title"><span className="profile-step-number">03</span><div><strong>Основная ссылка</strong><small>Например, GitHub, Behance или личный сайт.</small></div></div>
          <label className="field">
            <span>Основное портфолио (HTTPS-ссылка, необязательно)</span>
            <input type="url" maxLength="2048" pattern="[hH][tT][tT][pP][sS]://.+" value={form.portfolio} onChange={(e) => update("portfolio", e.target.value)} placeholder="https://github.com/username" />
            <small>{form.portfolio.length}/2048 символов. Только HTTPS-ссылка.</small>
          </label>
        </section>
        <section className="profile-form-section portfolio-items-editor">
          <div className="profile-form-section-title"><span className="profile-step-number">04</span><div><strong>Работы и проекты</strong><small>Добавьте отдельные кейсы, проекты и ссылки на результаты.</small></div></div>
          <div className="portfolio-items-list">
            {portfolioItems.map((item) => (
              <article className="portfolio-editor-item" key={item.id}>
                <div><strong>{item.title}</strong><small>{item.category || "Работа"}{item.description ? ` · ${item.description}` : ""}</small><a href={item.url} target="_blank" rel="noreferrer">{item.url}</a></div>
                <button type="button" className="favorite-remove" onClick={() => removePortfolioItem(item.id)}>Удалить</button>
              </article>
            ))}
            {portfolioItems.length === 0 && <p className="muted small-meta">Пока нет добавленных работ.</p>}
          </div>
          <div className="portfolio-add-grid">
            <label className="field"><span>Название работы</span><input value={portfolioDraft.title} maxLength="120" onChange={(e) => setPortfolioDraft((v) => ({ ...v, title: e.target.value }))} placeholder="Например, Интернет-магазин" /></label>
            <label className="field"><span>Категория</span><input value={portfolioDraft.category} maxLength="80" onChange={(e) => setPortfolioDraft((v) => ({ ...v, category: e.target.value }))} placeholder="Frontend, дизайн, маркетинг…" /></label>
            <label className="field"><span>Ссылка на работу (HTTPS)</span><input type="url" value={portfolioDraft.url} maxLength="2048" onChange={(e) => setPortfolioDraft((v) => ({ ...v, url: e.target.value }))} placeholder="https://…" /></label>
            <label className="field"><span>Краткое описание</span><input value={portfolioDraft.description} maxLength="1000" onChange={(e) => setPortfolioDraft((v) => ({ ...v, description: e.target.value }))} placeholder="Что именно вы сделали?" /></label>
          </div>
          <ErrorMessage error={portfolioError} />
          <button type="button" className="secondary-button" disabled={portfolioSaving || !portfolioDraft.title.trim() || !portfolioDraft.url.trim()} onClick={addPortfolioItem}>
            {portfolioSaving ? "Добавляем…" : "Добавить работу"} <Icon name="plus" size={15} />
          </button>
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
