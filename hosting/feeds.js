import list from "../collector/sources.json";

// Reads one source at a time, from the fixed list in collector/sources.json and nowhere else. The app asks for these when
// it is opened, so the news is current even if the scheduled collector is late. The rules match collector/collect.py.
export const SOURCES = list.filter(s => s.status === "live" && !s.job_only);  // job_only: refuses requests from Cloudflare, so only the scheduled job reads it
export const menu = () => SOURCES.map(s => ({ n: s.name, c: s.country, l: s.lang, ai: s.ai_only ? 1 : 0, own: s.first_hand ? 1 : 0, co: (s.note || "").startsWith("Speaks for itself") ? 1 : 0, d: s.day_only ? 1 : 0 }));
const DAYS = 4, ENOUGH = 400_000, MOST = 60;
const NAMED = Object.fromEntries("AElig:198 Aacute:193 Acirc:194 Agrave:192 Aring:197 Atilde:195 Auml:196 Ccedil:199 ETH:208 Eacute:201 Ecirc:202 Egrave:200 Euml:203 Iacute:205 Icirc:206 Igrave:204 Iuml:207 Ntilde:209 OElig:338 Oacute:211 Ocirc:212 Ograve:210 Oslash:216 Otilde:213 Ouml:214 Scaron:352 THORN:222 Uacute:218 Ucirc:219 Ugrave:217 Uuml:220 Yacute:221 aacute:225 acirc:226 acute:180 aelig:230 agrave:224 amp:38 aring:229 atilde:227 auml:228 bdquo:8222 brvbar:166 bull:8226 ccedil:231 cedil:184 cent:162 copy:169 curren:164 deg:176 divide:247 eacute:233 ecirc:234 egrave:232 emsp:8195 ensp:8194 eth:240 euml:235 euro:8364 frac12:189 frac14:188 frac34:190 gt:62 hellip:8230 iacute:237 icirc:238 iexcl:161 igrave:236 iquest:191 iuml:239 laquo:171 ldquo:8220 lsaquo:8249 lsquo:8216 lt:60 macr:175 mdash:8212 micro:181 middot:183 minus:8722 nbsp:160 ndash:8211 not:172 ntilde:241 oacute:243 ocirc:244 oelig:339 ograve:242 ordf:170 ordm:186 oslash:248 otilde:245 ouml:246 para:182 plusmn:177 pound:163 prime:8242 quot:34 raquo:187 rdquo:8221 reg:174 rsaquo:8250 rsquo:8217 sbquo:8218 scaron:353 sect:167 shy:173 sup1:185 sup2:178 sup3:179 szlig:223 thinsp:8201 thorn:254 times:215 trade:8482 uacute:250 ucirc:251 ugrave:249 uml:168 uuml:252 yacute:253 yen:165 yuml:255 zwj:8205 zwnj:8204 apos:39".split(" ").map(x => { const [n, c] = x.split(":"); return [n, String.fromCharCode(c)]; }));
const unescape_ = t => t.replace(/&(?:#(\d{1,7})|#x([\da-f]{1,6})|(\w{2,8}));/gi, (all, d, x, n) => { if (n) return NAMED[n] ?? all; const c = d ? +d : parseInt(x, 16); return c > 0 && c < 0x110000 && (c < 0xd800 || c > 0xdfff) ? String.fromCodePoint(c) : ""; });
// Control and direction-changing characters can disguise what a headline says.
const HIDDEN = /[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]/g;
export function plain(t, limit = 300) {
  t = t.replace(/^\s*<!\[CDATA\[([^]*?)\]\]>\s*$/, "$1").replace(/<[^>]+>/g, "");
  t = unescape_(unescape_(t)).replace(/<[^>]+>/g, "").replace(HIDDEN, " ").split(/\s+/).filter(Boolean).join(" ").replace(/(?<![^\s(])\?([\p{L}\p{N}][^?]{0,80})\?(?![^\s,.;:)])/gu, '"$1"');  // some feeds write their quotation marks as ?
  return t.length <= limit ? t : t.slice(0, limit - 1).trimEnd() + "…";
}
const tag = (b, ...names) => { for (const n of names) { const m = b.match(new RegExp(`<${n}(?:\\s[^>]*)?>([^]*?)</${n}>`)); if (m) return plain(m[1], 2000); } return ""; };
const stamp = t => { const m = t.match(/^(\d{1,2} \w+ \d{4}) - (\d\d:\d\d)$/); if (m) return Date.parse(m[1] + " " + m[2] + " UTC") - 36e5; t = t.replace(/^(\w{3}, .*) [+-]\d\d:\d\d$/, "$1 UTC"); return Date.parse(/^\d{4}-\d\d-\d\dT[\d:.]+$/.test(t) ? t + "Z" : t); };

// Plain patterns instead of an XML parser, so a hostile file has nothing to attack
export function parseFeed(text) {
  const out = [];
  for (const [b] of text.matchAll(/<(item|entry)[ >][^]*?<\/\1>/g)) {
    let link = tag(b, "link");
    if (!link.startsWith("http")) { const a = b.match(/<link[^>]*rel=["']alternate["'][^>]*href=["']([^"']+)/) || b.match(/<link[^>]*href=["']([^"']+)/); link = a ? unescape_(a[1]) : tag(b, "guid"); }
    out.push([tag(b, "title").slice(0, 300), link.trim(), stamp(tag(b, "pubDate", "published", "updated", "dc:date")), tag(b, "description", "summary", "media:description").replace(/^\s*\]\]>/, "").slice(0, 700)]);
    if (out.length === 150) break;
  }
  return out;
}
// Anthropic has no feed, only a page that lists each post
export function parseNewsroom(text) {
  const out = [];
  for (const m of text.matchAll(/<time[^>]*>([A-Z][a-z]{2} \d{1,2}, \d{4})<\/time>((?:(?!<time)[^]){0,1500})/g)) {
    const when = Date.parse(m[1] + " 12:00 UTC"), a = m[2].match(/href="(\/(?:news\/|research\/)?[a-z0-9-]+)"[^>]*>\s*<h\d[^>]*>([^]*?)<\/h\d>(?:\s*<p[^>]*>([^]*?)<\/p>)?/);
    if (a) { out.push([plain(a[2]), "https://www.anthropic.com" + a[1], when, plain(a[3] || "", 700)]); continue; }
    const s = m[2].match(/<span[^>]*>([^]*?)<\/span>/), before = [...text.slice(Math.max(0, m.index - 600), m.index).matchAll(/<a [^>]*href="(\/(?:news|research)\/[a-z0-9-]+)"/g)].at(-1);
    if (s && before) out.push([plain(s[1]), "https://www.anthropic.com" + before[1], when, ""]);
  }
  return out;
}

export function cleanLink(u) {
  const direct = u.match(/\*(https:\/\/[^ ]+)$/);
  try { const x = new URL(direct ? direct[1] : u); for (const k of [...x.searchParams.keys()]) if (/^(utm_|at_|wt_mc|cmp|ref|rss|src|maca|source|fbclid|gclid|mc_)/i.test(k)) x.searchParams.delete(k); x.hash = ""; return x.href; } catch { return ""; }
}
// Encrypted, no login details or odd port, no lookalike letters, and on the publisher's own site
export function safeLink(u, hosts) {
  try { const x = new URL(u), h = x.hostname; return x.protocol === "https:" && !x.username && !x.password && !x.port && /^[a-z0-9.-]+$/.test(h) && !h.includes("xn--") && !/[\s"'<>\\]/.test(u) && hosts.some(k => h === k || h.endsWith("." + k)); } catch { return false; }
}
export function items(source, text, now) {
  const seen = new Set(), out = [];
  for (let [h, u, t, a] of (source.day_only ? parseNewsroom : parseFeed)(text)) {
    u = cleanLink(u);
    if (!h || !t || seen.has(h) || !safeLink(u, source.hosts)) continue;
    t += (source.shift_hours || 0) * 36e5;
    if (t > now) { if (!source.day_only || t - now > 12 * 36e5) continue; t = now; }
    seen.add(h);
    if (t > now - DAYS * 864e5) out.push({ h, u, t, a });
  }
  return out.sort((x, y) => y.t - x.t).slice(0, MOST);
}

export async function readSource(source) {
  let url = source.feed, r;
  for (let hop = 0; hop < 5; hop++) {  // follows a move only to another encrypted address
    if (!url.startsWith("https://")) throw Error("not encrypted");
    r = await fetch(url, { redirect: "manual", headers: { "User-Agent": "Mozilla/5.0 (compatible; NewsFeedReader/1.0)", Accept: "*/*" }, cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 240 } }, signal: AbortSignal.timeout(12_000) });
    if (r.status < 300 || r.status > 399) break;
    url = new URL(r.headers.get("Location") || "", url).href;
  }
  if (r.status !== 200) throw Error("answered " + r.status);
  // The newest stories come first, so the start of a very long file is enough
  const parts = [], from = r.body.getReader(); let size = 0;
  while (size < ENOUGH) { const { done, value } = await from.read(); if (done) break; parts.push(value); size += value.length; }
  from.cancel().catch(() => {});
  const all = new Uint8Array(size); let at = 0; for (const p of parts) { all.set(p, at); at += p.length; }
  let label = new TextDecoder("latin1").decode(all.subarray(0, 200)).match(/encoding=["']([\w-]+)/)?.[1] || "utf-8", text;
  try { text = new TextDecoder(label).decode(all); } catch { text = new TextDecoder().decode(all); }
  return items(source, text, Date.now());
}
