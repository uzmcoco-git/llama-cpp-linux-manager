# Security / Güvenlik

The local inference endpoint is unauthenticated and listens on loopback by default. Do not expose it directly to the internet or an untrusted network. Use an authenticated, trusted tunnel if needed.

The manager-only self-update reads the official repository's `main` ref over HTTPS, pins that commit, verifies the Git blob SHA/size and Python syntax, and requires confirmation before atomic replacement. This protects against incomplete/mismatched source but is not an independently signed release verification. Anyone controlling the repository can change its main source; review it before confirming. The downloader does not execute the candidate or change the service.

If GitHub private vulnerability reporting is available, use the repository's Security tab to report a vulnerability privately. Otherwise, open a general issue requesting a private reporting channel without posting exploit details, credentials, or sensitive logs.

## Türkçe

Yerel API varsayılan olarak yalnızca localhost üzerinden çalışır ve kimlik doğrulaması yoktur. İnternete veya güvenilmeyen ağlara açma. Güvenlik açığını mümkünse Security sekmesinden özel olarak bildir; bu seçenek yoksa hassas ayrıntıları paylaşmadan özel iletişim kanalı iste.

Yönetici güncellemesi resmi repodaki `main` commit'ini sabitler, Git blob SHA/boyut ve Python sözdizimini doğrular; değişiklik öncesi onay ister. Bu bağımsız imzalı yayın doğrulaması değildir. Kaynağı incele. İndirilen kod güncelleme sırasında çalıştırılmaz ve servis değiştirilmez.
