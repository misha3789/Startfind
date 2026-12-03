import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";
import ProjectChat from "../components/ProjectChat.jsx";
import ProjectTaskBoard from "../components/ProjectTaskBoard.jsx";

export default function MyTeams() {
  const [teams, setTeams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [leavingId, setLeavingId] = useState(null);
  const [busyId, setBusyId] = useState(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      setTeams(await api.getMyTeams());
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function leave(team) {
    setBusyId(team.id);
    setError(null);
    try {
      await api.leaveTeam(team.id);
      setTeams((current) => current.filter((item) => item.id !== team.id));
      setLeavingId(null);
    } catch (e) {
      setError(e.body ?? { code: "SYS_INTERNAL" });
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="teams-screen">
      <div className="screen-heading">
        <div><span className="eyebrow">ВАША СТАРТАП-СРЕДА</span><h1>Мои команды</h1><p className="muted">Проекты, в которых основатели приняли вас в команду.</p></div>
        <button className="icon-button" onClick={load} aria-label="Обновить команды"><Icon name="clock" /></button>
      </div>
      <ErrorMessage error={error} />
      {loading ? (
        <div className="team-grid">{[1, 2].map((item) => <div className="team-skeleton" key={item} />)}</div>
      ) : teams.length === 0 ? (
        <div className="empty-state team-empty">
          <span className="empty-icon"><Icon name="users" size={28} /></span>
          <h3>Пока вы не состоите в командах</h3>
          <p>Откликайтесь на интересные роли в каталоге. Когда основатель примет вашу заявку, проект появится здесь.</p>
        </div>
      ) : (
        <div className="team-grid">
          {teams.map((team) => (
            <article className="team-card" key={team.id}>
              <div className="team-card-mark">{(team.project_title || "S").slice(0, 1).toUpperCase()}</div>
              <span className="status-chip status-accepted">Вы в команде</span>
              <h3>{team.project_title}</h3>
              <p className="muted">{team.role_title}</p>
              <div className="team-meta-row"><Icon name="clock" size={15} /><span>{team.hours_per_week} часов в неделю</span></div>
              <div className="team-meta-row"><Icon name="user" size={15} /><span>Ваша роль: {team.role_title}</span></div>
              {team.portfolio && <a className="portfolio-link" href={team.portfolio} target="_blank" rel="noreferrer">Ваше портфолио <Icon name="arrow" size={13} /></a>}
              <div className="team-card-footer"><span className="muted small-meta">С {new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium" }).format(new Date(team.joined_at))}</span><span className="team-active-dot"></span></div>
              <ProjectTaskBoard projectId={team.project_id} teamMemberId={team.id} />
              <ProjectChat projectId={team.project_id} projectTitle={team.project_title} />
              {leavingId === team.id ? (
                <div className="leave-team-confirm"><span>Выйти из этой команды?</span><button className="roster-confirm-remove" disabled={busyId === team.id} onClick={() => leave(team)}>{busyId === team.id ? "Выходим…" : "Подтвердить"}</button><button className="roster-cancel-remove" onClick={() => setLeavingId(null)}>Отмена</button></div>
              ) : (
                <button className="leave-team-button" onClick={() => setLeavingId(team.id)}>Выйти из команды</button>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
