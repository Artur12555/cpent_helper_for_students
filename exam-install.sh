#!/usr/bin/env bash
# Instalator CPENT Exam Assistant — samodzielny asystent na wlasny egzamin.
# Uruchom na dowolnej maszynie (Parrot/Kali/Linux):
#   curl -fsSL https://cpent.chlebicki.art/exam-install.sh | bash
# Albo z GitHuba:
#   curl -fsSL https://raw.githubusercontent.com/Artur12555/cpent_helper_for_students/main/exam-install.sh | bash
set -e
SITE="${CPENT_SITE:-https://cpent.chlebicki.art}"
RAW="https://raw.githubusercontent.com/Artur12555/cpent_helper_for_students/main"
DEST="$HOME/cpent-exam"

echo
echo "  ==> Instalacja CPENT Exam Assistant"
echo

need=""
for p in tmux python3 curl; do command -v "$p" >/dev/null 2>&1 || need="$need $p"; done
command -v tree >/dev/null 2>&1 || need="$need tree"
command -v xclip >/dev/null 2>&1 || need="$need xclip"
if [ -n "$need" ]; then
  echo "  Instaluje:$need"
  if command -v sudo >/dev/null 2>&1; then
    sudo apt-get update -y >/dev/null 2>&1 || true; sudo apt-get install -y $need
  else
    apt-get update -y >/dev/null 2>&1 || true; apt-get install -y $need
  fi
fi

echo "  Pobieram narzedzie ..."
rm -rf "$DEST"; mkdir -p "$DEST"
# Preferuj paczke z serwisu; fallback na pojedyncze pliki z GitHuba.
if curl -fsSL "$SITE/cpent-assistant.tar.gz" -o /tmp/cpent-exam.tar.gz 2>/dev/null; then
  tar -xzf /tmp/cpent-exam.tar.gz -C "$DEST" --strip-components=1
else
  for f in agent.py exam-run.sh README.md; do
    curl -fsSL "$RAW/$f" -o "$DEST/$f"
  done
fi
chmod +x "$DEST/exam-run.sh" "$DEST/agent.py" 2>/dev/null || true

mkdir -p "$HOME/.local/bin"
ln -sf "$DEST/exam-run.sh" "$HOME/.local/bin/cpent-exam"

echo
echo "  Gotowe!"
echo "  Uruchom:   cpent-exam        (lub $DEST/exam-run.sh)"
echo "  Przy pierwszym uruchomieniu wklej swoj klucz API GLM (z.ai) i/lub DeepSeek."
echo
