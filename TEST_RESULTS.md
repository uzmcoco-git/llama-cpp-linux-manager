# Test results / Test sonuçları

Date: 2026-12-25. Development environment: Linux x86_64, no physical NVIDIA or Vulkan device, no running systemd user session.

## v0.3.0 candidate — automated checks passed

- Exact starting checkout was public main `11cc40fe782985cec745a3065d47949c84d794dc` (v0.2.0); no public repository writes made.
- 53 isolated tests passed (47 retained/adapted from v0.2.0 + 6 new; the removed update-alias test was replaced by rejection checks).
- Tests reject all six removed flags, verify grouped help and single-operation enforcement, default/no-cache model-list JSON shape, deduplicated byte totals and recorded SHA without full rehash, exclusion of missing/invalid files, and unified context/idle parameter limits. Existing automatic benchmark comparison and service/configuration protection regressions remain passing.
- Actual Python syntax compilation, CLI help and version succeeded. Model-list/parameter/install/self-update dry-run entry points checked without changing real services.
- No physical GPU inference or new hardware performance result.

## v0.2.0 historical pre-release — automated checks passed

- Exact starting checkout was public main `05bcef77cc5a4d850908e19646ff36cbdb54d9e3`. Candidate preparation did not write to GitHub; v0.2.0 was subsequently published after successful [CI](https://github.com/uzmcoco-git/llama-cpp-linux-manager/actions/runs/51837473298).
- 48 isolated tests (33 earlier tests plus 15 new regressions) passed. Verified manager-only existing-install refresh, independent enable/disable and start/stop/restart, reset and rollback preserving model/backend/port/idle, Fedora generic drop-in allowance versus custom override rejection, automatic comparison and legacy/corrupt benchmark exclusion, server model alias/path mismatch, real model-byte corruption and invalid/cached timings rejection, manager self-update pinned identity/size/syntax/confirmation/downgrade/ownership safety, and `--apply` compatibility.
- Actual Python compilation and CLI help/version/install/self-update/reset/enable/test dry runs passed. Static `systemd-analyze --user verify` returned 0 for fresh CUDA 12.8, CUDA 13.5 and Vulkan units.
- Live read-only GitHub pinned-main source fetch succeeded: 49,842 bytes exactly matched the verified starting Git checkout (v0.1.0). This tests source retrieval, not installation of a published v0.2.0 update.
- No service, driver, or existing installation was changed on the development host. No live hardware or new physical performance result.

## v0.1.0 historical automated tests — passed

- 33 isolated tests run successfully using temporary project paths, simulated systemd lifecycle and GPU responses.
- Python compile, CLI help and clean install dry run passed.
- Verified GPU compatibility rules (Pascal vs modern NVIDIA, driver minima), exact published CUDA binary/runtime matching, missing digest rejection, GPU/device selection, software Vulkan rejection, model hash checks, safe archive extraction and atomic staging.
- Verified service ownership/port safeguards, busy-service rejection, backend switch and rollback, failed startup recovery, stopped-state preservation, update, benchmark matching across builds, model/cache protection and confirmed uninstall.
- Actual `systemd-analyze --user verify` passed for generated CUDA 12.8, CUDA 13.5 and Vulkan units in a temporary runtime directory. This is static unit validation, not a real service start.

## v0.1.0 historical live upstream asset validation — passed

Official llama.cpp release **b13712** (commit 0376b39f9): live GitHub release metadata resolved the following five files, each with its advertised SHA-256 and size.

| Backend | Verified archive(s) | Extraction/launch probe |
| --- | --- | --- |
| CUDA 12.8 | Executable 244,412,701 B; runtime 594,379,776 B | SHA-256 and size passed for both; archive extraction passed; `--list-devices` exit 0, no available device |
| CUDA 13.5 | Executable 227,638,249 B; runtime 444,080,023 B | SHA-256 and size passed for both; archive extraction passed; `--list-devices` exit 0, no available device |
| Vulkan | Executable 29,524,723 B | SHA-256 and size passed; extraction passed; version b13712 and `--list-devices` exit 0, no available device |

All five actual archives were downloaded and checked, then extracted to isolated temporary directories and removed. No runtime library, system service or driver was installed on the test host.

Live Hugging Face metadata for all six included GGUF model presets resolved an exact file, pinned revision, size and SHA-256: Qwen3.5 4B, Qwen3.5 2B, Phi-4 Mini, MiniCPM5 2B, Granite 4.2 3B, Qwen2.5-Coder 1.5B. Model weights were not downloaded during these tests.

## Pending hardware acceptance

- Real NVIDIA device detection with a compatible driver and actual CUDA 12.x/13.x inference; real Vulkan device selection and inference.
- Real systemd user service lifecycle, full GGUF download, generation performance and idle-sleep behavior.
- Verify performance and memory across different GPU models and distributions.

No physical GPU inference or performance measurement is claimed for the new manager. The separate original Fedora MX150 project records actual measurements; those do not validate this new manager.

## Türkçe

v0.3.0 adayında 53 izole otomatik test geçti. Altı kaldırılan komut reddedildi, gruplandırılmış yardım, birleşik parametre/model listeleme ve tekil model depolama toplamları doğrulandı. v0.2.0 adayında 48 izole otomatik test geçti (15 yeni). Canlı GitHub kaynak doğrulaması başarılı; fiziksel sistem ve GPU testleri henüz yapılmadı. v0.1.0 tarihsel testlerinde 33 otomatik testin tamamı geçti; ayrıca CUDA 12.8, CUDA 13.5 ve Vulkan için beş gerçek resmi arşivin boyut/SHA-256 ve açılma kontrolleri geçti. Üretilen üç systemd servis dosyasının statik doğrulaması başarılı. Test bilgisayarı fiziksel GPU içermediğinden gerçek üretim, VRAM ve hız ölçümü yapılmadı. İlk fiziksel donanım testi için [TESTING.md](TESTING.md) dosyasını kullan.
