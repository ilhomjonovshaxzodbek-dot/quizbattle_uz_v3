// Ilovani yuklab olish kartasi (APK havolasi admin paneldan). Ilova ichida ko'rinmaydi.
import { useState } from "react";
import { useConfig } from "./AppConfig";
import { u } from "./ui";
import type { AppLang } from "./i18n";

const DISMISS_KEY = "qb_install_dismissed";

export function isNativeApp(): boolean {
  return Boolean((window as any).Capacitor?.isNativePlatform?.());
}

export function InstallCard({ lang, force = false }: { lang: AppLang; force?: boolean }) {
  const cfg = useConfig();
  const [hidden, setHidden] = useState(() => {
    const t = Number(localStorage.getItem(DISMISS_KEY) || 0);
    return !force && Date.now() - t < 3 * 86400_000;
  });
  const apk = cfg?.settings.app_download_url ?? "";
  if (hidden || isNativeApp() || !apk || cfg?.settings.app_install_prompt === false) return null;
  return (
    <div className="card install-card">
      <b>{u(lang, "install")}</b>
      <div className="muted">{u(lang, "installText")}</div>
      <div className="row">
        <a className="btn" href={apk} target="_blank" rel="noopener noreferrer">{u(lang, "install")}</a>
        <button className="btn ghost" onClick={() => { localStorage.setItem(DISMISS_KEY, String(Date.now())); setHidden(true); }}>
          {u(lang, "later")}
        </button>
      </div>
    </div>
  );
}
