import { ROLE_LABELS } from "./RoleSelect.jsx";

export default function Home({ user, activeRole }) {
  return (
    <section>
      <h1>Привет, {user.name}!</h1>
      <p className="muted">Активная роль: {ROLE_LABELS[activeRole] ?? activeRole}</p>
      <p>{activeRole === "specialist" ? "Заполните профиль, чтобы представить свои навыки и доступность." : "Создайте проект и опишите, каких специалистов вы ищете."}</p>
    </section>
  );
}
