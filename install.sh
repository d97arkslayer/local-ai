#!/usr/bin/env bash
# Install local-ai for the current user: CLI link, config, systemd --user units. Idempotent, no sudo.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="${LOCAL_AI_BIN:-$HOME/.local/bin}"
CONF_DIR="$HOME/.config/local-ai"
UNIT_DIR="$HOME/.config/systemd/user"

python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || { echo "local-ai needs Python 3.11+ (tomllib)"; exit 1; }

mkdir -p "$BIN" "$CONF_DIR" "$UNIT_DIR"
ln -sf "$HERE/local-ai" "$BIN/local-ai"
[ -f "$CONF_DIR/config.toml" ] || { cp "$HERE/config.example.toml" "$CONF_DIR/config.toml"; echo "created $CONF_DIR/config.toml — edit it"; }

# Read the unit names and commands from the config (with ~ expanded) and render the unit templates.
read_cfg() { python3 - "$CONF_DIR/config.toml" "$1" "$2" "$3" <<'PY'
import os, sys, tomllib
cfg = tomllib.load(open(sys.argv[1], "rb"))
print(os.path.expanduser(str(cfg.get(sys.argv[2], {}).get(sys.argv[3], sys.argv[4]))))
PY
}
LLM_UNIT=$(read_cfg llm unit local-ai-llm.service)
COMFY_UNIT=$(read_cfg comfy unit local-ai-comfy.service)
LLM_COMMAND=$(read_cfg llm command "$HOME/llm/llm-server")
COMFY_COMMAND=$(read_cfg comfy command "$HOME/ComfyUI/.venv/bin/python $HOME/ComfyUI/main.py --listen 127.0.0.1 --port 8188")
LLM_COMMAND=${LLM_COMMAND//\~/$HOME}; COMFY_COMMAND=${COMFY_COMMAND//\~/$HOME}

render() { sed -e "s|@LLM_UNIT@|$LLM_UNIT|g" -e "s|@COMFY_UNIT@|$COMFY_UNIT|g" \
               -e "s|@LLM_COMMAND@|$LLM_COMMAND|g" -e "s|@COMFY_COMMAND@|$COMFY_COMMAND|g" "$1" > "$2"; }
render "$HERE/systemd/local-ai-llm.service.in" "$UNIT_DIR/$LLM_UNIT"
render "$HERE/systemd/local-ai-comfy.service.in" "$UNIT_DIR/$COMFY_UNIT"
systemctl --user daemon-reload

case ":$PATH:" in *":$BIN:"*) ;; *) echo "add $BIN to your PATH";; esac
echo "installed: $BIN/local-ai, units $LLM_UNIT and $COMFY_UNIT (not enabled at boot). Try: local-ai help"
