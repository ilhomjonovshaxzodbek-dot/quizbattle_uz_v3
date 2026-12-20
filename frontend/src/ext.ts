import { Browser } from "@capacitor/browser";

/** Tashqi havolani ochadi (ilovada — Chrome Custom Tab, Telegram havolalari Telegram ilovasini ochadi). */
export async function openExternal(url: string): Promise<void> {
  if ((window as any).Capacitor?.isNativePlatform?.()) {
    await Browser.open({ url });
  } else {
    window.open(url, "_blank", "noopener");
  }
}
