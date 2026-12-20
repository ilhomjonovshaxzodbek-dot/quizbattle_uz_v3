// Ilova (brauzer/PWA) uchun kirish: Telegram bot orqali bir martalik kod bilan.
import { useEffect, useRef, useState } from "react";
import { botLoginPoll, botLoginStart, type Me } from "./api";
import { openExternal } from "./ext";
import { u } from "./ui";
import type { AppLang } from "./i18n";

export function LoginGate({ lang, onDone }: { lang: AppLang; onDone: (me: Me) => void }) {
  const [code, setCode] = useState<string | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  const stop = () => {
    if (timer.current) window.clearInterval(timer.current);
    timer.current = null;
  };
  useEffect(() => stop, []);

  const start = async () => {
    setMsg(null);
    try {
      const r = await botLoginStart();
      if (!r.bot_link) {
        setMsg(u(lang, "loginNoBot"));
        return;
      }
      setCode(r.code);
      setLink(r.bot_link);
      void openExternal(r.bot_link);
      const began = Date.now();
      stop();
      timer.current = window.setInterval(async () => {
        if (Date.now() - began > 5 * 60_000) {
          stop();
          setCode(null);
          setMsg(u(lang, "loginFail"));
          return;
        }
        try {
          const me = await botLoginPoll(r.code);
          if (me) {
            stop();
            onDone(me);
          }
        } catch {
          stop();
          setCode(null);
          setMsg(u(lang, "loginFail"));
        }
      }, 2000);
    } catch {
      setMsg(u(lang, "loginFail"));
    }
  };

  return (
    <div className="stack center-text login-gate">
      <h1>{u(lang, "loginTitle")}</h1>
      <p className="muted">{u(lang, "loginText")}</p>
      <button className="btn" onClick={() => void start()} disabled={Boolean(code)}>
        {u(lang, "loginBtn")}
      </button>
      {code && link ? (
        <>
          <p className="muted">{u(lang, "loginWait")}</p>
          <button className="btn ghost" onClick={() => void openExternal(link)}>
            {u(lang, "loginBtn")}
          </button>
        </>
      ) : null}
      {msg ? <p className="err">{msg}</p> : null}
    </div>
  );
}
