# CPENT Helper — asystent AI w terminalu

Terminalowy asystent AI dla uczestników szkolenia **CPENT** (Certified Penetration Testing
Professional). Działa na maszynie **Parrot / Kali / dowolnym Linuksie**, prowadzi Cię przez
laboratoria krok po kroku — a jeśli chcesz, robi kroki **za Ciebie**. Ten sam tool masz też
w trybie **egzaminacyjnym**, żeby użyć go na własnym egzaminie.

> **Twoje klucze, Twoja władza.** Przy pierwszym uruchomieniu wklejasz **własny** klucz API
> (GLM z.ai i/lub DeepSeek). Klucze zostają **tylko lokalnie** na Twojej maszynie
> (`~/.cpent-*/keys.json`, prawa `600`) i idą prosto do modelu — nic nie przechodzi przez
> żaden pośredni serwer.

![Pierwsze uruchomienie](docs/img/launch.png)

---

## Dwa tryby

| | `cpent-assistant` — **kurs** | `cpent-exam` — **egzamin** |
|---|---|---|
| Po co | nauka i laby CPENT | Twój własny egzamin / autoryzowane zlecenie |
| Treść labów | tak (`get_lab`, moduły 03–14) — opcjonalnie po loginie ze strony | nie (samodzielny) |
| Strona cpent.chlebicki.art | opcjonalna | niepotrzebna |
| Styl | pełne wsparcie krok po kroku | asystent pentestera, pełna swoboda |
| Katalog pracy | `~/.cpent-assistant/workspace` | `~/.cpent-exam/workspace` |

Oba mają **pełny dostęp do narzędzi** i **żadnych sztucznych blokad** — jeśli poprosisz,
agent sam wykona rozpoznanie, odpali narzędzie, napisze i uruchomi exploit, zbierze dowody
i przygotuje raport. To Twój egzamin i Twoje podejście.

---

## Instalacja

**Tryb kursowy:**
```bash
curl -fsSL https://cpent.chlebicki.art/install.sh | bash
cpent-assistant
```

**Tryb egzaminacyjny:**
```bash
curl -fsSL https://cpent.chlebicki.art/exam-install.sh | bash
cpent-exam
```

Instalator sam dociąga brakujące zależności (`tmux`, `python3`, `curl`, `tree`, `xclip`)
i tworzy skróty w `~/.local/bin`. Zależności kodu: **tylko biblioteka standardowa Pythona 3**
— żadnego `pip`.

Alternatywnie, prosto z tego repo (bez strony):
```bash
curl -fsSL https://raw.githubusercontent.com/Artur12555/cpent_helper_for_students/main/exam-install.sh | bash
```

---

## Jak wygląda sesja

Narzędzie uruchamia się w **tmux**: po lewej rozmowa z agentem, po prawej **podgląd plików**,
które agent tworzy w swoim katalogu roboczym. Zamknięcie okna **nie** kończy sesji — stan
trzyma tmux, a ponowne `cpent-assistant` po prostu Cię podłącza z powrotem.

![Sesja — agent + pliki](docs/img/chat.png)

### Komendy

Wpisz je w dowolnym momencie w polu `Ty>`:

![Komendy](docs/img/options.png)

| Komenda | Działanie |
|---|---|
| `/model` | przełącz model (GLM 5.3 ↔ DeepSeek) |
| `/key` | zmień / dodaj klucze API |
| `/site` | (kurs) połącz się ze stroną po treść labów |
| `/lang pl\|en` | język asystenta |
| `/reset` | wyczyść historię rozmowy |
| `/help` | ściąga komend |
| `/exit` | wyjście |

---

## Tryb egzaminacyjny

Bez strony, bez labów — czysty asystent pentestera. Opisujesz cel, a agent prowadzi (lub
realizuje) pełną metodykę: **rozpoznanie → enumeracja → eksploatacja → eskalacja / lateral
movement → dowody i raport**.

![Tryb egzaminacyjny](docs/img/exam.png)

---

## Narzędzia agenta

- **run_command** — dowolna komenda powłoki w Twoim środowisku (recon, enumeracja, exploit, tooling)
- **write_file / read_file / list_dir** — pliki w katalogu roboczym (notatki, skrypty, raport)
- **web_search / fetch_url** — szukanie w sieci (błędy, techniki, CVE, składnia narzędzi)
- **get_lab** — *(tylko tryb kursowy)* pobranie treści laboratorium CPENT (moduły 03–14)

Modele: **GLM 5.3** (z.ai, endpoint coding) oraz **DeepSeek** (`deepseek-chat`) — oba z
obsługą narzędzi (tool-calling). Wybierasz, który z Twoich kluczy wkleisz; możesz mieć oba
i przełączać się `/model`.

---

## Prywatność i bezpieczeństwo

- Klucze API trzymane **lokalnie** (`~/.cpent-*/keys.json`, `chmod 600`), nigdzie nie wysyłane poza wybrany model.
- Historia rozmowy i pliki — lokalnie w `~/.cpent-*/`.
- Narzędzie zakłada, że cele są **autoryzowane** (środowisko labowe, Twój egzamin lub Twoje
  zlecenie). Używaj go wyłącznie wobec systemów, do których masz zgodę.

---

## Pliki w repo

| Plik | Rola |
|---|---|
| `agent.py` | cały agent (stdlib Python 3), oba tryby przez `CPENT_MODE` |
| `run.sh` | launcher tmux — tryb kursowy |
| `exam-run.sh` | launcher tmux — tryb egzaminacyjny |
| `install.sh` | instalator trybu kursowego |
| `exam-install.sh` | instalator trybu egzaminacyjnego |

Uruchomienie bez launchera: `CPENT_MODE=exam python3 agent.py`.
