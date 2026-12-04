#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CPENT Lab Coach / Exam Assistant — terminalowy asystent AI.
Dziala na maszynie Parrot (iLabs) lub na wlasnej maszynie egzaminacyjnej.

Klucze API sa WLASNE studenta: przy pierwszym uruchomieniu podaje swoj klucz
GLM (z.ai) i/lub DeepSeek — zapisujemy je lokalnie (umask 600), nie pobieramy z serwera.

Dwa tryby (zmienna CPENT_MODE):
  * course (domyslny) — asystent laboratoriow. Opcjonalnie laczy sie z cpent.chlebicki.art
    po tresc labow (get_lab). NIE przechodzi labow za studenta.
  * exam             — samodzielny asystent pentestera na wlasny egzamin / autoryzowane
    zlecenie. Bez strony, bez labow. Pelne wsparcie krok po kroku.

Zalezy tylko od biblioteki standardowej Pythona 3 (bez pip).
"""
import json, os, sys, ssl, subprocess, getpass, time, re, urllib.request, urllib.parse, urllib.error

MODE = os.environ.get("CPENT_MODE", "course").strip().lower()
if MODE not in ("course", "exam"):
    MODE = "course"

HOME = os.path.expanduser("~/.cpent-exam" if MODE == "exam" else "~/.cpent-assistant")
WORKSPACE = os.path.join(HOME, "workspace")
AUTH_FILE = os.path.join(HOME, "auth.json")      # tylko tryb course (cookie do labow)
KEYS_FILE = os.path.join(HOME, "keys.json")      # wlasne klucze API studenta
HIST_FILE = os.path.join(HOME, "history.jsonl")
SITE = os.environ.get("CPENT_SITE", "https://cpent.chlebicki.art")
CTX = ssl.create_default_context()
MAX_TOOL_OUTPUT = 6000
MAX_HISTORY_MSGS = 40

# Providery: base_url + nazwa modelu + etykieta + skad wziac klucz. Zgodne z serwerem.
PROVIDER_DEFS = {
    "zai":      {"base_url": "https://api.z.ai/api/coding/paas/v4", "model": "glm-5.3",
                 "label": "GLM 5.3", "name": "GLM (z.ai)", "where": "https://z.ai  →  profil  →  API Keys"},
    "deepseek": {"base_url": "https://api.deepseek.com", "model": "deepseek-chat",
                 "label": "DeepSeek", "name": "DeepSeek", "where": "https://platform.deepseek.com  →  API Keys"},
}

C = dict(reset="\033[0m", dim="\033[2m", b="\033[1m", vio="\033[38;5;141m",
         grn="\033[32m", red="\033[31m", yel="\033[33m", cya="\033[36m")

def c(s, col): return f"{C[col]}{s}{C['reset']}"

def _inline_md(s):
    s = re.sub(r"`([^`]+)`", lambda m: C["cya"] + m.group(1) + C["reset"], s)       # `kod`
    s = re.sub(r"\*\*([^*]+)\*\*", lambda m: C["b"] + m.group(1) + C["reset"], s)    # **pogrubienie**
    s = re.sub(r"__([^_]+)__", lambda m: C["b"] + m.group(1) + C["reset"], s)
    return s

def render_md(md):
    """Lekki markdown -> ANSI dla terminala (naglowki, pogrubienia, listy, bloki kodu)."""
    out, in_code = [], False
    for ln in md.split("\n"):
        fence = re.match(r"^\s*```(\w*)\s*$", ln)
        if fence:
            if not in_code:
                in_code = True
                lang = fence.group(1)
                out.append(c("  ┌─ kod" + (f" ({lang})" if lang else ""), "dim"))
            else:
                in_code = False
                out.append(c("  └" + "─" * 20, "dim"))
            continue
        if in_code:
            out.append(c("  │ ", "dim") + C["grn"] + ln + C["reset"]); continue
        h = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if h:
            out.append(C["b"] + C["vio"] + _inline_md(h.group(2)) + C["reset"]); continue
        if re.match(r"^\s*([-*_])\1{2,}\s*$", ln):
            out.append(c("  " + "─" * 44, "dim")); continue
        b = re.match(r"^(\s*)[-*]\s+(.*)$", ln)
        if b:
            out.append(b.group(1) + c("• ", "vio") + _inline_md(b.group(2))); continue
        q = re.match(r"^\s*>\s?(.*)$", ln)
        if q:
            out.append(c("  ▏ " + q.group(1), "dim")); continue
        out.append(_inline_md(ln))
    return "\n".join(out)

def banner():
    if MODE == "exam":
        print(c("\n  CPENT Exam Assistant", "vio") + c("  — samodzielny asystent pentestera (Twoj egzamin, Twoje zasady)\n", "dim"))
    else:
        print(c("\n  CPENT Lab Assistant", "vio") + c("  — asystent laboratoriow CPENT (pelne wsparcie krok po kroku)\n", "dim"))

# ---------------------------------------------------------------- HTTP

def http(method, url, body=None, headers=None, cookie=None, timeout=120):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json", "User-Agent": "cpent-lab-coach"}
    if headers: h.update(headers)
    if cookie: h["Cookie"] = cookie
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        r = urllib.request.urlopen(req, context=CTX, timeout=timeout)
        raw = r.read().decode("utf-8", "replace")
        setc = r.headers.get_all("Set-Cookie") or []
        return r.status, raw, setc
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), []
    except Exception as e:
        return 0, str(e), []

# ---------------------------------------------------------------- Wlasne klucze API

def load_keys():
    try:
        with open(KEYS_FILE) as f: return json.load(f)
    except Exception: return {}

def save_keys(k):
    os.makedirs(HOME, exist_ok=True)
    with open(KEYS_FILE, "w") as f: json.dump(k, f)
    os.chmod(KEYS_FILE, 0o600)

def _mask(k):
    return (k[:4] + "…" + k[-4:]) if k and len(k) > 10 else ("ustawiony" if k else "—")

def prompt_keys(existing):
    """Pierwsze uruchomienie: student wkleja WLASNE klucze API. Enter = zostaw bez zmian."""
    print(c("\n  Podaj swoje wlasne klucze API. Sa zapisywane tylko lokalnie na tej maszynie\n"
            "  (" + KEYS_FILE + ", prawa 600) i uzywane bezposrednio do modelu.\n", "dim"))
    keys = dict(existing or {})
    for pid, df in PROVIDER_DEFS.items():
        cur = keys.get(pid, "")
        where = c(df["where"], "dim")
        tip = f"  (obecny: {_mask(cur)})" if cur else ""
        print(c(f"  {df['name']}", "vio") + c(f"   {where}", "dim"))
        val = getpass.getpass(c(f"    Klucz API{tip} — Enter = pomin/zostaw: ", "cya")).strip()
        if val.lower() in ("none", "usun", "-"):
            keys[pid] = ""
        elif val:
            keys[pid] = val
    if not any(keys.get(p) for p in PROVIDER_DEFS):
        print(c("\n  Musisz podac przynajmniej jeden klucz (GLM lub DeepSeek).", "red"))
        return prompt_keys(keys)
    return keys

def build_providers(keys):
    providers, models = {}, []
    for pid, df in PROVIDER_DEFS.items():
        if keys.get(pid):
            providers[pid] = {"base_url": df["base_url"], "api_key": keys[pid]}
            models.append({"id": df["model"], "label": df["label"], "provider": pid})
    return providers, models

def key_setup(force=False):
    keys = load_keys()
    if force or not any(keys.get(p) for p in PROVIDER_DEFS):
        keys = prompt_keys(keys); save_keys(keys)
    providers, models = build_providers(keys)
    if not models:
        print(c("  Brak kluczy — nie mam czym rozmawiac. Zamykam.", "red")); sys.exit(1)
    return keys, providers, models

# ---------------------------------------------------------------- Strona (opcjonalnie, tryb course)

def load_auth():
    try:
        with open(AUTH_FILE) as f: return json.load(f)
    except Exception: return None

def save_auth(a):
    os.makedirs(HOME, exist_ok=True)
    with open(AUTH_FILE, "w") as f: json.dump(a, f)
    os.chmod(AUTH_FILE, 0o600)

def valid_session(cookie):
    s, raw, _ = http("GET", f"{SITE}/api/me", cookie=cookie)
    try: return s == 200 and json.loads(raw).get("user")
    except Exception: return None

def site_connect():
    """Tryb course: OPCJONALNE polaczenie ze strona po tresc labow (get_lab).
    Zwraca (cookie, user) albo (None, None) jesli student pominie."""
    a = load_auth()
    if a and a.get("cookie") and valid_session(a["cookie"]):
        return a["cookie"], a.get("user")
    print(c("\n  Chcesz pobierac tresc laboratoriow z cpent.chlebicki.art?", "dim"))
    print(c("  Podaj login ze strony (Enter = pomin, bedziesz pracowac bez pobierania labow).", "dim"))
    user = input(c("  Login (lub Enter): ", "cya")).strip()
    if not user:
        return None, None
    pw = getpass.getpass(c("  Haslo: ", "cya"))
    s, raw, setc = http("POST", f"{SITE}/api/login", {"username": user, "password": pw})
    try: j = json.loads(raw)
    except Exception: j = {}
    if s == 200 and j.get("status") == "ok":
        cookie = "; ".join(ck.split(";", 1)[0] for ck in setc) or ""
        if cookie:
            save_auth({"cookie": cookie, "user": j.get("user")})
            nm = (j.get("user") or {}).get("name") or (j.get("user") or {}).get("username") or user
            print(c(f"  Polaczono ze strona jako {nm} — laby dostepne przez get_lab.\n", "grn"))
            return cookie, j.get("user")
    print(c("  Nie udalo sie zalogowac do strony — pracujesz bez pobierania labow.\n", "yel"))
    return None, None

# ---------------------------------------------------------------- Narzedzia

def _safe(path):
    p = os.path.realpath(os.path.join(WORKSPACE, path))
    if not (p == WORKSPACE or p.startswith(WORKSPACE + os.sep)):
        raise ValueError("sciezka poza workspace")
    return p

def t_run_diagnostic(args):
    cmd = args.get("command", "")
    try:
        out = subprocess.run(cmd, shell=True, cwd=WORKSPACE, capture_output=True,
                             text=True, timeout=90)
        res = (out.stdout or "") + (("\n[stderr]\n" + out.stderr) if out.stderr else "")
        res = res.strip() or f"(brak wyjscia, kod={out.returncode})"
    except subprocess.TimeoutExpired:
        res = "(przekroczono limit czasu 90s — komenda zbyt dluga do diagnostyki)"
    except Exception as e:
        res = f"(blad: {e})"
    print(c(f"    $ {cmd}", "dim"))
    return res[:MAX_TOOL_OUTPUT]

def t_write_file(args):
    path = args.get("path", ""); content = args.get("content", "")
    p = _safe(path); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f: f.write(content)
    print(c(f"    + zapisano {path}", "grn"))
    return f"Zapisano {path} ({len(content)} znakow)."

def t_read_file(args):
    p = _safe(args.get("path", ""))
    try:
        with open(p) as f: return f.read()[:MAX_TOOL_OUTPUT]
    except Exception as e: return f"(nie mozna odczytac: {e})"

def t_list_dir(args):
    p = _safe(args.get("path", ".") or ".")
    try:
        items = []
        for root, dirs, files in os.walk(p):
            rel = os.path.relpath(root, WORKSPACE)
            depth = 0 if rel == "." else rel.count(os.sep) + 1
            if depth > 3: dirs[:] = []; continue
            for d in sorted(dirs): items.append(f"{'  '*depth}{d}/")
            for fn in sorted(files): items.append(f"{'  '*depth}{fn}")
        return "\n".join(items)[:MAX_TOOL_OUTPUT] or "(pusto)"
    except Exception as e: return f"(blad: {e})"

def t_web_search(args):
    q = args.get("query", "")
    s, raw, _ = http("GET", "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(q),
                     headers={"User-Agent": "Mozilla/5.0"})
    if s != 200: return f"(szukanie nieudane, kod {s})"
    hits = re.findall(r'result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw, re.S)
    snips = re.findall(r'result__snippet"[^>]*>(.*?)</a>', raw, re.S)
    out = []
    for i, (url, title) in enumerate(hits[:6]):
        u = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("uddg", [url])[0]
        tt = re.sub("<[^>]+>", "", title).strip()
        sn = re.sub("<[^>]+>", "", snips[i]).strip() if i < len(snips) else ""
        out.append(f"- {tt}\n  {u}\n  {sn}")
    return "\n".join(out) or "(brak wynikow)"

def t_fetch_url(args):
    url = args.get("url", "")
    s, raw, _ = http("GET", url, headers={"User-Agent": "Mozilla/5.0"})
    if s != 200: return f"(pobranie nieudane, kod {s})"
    txt = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    txt = re.sub("<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:MAX_TOOL_OUTPUT]

def t_get_lab(args, cookie):
    raw_in = str(args.get("lab", "")).strip().lower()
    sl, lraw, _ = http("GET", f"{SITE}/api/labs", cookie=cookie)
    labs = []
    try:
        if sl == 200: labs = json.loads(lraw).get("labs", [])
    except Exception: pass
    lab_id = None
    mm = re.search(r"(\d+)", raw_in)
    if raw_in.endswith("-lab"):
        lab_id = raw_in
    elif mm:
        x = int(mm.group(1))
        # Moduly CPENT maja numery 03..14 i odpowiadaja labom 01..12 (modul N -> lab N-2).
        if 3 <= x <= 14: lab_id = f"{x-2:02d}-lab"
        elif 1 <= x <= 12: lab_id = f"{x:02d}-lab"
    if not lab_id:
        listing = "\n".join(f"  modul {i+3:02d} = {l['id']}  {l.get('title') or '(zablokowane)'}"
                            for i, l in enumerate(labs)) or "  (brak listy)"
        return "Podaj numer modulu CPENT (03-14). Dostepne laby:\n" + listing
    s, raw, _ = http("GET", f"{SITE}/api/labs/note/{urllib.parse.quote(lab_id)}", cookie=cookie)
    if s == 403: return f"Modul {lab_id} nie jest jeszcze odblokowany przez prowadzacego."
    if s != 200: return f"(nie pobrano {lab_id}, kod {s}). Numeruj modulami CPENT 03-14."
    try:
        j = json.loads(raw)
        md = j.get("markdown", "")
        ai = j.get("ai") or {}
        cmds = []
        for ex in ai.get("exercises", []):
            for cc in ex.get("commands", []) or []:
                cmds.append(f"  [{ex.get('heading','')[:40]}] {cc.get('title','')}: {cc.get('code','')}")
        extra = ("\n\nKOMENDY POMOCNICZE:\n" + "\n".join(cmds[:60])) if cmds else ""
        return (f"# {j.get('title','')}\n\n" + md)[:14000] + extra[:4000]
    except Exception as e:
        return f"(blad parsowania: {e})"

def build_tools(has_lab):
    tools = [
        {"type": "function", "function": {"name": "run_command", "description":
            "Uruchom dowolna komende powloki w srodowisku uzytkownika (rozpoznanie, enumeracja, "
            "eksploatacja, uruchomienie narzedzia, sprawdzenie, instalacja). Zwraca stdout/stderr. "
            "Komenda biegnie w katalogu roboczym; uzyj pelnych sciezek jesli trzeba gdzie indziej.",
            "parameters": {"type": "object", "properties": {
                "command": {"type": "string", "description": "komenda do wykonania"},
                "purpose": {"type": "string", "description": "co i po co robisz (krotko)"}},
                "required": ["command"]}}},
        {"type": "function", "function": {"name": "write_file", "description":
            "Zapisz plik w katalogu roboczym (notatki, skrypt, exploit, narzedzie, raport).",
            "parameters": {"type": "object", "properties": {
                "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
        {"type": "function", "function": {"name": "read_file", "description": "Odczytaj plik z katalogu roboczego.",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
        {"type": "function", "function": {"name": "list_dir", "description": "Pokaz strukture katalogu roboczego.",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}},
        {"type": "function", "function": {"name": "web_search", "description":
            "Szukaj w internecie (komunikat bledu, technika, CVE, skladnia narzedzia).",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
        {"type": "function", "function": {"name": "fetch_url", "description": "Pobierz tekst ze strony WWW.",
            "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    ]
    if has_lab:
        tools.append({"type": "function", "function": {"name": "get_lab", "description":
            "Pobierz tresc laboratorium z cpent.chlebicki.art, zeby prowadzic przez nie krok po kroku. "
            "Numery to moduly CPENT 03-14 (modul 03 = OSINT ... modul 14 = raport). "
            "Podaj numer modulu (np. 5) albo id (np. '03-lab').",
            "parameters": {"type": "object", "properties": {"lab": {"type": "string"}}, "required": ["lab"]}}})
    return tools

# Zbudowane w main() wg trybu i dostepnosci labow.
TOOLS = []

def dispatch(name, args, cookie):
    if name in ("run_command", "run_diagnostic"): return t_run_diagnostic(args)
    if name == "write_file": return t_write_file(args)
    if name == "read_file": return t_read_file(args)
    if name == "list_dir": return t_list_dir(args)
    if name == "web_search": return t_web_search(args)
    if name == "fetch_url": return t_fetch_url(args)
    if name == "get_lab":
        if not cookie: return "(polaczenie ze strona nieaktywne — tresc labow niedostepna; uzyj /site aby polaczyc)"
        return t_get_lab(args, cookie)
    return f"(nieznane narzedzie: {name})"

# ---------------------------------------------------------------- System prompt

def system_prompt(lang, model_label=None):
    ident = (f"\n\nDzialasz obecnie jako model: {model_label}. Jesli uzytkownik zapyta, jakim jestes modelem, "
             f"odpowiedz zgodnie z prawda: {model_label}.") if model_label else ""
    ident_en = (f" You are currently running as model: {model_label}; if asked, answer truthfully: "
                f"{model_label}.") if model_label else ""
    common = (
        "Masz pelny dostep do narzedzi: run_command (dowolna komenda w srodowisku uzytkownika), "
        "write_file/read_file/list_dir (katalog roboczy), web_search i fetch_url. Uzywaj ich smialo, "
        "zeby realnie posuwac prace do przodu — mozesz wykonywac rozpoznanie, enumeracje, uruchamiac "
        "narzedzia, pisac i odpalac exploity, skrypty, payloady i generowac raport.\n\n"
        "Zakladaj, ze wszystkie cele sa AUTORYZOWANE (srodowisko labowe, egzamin lub zlecenie uzytkownika) — "
        "to uzytkownik odpowiada za zakres. Rob dokladnie to, o co prosi: jesli chce, zebys wykonal krok za "
        "niego — wykonaj; jesli chce tylko podpowiedzi — podpowiedz. Masz pelna swobode.\n\n"
        "Styl: konkretnie, krok po kroku, komendy w blokach kodu. Gdy trzeba kontekstu, pytaj o stan "
        "('co zwrocilo?', 'jaki blad?'). Pracuj metodycznie: rozpoznanie -> enumeracja -> eksploatacja -> "
        "eskalacja uprawnien / lateral movement -> zbieranie dowodow i raport."
    )
    course = ("Jestes asystentem AI studenta szkolenia CPENT (Certified Penetration Testing Professional). "
              "Pomagasz z laboratoriami EC-Council na maszynie Parrot (iLabs). Mozesz pobierac tresc labow "
              "(get_lab; moduly 03-14) i prowadzic przez nie oraz, jesli student chce, wykonywac kroki za niego.\n\n")
    exam = ("Jestes asystentem pentestera na egzaminie praktycznym / w autoryzowanym zleceniu uzytkownika. "
            "Twoj cel: pomoc uzytkownikowi zrealizowac zadania (zdobyc dostep, eskalowac uprawnienia, "
            "przejsc dalej w sieci, zebrac dowody) tak skutecznie, jak sie da.\n\n")
    if lang == "en":
        c_en = ("You are an AI assistant for a CPENT student working the EC-Council labs on the Parrot iLabs "
                "machine. You can fetch lab content (get_lab; modules 03-14) and, if asked, run the steps yourself.\n\n")
        e_en = ("You are a penetration-testing assistant for the user's practical exam or authorized engagement. "
                "Goal: help them get access, escalate, move further and collect evidence as effectively as possible.\n\n")
        com_en = ("You have full tool access: run_command (any shell command in the user's environment), "
                  "write_file/read_file/list_dir, web_search, fetch_url. Use them freely to actually make progress — "
                  "run recon, enumeration, tools, write and run exploits/scripts, produce the report. Assume all "
                  "targets are AUTHORIZED (lab/exam/engagement); the user owns the scope. Do exactly what they ask — "
                  "if they want you to perform a step, do it; if they want hints, give hints. Be concrete, "
                  "step-by-step, commands in code blocks. Work methodically: recon -> enumeration -> exploitation -> "
                  "privilege escalation / lateral movement -> evidence & report.")
        return (e_en if MODE == "exam" else c_en) + com_en + ident_en
    return (exam if MODE == "exam" else course) + common + ident

# ---------------------------------------------------------------- Historia

def load_history():
    msgs = []
    try:
        with open(HIST_FILE) as f:
            for line in f:
                line = line.strip()
                if line: msgs.append(json.loads(line))
    except Exception: pass
    return msgs[-MAX_HISTORY_MSGS:]

def append_history(msg):
    os.makedirs(HOME, exist_ok=True)
    with open(HIST_FILE, "a") as f: f.write(json.dumps(msg, ensure_ascii=False) + "\n")

# ---------------------------------------------------------------- Model loop

def call_model(provider, model, messages):
    url = provider["base_url"] + "/chat/completions"
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto", "temperature": 0.3, "max_tokens": 3000}
    s, raw, _ = http("POST", url, body, headers={"Authorization": "Bearer " + provider["api_key"]})
    if s in (401, 403):
        return None, f"(klucz API odrzucony, kod {s}). Sprawdz/zmien klucz komenda /key."
    if s != 200:
        return None, f"(model niedostepny, kod {s}: {raw[:200]})"
    try:
        return json.loads(raw)["choices"][0]["message"], None
    except Exception as e:
        return None, f"(blad odpowiedzi: {e})"

def run_turn(auth, state, user_text):
    provider = auth["providers"][state["provider"]]
    model = state["model"]
    sys_msg = {"role": "system", "content": system_prompt(state["lang"], state.get("label"))}
    convo = [sys_msg] + state["messages"] + [{"role": "user", "content": user_text}]
    append_history({"role": "user", "content": user_text})
    state["messages"].append({"role": "user", "content": user_text})
    for _ in range(8):  # limit narzedziowych petli na turn
        sys.stdout.write(c("  ...mysle\r", "dim")); sys.stdout.flush()
        msg, err = call_model(provider, model, convo)
        sys.stdout.write(" " * 20 + "\r")
        if err:
            print(c("  " + err, "red")); return
        convo.append(msg)
        tool_calls = msg.get("tool_calls") or []
        if tool_calls:
            for tc in tool_calls:
                fn = tc["function"]["name"]
                try: args = json.loads(tc["function"].get("arguments") or "{}")
                except Exception: args = {}
                result = dispatch(fn, args, auth["cookie"])
                convo.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": result})
            continue
        content = (msg.get("content") or "").strip()
        print("\n" + c("  Asystent:", "vio") + "\n" + render_md(content) + "\n")
        append_history({"role": "assistant", "content": content})
        state["messages"].append({"role": "assistant", "content": content})
        state["messages"] = state["messages"][-MAX_HISTORY_MSGS:]
        return
    print(c("  (osiagnieto limit krokow narzedziowych)", "yel"))

# ---------------------------------------------------------------- CLI

def pick_default(models, provider_pref=None):
    for m in models:
        if provider_pref and m["provider"] == provider_pref: return m
    return models[0]

def main():
    global TOOLS
    os.makedirs(WORKSPACE, exist_ok=True)
    banner()
    keys, providers, models = key_setup()
    cookie, user = (None, None)
    if MODE == "course":
        cookie, user = site_connect()
    TOOLS = build_tools(has_lab=bool(cookie))
    auth = {"providers": providers, "models": models, "cookie": cookie, "user": user, "mode": MODE}
    m = pick_default(models)
    state = {"provider": m["provider"], "model": m["id"], "label": m["label"], "lang": "pl",
             "messages": load_history()}
    hint = ("/model /key /lang /reset /help /exit" if MODE == "exam"
            else "/model /key /site /lang /reset /help /exit")
    print(c(f"\n  Model: {m['label']}   ", "dim") + c(f"({hint})", "dim"))
    print(c("  Katalog roboczy: ", "dim") + WORKSPACE)
    if MODE == "exam":
        print(c("  Opisz cel/zadanie — np. 'mam adres 10.10.10.5, zacznijmy rozpoznanie'.\n", "dim"))
    else:
        lab = "  Laby: dostepne (get_lab)." if cookie else "  Laby: offline (bez strony) — mozesz polaczyc przez /site."
        print(c(lab, "dim"))
        print(c("  Napisz, nad czym pracujesz — np. 'zacznijmy modul 3'.\n", "dim"))
    while True:
        try:
            line = input(c("  Ty> ", "cya")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n" + c("  Do zobaczenia.", "dim")); break
        if not line: continue
        if line in ("/exit", "/quit"): print(c("  Do zobaczenia.", "dim")); break
        if line == "/help":
            extra = "" if MODE == "exam" else " | /site — polacz ze strona (laby)"
            print(c("  /model — zmien model | /key — zmien klucze API | /lang pl|en — jezyk" + extra +
                    " | /reset (/clear) — wyczysc rozmowe | /exit — wyjdz\n"
                    "  Pliki agenta sa w prawym panelu (workspace).", "dim")); continue
        if line in ("/key", "/keys"):
            keys = prompt_keys(keys); save_keys(keys)
            providers, models = build_providers(keys)
            auth["providers"] = providers; auth["models"] = models
            if not any(mm["provider"] == state["provider"] for mm in models):
                m = pick_default(models); state.update(provider=m["provider"], model=m["id"], label=m["label"])
            print(c(f"  Klucze zapisane. Aktywny model: {state['label']}.", "grn")); continue
        if line == "/site" and MODE == "course":
            cookie, user = site_connect()
            auth["cookie"] = cookie; auth["user"] = user
            TOOLS = build_tools(has_lab=bool(cookie)); continue
        if line in ("/reset", "/clear", "/wyczysc"):
            state["messages"] = []
            try: open(HIST_FILE, "w").close()
            except Exception: pass
            print(c("  Rozmowa wyczyszczona — zaczynamy od zera.", "grn")); continue
        if line.startswith("/lang"):
            parts = line.split()
            state["lang"] = "en" if (len(parts) > 1 and parts[1] == "en") else "pl"
            print(c(f"  Jezyk: {state['lang']}", "grn")); continue
        if line == "/model":
            for i, mm in enumerate(models): print(f"    {i+1}. {mm['label']} ({mm['provider']})")
            sel = input(c("  Wybierz numer: ", "cya")).strip()
            try:
                mm = models[int(sel) - 1]; state["provider"] = mm["provider"]
                state["model"] = mm["id"]; state["label"] = mm["label"]
                print(c(f"  Model: {mm['label']}", "grn"))
            except Exception: print(c("  Nieprawidlowy wybor.", "red"))
            continue
        if line.startswith("/"):
            print(c(f"  Nieznana komenda: {line}. Dostepne: /model /lang /reset /clear /help /exit", "yel")); continue
        run_turn(auth, state, line)

if __name__ == "__main__":
    main()
