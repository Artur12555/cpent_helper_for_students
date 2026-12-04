# CPENT AI

Samodzielne narzędzie AI w terminalu dla uczestników szkolenia CPENT. Działa na Parrocie,
Kali i każdym innym Linuksie. Zrobiłem je tak, żeby dało się go użyć także na własnym
egzaminie. Jest jedna komenda: `cpent-exam`.

> Twoje klucze, Twoja władza. Nie ma logowania ani żadnej strony. Przy pierwszym uruchomieniu
> wklejasz własny klucz API do GLM (z.ai) albo do DeepSeeka, albo oba. Klucze zostają tylko na
> Twojej maszynie, w pliku `~/.cpent-exam/keys.json` z prawami `600`, i idą prosto do modelu.
> Nic nie przechodzi przez żaden pośredni serwer.

![Pierwsze uruchomienie](docs/img/launch.png)

## Instalacja

```bash
curl -fsSL https://cpent.chlebicki.art/exam-install.sh | bash
cpent-exam
```

Możesz też pobrać prosto z tego repo:

```bash
curl -fsSL https://raw.githubusercontent.com/Artur12555/cpent_helper_for_students/main/exam-install.sh | bash
```

Instalator sam dociąga to, czego brakuje (tmux, python3, curl, tree, xclip) i tworzy skrót
`cpent-exam` w `~/.local/bin`. Kod potrzebuje tylko standardowej biblioteki Pythona 3. Żadnego
pipa.

## Jak wygląda sesja

Narzędzie startuje w tmux. Po lewej rozmawiasz z agentem, po prawej widzisz pliki, które agent
tworzy w swoim katalogu roboczym. Zamknięcie okna nie kończy sesji. Stan trzyma tmux, a kolejne
`cpent-exam` po prostu podłącza Cię z powrotem.

![Sesja](docs/img/session.png)

To zwykłe narzędzie. Jak go użyjesz, to już Twoja sprawa. Poprosisz o podpowiedź, dostaniesz
podpowiedź. Poprosisz, żeby zrobił coś za Ciebie, czyli odpalił skan, napisał i uruchomił
exploita, zebrał dowody albo złożył raport, to zrobi. Nie ma żadnych sztucznych blokad.

### Komendy

![Komendy](docs/img/options.png)

| Komenda | Co robi |
|---|---|
| `/model` | zmienia model, kiedy masz oba klucze (GLM 5.3 albo DeepSeek) |
| `/key` | zmienia lub dodaje klucze API |
| `/lang pl\|en` | ustawia język |
| `/reset` | czyści historię rozmowy |
| `/help` | pokazuje ściągę komend |
| `/exit` | wychodzi |

## Narzędzia agenta

- `run_command`. Dowolna komenda powłoki w Twoim środowisku. Rozpoznanie, enumeracja, exploit, uruchomienie narzędzia.
- `write_file`, `read_file`, `list_dir`. Pliki w katalogu roboczym. Notatki, skrypty, raport.
- `web_search`, `fetch_url`. Szukanie w sieci. Błędy, techniki, CVE, składnia narzędzi.

Modele to GLM 5.3 (z.ai, endpoint coding) oraz DeepSeek (`deepseek-chat`). Oba obsługują
wywoływanie narzędzi. Podajesz jeden klucz albo oba. Kiedy masz oba, przełączasz je komendą
`/model`.

## Prywatność i bezpieczeństwo

- Klucze API leżą lokalnie w `~/.cpent-exam/keys.json` z prawami `600` i nigdzie nie wychodzą poza wybrany model.
- Historia rozmowy i pliki też są lokalnie, w `~/.cpent-exam`.
- Zakładaj, że cele są autoryzowane. Twoje środowisko, egzamin albo zlecenie. Używaj narzędzia tylko wobec systemów, na które masz zgodę.

## Pliki w repo

| Plik | Do czego |
|---|---|
| `agent.py` | cały agent, Python 3 na samej bibliotece standardowej |
| `exam-run.sh` | launcher tmux, czyli komenda `cpent-exam` |
| `exam-install.sh` | instalator |

Uruchomienie bez launchera: `python3 agent.py`.
