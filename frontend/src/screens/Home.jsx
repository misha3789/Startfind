import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import Icon from "../components/Icon.jsx";

const statusLabels = {
  sent: "Новый отклик",
  viewed: "Просмотрен",
  postponed: "Отложен",
  accepted: "Принят",
  rejected: "Отклонён",
};

function StatCard({ icon, label, value, note, tone }) {
  return (
    <article className={`stat-card stat-${tone || "blue"}`}>
      <div className="stat-top"><span className="stat-icon"><Icon name={icon} size={19} /></span><span className="stat-note">{note}</span></div>
      <strong className="stat-value">{value ?? 0}</strong>
      <span className="stat-label">{label}</span>
    </article>
  );
}

function ProjectMiniCard({ project, onOpen }) {
  const roleCount = project.roles?.filter((role) => role.status === "open").length ?? 0;
  return (
    <button className="mini-project" onClick={onOpen}>
      <span className="mini-project-mark">{(project.title || "S").slice(0, 1).toUpperCase()}</span>
      <span className="mini-project-copy">
        <strong>{project.title}</strong>
        <small>{project.topic || "Стартап"} · {project.stage || "Стадия не указана"}</small>
      </span>
      <span className="mini-project-count">{roleCount} ролей <Icon name="arrow" size={15} /></span>
    </button>
  );
}

function ApplicationMiniCard({ item, onOpen }) {
  return (
    <button className="mini-application" onClick={onOpen}>
      <span className="mini-avatar">{(item.candidate_name || "У").slice(0, 1).toUpperCase()}</span>
      <span className="mini-application-copy">
        <strong>{item.candidate_name}</strong>
        <small>{item.project_title} · {item.role_title}</small>
      </span>
      <span className={`status-chip status-${item.status}`}>{statusLabels[item.status] || item.status}</span>
    </button>
  );
}

export default function Home({ user, activeRole, onNavigate }) {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    api.getDashboard(activeRole)
      .then((data) => { if (alive) setDashboard(data); })
      .catch((e) => { if (alive) setError(e.body ?? { code: "SYS_INTERNAL" }); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [activeRole]);

  const founder = activeRole === "founder";
  const stats = dashboard?.stats ?? {};
  const name = (user.name || "друг").split(" ")[0];

  return (
    <section className="dashboard-screen">
      <div className="dashboard-greeting">
        <div>
          <span className="eyebrow">{founder ? "ПАНЕЛЬ ОСНОВАТЕЛЯ" : "ПРОСТРАНСТВО СПЕЦИАЛИСТА"}</span>
          <h1>Привет, {name} <span aria-hidden="true">✦</span></h1>
          <p className="muted">{founder ? "Большие идеи начинаются с правильных людей." : "Найди проект, в котором твои навыки станут частью чего-то большего."}</p>
        </div>
        <div className="dashboard-date">{new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "long" }).format(new Date())}</div>
      </div>

      <div className={founder ? "dashboard-hero founder-hero" : "dashboard-hero specialist-hero"}>
        <div className="hero-copy">
          <span className="hero-kicker"><Icon name="spark" size={15} /> STARTFIND / YOUR NEXT STEP</span>
          <h2>{founder ? "Соберите команду, которая двигает идею вперёд." : "Ваш следующий проект может начаться здесь."}</h2>
          <p>{founder ? "Публикуйте роли, находите специалистов и превращайте интерес к проекту в сильную команду." : "Открывайте стартапы, выбирайте роли и знакомьтесь с командами, которым нужны ваши навыки."}</p>
          <div className="hero-actions">
            <button className="hero-primary" onClick={() => onNavigate(founder ? "projects" : "catalog")}>
              {founder ? "Мои проекты" : "Открыть каталог"} <Icon name="arrow" size={17} />
            </button>
            <button className="hero-secondary" onClick={() => onNavigate(founder ? "specialists" : "profile")}>
              {founder ? "Найти специалистов" : "Мой профиль"}
            </button>
          </div>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-one"></div>
          <div className="orbit orbit-two"></div>
          <div className="orbit-core"><span>S</span></div>
          <span className="orbit-node node-one"><Icon name="user" size={19} /></span>
          <span className="orbit-node node-two"><Icon name="rocket" size={19} /></span>
          <span className="orbit-node node-three"><Icon name="spark" size={18} /></span>
        </div>
      </div>

      <ErrorMessage error={error} />
      {loading ? (
        <div className="stats-grid">
          {[1, 2, 3, 4].map((item) => <div className="stat-skeleton" key={item} />)}
        </div>
      ) : (
        <div className="stats-grid">
          {founder ? (
            <>
              <StatCard icon="building" label="Всего проектов" value={stats.projects_total} note={`${stats.projects_draft || 0} черновиков`} tone="blue" />
              <StatCard icon="inbox" label="Новые заявки" value={stats.pending_applications} note="Требуют внимания" tone="orange" />
              <StatCard icon="briefcase" label="Открытые роли" value={stats.open_roles} note="Идёт набор" tone="violet" />
              <StatCard icon="users" label="В команде" value={stats.team_members} note="Принятые участники" tone="green" />
            </>
          ) : (
            <>
              <StatCard icon="inbox" label="Мои отклики" value={stats.applications_total} note="За всё время" tone="blue" />
              <StatCard icon="clock" label="На рассмотрении" value={stats.applications_pending} note="Ждут ответа" tone="orange" />
              <StatCard icon="check" label="Приняты" value={stats.applications_accepted} note="Вы в команде" tone="green" />
              <StatCard icon="users" label="Мои команды" value={stats.team_members} note="Активное участие" tone="violet" />
            </>
          )}
        </div>
      )}

      <div className="dashboard-columns">
        <section className="dashboard-panel">
          <div className="panel-heading">
            <div><span className="eyebrow">{founder ? "РАБОЧЕЕ ПРОСТРАНСТВО" : "ВАШИ ВОЗМОЖНОСТИ"}</span><h3>{founder ? "Последние проекты" : "Подходящие стартапы"}</h3></div>
            <button className="panel-link" onClick={() => onNavigate(founder ? "projects" : "catalog")}>Все <Icon name="arrow" size={15} /></button>
          </div>
          {loading ? <p className="muted">Загружаем данные…</p> : (founder ? dashboard?.recent_projects : dashboard?.recommended_projects)?.length ? (
            (founder ? dashboard.recent_projects : dashboard.recommended_projects).slice(0, 3).map((project) => (
              <ProjectMiniCard key={project.id} project={project} onOpen={() => onNavigate(founder ? "projects" : "catalog")} />
            ))
          ) : (
            <div className="panel-empty">
              <span className="empty-icon"><Icon name={founder ? "rocket" : "search"} size={22} /></span>
              <strong>{founder ? "Ваш первый проект начинается здесь" : "Каталог ждёт ваших открытий"}</strong>
              <p>{founder ? "Создайте стартап и откройте роли для будущей команды." : "Заполните профиль и посмотрите, какие команды ищут специалистов."}</p>
              <button className="text-action" onClick={() => onNavigate(founder ? "projects" : "catalog")}>{founder ? "Создать проект" : "Найти проект"} <Icon name="arrow" size={15} /></button>
            </div>
          )}
        </section>

        <section className="dashboard-panel">
          <div className="panel-heading">
            <div><span className="eyebrow">{founder ? "КОМАНДА" : "АКТИВНОСТЬ"}</span><h3>{founder ? "Последние отклики" : "Последние отклики"}</h3></div>
            <button className="panel-link" onClick={() => onNavigate(founder ? "inbox" : "applications")}>Все <Icon name="arrow" size={15} /></button>
          </div>
          {loading ? <p className="muted">Загружаем активность…</p> : dashboard?.recent_applications?.length ? (
            dashboard.recent_applications.slice(0, 4).map((item) => (
              <ApplicationMiniCard key={item.id} item={item} onOpen={() => onNavigate(founder ? "inbox" : "applications")} />
            ))
          ) : (
            <div className="panel-empty compact-panel-empty">
              <span className="empty-icon"><Icon name="inbox" size={22} /></span>
              <strong>Здесь появится активность</strong>
              <p>{founder ? "Когда специалисты откликнутся на ваши роли, вы увидите их здесь." : "Ваши отправленные заявки и ответы основателей будут собраны в одном месте."}</p>
            </div>
          )}
        </section>
      </div>

      {!founder && dashboard && (
        <section className="profile-nudge">
          <div className="nudge-icon"><Icon name="user" size={20} /></div>
          <div><strong>{stats.profile_complete ? "Профиль готов к новым возможностям" : "Заполните профиль, чтобы вас заметили"}</strong><p>{stats.profile_complete ? "Ваши навыки и доступность видны основателям в каталоге специалистов." : "Добавьте направление, навыки и доступность — так основателям будет проще оценить ваш опыт."}</p></div>
          <button className="secondary-button" onClick={() => onNavigate("profile")}>{stats.profile_complete ? "Открыть профиль" : "Заполнить"} <Icon name="arrow" size={15} /></button>
        </section>
      )}
    </section>
  );
}
