---
name: local-ai
description: Start, stop, switch and inspect the local AI services on this machine with the `local-ai` CLI - a llama.cpp model router (OpenAI-compatible API), ComfyUI for local image and video generation, and optionally self-hosted Firecrawl. Use when a task needs a local model, local image or video generation, the GPU freed, or when the user asks which local models exist or what is running on the GPU.
---

# local-ai

`local-ai help` is the full reference and matches the installed version. Read commands take `--json`.

## Facts that shape every decision

- The GPU holds either the LLM router or ComfyUI, never both: `local-ai up comfy` stops the LLM and `local-ai up llm`
  stops ComfyUI. That can interrupt someone else's work, so run `local-ai status --json` first and tell the user
  before stopping a service you did not start.
- Leave the machine as you found it: restore the state from that first `status --json` when your task is done.
- The router loads a model on first request; `local-ai load <model>` loads it ahead of time. Model ids come from
  `local-ai models`.

## Typical flows

```
local-ai status --json                  # what is up, loaded model, VRAM
local-ai up llm && local-ai load <model>
curl -s 127.0.0.1:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"<model>","messages":[{"role":"user","content":"..."}]}'
local-ai up comfy                       # then run a pipeline command from `local-ai models`
local-ai test --json                    # end-to-end check of whatever is running
local-ai monitor --watch                # NDJSON: state changes, model loads, each finished request
local-ai down                           # free the GPU
```

If a command fails, `local-ai logs <service>` shows why; report the error line instead of retrying blindly.
