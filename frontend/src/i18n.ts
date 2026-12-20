export type AppLang = "uz" | "ru" | "en" | "ko";

const dict = {
  uz: {
    app: "Quiz Battle UZ", hello: "Salom", grade: "sinf", level: "Daraja", start: "Mashqni boshlash",
    duel: "1 ga 1 duel", duelSoon: "Duellar tez orada qoʻshiladi", subjects: "Fanlar",
    pickLang: "Tilni tanlang", pickGrade: "Sinfingizni tanlang", pickAvatar: "Avatarni tanlang", go: "Davom etish",
    difficulty: "Murakkablik", any: "Aralash", easy: "Oson", medium: "Oʻrtacha", hard: "Qiyin",
    questions: "Savollar soni", begin: "Boshlash", back: "Orqaga", question: "Savol", of: "/",
    check: "Tekshirish", next: "Keyingi", finish: "Yakunlash", yourAnswer: "Javobingiz", numberHint: "Raqam kiriting",
    correct: "Toʻgʻri!", wrong: "Notoʻgʻri", rightIs: "Toʻgʻri javob", result: "Natija", xpEarned: "Olingan XP",
    time: "Vaqt", review: "Takrorlash kerak", again: "Yana bir bor", otherSubject: "Boshqa fan", home: "Bosh sahifa",
    rating: "Reyting", profile: "Profil", empty: "Hozircha maʼlumot yoʻq", noQuestions: "Bu sinf va fan uchun savollar hali yoʻq",
    loading: "Yuklanmoqda…", retry: "Qayta urinish", offline: "Internet aloqasi yoʻq", error: "Xatolik yuz berdi",
    openInTelegram: "Ilovani Telegram ichida oching", demo: "DEMO savol — tekshirilmagan",
    hide: "Reytingda koʻrsatmaslik", lang: "Til", streak: "kun ketma-ket", rankLabel: "Reytingdagi oʻrningiz",
    sessionExpired: "Sessiya vaqti tugadi", questionsAvail: "ta savol",
  },
  ru: {
    app: "Quiz Battle UZ", hello: "Привет", grade: "класс", level: "Уровень", start: "Начать тренировку",
    duel: "Дуэль 1 на 1", duelSoon: "Дуэли скоро появятся", subjects: "Предметы",
    pickLang: "Выберите язык", pickGrade: "Выберите класс", pickAvatar: "Выберите аватар", go: "Продолжить",
    difficulty: "Сложность", any: "Любая", easy: "Лёгкая", medium: "Средняя", hard: "Сложная",
    questions: "Количество вопросов", begin: "Начать", back: "Назад", question: "Вопрос", of: "из",
    check: "Проверить", next: "Дальше", finish: "Завершить", yourAnswer: "Ваш ответ", numberHint: "Введите число",
    correct: "Верно!", wrong: "Неверно", rightIs: "Правильный ответ", result: "Результат", xpEarned: "Получено XP",
    time: "Время", review: "Стоит повторить", again: "Ещё раз", otherSubject: "Другой предмет", home: "На главную",
    rating: "Рейтинг", profile: "Профиль", empty: "Пока нет данных", noQuestions: "Для этого класса и предмета пока нет вопросов",
    loading: "Загрузка…", retry: "Повторить", offline: "Нет подключения к интернету", error: "Произошла ошибка",
    openInTelegram: "Откройте приложение внутри Telegram", demo: "ДЕМО-вопрос — не проверен",
    hide: "Скрыть меня из рейтинга", lang: "Язык", streak: "дн. подряд", rankLabel: "Ваше место в рейтинге",
    sessionExpired: "Время сессии истекло", questionsAvail: "вопр.",
  },
  en: {
    app: "Quiz Battle UZ", hello: "Hello", grade: "grade", level: "Level", start: "Start practice",
    duel: "1v1 Duel", duelSoon: "Duels coming soon", subjects: "Subjects",
    pickLang: "Select your language", pickGrade: "Select your grade", pickAvatar: "Choose avatar", go: "Continue",
    difficulty: "Difficulty", any: "Any", easy: "Easy", medium: "Medium", hard: "Hard",
    questions: "Number of questions", begin: "Start", back: "Back", question: "Question", of: "of",
    check: "Check", next: "Next", finish: "Finish", yourAnswer: "Your answer", numberHint: "Enter a number",
    correct: "Correct!", wrong: "Incorrect", rightIs: "Correct answer", result: "Result", xpEarned: "XP earned",
    time: "Time", review: "To review", again: "Try again", otherSubject: "Other subject", home: "Home",
    rating: "Leaderboard", profile: "Profile", empty: "No data yet", noQuestions: "No questions for this grade and subject yet",
    loading: "Loading…", retry: "Retry", offline: "No internet connection", error: "Something went wrong",
    openInTelegram: "Open the app inside Telegram", demo: "DEMO question — unverified",
    hide: "Hide me from leaderboard", lang: "Language", streak: "day streak", rankLabel: "Your rank",
    sessionExpired: "Session expired", questionsAvail: "questions",
  },
  ko: {
    app: "Quiz Battle UZ", hello: "안녕하세요", grade: "학년", level: "레벨", start: "연습 시작하기",
    duel: "1대1 듀얼", duelSoon: "듀얼 모드가 곧 추가됩니다", subjects: "과목",
    pickLang: "언어를 선택하세요", pickGrade: "학년을 선택하세요", pickAvatar: "아바타를 선택하세요", go: "계속하기",
    difficulty: "난이도", any: "전체", easy: "쉬움", medium: "보통", hard: "어려움",
    questions: "문항 수", begin: "시작", back: "뒤로", question: "문제", of: "/",
    check: "확인", next: "다음", finish: "완료", yourAnswer: "내 답안", numberHint: "숫자를 입력하세요",
    correct: "정답입니다!", wrong: "오답입니다", rightIs: "정답", result: "결과", xpEarned: "획득 XP",
    time: "시간", review: "복습 필요", again: "다시 도전", otherSubject: "다른 과목", home: "홈",
    rating: "랭킹", profile: "프로필", empty: "아직 데이터가 없습니다", noQuestions: "이 학년과 과목의 문제가 아직 없습니다",
    loading: "로딩 중…", retry: "다시 시도", offline: "인터넷 연결이 없습니다", error: "오류가 발생했습니다",
    openInTelegram: "텔레그램 앱 내에서 열어주세요", demo: "데모 문제 — 미검증",
    hide: "랭킹에서 숨기기", lang: "언어", streak: "일 연속", rankLabel: "내 랭킹",
    sessionExpired: "세션이 만료되었습니다", questionsAvail: "문제",
  },
} as const;

export type Key = keyof typeof dict.uz;

function normLang(lang: string): AppLang {
  if (lang === "ru" || lang === "en" || lang === "ko") return lang;
  return "uz";
}

export const t = (lang: string, key: Key): string => dict[normLang(lang)][key];

export const subjectName = (lang: string, s: { name_uz: string; name_ru: string }) =>
  normLang(lang) === "ru" ? s.name_ru : s.name_uz;