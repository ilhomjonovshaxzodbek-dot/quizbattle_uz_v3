// Reklama joyi. Yandex Reklama tarmog'i (RSY) bloki yoki o'z (custom) banneringiz.
// Sozlamalar admin paneldan: Reklama bo'limi. Premium foydalanuvchiga server reklamani umuman yubormaydi.
import { useEffect, useId } from "react";
import { useConfig } from "./AppConfig";
import { u } from "./ui";
import type { AppLang } from "./i18n";

declare global {
  interface Window {
    yaContextCb?: Array<() => void>;
    Ya?: { Context?: { AdvManager?: { render: (o: { blockId: string; renderTo: string }) => void } } };
  }
}

let yandexLoaded = false;
function loadYandex() {
  if (yandexLoaded) return;
  yandexLoaded = true;
  window.yaContextCb = window.yaContextCb || [];
  const s = document.createElement("script");
  s.src = "https://yandex.ru/ads/system/context.js";
  s.async = true;
  document.head.appendChild(s);
}

export function AdSlot({ placement, lang }: { placement: string; lang: AppLang }) {
  const cfg = useConfig();
  const id = "ya_" + useId().replace(/[^a-zA-Z0-9_]/g, "");
  const ad = cfg?.settings.ads_enabled ? cfg.ads.find((a) => a.placement === placement) : undefined;
  const blockId = ad?.provider === "yandex" ? ad.block_id : "";

  useEffect(() => {
    if (!blockId) return;
    loadYandex();
    window.yaContextCb!.push(() => {
      window.Ya?.Context?.AdvManager?.render({ blockId, renderTo: id });
    });
  }, [blockId, id]);

  if (!ad) return null;
  return (
    <div className="ad-slot">
      <span className="ad-label">{u(lang, "ad")}</span>
      {ad.provider === "yandex" ? (
        blockId ? <div id={id} /> : null
      ) : ad.image_url ? (
        <a href={ad.link_url || "#"} target="_blank" rel="noopener noreferrer sponsored">
          <img src={ad.image_url} alt="" loading="lazy" />
        </a>
      ) : null}
    </div>
  );
}
