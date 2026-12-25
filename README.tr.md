# llama.cpp Linux Yöneticisi

[English](README.md) | **Türkçe** · **v0.2.0 · ön sürüm adayı · donanım testi bekliyor**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Tests](https://github.com/uzmcoco-git/llama-cpp-linux-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/uzmcoco-git/llama-cpp-linux-manager/actions/workflows/tests.yml)

[Değişiklikler](CHANGELOG.md) · [Katkı](CONTRIBUTING.md) · [Güvenlik](SECURITY.md) · [Test sonuçları](TEST_RESULTS.md)

## Genel bakış

Yerel GGUF modellerini ve resmi llama.cpp Linux derlemelerini yönetmek için bir kullanıcı seviyesi araç. NVIDIA ekran kartı, compute capability, sürücü ve VRAM tespit edilir; uygun CUDA sürümleri veya Vulkan sunulur. Model, systemd servisi, güncelleme, ayarlar ve performans tek komuttan yönetilir. Sürücüler ve mevcut kurulumlar değiştirilmez.

**Durum:** Otomatik testler ve canlı sürüm metadata kontrolü tamamlandı. Yeni yöneticiyle gerçek CUDA/Vulkan model üretimi testi bekleniyor; performans garantisi verilmez.

## Gereksinimler

- Linux x86_64, çalışan systemd kullanıcı oturumu, Python 3.9+ (ek kütüphane gerekmez).
- Resmi Ubuntu x64 ikilileriyle uyumlu Linux kullanıcı alanı. Dağıtıma özel uyumluluk ayrıca test edilmelidir.
- CUDA için NVIDIA sürücüsü ve `nvidia-smi`; Vulkan için çalışan sürücü ve loader.
- İlk derleme/runtime/model indirmeleri için internet ve yeterli disk alanı. Sonrasında üretim yereldir.
- Yönetici sudo veya CUDA Toolkit kurmaz; sürücüyü değiştirmez.

## Hızlı başlangıç

```bash
python3 ./llama-manager --doctor --json
python3 ./llama-manager --list-backends
python3 ./llama-manager --install
export PATH="$HOME/.local/bin:$PATH"
llama-manager --status
```

Model ve donanıma uygun aday backend menüsü açılır. İndirilen resmi arşivlerin SHA-256 ve boyutu doğrulanır. Gerçek cihaz kontrolü, servis başlatma, API sağlık ve kısa üretim testi yapılır. Varsayılan port 8080 başka bir servise aitse mevcut servis korunur; geçiş yapacaksan önce kendin durdur.

Örnek, sisteminde bu seçenek görünüyorsa:

```bash
python3 ./llama-manager --install unsloth/Qwen3.5-4B-GGUF:Q4_K_M --backend cuda-12.8 --gpu 0
llama-manager --set-backend vulkan
```

## Komutlar

| Seçenek | İşlev |
| --- | --- |
| `--install [MODEL]` | Yönetici, backend, model ve kullanıcı servisinin kurulumu. |
| `--list-backends [--json]` | NVIDIA kartları ve uygun CUDA/Vulkan paket adayları. |
| `--set-backend [BACKEND]` | CUDA sürümü/Vulkan geçişi. NVIDIA kartı için `--gpu INDEX`; Vulkan için `--device VulkanN`. |
| `--list-devices` | Seçili backend'in gerçekten algıladığı cihazlar. |
| `--list-model`, `--set-model [MODEL]` | Model listeleme/seçme. |
| `--download-model`, `--remove-model` | Doğrulanmış model indirme/kaldırma; aktif ve geri dönüş modeli korunur. |
| `--check`, `--update` (`--apply`), `--rollback` | Seçili backend'in yeni sürümü ve önceki ayar/derlemeye dönüş. |
| `--start`, `--stop`, `--restart` | Sadece çalışma durumunu değiştir; otomatik başlatma ayarını koru. |
| `--enable`, `--disable` | Otomatik başlatmayı aç/kapat; çalışan servisi etkilemez. |
| `--status`, `--doctor`, `--logs` | Durum, tanılama ve servis kayıtları. |
| `--config`, `--get-params` | Tüm ayarları ya da yalnız parametreleri göster. |
| `--set-params KEY=VALUE ...`, `--reset-params` | Parametreleri değiştir veya temkinli üretim varsayılanlarına dön. |
| `--set-context N`, `--set-profile fast\|balanced\|long` | Bağlam ve 2K/4K/8K başlangıç profilleri. |
| `--idle-timeout N` | Desteklenen yerleşik uyku süresi; varsayılan -1 (kapalı). |
| `--export-config FILE`, `--import-config FILE` | Ayar dışa/içe aktarma; derleme yerelde bulunmalı. |
| `--disk-usage` | Yönetilen model önbelleği boyutları. |
| `--test [--compare] [--json]` | Gerçek ölçüm ve önceki doğrulanmış eşleşen testle otomatik karşılaştırma. |
| `--uninstall` | Onaylı tam yönetici kaldırma. |
| `--help`, `--version`, `--dry-run` | Yardım, yönetici sürümü, değişiklik yapmadan önizleme. |
| `--self-update` | Sabitlenmiş main commit'inden doğrulanmış yönetici kodunu onayla değiştir; servis yeniden başlamaz. |

## v0.1.0'dan yükseltme

v0.2.0 kaynak arşivini indirip aç. Mevcut yönetilen kurulumda `python3 ./llama-manager --install` çalıştır: sadece yönetici komutu yenilenir, ayarlar, modeller, servis durumu ve backend korunur. Tekrar derleme indirilmesi gerekmez. Bu geçişten sonra `llama-manager --self-update` deponun sabitlenmiş main commit'indeki kaynak kodu doğrular ve onayla kurar. Atomik değiştirme öncesinde Git blob SHA, dosya boyutu ve Python sözdizimi kontrol edilir. Eski sürüme dönüş veya ilgisiz komut üzerine yazma reddedilir. Bağımsız dijital imza doğrulaması yapılmaz; GitHub deposuna ve HTTPS bağlantısına güvenilir. llama.cpp ikilisini güncellemek için `--update` kullan.

**v0.2.0 davranış değişikliği:** çalışma ve otomatik başlatma birbirinden ayrıdır. İkisini birden etkinleştirmek için önce `--enable`, sonra `--start`; ikisini kapatmak için önce `--disable`, sonra `--stop` çalıştır. Otomatik başlatma systemd kullanıcı oturumuna bağlıdır (normalde oturum açılışında; oturum açmadan sistem başlangıcı için linger gerekir). Yeniden başlatma bu ayarı değiştirmez.

## Yapılandırma

- CUDA sürümleri son resmi llama.cpp yayınlarından bulunur; derleme ile runtime aynı yayın ve sürüme ait olmalıdır.
- CUDA 12.x: compute capability en az 5.0, Linux sürücüsü en az 525.60.13. CUDA 13.x: compute capability en az 7.5, sürücü en az 580. Minor sürüm uyumunda sınırlamalar olabilir. Pascal kartlara CUDA 13 sunulmaz.
- NVIDIA kartı UUID ile seçilir ve derlemenin CUDA0 cihazını algılaması şarttır. Vulkan gerçek `VulkanN` cihazları arasından seçilir. Vulkan API sürümü kurulu GPU sürücüsüne bağlıdır.
- Aday olarak gösterilmesi, her derlemenin her GPU mimarisinde çalışacağını veya modelin VRAM'e sığacağını garanti etmez.

Varsayılan: 4096 bağlam, 10 GPU katmanı (temkinli başlangıç), 4 CPU thread, batch 256, ubatch 128, q8_0 K/V, Flash Attention açık, tek slot, uyku kapalı. Donanım ve modeline göre ölçerek ayarla.

```bash
llama-manager --set-backend
llama-manager --list-devices
llama-manager --set-model
llama-manager --set-context 8192
llama-manager --get-params
llama-manager --set-params gpu_layers=15 threads=4
llama-manager --reset-params
```

Sıfırlama sadece üretim parametrelerini (`context`, `gpu_layers`, `threads`, `batch`, `ubatch`, `cache_k`, `cache_v`, `flash_attn`) yukarıdaki temkinli varsayılanlara döndürür. Model/takma ad, backend/cihaz, derleme, API portu ve uyku ayarı korunur. Makine tarafından okunabilir çıktı için `--get-params --json` kullan.

Dosyalar: `~/.local/bin/llama-manager`, `~/.local/share/llama-linux-manager/` (derlemeler, modeller, ayarlar), `~/.config/systemd/user/llama-linux-manager.service`. Global kurulum yapılmaz. Eski derlemeler geri dönüş için korunur.

## Performans

```bash
llama-manager --test
llama-manager --test --prompt 2048 --generate 64 --json
```

Gerçek GGUF dosyasının SHA-256 değeri doğrulanır (büyük modellerde zaman alabilir), önbelleksiz prompt ve çıktı hızı ölçülür. Doğrulanmış model, ayar ve token sayıları eşleşirse en son uygun v0.2.0 testi ile otomatik karşılaştırılır. Eski doğrulanmamış kayıtlar korunur ancak referans olmaz; `--compare` uyumluluk için geçerlidir. Aynı backend'in farklı upstream derlemeleri karşılaştırılabilir. Test sonrası RSS ve varsa NVIDIA GPU bilgileri gösterilir. Önbellekli, kesilmiş veya geçersiz ölçümler reddedilir. Tahmini skor veya tepe VRAM ölçümü raporlanmaz. Yeni yöneticinin fiziksel donanım ölçümleri bekleniyor.

## Yerel API ve istemciler

OpenAI uyumlu istemci (ör. VS Code Continue):

- API: `http://127.0.0.1:8080/v1`
- Model takma adı: `local-model`
- API key yer tutucu: `local` (yerel API kimlik doğrulamasızdır)

```bash
curl -fsS http://127.0.0.1:8080/health
```

API'yi yerel ağ veya internete doğrudan açma; gerekirse kimlik doğrulamalı SSH tüneli kullan.

## Sorun giderme

`llama-manager --doctor`, `--status`, `--logs` komutlarını kullan. Backend bulunmuyorsa sürücü ve resmi paketi kontrol et. Düşük VRAM'de bağlam, GPU katmanı veya ubatch azaltılabilir. Önceki yönetilen derleme ve ayar geri dönüş için saklanır; dışarıdan silinen ikili/bağımlılık varsa geri dönüş garanti edilmez.

## Kaldırma

```bash
llama-manager --uninstall --dry-run
llama-manager --uninstall
```

Silinecek yolları incele ve onayla. Yalnızca yönetilen servis, komut, model, ayar ve derlemeler silinir. Paylaşılan önbellekler, sürücüler ve diğer kurulumlar korunur.

## Testler

```bash
python3 -m unittest discover -s tests -v
python3 ./llama-manager --install --dry-run --json
```

[TESTING.md](TESTING.md) ve [TEST_RESULTS.md](TEST_RESULTS.md) dosyalarına bak. Simülasyon testleri gerçek GPU testinin yerine geçmez.

## İlgili projeler ve kaynaklar

- [Apple Silicon macOS Yöneticisi](https://github.com/uzmcoco-git/llama-cpp-macos-manager)
- [Orijinal Fedora MX150 CUDA projesi (donanımda test edildi)](https://github.com/uzmcoco-git/llama-cpp-cuda-mx150)
- [Resmi llama.cpp sürümleri](https://github.com/ggml-org/llama.cpp/releases)
- [NVIDIA CUDA uyumluluğu](https://docs.nvidia.com/deploy/cuda-compatibility/latest/)
- [NVIDIA mimari desteği](https://developer.nvidia.com/blog/navigating-gpu-architecture-support-a-guide-for-nvidia-cuda-developers/)

## Lisans

Yönetici kodu ve belgeler [MIT Lisansı](LICENSE) altında. Harici llama.cpp ikilileri, CUDA kütüphaneleri ve model ağırlıkları kendi lisanslarına tabidir.
