# llama.cpp Linux Manager

**English** | [Türkçe](README.tr.md) · **v0.1.0 · pre-release candidate · hardware validation pending**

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

| Option | Purpose |
| --- | --- |
| `--install [MODEL]` | Install manager, selected backend and model, and user service. |
| `--list-backends [--json]` | Detect NVIDIA cards and show available CUDA versions and Vulkan candidate. |
| `--set-backend [BACKEND]` | Switch backend; optionally choose exact CUDA version or Vulkan. `--gpu INDEX` selects NVIDIA card; `--device VulkanN` selects Vulkan device. |
| `--list-devices` | Probe actual devices in installed selected build. |
| `--list-model`, `--set-model [MODEL]` | List/switch models. |
| `--download-model`, `--remove-model` | Manage verified downloads; active/rollback weights protected. |
| `--check`, `--update`, `--rollback` | Check/upgrade exact selected backend and restore previous saved settings/build. |
| `--start`, `--stop`, `--restart` | Manage user service; start enables autostart, stop disables it. |
| `--enable`, `--disable` | Enable/start or disable/stop. |
| `--status`, `--doctor`, `--logs` | Inspect health, backend, device, driver and journal. |
| `--config`, `--set-params KEY=VALUE ...` | Show/adjust validated inference settings. |
| `--set-context N`, `--set-profile fast|balanced|long` | Set context or 2K/4K/8K starting profiles. |
| `--idle-timeout N` | Enable native sleep when supported; default -1 (disabled). |
| `--export-config FILE`, `--import-config FILE` | Export/import validated configuration; build must already be managed locally. |
| `--disk-usage` | Model cache and unique byte count. |
| `--test [--compare] [--json]` | Benchmark actual server, compare matching earlier test. |
| `--uninstall` | Confirm before removing all manager-owned files and models. |
| `--help`, `--version`, `--dry-run` | Help, manager version, or no-change operation preview. |
| `--self-update` | Reserved; disabled until trusted release integrity mechanism exists. |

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
llama-manager --set-context 8192
llama-manager --set-params gpu_layers=15 threads=4
```

Files: `~/.local/bin/llama-manager`, `~/.local/share/llama-linux-manager/` (builds, models and saved settings), `~/.config/systemd/user/llama-linux-manager.service`. No global install. Backend and old build files are kept for rollback; remove all managed files with confirmed uninstall.

## Performance

```bash
llama-manager --test
llama-manager --test --prompt 2048 --generate 64 --compare --json
```

The benchmark measures actual prompt and generation rates using uncached requests, records matching model/settings/token counts, and includes post-test RSS and available NVIDIA GPU readings. It does not fabricate a comparison, peak GPU memory or score. Same-backend comparisons exclude upstream build ID from match criteria so updates can be evaluated. Current project-specific hardware measurements are pending.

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
