#!/usr/bin/env bash
# Instalator CPENT Lab Coach. Uruchom na maszynie Parrot:
#   curl -fsSL https://cpent.chlebicki.art/install.sh | bash
set -e
SITE="${CPENT_SITE:-https://cpent.chlebicki.art}"
DEST="$HOME/cpent-assistant"

echo
echo "  ==> Instalacja CPENT Lab Coach"
echo

# Zaleznosci (tylko jesli brakuje)
need=""
for p in tmux python3 curl; do command -v "$p" >/dev/null 2>&1 || need="$need $p"; done
command -v tree >/dev/null 2>&1 || need="$need tree"
command -v xclip >/dev/null 2>&1 || need="$need xclip"   # kopiowanie zaznaczenia do schowka
if [ -n "$need" ]; then
  echo "  Instaluje:$need"
  if command -v sudo >/dev/null 2>&1; then
    sudo apt-get update -y >/dev/null 2>&1 || true
    sudo apt-get install -y $need
  else
    apt-get update -y >/dev/null 2>&1 || true
    apt-get install -y $need
  fi
fi

echo "  Pobieram narzedzie z $SITE ..."
RAW="https://raw.githubusercontent.com/Artur12555/cpent_helper_for_students/main"
rm -rf "$DEST"; mkdir -p "$DEST"
if curl -fsSL "$SITE/cpent-assistant.tar.gz" -o /tmp/cpent-assistant.tar.gz 2>/dev/null; then
  tar -xzf /tmp/cpent-assistant.tar.gz -C "$DEST" --strip-components=1
else
  for f in agent.py run.sh exam-run.sh README.md; do curl -fsSL "$RAW/$f" -o "$DEST/$f"; done
fi
chmod +x "$DEST/run.sh" "$DEST/exam-run.sh" "$DEST/agent.py" 2>/dev/null || true

mkdir -p "$HOME/.local/bin"
ln -sf "$DEST/run.sh" "$HOME/.local/bin/cpent-assistant"
[ -f "$DEST/exam-run.sh" ] && ln -sf "$DEST/exam-run.sh" "$HOME/.local/bin/cpent-exam"
rm -f "$HOME/.local/bin/cpent-coach" 2>/dev/null || true

echo
echo "  Gotowe!"
echo "  Uruchom:   cpent-assistant        (tryb kursowy)   lub $DEST/run.sh"
echo "             cpent-exam             (tryb egzaminacyjny)"
echo "  Przy pierwszym uruchomieniu wklej swoj klucz API GLM (z.ai) i/lub DeepSeek."
echo "  Tresc labow (tryb kursowy) jest opcjonalna — mozesz polaczyc sie loginem ze strony."
echo
