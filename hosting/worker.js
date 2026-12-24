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
const text = (body, status) => new Response(body, { status, headers: { ...GUARD, "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });

const door = (wrong, status = 401) => new Response(`<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Groundswell</title>
<style>:root{color-scheme:dark}body{margin:0;min-height:100dvh;display:grid;place-items:center;background:radial-gradient(circle at 50% 35%,#10294f,#04060c 60%);color:#edf2fc;font:18px/1.5 "Arial Narrow",Arial,sans-serif}form{width:min(340px,88vw);display:grid;gap:14px}svg{width:58px;fill:none;stroke:#6fdcff;stroke-width:2.2;stroke-linecap:round}h1{margin:0;font-size:40px;line-height:1}input,button{font:inherit;min-height:50px;border-radius:7px;box-sizing:border-box;width:100%}input{padding:0 14px;background:#0a0f1b;border:1px solid #40557a;color:inherit}button{border:0;background:#6fdcff;color:#03131b;font-weight:700;cursor:pointer}:focus-visible{outline:2px solid #6fdcff;outline-offset:2px}p{margin:0;color:#ffb3b3}</style>
<form method="post" action="/enter"><svg viewBox="0 0 34 26" aria-hidden="true"><path d="M1 24h32M6 24a11 11 0 0 1 22 0M11 24a6 6 0 0 1 12 0M1.500 19a16 16 0 0 1 31 0"/></svg><h1>Groundswell</h1><label for="p">Password</label><input id="p" name="password" type="password" autocomplete="current-password" required autofocus>${wrong ? '<p role="alert">That password is not right. Try again.</p>' : ""}<button>Open</button></form></html>`,
  { status, headers: { ...GUARD, "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'" } });

export default {
  async fetch(request, env) {
    const { pathname, protocol, hostname } = new URL(request.url);
    if ((env.SITE_PASSWORD || "").length < 12) return text("Groundswell is locked. No password of 12 characters or more has been set yet.", 503);
    if (protocol !== "https:" && hostname !== "127.0.0.1" && hostname !== "localhost") return text("Use https.", 403);

    // The news collector delivers and reads back the latest edition with its own key.
    const bearer = (request.headers.get("Authorization") || "").replace(/^Bearer /, "");
    const collector = (pathname === "/data/live.json" || pathname === "/think") && bearer !== "" && (await same(bearer, await sign(env, "collector")));
    if (pathname === "/think") {
      if (!collector || request.method !== "POST") return text("Not allowed.", 403);
      const ask = await request.json().catch(() => ({}));
      if (!MODELS.includes(ask.model) || !Array.isArray(ask.messages) || JSON.stringify(ask.messages).length > 40_000) return text("Not a question.", 400);
      const { model, messages, extra } = ask;
      try { return Response.json(await env.AI.run(model, { ...extra, messages, max_tokens: 3000, temperature: 0.2 }), { headers: { "Cache-Control": "no-store" } }); }
      catch (e) { return text("The reader is not available: " + String(e.message || e).slice(0, 200), 503); }
    }
    if (request.method === "PUT") {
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
    if (request.method !== "GET" && request.method !== "HEAD") return text("Not allowed.", 405);
    if (!collector && !(await signedIn(request, env))) return pathname === "/" || pathname === "/enter" ? door(false) : text("Sign in first.", 401);
    if (pathname === "/enter") return Response.redirect(new URL("/", request.url), 303);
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
