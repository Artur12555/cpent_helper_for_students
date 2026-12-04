# CPENT AI — terminalowe narzędzie-agent

Samodzielny agent AI w terminalu dla uczestników szkolenia **CPENT**. Działa na **Parrot /
Kali / dowolnym Linuksie** i jest pomyślany tak, żebyś mógł go użyć również **na własnym
egzaminie**. Jedna komenda: **`cpent-exam`**.

> **Twoje klucze, Twoja władza.** Żadnego logowania, żadnej strony, żadnego konta. Przy
> pierwszym uruchomieniu wklejasz **własny** klucz API (GLM z.ai i/lub DeepSeek). Klucze
> zostają **tylko lokalnie** (`~/.cpent-exam/keys.json`, prawa `600`) i idą prosto do modelu —
> nic nie przechodzi przez żaden pośredni serwer.

![Pierwsze uruchomienie](docs/img/launch.png)

---

## Instalacja

```bash
curl -fsSL https://cpent.chlebicki.art/exam-install.sh | bash
cpent-exam
```

Albo prosto z tego repo:
```bash
curl -fsSL https://raw.githubusercontent.com/Artur12555/cpent_helper_for_students/main/exam-install.sh | bash
```

Instalator sam dociąga brakujące zależności (`tmux`, `python3`, `curl`, `tree`, `xclip`)
i tworzy skrót `cpent-exam` w `~/.local/bin`. Zależności kodu: **tylko biblioteka
standardowa Pythona 3** — żadnego `pip`.

---

## Jak wygląda sesja

Narzędzie startuje w **tmux**: po lewej rozmowa z agentem, po prawej **podgląd plików**,
które agent tworzy w swoim katalogu roboczym. Zamknięcie okna **nie** kończy sesji — stan
trzyma tmux, a ponowne `cpent-exam` po prostu podłącza Cię z powrotem.

![Sesja — agent + pliki](docs/img/session.png)

To **zwykłe narzędzie-agent** — jak go użyjesz, to Twoja sprawa. Poprosisz o podpowiedź —
dostaniesz podpowiedź. Poprosisz, żeby zrobił coś za Ciebie (odpalił skan, napisał i
uruchomił exploit, zebrał dowody, złożył raport) — zrobi. Żadnych sztucznych blokad.

### Komendy

![Komendy](docs/img/options.png)

| Komenda | Działanie |
|---|---|
| `/model` | przełącz model (gdy masz oba klucze: GLM 5.3 ↔ DeepSeek) |
| `/key` | zmień / dodaj klucze API |
| `/lang pl\|en` | język |
| `/reset` | wyczyść historię rozmowy |
| `/help` | ściąga komend |
| `/exit` | wyjście |

---

## Narzędzia agenta

- **run_command** — dowolna komenda powłoki w Twoim środowisku (recon, enumeracja, exploit, tooling)
- **write_file / read_file / list_dir** — pliki w katalogu roboczym (notatki, skrypty, raport)
- **web_search / fetch_url** — szukanie w sieci (błędy, techniki, CVE, składnia narzędzi)

Modele: **GLM 5.3** (z.ai, endpoint coding) oraz **DeepSeek** (`deepseek-chat`) — oba z
obsługą narzędzi (tool-calling). Podajesz jeden klucz albo oba; przy obu przełączasz `/model`.

---

## Prywatność i bezpieczeństwo

- Klucze API trzymane **lokalnie** (`~/.cpent-exam/keys.json`, `chmod 600`), nigdzie nie wysyłane poza wybrany model.
- Historia rozmowy i pliki — lokalnie w `~/.cpent-exam/`.
- Zakładaj, że cele są **autoryzowane** (Twoje środowisko, egzamin lub zlecenie). Używaj
  narzędzia wyłącznie wobec systemów, do których masz zgodę.

---

## Pliki w repo

| Plik | Rola |
|---|---|
| `agent.py` | cały agent (stdlib Python 3) |
| `exam-run.sh` | launcher tmux (`cpent-exam`) |
| `exam-install.sh` | instalator |

Uruchomienie bez launchera: `python3 agent.py`.
