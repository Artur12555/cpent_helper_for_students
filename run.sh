#!/usr/bin/env bash
# Uruchamia CPENT Lab Coach w sesji tmux: po lewej agent, po prawej podglad plikow.
# Zamkniecie okna NIE konczy sesji — tmux trzyma stan; ponowne uruchomienie przywraca.
set -e
SESSION="cpent"
# Rozwiaz symlink (cpent-coach w ~/.local/bin wskazuje na ten plik), by znalezc agent.py.
SELF="$(readlink -f "$0" 2>/dev/null || echo "$0")"
DIR="$(cd "$(dirname "$SELF")" && pwd)"
WS="$HOME/.cpent-assistant/workspace"
mkdir -p "$WS"

# Juz dziala? Podlacz sie (nic nie ginie).
if tmux has-session -t "$SESSION" 2>/dev/null; then
  exec tmux attach -t "$SESSION"
fi

if command -v tree >/dev/null 2>&1; then
  FILECMD="while true; do clear; printf '\033[1;35m  PLIKI AGENTA (workspace)\033[0m\n\n'; tree -a -L 3 --dirsfirst \"$WS\" 2>/dev/null; sleep 2; done"
else
  FILECMD="while true; do clear; printf '\033[1;35m  PLIKI AGENTA (workspace)\033[0m\n\n'; ls -laR \"$WS\"; sleep 2; done"
fi

tmux new-session -d -s "$SESSION" -n coach \
  "cd '$DIR'; python3 agent.py; echo; echo '[agent zakonczony — nacisnij Enter]'; read _"
tmux split-window -h -l 34% -t "$SESSION" "bash -c \"$FILECMD\""
tmux select-pane -t "$SESSION".0
# Mysz: zaznaczenie w panelu jest pane-aware; po puszczeniu kopiuje do schowka systemu.
tmux set-option -t "$SESSION" mouse on >/dev/null 2>&1 || true
tmux set-option -t "$SESSION" set-clipboard on >/dev/null 2>&1 || true   # OSC52 - tez w przegladarce
if command -v xclip >/dev/null 2>&1; then
  CLIP='xclip -selection clipboard -in'
elif command -v xsel >/dev/null 2>&1; then
  CLIP='xsel --clipboard --input'
else
  CLIP='cat >/dev/null'
fi
for TBL in copy-mode copy-mode-vi; do
  tmux bind-key -T "$TBL" MouseDragEnd1Pane send-keys -X copy-pipe-and-cancel "$CLIP" 2>/dev/null || true
done
exec tmux attach -t "$SESSION"
