"""Plain word rules: is a headline about AI, and which topic does it belong to?

No AI model is involved, so this costs nothing and gives the same answer every time.
"""
import re

ABOUT_AI = re.compile(
    r"\b(A\.?I\.?|artificial intelligence|agentic|ChatGPT|OpenAI|Anthropic|Claude|Gemini|Nvidia|DeepSeek|Mistral|Perplexity|xAI|Grok"
    r"|chatbots?|deepfakes?|LLMs?|machine learning|humanoids?|semiconductors?|data cent(?:er|re)s?|chipmakers?|AMD|TSMC|KI|K\.?I\.?-\w+|IA"
    r"|inteligência artificial|inteligencia artificial|Künstliche Intelligenz|centros de datos|Kimi|Copilot|Qwen|Hugging Face|superintelligence|AGI)\b"
)
# Offers, podcasts, round-ups, columns and seasonal pieces are not news. This is the first barrier; reader.py is the second.
NOT_NEWS = re.compile(
    r"heise-Angebot|podcast|Sonderheft|KI-Update|LLMs im Browser|deep dives|The Download:|Jahresrückblick|KI-Expertin|horoscope"
    r"|\bdeals?: |% off\b|gift guide|sponsored|Morning Briefing|^(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag):"
    r"|^(?:editorial|opinion|op-ed|column|comment|analysis|letters?|notes from [\w ]+|quiz|watch|video|in pictures|photos)\s*[:|]"
    r"|year in review|^year of the|best of 20\d\d|most.read|am liebsten gelesen|retrospectiva|lo mejor de 20\d\d|es líder en consultas"
    r"|season.s greetings|\bSanta\b|christmas (?:decor|tree|card|gift)|tech the halls|crossword|recipe|webinar|register now|save the date", re.I
)

# topic: (weight, words). The highest total wins; ties go to the topic listed first.
TOPICS = {
    "cyber": [(4, r"hack|cyber|ransomware|malware|deepfake|phishing|scams?\b|\bvulnerabilit|zero.day|data breach|breach(?:ed|es)?\b|exploit|malicious|encrypt|Angriff|Lücke|Datenleck|golpe|estafa|ciberataque|autoataque|hacker|invadir|invas[ãa]o|cibern[ée]tic|ataques? a|roubar dados|Cyberangriff"),
              (2, r"security flaw|flaws?\b|attack|spy|secrets|fraud|botnet|password|patch(?:es|ed)?\b|security (?:oversight|crisis)|ServiceNow|Ivanti|Palo Alto")],
    "research": [(4, r"safety case|own goals|rogue|misalign|alignment|cheat(?:s|ed|ing)? (?:safety|on)|caught cheating|hid(?:ing)? evidence|consciousness|superintelligen|red.team|safeguards?|wedding|runaway|guardrails|self.improving|next self|unusual behaviou?r|ungewöhnliche|own (?:existence|nightmares|objectives)|objetivos próprios|casamento|run wild|humanity|frontier pacing|AI pause"),
                 (3, r"safety|researchers?|study (?:finds|says)|\bstudy\b|scientists?|conjecture|conjetura|theorem|breakthrough|existential|independent (?:assessment|test)|experiment|outside testers|estudo|estudio|Studie|Forscher|surveillance|hypothes|AI agents? (?:now|run|hid|were|could)|controlar agentes|controles d[ae] |filters out|pesquisador|race is|future of (?:work|the AI)|reckoning|midterms|training data|agents run the show"),
                 (2, r"evaluat|benchmark|risks?\b|warns?\b|pause\b|METR|Epoch")],
    "policy": [(4, r"export (?:controls?|ban|curbs)|chip (?:exports?|curbs|bill)|\blaws?\b|\blei\b|\bley\b|legislat|regulat|regul|Verbot|\bbans?\b|Senat|Congress|parliament|lower house|executive order|marco legal|C[âa]mara|Senado|restric(?:ciones|tions?) .{0,20}(?:chips|export)|restrições|exportação|ag[êe]ncia|agencia|federal (?:AI )?agency|chip (?:industry|bill)|antitrust|competition (?:authority|regulator|watchdog)|watchdog|lawsuit|sues?\b|court|judge|task force"),
               (3, r"government|minister|ministry|president|Trump|White House|\bEU\b|European Commission|federal agency|policy|national security|sovereign|election|treaty|countermeasures|geopolit|Behörde|governo|gobierno|strategy|consultation|framework|mira dos EUA|Washington|China deal|trade truce"),
               (1, r"rules?\b|restrict|limits?\b")],
    "money": [(4, r"\bIPO\b|valuation|funding|raises? \$|invest(?:s|ed|ing|ment|ors?)?\b|merger|acqui(?:re|sition)|shares?\b|stocks?\b|shareholders?|credit rating|downgrad|earnings|revenue|profit|billionaires?|Wall Street|ações|nota rebaixada|credores|acciones|perd[óo]n|Aktie|Provision|lenders?|bond|to charge|salar(?:y|ies)|subsid|tax breaks|growth amid|crisis team|commit \$|retail trading|let you down|commodity"),
              (2, r"\$\s?\d|\bbln\b|billion|trillion|market\b|pricing|price|charge|sentiment|deals?\b|tax|bubble|economy|CEO")],
    "compute": [(4, r"data cent(?:er|re)|Rechenzentr|centros? de dados|centros? de datos|gigafactory|semiconductor|chipmak|\bchips?\b|\bGPUs?\b|\bEUV\b|foundry|TSMC|SK hynix|Rubin\b|supercomput"),
                (2, r"Nvidia|\bAMD\b|\bIntel\b|Huawei|power grid|electricity|megawatt|gigawatt|energy|emissions|infrastructure")],
    "models": [(5, r"open.weights?|open.source (?:model|AI)|new (?:AI |frontier |flagship )?models?|frontier models?|(?:launch|releas|introduc|unveil|announc|debut)\w* .{0,40}?\b(?:models?|GPT|Claude|Opus|Sonnet|Gemini|Qwen|Llama|Mistral|Kimi|Grok|DeepSeek|Nemotron|Muse)\b"),
               (3, r"GPT-?\d|\bOpus\b|\bSonnet\b|\bHaiku\b|Kimi|Qwen|Nemotron|Llama\b|Gemini \d|Grok \d|MiniMax|DeepSeek|Mistral \d|GPT-[A-Z]|model access|experimental models|unreleased|OpenAI Voyager|tailor models|\bneue[sn]? .{0,12}Modell"),
               (1, r"\bmodels?\b|Modelle?\b|modelos?\b")],
    "tools": [(4, r"\btoys?\b|brinquedo|juguete|glasses|smart ?home|wearable|pendant|\bapp\b|\bapps\b|assistants?\b|Alexa|Siri|Copilot|browser|gadget|smartphone|iPhone|Pixel|how to|features?\b|tested|hands-on|review|voice|Muse Network|AI agent has|try these|Greetings|traditions|tradiciones|third-party AI"),
              (2, r"ChatGPT|Gemini|plugin|extension|update|tool\b|tools\b|chatbots?")],
    "adoption": [(4, r"jobs?\b|workers?|workplace|hiring|layoffs?|laid off|students?|schools?|teachers?|universit|exam|classroom|hospital|doctors?|patients?|publishers?|artists?|musicians?|Hollywood|actors?|farm|children|kids|parents|families|famil|office|employees?|boss|empleo|emprego"),
                 (2, r"users?|people|companies|customers?|shoppers?|adopt|culture|games?|film|internet|misinformation|slop|society|religio|church")],
}
_RULES = {t: [(w, re.compile(p, re.I)) for w, p in rules] for t, rules in TOPICS.items()}


def about_ai(title):
    return bool(ABOUT_AI.search(title)) and not NOT_NEWS.search(title)


# Unmistakable words only: one of these in a description means the story may be about AI even if its headline does not say so.
STRONG = re.compile(r"\b(artificial intelligence|A\.?I\.?|OpenAI|ChatGPT|Anthropic|DeepSeek|xAI|chatbots?|deepfakes?|LLMs?|Nvidia|Sam Altman|inteligencia artificial|inteligência artificial|Künstliche Intelligenz|KI)\b")


def maybe_ai(title, about):
    return len(STRONG.findall(about[:400])) >= 1 and not NOT_NEWS.search(title)


def topic(title):
    totals = {t: sum(w * len(set(m.group(0).lower() for m in p.finditer(title))) for w, p in rules) for t, rules in _RULES.items()}
    best = max(totals, key=totals.get)
    return best if totals[best] else "adoption"
