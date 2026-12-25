# Changelog

## 0.1.0 — initial pre-release candidate

- Linux x86_64 systemd user-level service manager; no sudo required.
- Detect NVIDIA GPU name, UUID, compute capability, driver and VRAM; select compatible official CUDA 12.x/13.x or Vulkan packages.
- Exact build/runtime matching, SHA-256 and size verification, safe archive extraction and GPU device probe.
- Interactive model/backend selection, verified GGUF downloads, configuration profiles and service management.
- Staged updates, rollback, explicit confirmation before removal, diagnostics and actual inference benchmarks.
- Isolated automated tests; real NVIDIA and Vulkan hardware acceptance tests pending.

Project versions are independent of upstream llama.cpp build IDs.
