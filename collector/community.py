"""Where people who build and use AI talk: forums, model pages and independent experts.

Only titles, links and counts are kept, never what someone wrote or who they are.
"""
import concurrent.futures, datetime as dt, json, re
from urllib.parse import quote

UTC = dt.timezone.utc
EVERY = 14  # minutes between visits, to go easy on community sites

# name, address, who is there, words a title must contain ('' = any)
FORUMS = [
    ("OpenAI community", "https://community.openai.com", "People using ChatGPT and building with OpenAI", ""),
    ("Hugging Face forum", "https://discuss.huggingface.co", "People running and training open models", ""),
    ("Google AI forum", "https://discuss.ai.google.dev", "People building with Gemini", ""),
    ("Nvidia developer forum", "https://forums.developer.nvidia.com", "People running AI on Nvidia hardware",
     r"\b(AI|LLMs?|NIM|Nemotron|DGX|Spark|inference|models?|vLLM|TensorRT|CUDA|agents?|NeMo|Jetson)\b"),
]
FEEDS = [
    ("LessWrong", "https://www.lesswrong.com/feed.xml?view=community-rss&karmaThreshold=30", ["lesswrong.com"], "AI safety researchers, long essays"),
    ("Alignment Forum", "https://www.alignmentforum.org/feed.xml", ["alignmentforum.org"], "Technical AI safety research"),
    ("Lobsters", "https://lobste.rs/t/ai.rss", None, "Programmers sharing links about AI"),
    ("Simon Willison", "https://simonwillison.net/atom/everything/", ["simonwillison.net"], "Tries every new model and says what works"),
    ("Interconnects", "https://www.interconnects.ai/feed", ["interconnects.ai"], "Nathan Lambert on open models"),
    ("Latent Space", "https://www.latent.space/feed", ["latent.space"], "Interviews with the people building AI"),
    ("Import AI", "https://importai.substack.com/feed", ["importai.substack.com"], "A weekly letter on AI research"),
]
# Accounts run by the makers themselves. Copies made by others are marked as such on the page.
LABS = {"openai": "OpenAI", "google": "Google", "meta-models": "Meta", "meta-llama": "Meta", "microsoft": "Microsoft", "nvidia": "Nvidia", "apple": "Apple",
        "mistralai": "Mistral", "deepseek-ai": "DeepSeek", "Qwen": "Alibaba (Qwen)", "moonshotai": "Moonshot (Kimi)", "zai-org": "Z.ai (GLM)", "MiniMaxAI": "MiniMax",
        "CohereLabs": "Cohere", "ibm-granite": "IBM", "allenai": "Ai2", "tencent": "Tencent", "ByteDance-Seed": "ByteDance", "XiaomiMiMo": "Xiaomi",
        "thinkingmachines": "Thinking Machines", "stepfun-ai": "StepFun", "xai-org": "xAI"}
# Models you can talk to. Specialist releases need more interest before they are listed.
TALKS = {"text-generation", "image-text-to-text", "any-to-any"}
# Not something to put in front of someone who asked for AI news.
UNFIT = re.compile(r"uncensored|abliterat|nsfw|heretic|erotic|porn|hentai|jailbr|obliterat|unfiltered|\bsex|shit|fuck|bitch|\bcunt|\bretard|nazi|\bdick\b", re.I)
FIELDS = "&".join("expand[]=" + f for f in ("safetensors", "likes", "downloads", "createdAt", "pipeline_tag", "cardData", "trendingScore"))


def model(m):
    owner, _, name = m["id"].partition("/")
    card = m.get("cardData") or {}
    size = (m.get("safetensors") or {}).get("total")
    lic = card.get("license")
    return {"id": m["id"], "by": LABS.get(owner, owner), "lab": int(owner in LABS), "n": name, "k": m.get("pipeline_tag") or "", "p": size or 0,
            "lic": lic if isinstance(lic, str) else "", "likes": m.get("likes") or 0, "dl": m.get("downloads") or 0, "t": (m.get("createdAt") or "")[:16] + "Z"}


def collect(fetch, previous, now):
    from collect import clean_link, parse_feed, parse_time, plain, safe_link  # shared safety rules
    if previous:
        last = parse_time(previous.get("at", ""))
        if last and (now - last).total_seconds() < EVERY * 60:
            return previous
    week = now - dt.timedelta(days=7)
    old = previous or {}
    keep = lambda key, name: next((x for x in old.get(key, []) if x["n"] == name), None)

    def forum(f):
        name, site, who, need = f
        try:
            topics, seen = [], set()
            for page, kind in (("/top.json?period=weekly", "busy"), ("/latest.json", "new")):
                for t in json.loads(fetch(site + page))["topic_list"]["topics"]:
                    at, title = parse_time(t.get("last_posted_at") or ""), plain(t.get("title", ""), 160)
                    if t["id"] in seen or t.get("pinned") or t.get("pinned_globally") or not at or at < week or UNFIT.search(title) or (need and not re.search(need, title)):
                        continue
                    seen.add(t["id"])
                    topics.append({"h": title, "u": f"{site}/t/{int(t['id'])}", "t": at.strftime("%Y-%m-%dT%H:%MZ"), "r": max(0, int(t.get("posts_count", 1)) - 1), "v": int(t.get("views", 0)), "s": kind})
            busy = sorted((t for t in topics if t["s"] == "busy"), key=lambda t: -t["r"])[:6]
            fresh = sorted((t for t in topics if t["s"] == "new"), key=lambda t: t["t"], reverse=True)[:6]
            return {"n": name, "site": site, "who": who, "topics": busy + fresh} if topics else keep("forums", name)
        except Exception:
            return keep("forums", name)

    def feed(f):
        name, url, hosts, who = f
        try:
            out = []
            for title, link, at in parse_feed(fetch(url)):
                # Lobsters links out to the wider web, so the link goes to its own discussion page instead.
                link = clean_link(link)
                if not at or at > now or not title or UNFIT.search(title) or not safe_link(link, hosts or [re.sub(r"^https://(?:www\.)?|/.*$", "", url)]):
                    continue
                out.append({"h": plain(title, 160), "u": link, "t": at.strftime("%Y-%m-%dT%H:%MZ")})
            out.sort(key=lambda x: x["t"], reverse=True)
            return {"n": name, "who": who, "topics": out[:5]} if out else keep("experts", name)
        except Exception:
            return keep("experts", name)

    def released(owner):
        try:
            return [model(m) for m in json.loads(fetch(f"https://huggingface.co/api/models?author={owner}&sort=createdAt&limit=12&{FIELDS}"))]
        except Exception:
            return []

    def threads(mid):
        try:
            d = json.loads(fetch(f"https://huggingface.co/api/models/{quote(mid)}/discussions"))["discussions"]
        except Exception:
            return []
        out = []
        for x in d:
            title, at = plain(x.get("title", ""), 160), parse_time(x.get("createdAt", ""))
            if x.get("isPullRequest") or not at or at < week or UNFIT.search(title):
                continue
            out.append({"m": mid, "h": title, "u": f"https://huggingface.co/{quote(mid)}/discussions/{int(x['num'])}", "r": int(x.get("numComments") or 0), "t": at.strftime("%Y-%m-%dT%H:%MZ")})
        return out

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        F, E = pool.map(forum, FORUMS), pool.map(feed, FEEDS)
        R = pool.map(released, LABS)
        try:
            trend = [model(m) for m in json.loads(fetch(f"https://huggingface.co/api/models?sort=trendingScore&limit=40&{FIELDS}"))]
        except Exception:
            trend = old.get("trending", [])
        trend = [m for m in trend if not UNFIT.search(m["id"])][:20]
        T = pool.map(threads, [m["id"] for m in trend if m["lab"]][:8])
        since = (now - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%MZ")
        # Conversions of the same model (smaller file formats and so on) would crowd out real releases.
        variant = re.compile(r"[-_](?:GGUF|FP8|FP4|BF16|INT4|INT8|NVFP4\S*|AWQ|GPTQ|ExecuTorch|MLX|ONNX|\d?bit|assistant|dspark|vllm)\b", re.I)
        fresh = sorted((m for a in R for m in a if m["t"] > since and not variant.search(m["n"]) and (m["likes"] >= 50 and m["k"] or m["likes"] >= 5 and m["k"] in TALKS)), key=lambda m: m["t"], reverse=True)
        labs, per = [], {}
        for m in fresh:
            per[m["by"]] = per.get(m["by"], 0) + 1
            if per[m["by"]] <= 3:
                labs.append(m)
        talk = sorted((t for a in T for t in a), key=lambda t: (-t["r"], t["t"]))[:12]
        return {"at": now.strftime("%Y-%m-%dT%H:%MZ"), "forums": [f for f in F if f], "experts": [e for e in E if e], "trending": trend,
                "labs": labs[:24] or old.get("labs", []), "threads": talk or old.get("threads", [])}
