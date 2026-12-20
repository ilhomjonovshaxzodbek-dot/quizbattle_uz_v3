// Yangi bo'limlar (Premium, Ilova, Kirish) matnlari. Emojisiz.
import type { AppLang } from "./i18n";

type Dict = Record<string, string>;
const uz: Dict = {
  premium: "Premium",
  premiumActive: "Premium faol",
  premiumUntil: "Amal qilish muddati",
  premiumHero: "Reklamasiz va cheksiz mashq",
  premiumPitch: "Premium bilan reklama yo'q, kunlik limit yo'q, yangi funksiyalar birinchi bo'lib sizda.",
  days: "kun",
  stars: "Stars",
  buy: "Sotib olish",
  checkStatus: "Holatni tekshirish",
  paymentOpened: "To'lov oynasi ochildi. To'lagach «Holatni tekshirish» tugmasini bosing.",
  freeLimit: "Bugungi bepul mashqlar tugadi. Premium bilan cheksiz davom eting.",
  getPremium: "Premiumni ko'rish",
  ad: "Reklama",
  install: "Ilovani yuklab olish",
  installText: "Yangi funksiyalar faqat ilovada. Telefoningizga o'rnating.",
  installIos: "Safari'da «Ulashish» tugmasini bosing va «Bosh ekranga qo'shish»ni tanlang.",
  installOpen: "Brauzerda ochish",
  later: "Keyinroq",
  loginTitle: "Quiz Battle UZ",
  loginText: "Telegram orqali xavfsiz kiring. Parol kerak emas.",
  loginBtn: "Telegram orqali kirish",
  loginWait: "Botda «Start» tugmasini bosing, keyin shu yerga qayting…",
  loginFail: "Kirish kodi eskirdi. Qaytadan urinib ko'ring.",
  loginNoBot: "Bot sozlanmagan (BOT_USERNAME).",
  admin: "Admin panel",
  logout: "Chiqish",
  maintenance: "Texnik ishlar olib borilmoqda",
};
const ru: Dict = {
  premium: "Премиум",
  premiumActive: "Премиум активен",
  premiumUntil: "Действует до",
  premiumHero: "Без рекламы и без лимитов",
  premiumPitch: "С Премиум нет рекламы и дневного лимита, а новые функции доступны первыми.",
  days: "дн.",
  stars: "Stars",
  buy: "Купить",
  checkStatus: "Проверить статус",
  paymentOpened: "Окно оплаты открыто. После оплаты нажмите «Проверить статус».",
  freeLimit: "Бесплатные тренировки на сегодня закончились. С Премиум без ограничений.",
  getPremium: "Открыть Премиум",
  ad: "Реклама",
  install: "Скачать приложение",
  installText: "Новые функции доступны только в приложении. Установите на телефон.",
  installIos: "В Safari нажмите «Поделиться» и выберите «На экран Домой».",
  installOpen: "Открыть в браузере",
  later: "Позже",
  loginTitle: "Quiz Battle UZ",
  loginText: "Войдите через Telegram. Пароль не нужен.",
  loginBtn: "Войти через Telegram",
  loginWait: "Нажмите «Start» в боте и вернитесь сюда…",
  loginFail: "Код входа устарел. Попробуйте снова.",
  loginNoBot: "Бот не настроен (BOT_USERNAME).",
  admin: "Админ-панель",
  logout: "Выйти",
  maintenance: "Идут технические работы",
};
const en: Dict = {
  premium: "Premium", premiumActive: "Premium active", premiumUntil: "Valid until",
  premiumHero: "No ads, no limits",
  premiumPitch: "Premium removes ads and the daily limit, and gives early access to new features.",
  days: "days", stars: "Stars", buy: "Buy", checkStatus: "Check status",
  paymentOpened: "Payment window opened. After paying, press \"Check status\".",
  freeLimit: "Today's free practice is over. Go Premium for unlimited practice.",
  getPremium: "See Premium", ad: "Ad", install: "Get the app",
  installText: "New features are available in the app only. Install it on your phone.",
  installIos: "In Safari tap Share, then \"Add to Home Screen\".", installOpen: "Open in browser", later: "Later",
  loginTitle: "Quiz Battle UZ", loginText: "Sign in securely with Telegram. No password.",
  loginBtn: "Sign in with Telegram", loginWait: "Press Start in the bot, then come back here…",
  loginFail: "Login code expired. Try again.", loginNoBot: "Bot is not configured (BOT_USERNAME).",
  admin: "Admin panel", logout: "Log out", maintenance: "Maintenance in progress",
};

export function u(lang: AppLang, key: keyof typeof uz): string {
  const d = lang === "ru" ? ru : lang === "uz" ? uz : en;
  return d[key] ?? uz[key] ?? String(key);
}
export function pickLang(lang: AppLang, o: { uz?: string; ru?: string }): string {
  return (lang === "ru" ? o.ru || o.uz : o.uz || o.ru) ?? "";
}
