# Testing / Test

## Isolated checks

Run as a regular user. No NVIDIA device, systemd session, model downloads or sudo are required.

```bash
python3 -m py_compile llama-manager
python3 -m unittest discover -s tests -v
python3 ./llama-manager --help
python3 ./llama-manager --install --dry-run --json
```

## Hardware acceptance / Donanım doğrulaması

On a disposable Linux x86_64 user account with a working systemd session and suitable drivers:

1. Run `python3 ./llama-manager --doctor --json` and `python3 ./llama-manager --list-backends`. Verify the card, compute capability, driver, candidate CUDA versions and Vulkan loader.
2. Check port 8080. Do not interrupt an existing or busy service.
3. Install interactively or select a small GGUF and exact CUDA runtime compatible with the detected GPU. Confirm device discovery and actual model generation.
4. Run `llama-manager --status`, `--list-devices`, `--test --json` and `--test --compare`. Save actual build, model and token counts. No synthetic scores.
5. Switch to Vulkan using `--set-backend vulkan`. Select the correct GPU. Benchmark only when idle. Check that the model and tunable parameters remain unchanged.
6. Switch back to CUDA; test rollback, stop/start, model switching, update, and confirmation-based removal. Do not run full removal on a productive setup without explicit consent.
7. Repeat on at least one older pre-Turing card and one modern card before claiming comprehensive hardware support.

Report exact hardware, driver, distributions, device, runtime, model/quantization, memory, build, and measured timings. A driver or loader being detected does not guarantee that a particular binary or model runs. Ubuntu binary compatibility with a specific Linux distribution must be verified.

Türkçe: Otomatik testler GPU kullanmaz. NVIDIA ve Vulkan donanım testleri ayrı yapılmalı; mevcut MX150 servisi, paylaşılan önbellekler ve başka kurulumlar korunmalıdır.
