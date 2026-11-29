# local-ai

A small CLI to run a local LLM and ComfyUI on **one** consumer GPU without fighting over VRAM: start, stop, switch,
test and watch them, with machine-readable output so coding agents (Claude Code, pi, ...) can drive it too.

```
local-ai up              # start the llama.cpp router and wait until it answers
local-ai load my-model   # load a model now instead of on first request
local-ai up comfy        # switch the GPU to image/video: the LLM stops automatically
local-ai monitor         # live dashboard: prompt size, cache hit %, tok/s per request, GPU, logs
local-ai status --json   # state for agents
local-ai down            # free the GPU
```

Python 3.11+ standard library only. Linux with systemd (user units) and an NVIDIA GPU (`nvidia-smi`).

## Why

On a 16 GB card a long-context LLM and a video model each want almost all the VRAM. Running them by hand ends in
OOMs, orphaned servers and "which one is up?". `local-ai` makes each a systemd user unit with `Conflicts=` on the
other, so exactly one owns the GPU, and gives humans a dashboard and agents a JSON/NDJSON interface.

## Install

```
git clone https://github.com/ohernandezdev/local-ai && cd local-ai
./install.sh                         # links ~/.local/bin/local-ai, creates ~/.config/local-ai/config.toml, renders units
$EDITOR ~/.config/local-ai/config.toml
local-ai help
```

Nothing starts at boot; nothing needs root.

## What you configure

`config.example.toml` documents every key. In short:

- `[llm]` the command that runs `llama-server` in **router mode** (`--models-preset`), its port, and the preset file.
  `presets/models.ini` is a measured example (Inkling 2 Mini, 256k context, 16 GB).
- `[comfy]` the command that runs ComfyUI and its models folder.
- `[firecrawl]` optional self-hosted Firecrawl (Docker Compose).
- `[[pipelines]]` the image/video scripts you use, so `local-ai models` can list them with the exact command.

## Commands

| Command | Does |
|---|---|
| `up / down / restart [svc]` | lifecycle; `svc` = `llm`, `comfy`, `firecrawl`, `gpu` (llm+comfy), `all`. A `llama-server` or ComfyUI started by hand on the service port is stopped too; any other program there makes the command fail (exit 1) unless you pass `--force` |
| `status [--json]` | services, URLs, loaded model, GPU summary |
| `models [--json]` | router presets with size and state, pipelines, model files |
| `load <model>` / `unload [model]` | router model control (waits for the async unload before loading the next) |
| `test [svc] [--json]` | end-to-end: a real completion with tok/s, ComfyUI stats, a Firecrawl scrape; exit 1 on failure |
| `gpu [--json]` | VRAM, temperature, power, GPU processes |
| `logs <svc> [-f]` | journal / docker compose logs |
| `monitor` | curses dashboard; `--once`, `--json` snapshot, `--watch` NDJSON events for agents |

Exit codes: 0 ok, 1 failure, 2 bad usage.

### The monitor

Reads the router's `/slots` and `/metrics` and follows the journal, so it shows what the model is doing right now
(reading the prompt at N t/s, generating at N t/s), how much of each prompt was served from the prompt cache, the
MoE expert cache size, and a table of recent requests (prompt, cache %, prefill t/s, generated tokens, decode t/s).
`--watch` emits `state`, `llm_model_log`, `llm_request_done`, `comfy_prompt_done` and `heartbeat` events.

## For agents

`skills/local-ai/SKILL.md` is an Agent Skill (Claude Code: `~/.claude/skills/`, pi: `~/.agents/skills/`). It tells the
agent that the GPU has one owner, to check `status --json` before switching, and to restore the previous state.

## Benchmarks behind the preset

`bench/bench.py` measures through the real API (short decode, 85k-token prefill + decode, a 213k-token needle test).
Results for Inkling 2 Mini on an RTX 5080 16 GB + Ryzen 7 9800X3D + 64 GB RAM are in `docs/RESULTS.md`. Headline:
**~93 tok/s decode on a short prompt with the 256k context loaded** (~69 tok/s at 85k tokens of depth), ~1600 tok/s
prefill, needle retrieved at 213k tokens. Mainline llama.cpp
managed 61.5 tok/s at 32k on the same box; the Unsloth build's banded flash attention for Inkling is what makes
256k fit.

## Tests

```
python3 -m unittest discover -s tests -v
```

They need no GPU and no running service: CLI behaviour against a temporary config, and the monitor's parser against
real llama.cpp journal lines.

## License

MIT
