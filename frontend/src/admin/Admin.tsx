// Admin panel (#/admin). Faqat role=admin. Hamma narsa shu yerdan o'zgaradi.
import { useCallback, useEffect, useState } from "react";
import { ApiError, req } from "../api";
import "./admin.css";

const A = (m: string, p: string, b?: unknown) => req<any>(m, `/admin${p}`, b);

type FType = "text" | "number" | "bool" | "area" | "lines" | "select";
interface Field { key: string; label: string; type?: FType; options?: string[]; }

const TABS = [
  ["stats", "Statistika"], ["users", "Foydalanuvchilar"], ["questions", "Savollar"],
  ["subjects", "Fanlar"], ["topics", "Mavzular"], ["plans", "Premium tariflar"], ["ads", "Reklama"],
  ["announcements", "E'lonlar"], ["settings", "Sozlamalar"], ["payments", "To'lovlar"], ["audit", "Jurnal"],
] as const;
type Tab = (typeof TABS)[number][0];

function msg(e: unknown) {
  return e instanceof ApiError ? e.message : "Xatolik";
}

export default function Admin({ onExit }: { onExit: () => void }) {
  const [tab, setTab] = useState<Tab>("stats");
  const [toast, setToast] = useState<string | null>(null);
  const say = useCallback((t: string) => {
    setToast(t);
    window.setTimeout(() => setToast(null), 2500);
  }, []);

  return (
    <div className="adm">
      <aside className="adm-side">
        <div className="adm-logo">Admin</div>
        {TABS.map(([k, l]) => (
          <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>
        ))}
        <button className="adm-exit" onClick={onExit}>Ilovaga qaytish</button>
      </aside>
      <main className="adm-main">
        {tab === "stats" && <Stats />}
        {tab === "users" && <Users say={say} />}
        {tab === "questions" && <Questions say={say} />}
        {tab === "subjects" && (
          <Crud path="subjects" say={say} title="Fanlar" fields={[
            { key: "code", label: "Kod (math)" }, { key: "name_uz", label: "Nomi (uz)" },
            { key: "name_ru", label: "Nomi (ru)" }, { key: "icon", label: "Ikonka kodi" },
            { key: "sort_order", label: "Tartib", type: "number" }]} />
        )}
        {tab === "topics" && (
          <Crud path="topics" say={say} title="Mavzular" fields={[
            { key: "subject_id", label: "Fan ID", type: "number" }, { key: "code", label: "Kod" },
            { key: "name_uz", label: "Nomi (uz)" }, { key: "name_ru", label: "Nomi (ru)" }]} />
        )}
        {tab === "plans" && (
          <Crud path="plans" say={say} title="Premium tariflar" fields={[
            { key: "code", label: "Kod" }, { key: "name_uz", label: "Nomi (uz)" }, { key: "name_ru", label: "Nomi (ru)" },
            { key: "days", label: "Kunlar", type: "number" }, { key: "price_stars", label: "Narx (Stars)", type: "number" },
            { key: "price_uzs", label: "Narx (so'm, ma'lumot)", type: "number" },
            { key: "features", label: "Imkoniyatlar (har qatorda bittadan)", type: "lines" },
            { key: "active", label: "Faol", type: "bool" }, { key: "sort_order", label: "Tartib", type: "number" }]} />
        )}
        {tab === "ads" && (
          <Crud path="ads" say={say} title="Reklama joylari" hint="Yandex: block_id ni Yandex Reklama tarmog'idan (R-A-XXXXXX-N) oling. Premium foydalanuvchilarga reklama ko'rsatilmaydi." fields={[
            { key: "placement", label: "Joy", type: "select", options: ["home_banner", "result_banner", "board_banner", "profile_banner"] },
            { key: "provider", label: "Manba", type: "select", options: ["yandex", "custom"] },
            { key: "block_id", label: "Yandex block_id" }, { key: "image_url", label: "Rasm URL (custom)" },
            { key: "link_url", label: "Havola (custom)" }, { key: "enabled", label: "Yoqilgan", type: "bool" },
            { key: "hide_for_premium", label: "Premiumga yashirish", type: "bool" }]} />
        )}
        {tab === "announcements" && (
          <Crud path="announcements" say={say} title="E'lonlar" fields={[
            { key: "kind", label: "Turi", type: "select", options: ["info", "update", "promo"] },
            { key: "title_uz", label: "Sarlavha (uz)" }, { key: "title_ru", label: "Sarlavha (ru)" },
            { key: "body_uz", label: "Matn (uz)", type: "area" }, { key: "body_ru", label: "Matn (ru)", type: "area" },
            { key: "active", label: "Faol", type: "bool" }]} />
        )}
        {tab === "settings" && <Settings say={say} />}
        {tab === "payments" && <Simple title="To'lovlar" path="/payments" />}
        {tab === "audit" && <Simple title="Jurnal (so'nggi 100 amal)" path="/audit" />}
      </main>
      {toast ? <div className="adm-toast">{toast}</div> : null}
    </div>
  );
}

/* ---------- umumiy maydon ---------- */
function Input({ f, value, onChange }: { f: Field; value: any; onChange: (v: any) => void }) {
  const t = f.type ?? "text";
  if (t === "bool")
    return <input type="checkbox" checked={Boolean(value)} onChange={(e) => onChange(e.target.checked)} />;
  if (t === "select")
    return (
      <select value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        <option value="" />
        {f.options!.map((o) => <option key={o}>{o}</option>)}
      </select>
    );
  if (t === "area" || t === "lines")
    return (
      <textarea rows={t === "lines" ? 4 : 3}
        value={t === "lines" ? (Array.isArray(value) ? value.join("\n") : value ?? "") : value ?? ""}
        onChange={(e) => onChange(t === "lines" ? e.target.value.split("\n") : e.target.value)} />
    );
  return (
    <input type={t === "number" ? "number" : "text"} value={value ?? ""}
      onChange={(e) => onChange(t === "number" ? (e.target.value === "" ? null : Number(e.target.value)) : e.target.value)} />
  );
}

function FormGrid({ fields, data, set }: { fields: Field[]; data: any; set: (k: string, v: any) => void }) {
  return (
    <div className="adm-form">
      {fields.map((f) => (
        <label key={f.key}><span>{f.label}</span><Input f={f} value={data[f.key]} onChange={(v) => set(f.key, v)} /></label>
      ))}
    </div>
  );
}

/* ---------- umumiy CRUD jadval ---------- */
function Crud({ path, title, fields, say, hint }: { path: string; title: string; fields: Field[]; say: (t: string) => void; hint?: string }) {
  const [rows, setRows] = useState<any[]>([]);
  const [edit, setEdit] = useState<any | null>(null);
  const load = useCallback(() => { A("GET", `/${path}`).then(setRows).catch((e) => say(msg(e))); }, [path, say]);
  useEffect(load, [load]);

  const save = async () => {
    try {
      const body: any = {};
      fields.forEach((f) => { if (edit[f.key] !== undefined) body[f.key] = f.type === "lines" ? (edit[f.key] as string[]).map((x) => x.trim()).filter(Boolean) : edit[f.key]; });
      if (edit.id) await A("PATCH", `/${path}/${edit.id}`, body);
      else await A("POST", `/${path}`, body);
      setEdit(null); load(); say("Saqlandi");
    } catch (e) { say(msg(e)); }
  };
  const del = async (id: number) => {
    if (!window.confirm("O'chirishni tasdiqlaysizmi?")) return;
    try { await A("DELETE", `/${path}/${id}`); load(); say("O'chirildi"); } catch (e) { say(msg(e)); }
  };

  return (
    <section>
      <div className="adm-head"><h2>{title}</h2><button className="btn" onClick={() => setEdit({})}>Qo'shish</button></div>
      {hint ? <p className="muted">{hint}</p> : null}
      {edit ? (
        <div className="adm-card">
          <FormGrid fields={fields} data={edit} set={(k, v) => setEdit({ ...edit, [k]: v })} />
          <div className="row"><button className="btn" onClick={() => void save()}>Saqlash</button><button className="btn ghost" onClick={() => setEdit(null)}>Bekor</button></div>
        </div>
      ) : null}
      <div className="adm-table"><table>
        <thead><tr><th>ID</th>{fields.slice(0, 5).map((f) => <th key={f.key}>{f.label}</th>)}<th /></tr></thead>
        <tbody>{rows.map((r) => (
          <tr key={r.id}><td>{r.id}</td>
            {fields.slice(0, 5).map((f) => <td key={f.key}>{typeof r[f.key] === "boolean" ? (r[f.key] ? "Ha" : "Yo'q") : Array.isArray(r[f.key]) ? r[f.key].length : String(r[f.key] ?? "")}</td>)}
            <td className="adm-actions"><button onClick={() => setEdit(r)}>Tahrirlash</button><button onClick={() => void del(r.id)}>O'chirish</button></td></tr>
        ))}</tbody></table></div>
    </section>
  );
}

/* ---------- statistika ---------- */
function Stats() {
  const [s, setS] = useState<Record<string, number> | null>(null);
  useEffect(() => { A("GET", "/stats").then(setS).catch(() => setS(null)); }, []);
  const L: Record<string, string> = {
    users_total: "Jami foydalanuvchi", users_today: "Bugun qo'shilgan", active_today: "Bugun faol",
    premium_users: "Premium foydalanuvchi", attempts_today: "Bugungi mashqlar", questions_total: "Savollar (jami)",
    questions_published: "Chop etilgan savollar", payments_paid: "To'lovlar soni", stars_total: "Jami Stars",
  };
  return (
    <section><h2>Statistika</h2>
      <div className="adm-stats">{s ? Object.entries(L).map(([k, l]) => (
        <div key={k} className="adm-card"><div className="muted">{l}</div><div className="adm-num">{s[k] ?? 0}</div></div>
      )) : <p className="muted">Yuklanmoqda…</p>}</div>
    </section>
  );
}

/* ---------- foydalanuvchilar ---------- */
function Users({ say }: { say: (t: string) => void }) {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<{ total: number; items: any[] }>({ total: 0, items: [] });
  const [days, setDays] = useState<Record<number, string>>({});
  const load = useCallback(() => {
    A("GET", `/users?q=${encodeURIComponent(q)}&page=${page}`).then(setData).catch((e) => say(msg(e)));
  }, [q, page, say]);
  useEffect(load, [load]);
  const patch = async (id: number, body: object) => {
    try { await A("PATCH", `/users/${id}`, body); say("Saqlandi"); load(); } catch (e) { say(msg(e)); }
  };
  return (
    <section>
      <div className="adm-head"><h2>Foydalanuvchilar ({data.total})</h2>
        <input placeholder="Ism, ID yoki Telegram ID" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} /></div>
      <div className="adm-table"><table>
        <thead><tr><th>ID</th><th>Ism</th><th>Telegram ID</th><th>Sinf</th><th>XP</th><th>Premium</th><th>Holat</th><th>Amallar</th></tr></thead>
        <tbody>{data.items.map((u) => (
          <tr key={u.id}><td>{u.id}</td><td>{u.display_name}</td><td>{u.telegram_id}</td><td>{u.grade ?? "-"}</td><td>{u.xp}</td>
            <td>{u.is_premium ? String(u.premium_until).slice(0, 10) : "-"}</td>
            <td>{u.is_banned ? "Bloklangan" : u.role === "admin" ? "Admin" : "Faol"}</td>
            <td className="adm-actions">
              <input className="adm-mini" type="number" placeholder="kun" value={days[u.id] ?? ""} onChange={(e) => setDays({ ...days, [u.id]: e.target.value })} />
              <button onClick={() => void patch(u.id, { premium_days: Number(days[u.id] || 0) })}>Premium bering</button>
              <button onClick={() => void patch(u.id, { is_banned: !u.is_banned })}>{u.is_banned ? "Blokdan chiqarish" : "Bloklash"}</button>
              <button onClick={() => void patch(u.id, { role: u.role === "admin" ? "user" : "admin" })}>{u.role === "admin" ? "Adminlikni olish" : "Admin qilish"}</button>
            </td></tr>))}</tbody></table></div>
      <Pager page={page} total={data.total} setPage={setPage} />
    </section>
  );
}

function Pager({ page, total, setPage }: { page: number; total: number; setPage: (n: number) => void }) {
  const last = Math.max(1, Math.ceil(total / 30));
  return (
    <div className="row adm-pager">
      <button className="btn ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Oldingi</button>
      <span className="muted">{page} / {last}</span>
      <button className="btn ghost" disabled={page >= last} onClick={() => setPage(page + 1)}>Keyingi</button>
    </div>
  );
}

/* ---------- savollar ---------- */
const QF: Field[] = [
  { key: "subject_id", label: "Fan ID", type: "number" }, { key: "grade", label: "Sinf (5-11)", type: "number" },
  { key: "difficulty", label: "Qiyinlik", type: "select", options: ["easy", "medium", "hard"] },
  { key: "question_type", label: "Turi", type: "select", options: ["single", "numeric"] },
  { key: "statement_uz", label: "Savol (uz)", type: "area" }, { key: "statement_ru", label: "Savol (ru)", type: "area" },
  { key: "options_uz", label: "Variantlar uz (har qatorda bittadan)", type: "lines" },
  { key: "options_ru", label: "Variantlar ru (har qatorda bittadan)", type: "lines" },
  { key: "correct_option", label: "To'g'ri variant raqami (0 dan)", type: "number" },
  { key: "correct_numeric", label: "To'g'ri son", type: "number" }, { key: "tolerance", label: "Xatolik chegarasi", type: "number" },
  { key: "unit", label: "Birlik" }, { key: "explanation_uz", label: "Izoh (uz)", type: "area" }, { key: "explanation_ru", label: "Izoh (ru)", type: "area" },
  { key: "source_title", label: "Manba (darslik)" },
  { key: "verification_status", label: "Tekshiruv", type: "select", options: ["demo_unverified", "needs_review", "verified"] },
  { key: "status", label: "Holat", type: "select", options: ["draft", "review", "approved", "published", "archived"] },
];

function Questions({ say }: { say: (t: string) => void }) {
  const [q, setQ] = useState(""); const [status, setStatus] = useState(""); const [page, setPage] = useState(1);
  const [data, setData] = useState<{ total: number; items: any[] }>({ total: 0, items: [] });
  const [edit, setEdit] = useState<any | null>(null);
  const [imp, setImp] = useState<string | null>(null);
  const load = useCallback(() => {
    A("GET", `/questions?q=${encodeURIComponent(q)}&page=${page}${status ? `&status=${status}` : ""}`).then(setData).catch((e) => say(msg(e)));
  }, [q, page, status, say]);
  useEffect(load, [load]);

  const save = async () => {
    try {
      const body: any = {};
      QF.forEach((f) => { const v = edit[f.key]; if (v !== undefined) body[f.key] = f.type === "lines" ? (v as string[]).map((x) => x.trim()).filter(Boolean) : v; });
      if (edit.id) await A("PATCH", `/questions/${edit.id}`, body); else await A("POST", "/questions", body);
      setEdit(null); load(); say("Saqlandi");
    } catch (e) { say(msg(e)); }
  };
  const doImport = async () => {
    try {
      const items = JSON.parse(imp ?? "[]");
      const r = await A("POST", "/questions/import", { items: Array.isArray(items) ? items : items.items });
      say(`Qo'shildi: ${r.added}, xato: ${r.errors.length}`); setImp(null); load();
    } catch (e) { say(e instanceof SyntaxError ? "JSON noto'g'ri" : msg(e)); }
  };

  return (
    <section>
      <div className="adm-head"><h2>Savollar ({data.total})</h2>
        <div className="row"><input placeholder="Qidirish" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
          <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">Hammasi</option>{["draft", "review", "approved", "published", "archived"].map((s) => <option key={s}>{s}</option>)}</select>
          <button className="btn" onClick={() => setEdit({ question_type: "single", difficulty: "easy", status: "draft" })}>Qo'shish</button>
          <button className="btn ghost" onClick={() => setImp("")}>JSON import</button></div></div>
      {imp !== null ? (
        <div className="adm-card"><p className="muted">{'{"items":[{ ...savol maydonlari... }]} yoki savollar ro\'yxati (maks. 500)'}</p>
          <textarea rows={8} value={imp} onChange={(e) => setImp(e.target.value)} />
          <div className="row"><button className="btn" onClick={() => void doImport()}>Import</button><button className="btn ghost" onClick={() => setImp(null)}>Bekor</button></div></div>) : null}
      {edit ? (
        <div className="adm-card"><FormGrid fields={QF} data={edit} set={(k, v) => setEdit({ ...edit, [k]: v })} />
          <div className="row"><button className="btn" onClick={() => void save()}>Saqlash</button><button className="btn ghost" onClick={() => setEdit(null)}>Bekor</button></div></div>) : null}
      <div className="adm-table"><table>
        <thead><tr><th>ID</th><th>Sinf</th><th>Savol</th><th>Qiyinlik</th><th>Holat</th><th /></tr></thead>
        <tbody>{data.items.map((r) => (
          <tr key={r.id}><td>{r.id}</td><td>{r.grade}</td><td className="adm-clip">{r.statement_uz}</td><td>{r.difficulty}</td><td>{r.status}</td>
            <td className="adm-actions"><button onClick={() => setEdit(r)}>Tahrirlash</button>
              {r.status !== "published" && <button onClick={async () => { try { await A("PATCH", `/questions/${r.id}`, { status: "published", verification_status: "verified" }); load(); } catch (e) { say(msg(e)); } }}>Chop etish</button>}
              <button onClick={async () => { if (window.confirm("Arxivlansinmi?")) { await A("DELETE", `/questions/${r.id}`); load(); } }}>Arxiv</button></td></tr>))}</tbody></table></div>
      <Pager page={page} total={data.total} setPage={setPage} />
    </section>
  );
}

/* ---------- sozlamalar ---------- */
const SL: Record<string, string> = {
  free_daily_sessions: "Bepul foydalanuvchi uchun kunlik mashqlar (0 = cheksiz)", ads_enabled: "Reklama yoqilgan",
  premium_enabled: "Premium yoqilgan", duels_enabled: "Duellar yoqilgan", dictionary_enabled: "Lug'at yoqilgan",
  maintenance: "Texnik ishlar rejimi", maintenance_text: "Texnik ishlar matni", app_download_url: "Ilova yuklab olish havolasi (APK/do'kon)",
  app_install_prompt: "«Ilovani yuklab oling» tavsiyasini ko'rsatish", app_version: "Ilova versiyasi",
  min_app_version: "Minimal versiya", season_mode: "Fasl (auto = sanaga qarab)", support_link: "Yordam havolasi", yandex_partner_note: "Eslatma (Yandex hisobi va h.k.)",
};
function Settings({ say }: { say: (t: string) => void }) {
  const [s, setS] = useState<Record<string, any> | null>(null);
  useEffect(() => { A("GET", "/settings").then(setS).catch((e) => say(msg(e))); }, [say]);
  if (!s) return <p className="muted">Yuklanmoqda…</p>;
  return (
    <section><h2>Sozlamalar</h2>
      <div className="adm-card"><div className="adm-form">{Object.keys(SL).map((k) => (
        <label key={k}><span>{SL[k]}</span>
          {k === "season_mode" ? <select value={s[k] ?? "auto"} onChange={(e) => setS({ ...s, [k]: e.target.value })}>{["auto", "winter", "spring", "summer", "autumn", "none"].map((o) => <option key={o}>{o}</option>)}</select>
            : typeof s[k] === "boolean" ? <input type="checkbox" checked={s[k]} onChange={(e) => setS({ ...s, [k]: e.target.checked })} />
            : <input type={typeof s[k] === "number" ? "number" : "text"} value={s[k] ?? ""} onChange={(e) => setS({ ...s, [k]: typeof s[k] === "number" ? Number(e.target.value) : e.target.value })} />}
        </label>))}</div>
        <button className="btn" onClick={async () => { try { setS(await A("PUT", "/settings", s)); say("Saqlandi"); } catch (e) { say(msg(e)); } }}>Saqlash</button></div>
    </section>
  );
}

function Simple({ title, path }: { title: string; path: string }) {
  const [rows, setRows] = useState<any[]>([]);
  useEffect(() => { A("GET", path).then((d) => setRows(Array.isArray(d) ? d : d.items)).catch(() => setRows([])); }, [path]);
  const cols = rows[0] ? Object.keys(rows[0]) : [];
  return (
    <section><h2>{title}</h2><div className="adm-table"><table>
      <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{cols.map((c) => <td key={c}>{typeof r[c] === "object" && r[c] ? JSON.stringify(r[c]) : String(r[c] ?? "")}</td>)}</tr>)}</tbody></table></div></section>
  );
}
