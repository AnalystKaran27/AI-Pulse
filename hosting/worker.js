import { door as page } from "./door.js";
import { SOURCES, menu, readSource, safeLink } from "./feeds.js";
import PROMPT from "../collector/prompt.txt";

// The front door. Every request comes through here, and nothing is served without the password.
// If no password has been set, the site stays shut.
// Models the reader may use, all inside Cloudflare's free daily allowance. Past the allowance they refuse; they never bill.
const MODELS = ["@cf/google/gemma-4-26b-a4b-it", "@cf/zai-org/glm-4.7-flash", "@cf/openai/gpt-oss-20b", "@cf/mistralai/mistral-small-3.1-24b-instruct"];
const DAYS = 30, COOKIE = "__Host-groundswell", MAX = 5_000_000;
const enc = new TextEncoder();
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");

async function sign(env, text) {
  const key = await crypto.subtle.importKey("raw", enc.encode(env.SITE_PASSWORD), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, enc.encode(text)));
}
// Compares fixed-length digests, so timing says nothing about how close a guess was.
async function same(a, b) {
  const [x, y] = await Promise.all([a, b].map(async v => new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(v)))));
  let d = 0;
  for (let i = 0; i < x.length; i++) d |= x[i] ^ y[i];
  return d === 0;
}
async function signedIn(request, env) {
  const m = (request.headers.get("Cookie") || "").match(new RegExp(`(?:^|;\\s*)${COOKIE}=(\\d{13})\\.([0-9a-f]{64})(?:;|$)`));
  return !!m && +m[1] > Date.now() && same(m[2], await sign(env, "visitor:" + m[1]));
}
const GUARD = { "X-Robots-Tag": "noindex, nofollow", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "strict-origin-when-cross-origin", "Strict-Transport-Security": "max-age=31536000" };
// Late headlines, read by the same model with the same instructions as the collector uses. Only headlines from the
// site's own sources are accepted, at most seven at a time, and answers are kept so nothing is read twice.
async function brief(request, env) {
  const url = new URL(request.url), list = await request.json().catch(() => null);
  if (request.headers.get("Origin") !== url.origin) return text("Not allowed.", 403);
  const good = Array.isArray(list) && list.length > 0 && list.length <= 7 && list.every(x => x && ["h", "o", "u", "a"].every(k => typeof x[k] === "string" && x[k].length <= 900) && SOURCES.some(s => s.name === x.o && safeLink(x.u, s.hosts)));
  if (!good) return text("Not a question.", 400);
  const known = (await env.NEWS.get("briefs", "json")) || {}, todo = list.filter(x => !known[x.u]);
  if (todo.length) {
    const LANG = { de: "German", es: "Spanish", pt: "Portuguese", sv: "Swedish" }, lang = x => LANG[SOURCES.find(s => s.name === x.o).lang];
    const ask = todo.map((x, i) => `${i + 1}. Headline: ${x.h}\n   Outlet: ${x.o}${lang(x) ? ", in " + lang(x) : ""}\n   Description: ${x.a || "(none)"}`).join("\n");
    let said;
    try { said = await env.AI.run(MODELS[0], { messages: [{ role: "system", content: PROMPT }, { role: "user", content: ask }], chat_template_kwargs: { enable_thinking: false }, max_tokens: 3000, temperature: 0.2 }); }
    catch { return text("The reader is resting.", 503); }
    const words = said.choices?.[0]?.message?.content ?? (typeof said.response === "string" ? said.response : JSON.stringify(said.response ?? ""));
    let rows = []; try { rows = JSON.parse(words.match(/\[\s*\{[^]*\}\s*\]/)?.[0] || "[]"); } catch {}
    const now = Date.now();
    for (const r of rows) if (todo[r?.n - 1]) known[todo[r.n - 1].u] = { v: r.v, k: r.k, e: r.e, b: r.b, m: r.m, p: r.p, i: r.i, at: now };
    for (const u in known) if (now - known[u].at > 4 * 864e5) delete known[u];
    if (rows.length) await env.NEWS.put("briefs", JSON.stringify(known));
  }
  return Response.json(Object.fromEntries(list.filter(x => known[x.u]).map(x => [x.u, known[x.u]])), { headers: { ...GUARD, "Cache-Control": "no-store" } });
}
const text = (body, status) => new Response(body, { status, headers: { ...GUARD, "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });

const door = (wrong, status = 401) => new Response(page(wrong), { status, headers: { ...GUARD, "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; font-src data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'" } });

export default {
  async fetch(request, env) {
    const { pathname, protocol, hostname } = new URL(request.url);
    if ((env.SITE_PASSWORD || "").length < 12) return text("Groundswell is locked. No password of 12 characters or more has been set yet.", 503);
    if (protocol !== "https:" && hostname !== "127.0.0.1" && hostname !== "localhost") return text("Use https.", 403);

    // The news collector delivers and reads back the latest edition with its own key.
    const bearer = (request.headers.get("Authorization") || "").replace(/^Bearer /, "");
    const collector = ["/data/live.json", "/data/briefs.json", "/think", "/feed"].includes(pathname) && bearer !== "" && (await same(bearer, await sign(env, "collector")));
    if (pathname === "/think") {
      if (!collector || request.method !== "POST") return text("Not allowed.", 403);
      const ask = await request.json().catch(() => ({}));
      if (!MODELS.includes(ask.model) || !Array.isArray(ask.messages) || JSON.stringify(ask.messages).length > 40_000) return text("Not a question.", 400);
      const { model, messages, extra } = ask;
      try { return Response.json(await env.AI.run(model, { ...extra, messages, max_tokens: 3000, temperature: 0.2 }), { headers: { "Cache-Control": "no-store" } }); }
      catch (e) { return text("The reader is not available: " + String(e.message || e).slice(0, 200), 503); }
    }
    if (request.method === "PUT" && pathname === "/data/live.json") {
      if (!collector) return text("Not allowed.", 403);
      const body = await request.text();
      if (body.length > MAX) return text("Too large.", 413);
      try { if (!JSON.parse(body).wire.length) throw 0; } catch { return text("Not an edition.", 400); }
      await env.NEWS.put("live.json", body);
      return text("Saved.", 200);
    }
    if (request.method === "POST" && pathname === "/enter") {
      const given = String((await request.formData().catch(() => new FormData())).get("password") || "").slice(0, 500);
      if (!(await same(given, env.SITE_PASSWORD))) { await new Promise(r => setTimeout(r, 1000)); return door(true); }
      const until = Date.now() + DAYS * 864e5;
      return new Response(null, { status: 303, headers: { ...GUARD, Location: "/", "Cache-Control": "no-store", "Set-Cookie": `${COOKIE}=${until}.${await sign(env, "visitor:" + until)}; Path=/; Max-Age=${DAYS * 86400}; HttpOnly; Secure; SameSite=Lax` } });
    }
    if (request.method === "POST" && pathname === "/brief") return (await signedIn(request, env)) ? brief(request, env) : text("Sign in first.", 401);
    if (request.method !== "GET" && request.method !== "HEAD") return text("Not allowed.", 405);
    if (!collector && !(await signedIn(request, env))) return pathname === "/" || pathname === "/enter" ? door(false) : text("Sign in first.", 401);
    if (pathname === "/enter") return Response.redirect(new URL("/", request.url), 303);
    const keep = { headers: { ...GUARD, "Cache-Control": "private, no-store" } };
    if (pathname === "/feed") {
      const n = new URL(request.url).searchParams.get("n");
      if (n === null) return Response.json(menu(), keep);
      const source = /^\d{1,3}$/.test(n) && SOURCES[+n];
      if (!source) return text("No such source.", 404);
      try { return Response.json(await readSource(source), keep); } catch (e) { return text(String(e.message || "no answer").slice(0, 80), 502); }
    }
    if (pathname === "/data/briefs.json") return Response.json((await env.NEWS.get("briefs", "json")) || {}, keep);
    if (pathname === "/data/live.json") {
      const news = await env.NEWS.get("live.json", "stream");
      return news ? new Response(news, { headers: { ...GUARD, "Content-Type": "application/json", "Cache-Control": "private, no-store" } }) : text("No edition yet.", 404);
    }
    const r = await env.ASSETS.fetch(request), out = new Response(r.body, r);
    for (const k in GUARD) out.headers.set(k, GUARD[k]);
    out.headers.set("Cache-Control", "private, no-cache");
    return out;
  },
};
