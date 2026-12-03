import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import ProjectDetails from "./ProjectDetails.jsx";

function MatchMeter({ score }) {
  return (
    <div className="match-meter-wrap" aria-label={`Совпадение ${score}%`}>
      <div className="match-meter"><span style={{ width: `${score}%` }} /></div>
      <strong>{score}%</strong>
    </div>
  );
}

export default function Recommendations({ user, activeRole }) {
  const [items, setItems] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [selectedSpecialist, setSelectedSpecialist] = useState(null);
  const [loading, setLoading] = useState(true);
  const [openingId, setOpeningId] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    const load = activeRole === "founder" ? api.getRecommendedSpecialists() : api.getRecommendedProjects();
    load.then((rows) => { if (alive) setItems(rows); })
      .catch((e) => { if (alive) setError(e.body ?? { code: "SYS_INTERNAL" }); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [activeRole]);

  async function openItem(item) {
    setOpeningId(item.project_id ?? item.profile_id);
    setError(null);
    try {
      if (activeRole === "founder") setSelectedSpecialist(await api.getSpecialist(item.profile_id));
      else setSelectedProject(await api.getProject(item.project_id));
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setOpeningId(null);
    }
  }

  if (selectedProject) {
    return <ProjectDetails project={selectedProject} currentUserId={user.id} activeRole={activeRole}
      onBack={() => setSelectedProject(null)} />;
  }

  if (selectedSpecialist) {
    return (
      <section className="specialist-detail-screen">
        <button className="link back-link" onClick={() => setSelectedSpecialist(null)}>← К рекомендациям</button>
        <article className="specialist-profile-card">
          <div className="specialist-profile-top">
            <span className="large-avatar">{(selectedSpecialist.name || "S").slice(0, 1).toUpperCase()}</span>
            <div><span className="eyebrow">ПОДХОДЯЩИЙ СПЕЦИАЛИСТ</span><h1>{selectedSpecialist.name}</h1><p className="muted">{selectedSpecialist.direction || "Направление не указано"}</p></div>
          </div>
          <div className="profile-stat-row">
            <div><strong>{selectedSpecialist.hours_per_week}</strong><span>часов в неделю</span></div>
            <div><strong>{selectedSpecialist.skills?.length ?? 0}</strong><span>навыков</span></div>
          </div>
          <h3>Навыки и компетенции</h3>
          <div className="candidate-skill-row">{(selectedSpecialist.skills || []).map((skill) => <span className="role-tag" key={skill.id}>{skill.name} · {skill.level === "advanced" ? "Продвинутый" : skill.level === "confident" ? "Уверенный" : "Базовый"}</span>)}</div>
          {selectedSpecialist.portfolio && <a className="portfolio-link profile-portfolio" href={selectedSpecialist.portfolio} target="_blank" rel="noreferrer">Открыть портфолио <Icon name="arrow" size={14} /></a>}
        </article>
      </section>
    );
  }

  const isFounder = activeRole === "founder";
  return (
    <section className="recommendations-screen">
      <div className="screen-heading">
        <div>
          <span className="eyebrow">ПОДБОР ПО СОВМЕСТИМОСТИ</span>
          <h1>{isFounder ? "Подходящие специалисты" : "Подходящие стартапы"}</h1>
          <p className="muted">{isFounder
            ? "Кандидаты ранжированы по совпадению навыков с открытыми ролями в твоих проектах."
            : "Мы сравнили твои навыки и доступность с требованиями открытых ролей."}</p>
        </div>
        <span className="heading-count"><Icon name="sparkles" size={17} /> {items.length}</span>
      </div>
      <div className="match-explainer"><Icon name="info" size={17} /><span>Оценка учитывает совпадение навыков и уровень владения ими (85%), а также доступное время (15%). Это ориентир, а не гарантия совместимости.</span></div>
      <ErrorMessage error={error} />
      {loading ? <p className="muted">Подбираем наиболее подходящие варианты…</p> : items.length === 0 ? (
        <div className="empty-state">
          <span className="empty-icon"><Icon name="sparkles" size={24} /></span>
          <h3>{isFounder ? "Пока нет подходящих кандидатов" : "Пока нет подходящих проектов"}</h3>
          <p>{isFounder
            ? "Опубликуй проект с открытыми ролями и требованиями к навыкам. Когда появятся подходящие специалисты, они отобразятся здесь."
            : "Добавь навыки и укажи доступные часы в профиле. Мы сможем точнее подобрать открытые роли."}</p>
        </div>
      ) : (
        <div className="recommendation-list">
          {items.map((item) => (
            <article className="recommendation-card" key={isFounder ? item.profile_id : item.project_id}>
              <div className="recommendation-card-main">
                <div className="recommendation-card-heading">
                  <span className="recommendation-avatar"><Icon name={isFounder ? "user-round" : "rocket"} size={19} /></span>
                  <div className="recommendation-title">
                    <strong>{isFounder ? item.name : item.title}</strong>
                    <span>{isFounder
                      ? `${item.direction || "Специалист"} · ${item.hours_per_week} ч/нед.`
                      : `${item.topic || "Стартап"} · ${item.stage || "Стадия не указана"}`}</span>
                  </div>
                  <MatchMeter score={item.match_score} />
                </div>
                <div className="recommendation-role"><span>{isFounder ? item.project_title : item.role_title}</span><small>{isFounder ? "Проект · роль" : `Нужно ${item.hours_needed} ч/нед. · мест: ${item.available_places}`}</small></div>
                <div className="recommendation-skills">
                  {item.matched_skills.map((skill) => <span className="match-skill" key={skill}><Icon name="check" size={12} />{skill}</span>)}
                  {item.missing_skills.map((skill) => <span className="missing-skill" key={skill}>{skill}</span>)}
                </div>
                <div className="recommendation-card-footer">
                  <span className="muted">{item.matched_skills.length} совпавших навыков{item.missing_skills.length ? ` · ${item.missing_skills.length} требуют развития` : ""}</span>
                  <button className="secondary-button" disabled={openingId === (item.project_id ?? item.profile_id)} onClick={() => openItem(item)}>
                    {openingId === (item.project_id ?? item.profile_id) ? "Открываем…" : isFounder ? "Профиль" : "Посмотреть проект"} <Icon name="arrow" size={14} />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
