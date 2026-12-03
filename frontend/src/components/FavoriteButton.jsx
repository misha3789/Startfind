import Icon from "./Icon.jsx";

export default function FavoriteButton({ isFavorite, busy = false, onClick }) {
  return (
    <button
      type="button"
      className={isFavorite ? "favorite-button is-favorite" : "favorite-button"}
      aria-label={isFavorite ? "Убрать из избранного" : "Добавить в избранное"}
      aria-pressed={isFavorite}
      title={isFavorite ? "Убрать из избранного" : "Добавить в избранное"}
      disabled={busy}
      onClick={onClick}
    >
      <Icon name="heart" size={17} />
    </button>
  );
}
