import { useState } from "react";
import ErrorMessage from "./components/ErrorMessage.jsx";
import RoleSwitcher from "./components/RoleSwitcher.jsx";
import Home from "./screens/Home.jsx";
import RoleSelect from "./screens/RoleSelect.jsx";
import Profile from "./screens/Profile.jsx";
import MyProjects from "./screens/MyProjects.jsx";
import ProjectCatalog from "./screens/ProjectCatalog.jsx";
import MyApplications from "./screens/MyApplications.jsx";
import { SessionProvider, useSession } from "./session.jsx";

const TABS = [
  { id: "home", label: "Главная" },
  { id: "catalog", label: "Каталог" },
  { id: "activity", founderLabel: "Мои проекты", specialistLabel: "Мои заявки" },
  { id: "profile", label: "Профиль" },
];

function Shell() {
  const { status, user, error, activeRole, retry } = useSession();
  const [tab, setTab] = useState("home");
  const [addingRole, setAddingRole] = useState(false);

  if (status === "loading") return <main className="content muted">Загрузка Startfind…</main>;
  if (status === "error") {
    return (
      <main className="content">
        <h1>Startfind</h1>
        <ErrorMessage error={error} onAction={retry} />
      </main>
    );
  }
  if (user.roles.length === 0) {
    return <main className="content"><RoleSelect /></main>;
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
      <header className="header">
        <div className="brand-row">
          <div className="brand-mark" aria-hidden="true">S</div>
          <div><strong>Startfind</strong><small>Платформа для стартап-команд</small></div>
        </div>
        <RoleSwitcher onAddRole={() => setAddingRole(true)} />
      </header>
      <main className="content">
        {tab === "home" && <Home user={user} activeRole={activeRole} />}
        {tab === "catalog" && <ProjectCatalog user={user} activeRole={activeRole} />}
        {tab === "activity" && (activeRole === "founder" ? <MyProjects user={user} /> : <MyApplications />)}
        {tab === "profile" && <Profile key={user.id} userId={user.id} activeRole={activeRole} />}
      </main>
      <nav className="tabbar" aria-label="Основная навигация">
        {TABS.map((item) => {
          const label = item.id === "activity"
            ? (activeRole === "founder" ? item.founderLabel : item.specialistLabel)
            : item.label;
          return (
            <button
              key={item.id}
              className={item.id === tab ? "tab active" : "tab"}
              aria-current={item.id === tab ? "page" : undefined}
              onClick={() => setTab(item.id)}
            >
              {label}
            </button>
          );
        })}
      </nav>
    </div>
  );
}

export default function App() {
  return <SessionProvider><Shell /></SessionProvider>;
}
