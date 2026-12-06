import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "./ErrorMessage.jsx";

const LEVELS = [
  { value: "basic", label: "Базовый" },
  { value: "confident", label: "Уверенный" },
  { value: "advanced", label: "Продвинутый" },
];

/**
 * Направление и навыки выбираются из единого серверного справочника.
 * value: [{ skill_id, level }].
 */
export default function SkillPicker({
  direction,
  onDirectionChange,
  value = [],
  onChange,
  levelField = "level",
  showLevels = true,
  minQueryLength = 3,
  showDirection = true,
}) {
  const [directions, setDirections] = useState([]);
  const [directionError, setDirectionError] = useState(null);
  const [directionsAttempt, setDirectionsAttempt] = useState(0);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loadingDirections, setLoadingDirections] = useState(true);
  const [loadingSkills, setLoadingSkills] = useState(false);
  const [skillError, setSkillError] = useState(null);
  const [knownSkills, setKnownSkills] = useState({});

  useEffect(() => {
    let active = true;
    setLoadingDirections(true);
    setDirectionError(null);
    api.directions()
      .then((items) => {
        if (active) setDirections(Array.isArray(items) ? items : []);
      })
      .catch((e) => {
        if (active) setDirectionError(e.body ?? { code: "SYS_INTERNAL" });
      })
      .finally(() => {
        if (active) setLoadingDirections(false);
      });
    return () => { active = false; };
  }, [directionsAttempt]);

  useEffect(() => {
    let active = true;
    const term = query.trim();
    setResults([]);
    setSkillError(null);

    if (term.length < minQueryLength) {
      setLoadingSkills(false);
      return () => { active = false; };
    }

    setLoadingSkills(true);
    const timer = setTimeout(() => {
      api.searchSkills(term)
        .then((items) => {
          if (active) setResults(Array.isArray(items) ? items : []);
        })
        .catch((e) => {
          if (active) setSkillError(e.body ?? { code: "SYS_INTERNAL" });
        })
        .finally(() => {
          if (active) setLoadingSkills(false);
        });
    }, 250);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query, minQueryLength]);

  const selectedIds = new Set(value.map((item) => item.skill_id));
  const addSkill = (skill) => {
    if (selectedIds.has(skill.id)) return;
    setKnownSkills((current) => ({ ...current, [skill.id]: skill.name }));
    onChange([...value, { skill_id: skill.id, [levelField]: "basic", name: skill.name }]);
    setQuery("");
    setResults([]);
  };
  const removeSkill = (skillId) => onChange(value.filter((item) => item.skill_id !== skillId));
  const updateLevel = (skillId, level) => onChange(
    value.map((item) => item.skill_id === skillId ? { ...item, [levelField]: level } : item)
  );

  return (
    <section className="skill-picker">
      {showDirection && (
        <div className="field">
          <span>Направление</span>
          {loadingDirections ? (
            <p className="muted helper" role="status">Загружаем направления…</p>
          ) : directionError ? (
            <div className="catalog-inline-state" role="alert">
              <p>Не удалось загрузить направления. Проверьте подключение и повторите попытку.</p>
              <button type="button" className="secondary-button" onClick={() => setDirectionsAttempt((n) => n + 1)}>
                Повторить загрузку
              </button>
              <ErrorMessage error={directionError} />
            </div>
          ) : directions.length === 0 ? (
            <div className="catalog-inline-state" role="status">
              <p>Справочник направлений пока пуст. После загрузки справочника здесь появятся варианты выбора.</p>
              <button type="button" className="secondary-button" onClick={() => setDirectionsAttempt((n) => n + 1)}>
                Обновить список
              </button>
            </div>
          ) : (
            <div className="direction-options" role="group" aria-label="Выберите направление">
              {directions.map((item) => (
                <button
                  type="button"
                  key={item}
                  className={direction === item ? "direction-option active" : "direction-option"}
                  aria-pressed={direction === item}
                  onClick={() => onDirectionChange?.(item)}
                >
                  {item}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      <label className="field">
        <span>Добавить навык</span>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={`Введите не менее ${minQueryLength} символов`}
          autoComplete="off"
          aria-label="Поиск навыка в справочнике"
        />
      </label>

      {query.trim().length > 0 && query.trim().length < minQueryLength && (
        <p className="muted helper">Для поиска введите ещё {minQueryLength - query.trim().length} симв.</p>
      )}
      {loadingSkills && <p className="muted helper" role="status">Ищем в справочнике…</p>}
      {!loadingSkills && !skillError && results.length > 0 && (
        <div className="suggestions" role="listbox" aria-label="Найденные навыки">
          {results.filter((skill) => !selectedIds.has(skill.id)).map((skill) => (
            <button type="button" className="suggestion" key={skill.id} onClick={() => addSkill(skill)}>
              <span>{skill.name}</span><small>{skill.direction}</small>
            </button>
          ))}
        </div>
      )}
      {!loadingSkills && !skillError && query.trim().length >= minQueryLength && results.length === 0 && (
        <p className="muted helper" role="status">Совпадений нет. Проверьте написание или попробуйте другое название.</p>
      )}
      {skillError && <ErrorMessage error={skillError} />}

      <div className="selected-skills">
        <strong>Выбранные навыки ({value.length})</strong>
        {value.length === 0 && <p className="muted helper">Пока навыки не выбраны.</p>}
        {value.map((item) => {
          const knownName = knownSkills[item.skill_id] ?? item.name;
          return (
            <div className="selected-skill" key={item.skill_id}>
              <span>{knownName || `Навык #${item.skill_id}`}</span>
              {showLevels && (
                <select
                  aria-label={`Уровень навыка ${item.skill_id}`}
                  value={item[levelField] ?? "basic"}
                  onChange={(e) => updateLevel(item.skill_id, e.target.value)}
                >
                  {LEVELS.map((level) => <option key={level.value} value={level.value}>{level.label}</option>)}
                </select>
              )}
              <button type="button" className="link danger-link" onClick={() => removeSkill(item.skill_id)}>Убрать</button>
            </div>
          );
        })}
      </div>
    </section>
  );
}
