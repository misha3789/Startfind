import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import ProjectDetails from "./ProjectDetails.jsx";
import FavoriteButton from "../components/FavoriteButton.jsx";

export default function ProjectCatalog({ user, activeRole }) {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [query, setQuery] = useState("");
  const [topic, setTopic] = useState("");
  const [stage, setStage] = useState("");
  const [sort, setSort] = useState("recent");
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [favoriteIds, setFavoriteIds] = useState(new Set());
  const [favoriteBusy, setFavoriteBusy] = useState(new Set());
  const hasFilters = Boolean(query.trim() || topic.trim() || stage.trim());

  useEffect(() => {
    api.getMyFavorites().then((rows) => setFavoriteIds(new Set(rows.filter((row) => row.target_type === "project").map((row) => row.target_id)))).catch(() => {});
  }, []);

  async function toggleFavorite(projectId) {
    setFavoriteBusy((current) => new Set(current).add(projectId));
    try {
      if (favoriteIds.has(projectId)) {
        await api.removeFavorite("project", projectId);
        setFavoriteIds((current) => { const next = new Set(current); next.delete(projectId); return next; });
      } else {
        await api.addFavorite("project", projectId);
        setFavoriteIds((current) => new Set(current).add(projectId));
      }
    } catch (e) { setError(e.body ?? { code: "SYS_INTERNAL" }); }
    finally { setFavoriteBusy((current) => { const next = new Set(current); next.delete(projectId); return next; }); }
  }

  useEffect(() => {
    let alive = true;
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api.getCatalogProjects({ query, topic, stage, sort, page, limit: 20 })
        .then((items) => {
          if (!alive) return;
          setProjects((current) => page === 1 ? items : [...current, ...items]);
          setHasMore(items.length === 20);
        })
        .catch((e) => { if (alive) setError(e.body ?? { code: "SYS_INTERNAL" }); })
        .finally(() => { if (alive) setLoading(false); });
    }, 220);
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, [query, topic, stage, sort, page]);

  function updateFilter(setter, value) {
    setProjects([]);
    setPage(1);
    setter(value);
  }

  const reload = async () => {
    setLoading(true);
    setError(null);
    try {
      const items = await api.getCatalogProjects({ query, topic, stage, sort, page: 1, limit: 20 });
      setProjects(items);
      setPage(1);
      setHasMore(items.length === 20);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  };

  function resetFilters() {
    setQuery("");
    setTopic("");
    setStage("");
    setSort("recent");
    setPage(1);
    setProjects([]);
  }

  if (selected) {
    return (
      <ProjectDetails
        project={selected}
        currentUserId={user.id}
        activeRole={activeRole}
        onBack={() => { setSelected(null); reload(); }}
        onChanged={(project) => {
          setSelected(project);
          setProjects((items) => items.map((item) => item.id === project.id ? project : item));
        }}
      />
    );
  }

  return (
    <section className="catalog-screen">
      <div className="screen-heading">
        <div><span className="eyebrow">ВОЗМОЖНОСТИ ДЛЯ ВАС</span><h1>Каталог стартапов</h1><p className="muted">Выбирайте проекты по интересам, стадии и направлениям команды.</p></div>
        <span className="heading-count"><Icon name="rocket" size={17} /> {projects.length}{hasMore ? "+" : ""}</span>
      </div>
      <div className="catalog-visibility-note">
        <Icon name="info" size={17} />
        <p>В каталоге отображаются только опубликованные проекты с открытым набором. Черновики видны их авторам в разделе «Мои проекты». Если актуальность проекта не подтверждена в течение 15 дней, он временно скрывается до повторного подтверждения основателем.</p>
      </div>
      <div className="catalog-toolbar">
        <label className="search-field"><Icon name="search" size={18} /><input type="search" value={query} onChange={(e) => updateFilter(setQuery, e.target.value)} placeholder="Название, идея или тематика" maxLength="100" /></label>
        <div className="catalog-filter-grid">
          <label className="filter-select"><span>Тематика</span><input value={topic} onChange={(e) => updateFilter(setTopic, e.target.value)} placeholder="Например, EdTech" maxLength="255" /></label>
          <label className="filter-select"><span>Стадия</span><input value={stage} onChange={(e) => updateFilter(setStage, e.target.value)} placeholder="Например, MVP" maxLength="255" /></label>
          <label className="filter-select"><span>Сортировка</span><select value={sort} onChange={(e) => updateFilter(setSort, e.target.value)}><option value="recent">Сначала новые</option><option value="title">По названию</option></select></label>
        </div>
      </div>
      <ErrorMessage error={error} />
      {loading && page === 1 && projects.length === 0 ? (
        <div className="project-grid">{[1, 2, 3].map((item) => <div className="project-skeleton" key={item} />)}</div>
      ) : error && projects.length === 0 ? (
        <div className="empty-state">
          <span className="empty-icon"><Icon name="refresh" size={24} /></span>
          <h3>Не удалось загрузить каталог</h3>
          <p>Проверьте подключение и попробуйте ещё раз.</p>
          <button type="button" className="secondary-button" onClick={reload}>Повторить загрузку</button>
        </div>
      ) : projects.length === 0 ? (
        <div className="empty-state">
          <span className="empty-icon"><Icon name="search" size={24} /></span>
          <h3>{hasFilters ? "По этим условиям проектов нет" : "Пока нет открытых проектов"}</h3>
          <p>{hasFilters ? "Измените запрос или сбросьте фильтры, чтобы увидеть больше вариантов." : "Новые проекты появятся здесь после публикации. Попросите основателя проверить, что проект опубликован и набор открыт."}</p>
          {!hasFilters && (
            <ul className="catalog-empty-rules">
              <li>Черновики отображаются только у их автора в разделе «Мои проекты».</li>
              <li>Опубликованный проект должен иметь открытые роли и актуальное подтверждение.</li>
              <li>После 14 дней приложение предлагает автору подтвердить актуальность; после 15 дней без подтверждения проект скрывается из каталога.</li>
            </ul>
          )}
          <div className="empty-state-actions">
            {hasFilters && <button type="button" className="secondary-button" onClick={resetFilters}>Сбросить фильтры</button>}
            <button type="button" className="secondary-button" onClick={reload}>Обновить список</button>
          </div>
        </div>
      ) : (
        <>
          <div className="catalog-results-heading"><strong>Открытые возможности</strong><span className="muted">Показано: {projects.length}{hasMore ? "+" : ""}</span></div>
          <div className="project-grid">
            {projects.map((project) => {
              const openRoles = project.roles?.filter((role) => role.status === "open") ?? [];
              return (
                <article className="catalog-card" key={project.id}>
                  <button className="catalog-card-open" onClick={() => setSelected(project)}>
                    <div className="catalog-card-top"><span className="eyebrow">{project.topic || "Стартап"}</span><span className="status-chip status-open">Набор открыт</span></div>
                    <h2>{project.title}</h2>
                    <p className="catalog-description">{project.description || "Основатель пока не добавил описание."}</p>
                    <div className="catalog-meta"><span>{project.stage || "Стадия не указана"}</span><span>{openRoles.length} открытых ролей</span></div>
                    <div className="catalog-role-list">{openRoles.slice(0, 3).map((role) => <span className="role-tag" key={role.id}>{role.title}</span>)}{openRoles.length > 3 && <span className="role-tag">+{openRoles.length - 3}</span>}</div>
                    <span className="catalog-open-link">Изучить проект <Icon name="arrow" size={15} /></span>
                  </button>
                  <FavoriteButton isFavorite={favoriteIds.has(project.id)} busy={favoriteBusy.has(project.id)} onClick={() => toggleFavorite(project.id)} />
                </article>
              );
            })}
          </div>
          {loading && page > 1 && <p className="muted helper">Загружаем ещё стартапы…</p>}
          {hasMore && !loading && <button className="secondary-button load-more-button" onClick={() => setPage((current) => current + 1)}>Показать ещё проекты <Icon name="arrow" size={15} /></button>}
        </>
      )}
    </section>
  );
}
