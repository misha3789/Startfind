import { useEffect, useState } from "react";
import { api } from "../api.js";
import ErrorMessage from "./ErrorMessage.jsx";

const LEVELS = [
  { value: "basic", label: "Базовый" },
  { value: "confident", label: "Уверенный" },
  { value: "advanced", label: "Продвинутый" },
];

/**
 * Выбор направления и навыков только из серверного справочника.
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
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loadingDirections, setLoadingDirections] = useState(true);
  const [loadingSkills, setLoadingSkills] = useState(false);
  const [error, setError] = useState(null);
  const [knownSkills, setKnownSkills] = useState({});

  useEffect(() => {
    let active = true;
    api.directions()
      .then((items) => { if (active) setDirections(items); })
      .catch((e) => { if (active) setError(e.body ?? { code: "SYS_INTERNAL" }); })
      .finally(() => { if (active) setLoadingDirections(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const term = query.trim();
    if (term.length < minQueryLength) {
      setResults([]);
      setLoadingSkills(false);
      return undefined;
    }
    let active = true;
    const timer = setTimeout(() => {
      setLoadingSkills(true);
      api.searchSkills(term)
        .then((items) => { if (active) setResults(items); })
        .catch((e) => { if (active) setError(e.body ?? { code: "SYS_INTERNAL" }); })
        .finally(() => { if (active) setLoadingSkills(false); });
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
        <label className="field">
          <span>Направление</span>
          <select value={direction ?? ""} onChange={(e) => onDirectionChange(e.target.value)} disabled={loadingDirections}>
            <option value="">{loadingDirections ? "Загрузка направлений…" : "Выберите направление"}</option>
            {directions.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
      )}

      <label className="field">
        <span>Добавить навык</span>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={`Введите не менее ${minQueryLength} символов`}
          autoComplete="off"
        />
      </label>

      {query.trim().length > 0 && query.trim().length < minQueryLength && (
        <p className="muted helper">Для поиска введите ещё {minQueryLength - query.trim().length} симв.</p>
      )}
      {loadingSkills && <p className="muted helper">Ищем в справочнике…</p>}
      {!loadingSkills && results.length > 0 && (
        <div className="suggestions" role="listbox" aria-label="Найденные навыки">
          {results.filter((skill) => !selectedIds.has(skill.id)).map((skill) => (
            <button type="button" className="suggestion" key={skill.id} onClick={() => addSkill(skill)}>
              <span>{skill.name}</span><small>{skill.direction}</small>
            </button>
          ))}
        </div>
      )}
      {!loadingSkills && query.trim().length >= minQueryLength && results.length === 0 && (
        <p className="muted helper">Ничего не найдено в справочнике.</p>
      )}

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
      <ErrorMessage error={error} />
    </section>
  );
}
