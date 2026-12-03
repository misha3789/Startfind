import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import FavoriteButton from "../components/FavoriteButton.jsx";

export default function SpecialistCatalog() {
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(null);
  const [query, setQuery] = useState("");
  const [direction, setDirection] = useState("");
  const [minHours, setMinHours] = useState("");
  const [directions, setDirections] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [favoriteIds, setFavoriteIds] = useState(new Set());
  const [favoriteBusy, setFavoriteBusy] = useState(new Set());

  useEffect(() => {
    api.getMyFavorites().then((rows) => setFavoriteIds(new Set(rows.filter((row) => row.target_type === "specialist").map((row) => row.target_id)))).catch(() => {});
  }, []);

  async function toggleFavorite(profileId) {
    setFavoriteBusy((current) => new Set(current).add(profileId));
    try {
      if (favoriteIds.has(profileId)) {
        await api.removeFavorite("specialist", profileId);
        setFavoriteIds((current) => { const next = new Set(current); next.delete(profileId); return next; });
      } else {
        await api.addFavorite("specialist", profileId);
        setFavoriteIds((current) => new Set(current).add(profileId));
      }
    } catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
    finally { setFavoriteBusy((current) => { const next = new Set(current); next.delete(profileId); return next; }); }
  }

  useEffect(() => {
    api.directions().then(setDirections).catch(() => setDirections([]));
  }, []);

  useEffect(() => {
    let alive = true;
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api.getCatalogSpecialists({ query, direction, min_hours: minHours, page, limit: 20 })
        .then((rows) => {
          if (!alive) return;
          setItems((current) => page === 1 ? rows : [...current, ...rows]);
          setHasMore(rows.length === 20);
        })
        .catch((e) => { if (alive) setError(e.body ?? { code: "SYS_INTERNAL" }); })
        .finally(() => { if (alive) setLoading(false); });
    }, 220);
    return () => { alive = false; window.clearTimeout(timer); };
  }, [query, direction, minHours, page]);

  function resetFilters(change) {
    setItems([]);
    setPage(1);
    change();
  }

  async function openProfile(id) {
    setLoading(true);
    setError(null);
    try {
      setSelected(await api.getSpecialist(id));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }

  if (selected) {
    return (
      <section className="specialist-detail-screen">
        <button className="link back-link" onClick={() => setSelected(null)}>← К специалистам</button>
        <article className="specialist-profile-card">
          <div className="specialist-profile-top">
            <span className="large-avatar">{(selected.name || "S").slice(0, 1).toUpperCase()}</span>
            <div><span className="eyebrow">ПРОФИЛЬ СПЕЦИАЛИСТА</span><h1>{selected.name}</h1><p className="muted">{selected.direction || "Направление не указано"}</p></div>
          </div>
          <div className="profile-stat-row">
            <div><strong>{selected.hours_per_week}</strong><span>часов в неделю</span></div>
            <div><strong>{selected.skills?.length ?? 0}</strong><span>навыков</span></div>
          </div>
          <h3>Навыки и компетенции</h3>
          <div className="candidate-skill-row">{(selected.skills || []).map((skill) => <span className="role-tag" key={skill.id}>{skill.name} · {skill.level === "advanced" ? "Продвинутый" : skill.level === "confident" ? "Уверенный" : "Базовый"}</span>)}</div>
          {selected.portfolio && <a className="portfolio-link profile-portfolio" href={selected.portfolio} target="_blank" rel="noreferrer">Открыть основное портфолио <Icon name="arrow" size={14} /></a>}
          {selected.portfolio_items?.length > 0 && <div className="public-portfolio-items"><h3>Работы и проекты</h3>{selected.portfolio_items.map((item) => <a className="public-portfolio-item" key={item.id} href={item.url} target="_blank" rel="noreferrer"><span><strong>{item.title}</strong><small>{item.category || "Проект"}{item.description ? ` · ${item.description}` : ""}</small></span><Icon name="external-link" size={15} /></a>)}</div>}
        </article>
        <div className="info-note"><Icon name="spark" size={18} /><span>Профили показывают навыки и доступность кандидата. Его Telegram и личные данные остаются закрытыми.</span></div>
      </section>
    );
  }

  return (
    <section className="specialists-screen">
      <div className="screen-heading">
        <div><span className="eyebrow">ПОИСК УЧАСТНИКОВ</span><h1>Специалисты</h1><p className="muted">Находите людей по направлению, навыкам и доступности.</p></div>
        <span className="heading-count"><Icon name="users" size={17} /> {items.length}{hasMore ? "+" : ""}</span>
      </div>
      <div className="specialist-filters">
        <label className="search-field"><Icon name="search" size={18} /><input value={query} onChange={(e) => resetFilters(() => setQuery(e.target.value))} placeholder="Имя, направление или навык" /></label>
        <label className="filter-select"><span>Направление</span><select value={direction} onChange={(e) => resetFilters(() => setDirection(e.target.value))}><option value="">Любое</option>{directions.map((item) => <option value={item} key={item}>{item}</option>)}</select></label>
        <label className="filter-select"><span>Доступность</span><select value={minHours} onChange={(e) => resetFilters(() => setMinHours(e.target.value))}><option value="">Любая</option><option value="5">От 5 ч/нед.</option><option value="10">От 10 ч/нед.</option><option value="20">От 20 ч/нед.</option></select></label>
      </div>
      <ErrorMessage error={error} />
      {loading && page === 1 && items.length === 0 ? <p className="muted">Ищем специалистов…</p> : items.length === 0 ? (
        <div className="empty-state"><span className="empty-icon"><Icon name="search" size={24} /></span><h3>Подходящих специалистов пока нет</h3><p>Измени параметры поиска или загляни позже.</p></div>
      ) : (
        <>
          <div className="specialist-grid">
            {items.map((item) => (
              <article className="specialist-card" key={item.profile_id}>
                <button className="specialist-card-open" onClick={() => openProfile(item.profile_id)}>
                  <div className="specialist-card-head"><span className="candidate-avatar">{(item.name || "S").slice(0, 1).toUpperCase()}</span><span className="availability-pill"><span></span>{item.hours_per_week} ч/нед.</span></div>
                  <strong>{item.name}</strong>
                  <span className="muted specialist-direction">{item.direction || "Направление не указано"}</span>
                  <div className="candidate-skill-row">{(item.skills || []).slice(0, 4).map((skill) => <span className="role-tag" key={skill.id}>{skill.name}</span>)}{item.skills?.length > 4 && <span className="role-tag">+{item.skills.length - 4}</span>}</div>
                  <span className="specialist-open">Смотреть профиль <Icon name="arrow" size={14} /></span>
                </button>
                <FavoriteButton isFavorite={favoriteIds.has(item.profile_id)} busy={favoriteBusy.has(item.profile_id)} onClick={() => toggleFavorite(item.profile_id)} />
              </article>
            ))}
          </div>
          {loading && page > 1 && <p className="muted helper">Загружаем ещё…</p>}
          {hasMore && !loading && <button className="secondary-button load-more-button" onClick={() => setPage((current) => current + 1)}>Показать ещё специалистов</button>}
        </>
      )}
    </section>
  );
}
