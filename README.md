# Hoyolab Auto Check-in

Otomatisasi check-in harian HoYoLAB untuk Genshin Impact, Honkai: Star Rail, dan
Zenless Zone Zero. Repo ini berisi skrip Python sumber; di production check-in
berjalan lewat workflow n8n di VPS, bukan lewat GitHub Actions.

## Status production (20 Desember 2026)

- **Penjadwal:** workflow n8n `Hoyolab Daily Check-in → Telegram`
  (`H9J8CsH2xUAKaqCI`), timezone `Asia/Jakarta`.
- **Jadwal:** 03:22 WIB (utama), 03:52 WIB (cadangan), 08:22 WIB (cadangan
  pagi), plus tombol tes manual.
- **GitHub Actions dinonaktifkan.** File `.github/workflows/checkin.yml` hanya
  `workflow_dispatch`. Jangan aktifkan jadwal GitHub lagi agar notifikasi tidak
  dobel dengan n8n.
- **Repo ini dipakai untuk:** sumber kode, backup workflow n8n, riwayat
  check-in, dan `RESTORE.md` (lewat backup dari repo `endfield-daily-claim`).

### Aturan check-in di n8n

- Game yang dicek: Genshin Impact, Honkai: Star Rail, Zenless Zone Zero.
- Klaim hanya dikirim kalau status server menunjukkan belum check-in
  (`is_sign === false`).
- Verifikasi memakai `is_sign`, `today`, dan `total_sign_day` dari server, serta
  mencocokkan bulan kalender hadiah. Klaim tidak diumumkan berhasil sebelum
  pengecekan ulang memastikan status berubah.
- Beberapa akun didukung: cookie dipisah `#` di env `HOYOLAB_COOKIE`.
- Anti dobel: satu hari satu pesan Telegram. Kalau hari itu sudah ada
  `message_id` di riwayat, pesan diedit (`editMessageText`), bukan dikirim baru.
- Riwayat disimpan di `/home/n8n/.n8n/.n8n/hoyolab-history.jsonl`; entri lebih
  tua dari 400 hari dibuang.
- Notifikasi Telegram berisi status tiap game, hadiah (nama, jumlah, ikon bila
  API mengirimnya), tautan halaman check-in resmi, dan tautan run.
- **Heartbeat** `Hoyolab Heartbeat → Telegram` (`h1T4ecOY9ycycaoF`) jalan
  09:05 WIB. Mengirim alert kalau hari itu tidak ada run atau tidak ada klaim
  sukses.
- **Peringatan umur cookie:** heartbeat membaca `hoyolab-cookie-state.json` dan
  mengirim pengingat kalau umur cookie ≥ `HOYOLAB_COOKIE_WARN_DAYS` (default 21
  hari). Dikirim sekali per hari lewat `alert-state.json`.
- **Error alert:** workflow `n8n Error Alert → Telegram` (`Sbz5mnHYdVAz3Hl9`)
  mengirim alert kalau ada execution gagal. Maksimal sekali per workflow per
  hari. Heartbeat diam kalau error alert workflow ini sudah terkirim hari itu.
- **Backup:** tiap hari 04:30 WIB, `backup.sh` di VPS membuat arsip workflow +
  `RESTORE.md` + arsip terenkripsi database/config n8n. `backup-push.mjs`
  mengirim workflow live dan riwayat ke folder `backup/` repo privat
  `Farhan-L4h/endfield-daily-claim`, lalu riwayat ke Google Sheet.

### Environment n8n (VPS)

File: `/root/.config/n8n-endfield.env` (mode 600). Restart n8n setelah mengubah
file ini karena env dibaca saat start.

| Variabel | Isi |
| --- | --- |
| `HOYOLAB_COOKIE` | satu atau beberapa cookie HoYoLAB, pisah dengan `#` |
| `HOYOLAB_USER_AGENT` | opsional; user agent browser |
| `HOYOLAB_HISTORY_FILE` | path riwayat JSONL |
| `HOYOLAB_COOKIE_WARN_DAYS` | opsional; ambang peringatan umur cookie, default 21 |
| `TELEGRAM_BOT_TOKEN` | token bot Telegram |
| `TELEGRAM_CHAT_ID` | chat id penerima notifikasi |
| `ALERT_STATE_FILE` | opsional; default `/home/n8n/.n8n/.n8n/alert-state.json` |

Helper workflow butuh `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` dan
`NODE_FUNCTION_ALLOW_BUILTIN=crypto,fs,path` di `/usr/local/bin/n8n-run.sh`.

## Fitur skrip Python

- Check-in otomatis untuk Genshin Impact, Honkai: Star Rail, dan Zenless Zone
  Zero.
- Notifikasi Discord webhook (opsional) dan Telegram (opsional): status, nama
  dan jumlah hadiah, tautan ikon hadiah bila tersedia, tautan halaman check-in
  resmi, dan tautan run GitHub Actions.
- Multi-akun lewat satu string cookie yang dipisah `#`.

## Setup mandiri (opsional, di luar production)

Langkah ini hanya untuk menjalankan skrip langsung atau menguji manual.

1. **Ambil cookie HoYoLAB:**
   - Buka halaman Daily Check-in HoYoLAB dan login.
   - Buka DevTools (F12) → **Network**, lalu klaim hadiah harian.
   - Cari request ke URL yang mengandung `sign`, misalnya
     `https://sg-hk4e-api.hoyolab.com/event/sol/sign`.
   - Salin seluruh nilai header `Cookie`.

2. **Ambil user agent:** cari "my user agent" di browser, lalu salin string-nya.

3. **Set secret/variabel:**
   - `COOKIE` — cookie HoYoLAB; beberapa akun dipisah `#`.
   - `USER_AGENT` — user agent browser.
   - `DISCORD_WEBHOOK` — opsional.
   - `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID` — opsional; kirim `/start` ke
     bot dulu untuk chat pribadi. Notifikasi Telegram dilewati kalau salah satu
     kosong.

4. Jalankan skrip dengan environment tersebut. Untuk production, ubah
   `HOYOLAB_COOKIE` di `/root/.config/n8n-endfield.env` di VPS, bukan di GitHub.

## Catatan penting

- **Keamanan cookie:** cookie HoYoLAB seperti password. Jangan pernah commit,
  kirim ke chat, atau tampilkan di screenshot. Rotasi cookie kalau bocor.
- **Verifikasi klaim:** skrip memakai `is_sign`, `today`, dan `total_sign_day`
  dari server, mengecek bulan kalender hadiah, dan memastikan `total_sign_day`
  bertambah pada hari yang sama sebelum menyebut klaim berhasil.
- **Tautan bukti:** Discord dan Telegram menyertakan halaman check-in resmi ZZZ.
  Kalau API hadiah mengirim URL ikon, pesan juga menyertakan tautan gambar
  hadiah itu. Nama dan jumlah hadiah diambil dari kalender hadiah yang cocok
  dengan status dari server.
- **API berubah:** API HoYoLAB tidak resmi untuk skrip ini dan bisa berubah
  sewaktu-waktu. Kalau check-in gagal, perbarui cookie dulu, lalu cek log
  eksekusi n8n.

## Troubleshooting

| Gejala | Penyebab / tindakan |
| --- | --- |
| Cookie ditolak / login required | Cookie kedaluwarsa. Ambil cookie baru dan ganti `HOYOLAB_COOKIE` di env VPS, lalu restart n8n. |
| Notifikasi tidak masuk | Cek `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` di env, dan cek apakah pesan hari itu sudah diedit. |
| Tidak ada alert saat check-in gagal | Cek heartbeat 09:05 WIB dan error alert di n8n; lihat `alert-state.json`. |
| Check-in dobel | Pastikan jadwal GitHub Actions tetap nonaktif; hanya n8n yang menjadwalkan. |
| Riwayat menumpuk | Entri lebih tua dari 400 hari dibuang otomatis saat workflow menyimpan riwayat. |

## Disclaimer

Skrip ini disediakan untuk kemudahan. Pakai dengan risiko sendiri. Penulis
tidak bertanggung jawab atas masalah atau akibat yang timbul dari penggunaan
skrip ini.
