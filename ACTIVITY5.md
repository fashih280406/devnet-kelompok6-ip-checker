# Activity 5 Kelompok 6 — Otomatisasi NETCONF

Lanjutan IP Checker Kelompok 6 dari Activity 3/4 (https://github.com/fashih280406/devnet-kelompok6-ip-checker), bukan aplikasi baru. IP yang Boss masukkan divalidasi dulu memakai `validate_ip()` dari `ip_checker.py` asli — file itu salinan persis dari repo, tidak diubah, dan 6 unit test lamanya tetap lulus. Kalau IP-nya tidak valid, program berhenti dan perangkat tidak disentuh. Kalau lolos, program menerapkan IP itu ke Loopback6 lewat NETCONF (`ietf-interfaces` + `ietf-ip`), mengisi description GigabitEthernet2, menampilkan running-config sebelum dan sesudah, lalu menyiapkan notifikasi Webex.

IP Loopback biasanya private, sedangkan ip-api.com menolak IP private dengan pesan "private range". Jadi validasi formatnya jalan untuk semua IP, pengecekan lokasi ke API cuma untuk IP publik.


## Cara menjalankan (mode simulasi lokal)

Cukup Python 3, tidak perlu install apa pun. Buka terminal di folder ini, lalu jalankan satu perintah:

```
python netconf_automation.py 10.6.6.1
```

Coba juga gerbangnya, program harus menolak dan tidak menyentuh perangkat:

```
python netconf_automation.py bukan-ip-123
```

Outputnya tiga bagian: running-config sebelum perubahan, balasan `<ok/>` dari edit-config lalu running-config sesudahnya, dan payload notifikasi Webex. Mode ini memakai server NETCONF simulasi lokal yang ada di file yang sama, bukan perangkat Cisco asli, tapi XML dan model YANG-nya sama persis.

## Cara menjalankan ke perangkat asli

Install ncclient dulu:

```
pip install ncclient
```

Isi alamat dan kredensial perangkat lewat environment variable (contoh di PowerShell, satu baris per perintah):

```
$env:NETCONF_HOST = "devnetsandboxiosxec8k.cisco.com"
```

```
$env:NETCONF_USERNAME = "username-dari-portal-devnet"
```

```
$env:NETCONF_PASSWORD = "password-dari-portal-devnet"
```

Kredensial sandbox Always-On Cisco sekarang unik per pengguna dan diambil dari portal developer.cisco.com setelah menekan Launch, jadi tidak ada username/password statis lagi. Setelah terisi, jalankan:

```
python netconf_automation.py 10.6.6.1 --perangkat
```

## Notifikasi Webex

Tanpa token, program menampilkan payload pesannya saja dan menulis status BELUM TERKIRIM. Supaya pesannya benar-benar terkirim, ambil access token dari developer.webex.com, buat room, lalu isi:

```
$env:WEBEX_ACCESS_TOKEN = "token-webex"
```

```
$env:WEBEX_ROOM_ID = "id-room-webex"
```

Jalankan lagi perintah yang sama, pesannya akan dikirim ke `POST https://webexapis.com/v1/messages`.

## Isi file

`netconf_automation.py` file barunya, `ip_checker.py` file lama dari repo yang diimpornya. Isi file baru: payload edit-config di atas, kelas server simulasi dengan datastore running, fungsi sesi perangkat asli, fungsi Webex, lalu alur utamanya. Tiap fungsi ada komentar bernomor di atasnya.
