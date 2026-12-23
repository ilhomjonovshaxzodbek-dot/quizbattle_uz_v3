// Клиент API. Токен хранится только в памяти; при каждом запуске выдаётся заново по initData.
// Клиент НИКОГДА не передаёт XP, счёт или права — только выбор пользователя.

export type Lang = "uz" | "ru" | "en" | "ko";
export type DictionaryLang = Lang;

export interface Me {
  public_id: string;
  display_name: string;
  age?: number | null;
  language: Lang;
  grade: number | null;
  avatar: string;
  xp: number;
  level: number;
  level_xp_start: number;
  level_xp_next: number;
  streak_days: number;
  onboarded: boolean;
  hidden_from_leaderboard: boolean;
  rank?: number | null;
  is_premium?: boolean;
  premium_until?: string | null;
  role?: "user" | "admin";
}

export interface Plan {
  code: string;
  name_uz: string;
  name_ru: string;
  days: number;
  price_stars: number;
  price_uzs: number;
  features: string[];
}

export interface AdConfig {
  placement: string;
  provider: "yandex" | "custom";
  block_id: string;
  image_url: string;
  link_url: string;
}

export interface PublicConfig {
  settings: {
    ads_enabled: boolean;
    premium_enabled: boolean;
    duels_enabled: boolean;
    dictionary_enabled: boolean;
    maintenance: boolean;
    maintenance_text: string;
    app_download_url: string;
    app_install_prompt: boolean;
    app_version: string;
    min_app_version: string;
    support_link: string;
    free_daily_sessions: number;
    season_mode: string;
  };
  ads: AdConfig[];
  plans: Plan[];
  announcements: { id: number; kind: string; title_uz: string; title_ru: string; body_uz: string; body_ru: string }[];
  bot_username: string;
}

export interface Subject {
  code: string;
  name_uz: string;
  name_ru: string;
  icon: string;
  question_count: number;
}

export interface Question {
  id: number;
  type: "single" | "numeric";
  statement: string;
  options: string[] | null;
  unit: string | null;
  difficulty: string;
  is_demo: boolean;
  answered?: boolean;
}

export interface SessionView {
  session_id: string;
  status: string;
  expired: boolean;
  total: number;
  answered: number;
  language: Lang;
  current_question: Question | null;
}

export interface AnswerResult {
  is_correct: boolean;
  correct_answer: string;
  correct_option: number | null;
  explanation: string;
  has_next: boolean;
}

export interface Result {
  total: number;
  correct: number;
  wrong: number;
  percent: number;
  xp_awarded: number;
  duration_seconds: number;
  topics_to_review: string[];
  review: {
    statement: string;
    your_answer: string | null;
    answered: boolean;
    correct_answer: string;
    explanation: string;
  }[];
}

export interface BoardRow {
  rank: number;
  public_id: string;
  display_name: string;
  avatar: string;
  level: number;
  xp: number;
}

export interface DuelPlayerBrief {
  id: number;
  public_id: string;
  display_name: string;
  avatar: string;
  grade: number | null;
  xp: number;
}

export interface DuelParticipantProgress {
  user_id: number;
  answered: number;
  total: number;
  correct: number;
  duration_seconds: number;
  xp_awarded: number;
  finished: boolean;
}

export interface DuelView {
  duel_id: string;
  code: string;
  mode: "invite" | "matchmaking" | string;
  status: "waiting" | "active" | "finished" | string;
  subject: string;
  grade: number;
  difficulty: string | null;
  language: Lang;
  num_questions: number;
  is_draw: boolean;
  winner_id: number | null;
  creator: DuelPlayerBrief | null;
  opponent: DuelPlayerBrief | null;
  creator_progress: DuelParticipantProgress | null;
  opponent_progress: DuelParticipantProgress | null;
  questions: Question[];
}

export interface DuelAnswerResult {
  is_correct: boolean;
  correct_answer: string;
  correct_option: number | null;
  explanation: string;
  answered: number;
  total: number;
}

export interface DuelCreatePayload {
  subject: string;
  grade?: number | null;
  difficulty?: "easy" | "medium" | "hard" | null;
  count?: number;
  language?: Lang | null;
}

export interface DictionaryWordItem {
  id: string;
  topic: string;
  level: string;
  en: string;
  ru: string;
  uz: string;
  ko: string;
  ko_rom?: string;
}

export interface DictionaryWordsResponse {
  total: number;
  items: DictionaryWordItem[];
  limit?: number;
  offset?: number;
}

export interface FetchDictionaryParams {
  topic?: string;
  level?: string;
  query?: string;
  limit?: number;
  offset?: number;
}

export type SettingsPatch = Partial<
  Pick<Me, "language" | "grade" | "avatar" | "display_name" | "age" | "hidden_from_leaderboard">
>;

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

const TOKEN_KEY = "qb_token";
let token = "";
try {
  token = localStorage.getItem(TOKEN_KEY) ?? "";
} catch {
  /* private mode */
}

function saveToken(value: string) {
  token = value;
  try {
    if (value) localStorage.setItem(TOKEN_KEY, value);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* ignore */
  }
}

export function logout() {
  saveToken("");
}

export const API_BASE: string = (import.meta.env.VITE_API_URL as string | undefined) ?? "/api/v1";
let loginPromise: Promise<Me> | null = null;

export function normalizeDisplayName(name: string): string {
  return name.trim().replace(/\s+/g, " ");
}

function sanitizeAge(age: number | null | undefined): number | null | undefined {
  if (age === undefined) return undefined;
  if (age === null) return null;
  const num = Math.trunc(Number(age));
  if (!Number.isFinite(num) || num < 6 || num > 99) return undefined;
  return num;
}

function sanitizePatch(patch: SettingsPatch): SettingsPatch {
  const next: SettingsPatch = { ...patch };
  if (typeof next.display_name === "string") {
    const cleaned = normalizeDisplayName(next.display_name);
    if (cleaned.length >= 2) {
      next.display_name = cleaned.slice(0, 60);
    } else {
      delete next.display_name;
    }
  }
  if ("age" in next) {
    const validAge = sanitizeAge(next.age);
    if (validAge === undefined) delete next.age;
    else next.age = validAge;
  }
  return next;
}

async function rawFetch<T>(
  method: string,
  path: string,
  body?: unknown
): Promise<{ ok: boolean; status: number; data: any }> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "network", "network");
  }
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

export async function req<T>(method: string, path: string, body?: unknown, canRetryAuth = true): Promise<T> {
  let { ok, status, data } = await rawFetch<T>(method, path, body);

  if (!ok && status === 401 && canRetryAuth && !path.startsWith("/auth/")) {
    try {
      saveToken("");
      await login();
      ({ ok, status, data } = await rawFetch<T>(method, path, body));
    } catch {
      // Если повторный вход не удался, пробрасываем исходную ошибку 401
    }
  }

  if (!ok) {
    throw new ApiError(status, data?.error?.code ?? "error", data?.error?.message ?? "error");
  }
  return data as T;
}

export async function login(): Promise<Me> {
  if (loginPromise) return loginPromise;

  loginPromise = (async () => {
    try {
      const tg = (window as any).Telegram?.WebApp;
      const initData: string = tg?.initData ?? "";
      let res: { token: string; user: Me };
      if (initData) {
        res = await req("POST", "/auth/telegram", { init_data: initData }, false);
      } else if (token) {
        // Ilova (PWA/brauzer): oldin bot orqali kirgan bo'lsa, saqlangan token bilan davom etamiz
        const me = await req<Me>("GET", "/me", undefined, false);
        return me;
      } else if (import.meta.env.DEV) {
        // Только в `vite dev` и только если на сервере DEV_AUTH_ENABLED=true.
        res = await req("POST", "/auth/dev", { telegram_id: 1000001, first_name: "Dev" }, false);
      } else {
        throw new ApiError(401, "not_in_telegram", "not_in_telegram");
      }
      saveToken(res.token);
      return res.user;
    } finally {
      loginPromise = null;
    }
  })();

  return loginPromise;
}

export function fetchDictionaryWords(
  params: FetchDictionaryParams = {}
): Promise<DictionaryWordsResponse> {
  const search = new URLSearchParams();
  if (params.topic && params.topic !== "all") search.set("topic", params.topic);
  if (params.level && params.level !== "all") search.set("level", params.level);
  if (params.query?.trim()) search.set("query", params.query.trim());
  if (typeof params.limit === "number") search.set("limit", String(params.limit));
  if (typeof params.offset === "number") search.set("offset", String(params.offset));

  const qs = search.toString();
  return req<DictionaryWordsResponse>("GET", `/dictionary/words${qs ? `?${qs}` : ""}`);
}

export interface BotLoginStart {
  code: string;
  bot_link: string | null;
}

export async function botLoginStart(): Promise<BotLoginStart> {
  return req<BotLoginStart>("POST", "/auth/bot-login/start", undefined, false);
}

/** null — hali tasdiqlanmagan; Me — kirish tayyor (token saqlanadi). */
export async function botLoginPoll(code: string): Promise<Me | null> {
  const res = await req<{ status: string; token?: string; user?: Me }>(
    "GET",
    `/auth/bot-login/${encodeURIComponent(code)}`,
    undefined,
    false
  );
  if (res.status === "ok" && res.token && res.user) {
    saveToken(res.token);
    return res.user;
  }
  return null;
}

export const api = {
  config: () => req<PublicConfig>("GET", "/config"),
  checkout: (plan_code: string) =>
    req<{ payment_id: number; invoice_link: string }>("POST", "/premium/checkout", { plan_code }),
  me: () => req<Me>("GET", "/me"),
  settings: (patch: SettingsPatch) => req<Me>("PATCH", "/me/settings", sanitizePatch(patch)),
  completeOnboarding: (payload: {
    display_name: string;
    age: number;
    grade: number;
    avatar: string;
    language: Lang;
  }) => {
    const cleanedName = normalizeDisplayName(payload.display_name).slice(0, 60);
    const validAge = sanitizeAge(payload.age);
    return req<Me>("PATCH", "/me/settings", {
      display_name: cleanedName,
      ...(validAge !== undefined ? { age: validAge } : {}),
      grade: payload.grade,
      avatar: payload.avatar,
      language: payload.language,
    });
  },
  subjects: (grade: number) => req<Subject[]>("GET", `/subjects?grade=${grade}`),
  startSession: (subject: string, difficulty: string | null, count: number) =>
    req<SessionView>("POST", "/quiz/sessions", { subject, difficulty, count }),
  answer: (sid: string, question_id: number, answer: number | string) =>
    req<AnswerResult>("POST", `/quiz/sessions/${sid}/answers`, { question_id, answer }),
  session: (sid: string) => req<SessionView>("GET", `/quiz/sessions/${sid}`),
  finish: (sid: string) => req<Result>("POST", `/quiz/sessions/${sid}/finish`),
  leaderboard: () => req<BoardRow[]>("GET", "/leaderboard"),
  dictionaryWords: (params: FetchDictionaryParams = {}) => fetchDictionaryWords(params),

  // Дуэли 1 на 1 (приглашение по коду + быстрый поиск соперника)
  createDuel: (payload: DuelCreatePayload) =>
    req<DuelView>("POST", "/duels", payload),
  matchmakingDuel: (payload: DuelCreatePayload) =>
    req<DuelView>("POST", "/duels/matchmaking", payload),
  joinDuel: (code: string) =>
    req<DuelView>("POST", "/duels/join", { code: code.trim().toUpperCase() }),
  getDuel: (duelId: string) =>
    req<DuelView>("GET", `/duels/${duelId}`),
  answerDuel: (duelId: string, question_id: number, answer: number | string) =>
    req<DuelAnswerResult>("POST", `/duels/${duelId}/answer`, { question_id, answer }),
  finishDuel: (duelId: string, duration_seconds: number) =>
    req<DuelView>("POST", `/duels/${duelId}/finish`, { duration_seconds: Math.max(0, Math.round(duration_seconds)) }),
};