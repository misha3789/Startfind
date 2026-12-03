import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import ProjectDetails from "./ProjectDetails.jsx";

const statusLabels = { active: "Активный набор", open: "Набор открыт" };

export default function ProjectCatalog({ user, activeRole }) {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      api.getCatalogProjects({ query })
        .then((items) => { if (alive) setProjects(items); })
        .catch((e) => { if (alive) setError(e.body ?? { code: "SYS_INTERNAL" }); })
        .finally(() => { if (alive) setLoading(false); });
    }, 220);
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, [query]);

  const reload = () => api.getCatalogProjects({ query }).then(setProjects).catch((e) => {
    setError(e.body ?? { code: "SYS_INTERNAL" });
  });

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
      <div className="section-heading">
        <div>
          <h1>Каталог стартапов</h1>
          <p className="muted">Находите проекты, знакомьтесь с командами и выбирайте подходящие роли.</p>
        </div>
      </div>
      <label className="field catalog-search">
        <span>Поиск по названию, описанию или тематике</span>
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Например, образование или AI"
          maxLength="100"
        />
      </label>
      <ErrorMessage error={error} />
      {loading ? <p className="muted">Ищем подходящие стартапы…</p> : projects.length === 0 ? (
        <div className="empty-state">
          <h3>Пока нет подходящих проектов</h3>
          <p className="muted">{query ? "Попробуйте изменить поисковый запрос." : "Новые проекты появятся здесь после публикации основателями."}</p>
        </div>
      ) : (
        <>
          <p className="muted catalog-count">Найдено проектов: {projects.length}</p>
          <div className="project-grid">
            {projects.map((project) => (
              <article className="catalog-card" key={project.id}>
                <button className="catalog-card-open" onClick={() => setSelected(project)}>
                  <div className="catalog-card-top">
                    <span className="eyebrow">{project.topic || "Стартап"}</span>
                    <span className="status-chip">{statusLabels[project.status] || "Опубликован"}</span>
                  </div>
                  <h2>{project.title}</h2>
                  <p className="catalog-description">{project.description || "Основатель пока не добавил описание."}</p>
                  <div className="catalog-meta">
                    <span>{project.stage || "Стадия не указана"}</span>
                    <span>{project.roles?.length ?? 0} ролей</span>
                  </div>
                  <div className="catalog-role-list">
                    {(project.roles ?? []).slice(0, 3).map((role) => (
                      <span className="role-tag" key={role.id}>{role.title}</span>
                    ))}
                    {(project.roles?.length ?? 0) > 3 && <span className="role-tag">+{project.roles.length - 3}</span>}
                  </div>
                  <span className="catalog-open-link">Открыть проект <span aria-hidden="true">→</span></span>
                </button>
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
