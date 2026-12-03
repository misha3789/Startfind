import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import ProjectDetails from "./ProjectDetails.jsx";

export default function Favorites({ user, activeRole }) {
  const [items, setItems] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [selectedSpecialist, setSelectedSpecialist] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState(null);

  async function load() {
    setLoading(true);
    try { setItems(await api.getMyFavorites()); }
    catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, []);

  async function openItem(item) {
    setError(null);
    try {
      if (item.target_type === "project") setSelectedProject(await api.getProject(item.target_id));
      else setSelectedSpecialist(await api.getSpecialist(item.target_id));
    } catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
  }

  async function removeItem(item) {
    setBusyId(item.id);
    try {
      await api.removeFavorite(item.target_type, item.target_id);
      setItems((current) => current.filter((entry) => entry.id !== item.id));
    } catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
    finally { setBusyId(null); }
  }

  if (selectedProject) {
    return <ProjectDetails project={selectedProject} currentUserId={user.id} activeRole={activeRole}
      onBack={() => { setSelectedProject(null); load(); }} />;
  }

  if (selectedSpecialist) {
    return (
      <section className="specialist-detail-screen">
        <button className="link back-link" onClick={() => setSelectedSpecialist(null)}>← К избранному</button>
        <article className="specialist-profile-card">
          <div className="specialist-profile-top">
            <span className="large-avatar">{(selectedSpecialist.name || "S").slice(0, 1).toUpperCase()}</span>
            <div><span className="eyebrow">ПРОФИЛЬ СПЕЦИАЛИСТА</span><h1>{selectedSpecialist.name}</h1><p className="muted">{selectedSpecialist.direction || "Направление не указано"}</p></div>
          </div>
          <div className="profile-stat-row">
            <div><strong>{selectedSpecialist.hours_per_week}</strong><span>часов в неделю</span></div>
            <div><strong>{selectedSpecialist.skills?.length ?? 0}</strong><span>навыков</span></div>
          </div>
          <h3>Навыки и компетенции</h3>
          <div className="candidate-skill-row">{(selectedSpecialist.skills || []).map((skill) => <span className="role-tag" key={skill.id}>{skill.name}</span>)}</div>
          {selectedSpecialist.portfolio && <a className="portfolio-link profile-portfolio" href={selectedSpecialist.portfolio} target="_blank" rel="noreferrer">Открыть портфолио <Icon name="arrow" size={14} /></a>}
        </article>
      </section>
    );
  }

  return (
    <section className="favorites-screen">
      <div className="screen-heading">
        <div><span className="eyebrow">СОХРАНЁННЫЕ МАТЕРИАЛЫ</span><h1>Избранное</h1><p className="muted">Проекты и специалисты, к которым вы хотите вернуться.</p></div>
        <span className="heading-count"><Icon name="heart" size={17} /> {items.length}</span>
      </div>
      <ErrorMessage error={error} />
      {loading ? <p className="muted">Загружаем избранное…</p> : items.length === 0 ? (
        <div className="empty-state"><span className="empty-icon"><Icon name="heart" size={24} /></span><h3>Здесь пока пусто</h3><p>Сохраняйте интересные проекты и профили специалистов с помощью значка сердца.</p></div>
      ) : (
        <div className="favorites-list">
          {items.map((item) => (
            <article className="favorite-item" key={item.id}>
              <button className="favorite-item-open" onClick={() => openItem(item)}>
                <span className="favorite-item-icon"><Icon name={item.target_type === "project" ? "rocket" : "user"} size={18} /></span>
                <span className="favorite-item-copy"><strong>{item.title}</strong><small>{item.target_type === "project" ? "Стартап" : "Специалист"} · {item.subtitle}</small></span>
                <Icon name="arrow" size={16} />
              </button>
              <button className="favorite-remove" disabled={busyId === item.id} onClick={() => removeItem(item)}>{busyId === item.id ? "…" : "Убрать"}</button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
