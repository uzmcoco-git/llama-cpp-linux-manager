# Changelog

## 0.2.0 — command standardization pre-release candidate

- Unified command design: `--get-params`, `--set-params`, and `--reset-params` with model/backend/port/idle preservation.
- Runtime and autostart operations are independent: start/stop/restart preserve autostart; enable/disable preserve runtime. This changes v0.1.0 combined behavior.
- Automatic comparable benchmarks with actual local GGUF SHA-256 validation, exact settings/token counts and valid uncached timing; legacy records retained, not compared.
- Explicitly confirmed manager-only `--self-update` from pinned GitHub main, exact Git blob identity/size/syntax validation and atomic replacement. No independent signature; no code execution during update.
- `--apply` is an alias for binary updates, `--compare` accepted for compatibility.
- Allow only Fedora’s generic timeout-only systemd drop-in; custom overrides remain protected.
- Regression tests and bilingual usage/migration docs updated. Physical GPU validation remains pending.

## 0.1.0 — initial pre-release candidate

- Linux x86_64 systemd user-level service manager; no sudo required.
- Detect NVIDIA GPU name, UUID, compute capability, driver and VRAM; select compatible official CUDA 12.x/13.x or Vulkan packages.
- Exact build/runtime matching, SHA-256 and size verification, safe archive extraction and GPU device probe.
- Interactive model/backend selection, verified GGUF downloads, configuration profiles and service management.
- Staged updates, rollback, explicit confirmation before removal, diagnostics and actual inference benchmarks.
- Isolated automated tests; real NVIDIA and Vulkan hardware acceptance tests pending.

Project versions are independent of upstream llama.cpp build IDs.
