#!/bin/bash
# Optional: sets up tmux on the remote host from config.toml.
# Adds one line to its ~/.tmux.conf (after a backup). If tmux-resurrect is
# installed there, sessions are also saved every 5 minutes.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -e "$HERE/config.toml" ] || { echo "Run ./install.sh first."; exit 1; }
settings="$(python3 "$HERE/tools/render-config.py" "$HERE/config.toml")"
eval "$settings"

COPYFILE_DISABLE=1 tar -C "$HERE/remote" -cf - . | ssh "$HOST" '
  set -e
  dir="$HOME/.config/velobyte-terminal"
  mkdir -p "$dir" "$HOME/.local/bin"
  tar -C "$dir" -xf -
  install -m 755 "$dir/velo-tmux-autosave" "$dir/velo-resurrect-strip" "$HOME/.local/bin/"
  line="source-file ~/.config/velobyte-terminal/tmux.conf"
  touch "$HOME/.tmux.conf"
  if ! grep -qxF "$line" "$HOME/.tmux.conf"; then
    cp -p "$HOME/.tmux.conf" "$HOME/.tmux.conf.bak-$(date +%Y%m%d%H%M%S)"
    printf "\n%s\n" "$line" >>"$HOME/.tmux.conf"
  fi
  tmux source-file "$dir/tmux.conf" 2>/dev/null || true
  if [ -x "$HOME/.tmux/plugins/tmux-resurrect/scripts/save.sh" ] && command -v systemctl >/dev/null; then
    mkdir -p "$HOME/.config/systemd/user"
    cp "$dir/velo-tmux-autosave.service" "$dir/velo-tmux-autosave.timer" "$HOME/.config/systemd/user/"
    systemctl --user daemon-reload
    systemctl --user enable --now velo-tmux-autosave.timer
    echo "Autosave is on."
  else
    echo "Skipped autosave: it needs tmux-resurrect and systemd."
  fi
'
echo "Set up tmux on $HOST"
