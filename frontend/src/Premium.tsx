import { useState } from "react";
import { api, type Me } from "./api";
import { useConfig } from "./AppConfig";
import { openExternal } from "./ext";
import { pickLang, u } from "./ui";
import type { AppLang } from "./i18n";

export function PremiumScreen({ me, lang, onBack, onRefresh }: {
  me: Me; lang: AppLang; onBack: () => void; onRefresh: () => Promise<void>;
}) {
  const cfg = useConfig();
  const [busy, setBusy] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);

  const buy = async (code: string) => {
    setBusy(code);
    setNote(null);
    try {
      const { invoice_link } = await api.checkout(code);
      const tg = (window as any).Telegram?.WebApp;
      if (tg?.openInvoice) {
        tg.openInvoice(invoice_link, (status: string) => {
          if (status === "paid") void onRefresh();
        });
      } else {
        void openExternal(invoice_link);
        setNote(u(lang, "paymentOpened"));
      }
    } catch {
      setNote("Xatolik / Ошибка");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="stack">
      <button type="button" className="link" onClick={onBack}>← </button>
      <div className="card premium-hero">
        <h2>{u(lang, "premiumHero")}</h2>
        <p className="muted">{u(lang, "premiumPitch")}</p>
        {me.is_premium && me.premium_until ? (
          <div className="pill-badge">
            {u(lang, "premiumActive")} · {u(lang, "premiumUntil")}: {me.premium_until.slice(0, 10)}
          </div>
        ) : null}
      </div>

      {cfg?.plans.map((p) => (
        <div key={p.code} className="card plan">
          <div className="row between">
            <b>{pickLang(lang, { uz: p.name_uz, ru: p.name_ru })}</b>
            <span>{p.price_stars} {u(lang, "stars")} · {p.days} {u(lang, "days")}</span>
          </div>
          <ul className="plan-features">
            {p.features.map((f) => <li key={f}>{f}</li>)}
          </ul>
          <button className="btn" disabled={busy !== null} onClick={() => void buy(p.code)}>
            {u(lang, "buy")}
          </button>
        </div>
      ))}

      {note ? <p className="muted">{note}</p> : null}
      <button className="btn ghost" onClick={() => void onRefresh()}>{u(lang, "checkStatus")}</button>
    </div>
  );
}
