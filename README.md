# IP Checker — DevNet Kelompok 6

Aplikasi CLI Python untuk mengecek informasi alamat IPv4/IPv6 lewat REST API ip-api.com. Tidak perlu API key, hanya memakai library standar Python.

## Cara menjalankan

```bash
python ip_checker.py 8.8.8.8
python ip_checker.py 2001:4860:4860::8888
python ip_checker.py
```

Tanpa alamat, program mengecek IP publik perangkat ini.

## Cara menjalankan test

```bash
python -m unittest discover -s tests -v
```

Test tidak butuh internet karena respons API di-mock.

## Backlog

- PB-01 Riset endpoint REST API cek IP — Fashih — Done
- PB-02 Tampilan hasil rapi di CLI — Habibie — Done
- PB-03 README dan dokumentasi — Racita — Done
- PB-04 Validasi input IPv4/IPv6 dan penanganan error — Activity 4 — Done
- PB-05 Unit test dan pipeline CI/CD — Activity 4 — Done

## CI/CD

Setiap push dan Pull Request menjalankan GitHub Actions di `.github/workflows/ci.yml`: checkout, setup Python, lalu unit test.

## Tim

- Fashih Nur Huda — Scrum Leader dan Lead Developer
- Muhammad Habibie Fatonah — Developer
- Racita Jasmine Puteri Evan — Product Owner dan Tester

Catatan: input alamat IP divalidasi sebagai IPv4/IPv6 sebelum dikirim ke REST API.
