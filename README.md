# llama.cpp Linux Manager

**English** | [Türkçe](README.tr.md) · **v0.3.0 · pre-release candidate · hardware validation pending**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Tests](https://github.com/uzmcoco-git/llama-cpp-linux-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/uzmcoco-git/llama-cpp-linux-manager/actions/workflows/tests.yml)

[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Test results](TEST_RESULTS.md)

## Overview

A user-level manager for local GGUF models and official llama.cpp Linux builds. Detect NVIDIA GPU models, compute capabilities, drivers and VRAM, then choose an available CUDA runtime or Vulkan backend. Manage models, systemd services, updates, settings and benchmarks from one command. Drivers and existing installations are not modified.

**Status:** Automated tests and live release metadata checks are complete; actual CUDA/Vulkan model inference with this new manager is pending. This is not a performance guarantee.

## Requirements

- Linux x86_64 with a working systemd user session and Python 3.9+ (standard library only).
- A compatible Linux userspace for the official Ubuntu x64 binary packages. Distribution-specific compatibility must be tested.
- NVIDIA driver and `nvidia-smi` for CUDA; a working Vulkan driver/loader for Vulkan.
- Internet and sufficient disk space for initial build/runtime/model downloads. Inference is local afterward.
- No sudo or CUDA Toolkit installation is required by the manager. It does not install drivers.

## Quick start

```bash
python3 ./llama-manager --doctor --json
python3 ./llama-manager --list-backends
python3 ./llama-manager --install
export PATH="$HOME/.local/bin:$PATH"
llama-manager --status
```

The install menu offers a model and hardware-compatible backend candidates. Downloaded upstream assets must have matching SHA-256 and size. The manager checks the actual device, starts the service, verifies API health, alias and a short generation. The default endpoint is loopback port 8080; an existing service on that port is preserved. Stop it yourself before a new install if you choose to migrate; no old installation is automatically deleted.

Example, only if these options are listed for your system:

```bash
python3 ./llama-manager --install unsloth/Qwen3.5-4B-GGUF:Q4_K_M --backend cuda-12.8 --gpu 0
llama-manager --set-backend vulkan
```

## Commands

Run `llama-manager --help` for grouped command help. Choose one command per invocation.

### Installation

| Command | Purpose |
| --- | --- |
| `--install [MODEL]`, `--uninstall` | Set up or remove the manager-owned installation (removal requires confirmation). |
| `--list-backends` | Detect NVIDIA cards and available CUDA versions/Vulkan candidates. |
| `--set-backend [BACKEND]`, `--list-devices` | Choose an exact CUDA/Vulkan backend and probe its actual devices. Use `--gpu INDEX` for CUDA or `--device VulkanN` for Vulkan. |

### Service

| Command | Purpose |
| --- | --- |
| `--start`, `--stop`, `--restart` | Manage current service runtime only; preserve autostart. |
| `--enable`, `--disable` | Enable/disable autostart independently; do not start/stop runtime. |
| `--status` | Inspect model, backend and service health. |

### Models

| Command | Purpose |
| --- | --- |
| `--list-model [--json]` | List presets and downloaded models, per-model sizes and total unique managed model storage. |
| `--set-model [MODEL]` | Select/switch a model; no argument opens a menu. |
| `--download-model [MODEL]`, `--remove-model [MODEL]` | Manage verified downloads; active/rollback weights protected. |

To view installed model sizes, run `llama-manager --list-model`. For JSON output, use `--list-model --json` (keys: `models`, `unique_model_bytes`). Each entry includes its name, id, availability (`downloaded`), bytes and recorded SHA-256. The model's SHA-256 was verified at download. Listing checks its file, header and size, without rehashing large weights. Missing or incomplete files are excluded; identical managed SHA-256 entries count once in the total. Benchmarking still fully rehashes the model.

### Parameters and configuration

| Command | Purpose |
| --- | --- |
| `--config`, `--get-params` | Show full configuration or validated parameters only. |
| `--set-params KEY=VALUE ...`, `--reset-params` | Adjust parameters (including context and idle time) or restore conservative inference defaults. |
| `--set-profile fast\|balanced\|long` | Apply a 2K/4K/8K starting profile. |
| `--export-config FILE`, `--import-config FILE` | Export/import validated configuration; build must already be managed locally. |

### Maintenance and diagnostics

| Command | Purpose |
| --- | --- |
| `--check`, `--update`, `--rollback` | Check/upgrade exact selected backend and restore previous saved settings/build. |
| `--self-update` | Confirm replacement of manager command from verified pinned main source; no service restart. |
| `--test [--json]` | Benchmark actual server; automatically compare an earlier verified matching test. |
| `--doctor`, `--logs`, `--version` | Inspect device/driver, service journal and manager version. |

Options: `--help`, `--dry-run`, `--json`; `--backend`/`--gpu`/`--device` for installation/backend selection; `--prompt`/`--generate` for benchmark lengths.

## Upgrade an existing installation

Extract the v0.3.0 source archive and run `python3 ./llama-manager --install` for an existing managed installation. This refreshes only the manager executable; existing settings, models, service state and backend remain unchanged. No separate backend download is needed. `llama-manager --self-update` can also check and install the exact source from the repository's pinned main commit, after explicit confirmation. The Git blob hash, byte count and Python syntax are verified before an atomic replacement. Downgrades and unrelated files are refused. It does **not** verify an independent signature; the trust boundary is this GitHub repository and HTTPS. Use `--update` to update the llama.cpp binary instead.

**v0.3.0 changes the command interface:** redundant commands and aliases were removed. Use the grouped help above and update existing command invocations. The service and saved configuration format remain compatible. Runtime and autostart are separate (introduced in v0.2.0). Use `--enable` then `--start` for both; use `--disable` then `--stop` to turn both off. Autostart means the systemd user-session target (normally login; boot without login depends on systemd linger). Restart preserves autostart.

## Configuration

### GPU and runtime selection

- CUDA options are discovered from recent official llama.cpp releases, not hard-coded build numbers. Binary and runtime must belong to the same release and exact CUDA version.
- CUDA 12.x candidate: compute capability at least 5.0 and Linux driver at least 525.60.13. CUDA 13.x candidate: compute capability at least 7.5 and driver at least 580. Minor-version compatibility has limitations; device probe and inference are still mandatory. Older Pascal cards are therefore not offered CUDA 13.
- NVIDIA GPU selection uses the device UUID and checks that the selected build sees CUDA0. Vulkan uses the actual `VulkanN` device list; the user can choose one of several GPUs. Vulkan API version is provided by the installed driver, not a separately downloaded CUDA-style runtime.
- Compatibility is a *candidate*, not a promise that every binary contains every GPU architecture or that a particular model fits in VRAM.

Default configuration: 4,096 context, 10 GPU layers (conservative start), 4 CPU threads, batch 256, microbatch 128, q8_0 K/V cache, Flash Attention on, one parallel slot, sleep disabled. Model size and desired context influence memory usage. Tune gradually; use `--set-params gpu_layers=15` only after validating your hardware.

```bash
llama-manager --set-backend
llama-manager --list-devices
llama-manager --set-model
llama-manager --set-params context=8192 idle_seconds=-1
llama-manager --get-params
llama-manager --set-params gpu_layers=15 threads=4
llama-manager --reset-params
```

The reset restores only inference tunables (`context`, `gpu_layers`, `threads`, `batch`, `ubatch`, `cache_k`, `cache_v`, `flash_attn`) to the conservative defaults above. It preserves the model/alias, backend/device, build, API port and idle timer. Set `idle_seconds=-1` to disable native sleep, or a positive number of seconds to enable it on supported builds. Run `--get-params --json` for machine-readable values.

Files: `~/.local/bin/llama-manager`, `~/.local/share/llama-linux-manager/` (builds, models and saved settings), `~/.config/systemd/user/llama-linux-manager.service`. No global install. Backend and old build files are kept for rollback; remove all managed files with confirmed uninstall.

## Performance

```bash
llama-manager --test
llama-manager --test --prompt 2048 --generate 64 --json
```

The benchmark hashes the actual managed GGUF against its verified SHA-256 (this may take time for large models), measures uncached prompt and generation rates, records verified model/settings/token counts, and includes post-test RSS and available NVIDIA GPU readings. It automatically compares the most recent compatible benchmark from v0.2.0 or later, if present; previous unverified benchmark records are retained but not used as baselines. Same-backend comparisons exclude upstream build ID from match criteria so updates can be evaluated. Cached, truncated or invalid timings are rejected. No fabricated comparison, peak GPU memory or score. Current project-specific hardware measurements are pending.

## Local API and clients

Use an OpenAI-compatible client (such as VS Code Continue) with:

- Base URL: `http://127.0.0.1:8080/v1`
- Model alias: `local-model`
- API key placeholder: `local` (the local API itself is unauthenticated)

```bash
curl -fsS http://127.0.0.1:8080/health
```

Do not expose the unauthenticated endpoint to LAN/internet; use an authenticated SSH tunnel if necessary.

## Troubleshooting

Run `llama-manager --doctor`, `--status`, and `--logs`. If a backend is missing, verify the installed driver and the matching published package. For low VRAM, reduce context/GPU layers/ubatch before increasing them. The prior managed configuration and build are retained; rollback is best-effort if files or dependencies were externally removed.

## Uninstall

```bash
llama-manager --uninstall --dry-run
llama-manager --uninstall
```

Review paths and confirm removal. Only the manager-owned unit, executable, models, configuration and downloaded builds are removed. Shared model caches, drivers, other services and older projects remain intact.

## Tests

```bash
python3 -m unittest discover -s tests -v
python3 ./llama-manager --install --dry-run --json
```

See [TESTING.md](TESTING.md) and [TEST_RESULTS.md](TEST_RESULTS.md). Simulated GPU tests are not physical GPU tests.

## Related projects and upstream

- [Apple Silicon macOS Manager](https://github.com/uzmcoco-git/llama-cpp-macos-manager)
- [Original Fedora MX150 CUDA project (hardware-tested)](https://github.com/uzmcoco-git/llama-cpp-cuda-mx150)
- [Official llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases)
- [NVIDIA CUDA compatibility](https://docs.nvidia.com/deploy/cuda-compatibility/latest/)
- [NVIDIA architecture support](https://developer.nvidia.com/blog/navigating-gpu-architecture-support-a-guide-for-nvidia-cuda-developers/)

## License

Manager code and documentation: [MIT License](LICENSE). Upstream llama.cpp, CUDA libraries, and model weights retain their respective licenses.
