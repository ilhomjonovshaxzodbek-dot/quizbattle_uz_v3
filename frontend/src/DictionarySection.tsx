import { useEffect, useMemo, useState, type FC } from "react";
import {
  fetchDictionaryWords,
  type DictionaryLang,
  type DictionaryWordItem,
} from "./api";

const LANG_OPTIONS: { id: DictionaryLang; label: string; native: string }[] = [
  { id: "ru", label: "RU", native: "Русский" },
  { id: "en", label: "EN", native: "English" },
  { id: "uz", label: "UZ", native: "Oʻzbekcha" },
  { id: "ko", label: "KO", native: "한국어" },
];

const PAGE_SIZE = 24;

interface DictionarySectionProps {
  initialLang?: DictionaryLang;
}

export const DictionarySection: FC<DictionarySectionProps> = ({ initialLang = "ru" }) => {
  const [dictLang, setDictLang] = useState<DictionaryLang>(initialLang);
  const [level, setLevel] = useState<string>("all");
  const [topic, setTopic] = useState<string>("all");
  const [query, setQuery] = useState<string>("");
  const [debouncedQuery, setDebouncedQuery] = useState<string>("");
  const [offset, setOffset] = useState<number>(0);

  const [items, setItems] = useState<DictionaryWordItem[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [levels, setLevels] = useState<string[]>(["A1", "A2", "B1", "B2"]);
  const [topics, setTopics] = useState<string[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setDictLang(initialLang);
  }, [initialLang]);

  // Небольшой debounce для поиска, чтобы не дёргать API на каждый символ
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setOffset(0);
      setDebouncedQuery(query);
    }, 250);
    return () => window.clearTimeout(timer);
  }, [query]);

  // Загружаем списки доступных уровней и тем
  useEffect(() => {
    let active = true;
    fetchDictionaryWords({ limit: 1027, offset: 0 })
      .then((data) => {
        if (!active) return;
        const uniqLevels = Array.from(
          new Set(data.items.map((w) => w.level).filter(Boolean))
        ).sort();
        const uniqTopics = Array.from(
          new Set(data.items.map((w) => w.topic).filter(Boolean))
        ).sort();
        if (uniqLevels.length) setLevels(uniqLevels);
        if (uniqTopics.length) setTopics(uniqTopics);
      })
      .catch(() => {
        // Не блокируем основной список, если справочник фильтров не загрузился отдельно
      });
    return () => {
      active = false;
    };
  }, []);

  // Основной запрос слов с учётом фильтров и пагинации
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);

    fetchDictionaryWords({
      level,
      topic,
      query: debouncedQuery,
      limit: PAGE_SIZE,
      offset,
    })
      .then((data) => {
        if (!active) return;
        setItems(data.items);
        setTotal(data.total);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Ошибка загрузки словаря");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [level, topic, debouncedQuery, offset]);

  const secondaryLangs = useMemo(
    () => LANG_OPTIONS.filter((l) => l.id !== dictLang),
    [dictLang]
  );

  const pageNumber = Math.floor(offset / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <section className="dict-section">
      <div className="dict-header">
        <div>
          <h2>Словари по языкам</h2>
          <p className="dict-subtitle">
            Найдено слов: <strong>{total}</strong>
          </p>
        </div>

        {/* Переключатель основного языка словаря */}
        <div className="dict-lang-switch" role="tablist" aria-label="Язык словаря">
          {LANG_OPTIONS.map((opt) => (
            <button
              key={opt.id}
              type="button"
              className={`dict-lang-btn ${dictLang === opt.id ? "is-active" : ""}`}
              onClick={() => setDictLang(opt.id)}
            >
              <span className="dict-lang-code">{opt.label}</span>
              <span className="dict-lang-native">{opt.native}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Панель фильтров и поиска */}
      <div className="dict-filters">
        <input
          type="search"
          className="dict-search"
          placeholder="Поиск слова или перевода..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />

        <select
          className="dict-select"
          value={level}
          onChange={(e) => {
            setOffset(0);
            setLevel(e.target.value);
          }}
        >
          <option value="all">Все уровни</option>
          {levels.map((lvl) => (
            <option key={lvl} value={lvl}>
              {lvl}
            </option>
          ))}
        </select>

        <select
          className="dict-select"
          value={topic}
          onChange={(e) => {
            setOffset(0);
            setTopic(e.target.value);
          }}
        >
          <option value="all">Все темы</option>
          {topics.map((tp) => (
            <option key={tp} value={tp}>
              {tp}
            </option>
          ))}
        </select>

        {(level !== "all" || topic !== "all" || query.trim() !== "") && (
          <button
            type="button"
            className="dict-reset-btn"
            onClick={() => {
              setLevel("all");
              setTopic("all");
              setQuery("");
              setDebouncedQuery("");
              setOffset(0);
            }}
          >
            Сбросить
          </button>
        )}
      </div>

      {error && <div className="dict-error">{error}</div>}

      {loading ? (
        <div className="dict-loading">Загрузка слов...</div>
      ) : items.length === 0 ? (
        <div className="dict-empty">По выбранным фильтрам слова не найдены.</div>
      ) : (
        <div className="dict-grid">
          {items.map((word) => {
            const primaryText = word[dictLang];
            const showKoRomOnMain = dictLang === "ko" && word.ko_rom;

            return (
              <article key={word.id} className="dict-card">
                <div className="dict-card-top">
                  <span className="dict-badge">{word.level}</span>
                  <span className="dict-topic">{word.topic}</span>
                </div>

                <div className="dict-primary">{primaryText}</div>
                {showKoRomOnMain && (
                  <div className="dict-translit">[{word.ko_rom}]</div>
                )}

                <div className="dict-translations">
                  {secondaryLangs.map((sec) => (
                    <div key={sec.id} className="dict-tr-row">
                      <span className="dict-tr-lang">{sec.label}:</span>
                      <span className="dict-tr-val">
                        {word[sec.id]}
                        {sec.id === "ko" && word.ko_rom ? ` (${word.ko_rom})` : ""}
                      </span>
                    </div>
                  ))}
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Пагинация */}
      {total > PAGE_SIZE && (
        <div className="dict-pagination">
          <button
            type="button"
            disabled={offset === 0 || loading}
            onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
          >
            Назад
          </button>
          <span>
            Страница {pageNumber} из {totalPages}
          </span>
          <button
            type="button"
            disabled={offset + PAGE_SIZE >= total || loading}
            onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
          >
            Вперёд
          </button>
        </div>
      )}
    </section>
  );
};