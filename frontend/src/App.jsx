import { useEffect, useState } from "react";
import ErrorMessage from "./components/ErrorMessage.jsx";
import Icon from "./components/Icon.jsx";
import NotificationBell from "./components/NotificationBell.jsx";
import RoleSwitcher from "./components/RoleSwitcher.jsx";
import Home from "./screens/Home.jsx";
import RoleSelect from "./screens/RoleSelect.jsx";
import Profile from "./screens/Profile.jsx";
import MyProjects from "./screens/MyProjects.jsx";
import ProjectCatalog from "./screens/ProjectCatalog.jsx";
import MyApplications from "./screens/MyApplications.jsx";
import FounderInbox from "./screens/FounderInbox.jsx";
import SpecialistCatalog from "./screens/SpecialistCatalog.jsx";
import MyTeams from "./screens/MyTeams.jsx";
import Favorites from "./screens/Favorites.jsx";
import Recommendations from "./screens/Recommendations.jsx";
import { SessionProvider, useSession } from "./session.jsx";
import { trackScreen } from "./analytics.js";

const FOUNDER_TABS = [
  { id: "home", label: "Обзор", icon: "home" },
  { id: "projects", label: "Проекты", icon: "building" },
  { id: "specialists", label: "Специалисты", icon: "users" },
  { id: "matches", label: "Подбор", icon: "sparkles" },
  { id: "inbox", label: "Заявки", icon: "inbox" },
  { id: "favorites", label: "Избранное", icon: "heart" },
  { id: "profile", label: "Профиль", icon: "user" },
];
const SPECIALIST_TABS = [
  { id: "home", label: "Обзор", icon: "home" },
  { id: "catalog", label: "Стартапы", icon: "rocket" },
  { id: "matches", label: "Подбор", icon: "sparkles" },
  { id: "applications", label: "Отклики", icon: "inbox" },
  { id: "teams", label: "Команды", icon: "users" },
  { id: "favorites", label: "Избранное", icon: "heart" },
  { id: "profile", label: "Профиль", icon: "user" },
];

function Shell() {
  const { status, user, error, activeRole, retry } = useSession();
  const [tab, setTab] = useState("home");
  const [addingRole, setAddingRole] = useState(false);
  const tabs = activeRole === "founder" ? FOUNDER_TABS : SPECIALIST_TABS;

  useEffect(() => {
    if (status === "loading" || status === "error") return;
    if (!user?.roles?.length) {
      trackScreen("role_select", "none");
      return;
    }
    if (addingRole) {
      trackScreen("add_role", activeRole || "none");
      return;
    }
    if (activeRole) trackScreen(tab, activeRole);
  }, [status, user?.roles?.length, addingRole, activeRole, tab]);

  useEffect(() => {
    setTab("home");
  }, [activeRole]);

  if (status === "loading") {
    return <main className="boot-screen"><div className="boot-mark">S</div><strong>Startfind</strong><span>Создаём пространство для вашей команды…</span></main>;
  }
  if (status === "error") {
    return <main className="content"><h1>Startfind</h1><ErrorMessage error={error} onAction={retry} /></main>;
  }
  if (user.roles.length === 0) {
    return <main className="content role-welcome"><div className="brand-mark">S</div><RoleSelect /></main>;
  }
  if (addingRole) {
    return (
      <main className="content">
        <RoleSelect title="Добавить роль" exclude={user.roles} onDone={() => setAddingRole(false)} />
        <button className="link" onClick={() => setAddingRole(false)}>Отмена</button>
      </main>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header-inner">
          <div className="brand-row">
            <div className="brand-mark" aria-hidden="true">S</div>
            <div><strong>Startfind</strong><small>Связи, из которых вырастают стартапы</small></div>
          </div>
          <div className="header-account">
            <NotificationBell userRole={activeRole} onNavigate={setTab} />
            <span className="header-avatar">{(user.name || "S").slice(0, 1).toUpperCase()}</span>
            <span className="header-user-name">{user.name}</span>
          </div>
        </div>
        <div className="role-switcher-row">
          <span className="role-label">Вы работаете как</span>
          <RoleSwitcher onAddRole={() => setAddingRole(true)} />
        </div>
      </header>

      <main className="content app-content">
        {tab === "home" && <Home user={user} activeRole={activeRole} onNavigate={setTab} />}
        {tab === "projects" && activeRole === "founder" && <MyProjects user={user} />}
        {tab === "specialists" && activeRole === "founder" && <SpecialistCatalog />}
        {tab === "matches" && <Recommendations user={user} activeRole={activeRole} />}
        {tab === "inbox" && activeRole === "founder" && <FounderInbox />}
        {tab === "catalog" && activeRole === "specialist" && <ProjectCatalog user={user} activeRole={activeRole} />}
        {tab === "applications" && activeRole === "specialist" && <MyApplications />}
        {tab === "teams" && activeRole === "specialist" && <MyTeams />}
        {tab === "favorites" && <Favorites user={user} activeRole={activeRole} />}
        {tab === "profile" && <Profile key={user.id} userId={user.id} user={user} activeRole={activeRole} onNavigate={setTab} />}
      </main>

      <nav className="tabbar" aria-label="Основная навигация">
        {tabs.map((item) => (
          <button
            key={item.id}
            className={item.id === tab ? "tab active" : "tab"}
            aria-current={item.id === tab ? "page" : undefined}
            onClick={() => setTab(item.id)}
          >
            <Icon name={item.icon} size={19} />
            <span>{item.label}</span>
          </button>
        ))}
      </nav>
    </div>
  );
}

export default function App() {
  return <SessionProvider><Shell /></SessionProvider>;
}
