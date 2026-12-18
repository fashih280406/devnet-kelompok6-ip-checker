"""
Project Activity 5 - Network Programmability and Automation
Kelompok 6 (3 TRK B): Fashih Nur Huda, Muhammad Habibie Fatonah,
Racita Jasmine Puteri Evan.

Ini lanjutan aplikasi yang sama dari Activity 3 dan 4, bukan aplikasi
baru. IP Checker di repo devnet-kelompok6-ip-checker dulu cuma mengecek
alamat IP lewat REST API; sekarang hasil pengecekan itu dipakai untuk
mengubah perangkat sungguhan lewat NETCONF.

Alurnya: IP yang dimasukkan divalidasi dulu memakai validate_ip() dari
ip_checker.py yang asli, fungsi yang sama yang diuji 6 unit test di
Activity 4. Kalau IP-nya tidak valid, program berhenti di situ dan
perangkat tidak disentuh sama sekali. Kalau valid, program menerapkan
IP itu ke interface Loopback6 lewat NETCONF dengan model YANG
ietf-interfaces (RFC 8343) dan ietf-ip (RFC 8344), sekalian mengisi
description GigabitEthernet2, lalu mengambil running-config sebelum
dan sesudahnya sebagai bukti.

Soal IP private: IP Loopback di perangkat memang biasanya private,
sedangkan ip-api.com menolak IP private dengan pesan "private range"
(ini yang kami temukan di Activity 4 waktu mencoba 192.168.1.13). Jadi
validasi formatnya tetap memakai fungsi lama untuk semua IP, sedangkan
pengecekan lokasi ke API hanya jalan untuk IP publik dan dilewati
dengan pesan yang jelas untuk IP private.

Cara jalan:
  python netconf_automation.py 10.6.6.1              -> simulasi lokal
  python netconf_automation.py 10.6.6.1 --perangkat  -> perangkat asli

Mode perangkat asli butuh NETCONF_HOST, NETCONF_USERNAME, dan
NETCONF_PASSWORD. Notifikasi Webex butuh WEBEX_ACCESS_TOKEN dan
WEBEX_ROOM_ID; kalau belum ada, program menampilkan payload pesannya
saja (dry-run) dan menulis jelas bahwa pesannya belum terkirim.
Semua kredensial dibaca dari environment variable, tidak ada yang
ditulis di kode.
"""

import argparse
import copy
import ipaddress
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET

# Fungsi lama dari repo Activity 3, diimpor apa adanya. File
# ip_checker.py di folder ini salinan persis dari repo, tidak diubah.
from ip_checker import fetch_ip_info, validate_ip

# Namespace model YANG yang dipakai, sesuai RFC 8343 dan RFC 8344.
NS_IF = "urn:ietf:params:xml:ns:yang:ietf-interfaces"
NS_IP = "urn:ietf:params:xml:ns:yang:ietf-ip"
NS_NC = "urn:ietf:params:xml:ns:netconf:base:1.0"
ET.register_namespace("", NS_IF)
ET.register_namespace("ip", NS_IP)

# 1. Menyusun payload edit-config dari IP yang sudah lolos validasi.
def buat_payload(versi, ip):
    # Bentuk XML-nya mengikuti ietf-interfaces dan ietf-ip, dan sama
    # persis untuk mode simulasi maupun perangkat asli. Loopback memakai
    # /32 untuk IPv4 dan /128 untuk IPv6, karena isinya satu alamat saja.
    keluarga = "ipv4" if versi == "IPv4" else "ipv6"
    prefix = 32 if versi == "IPv4" else 128
    return f"""<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface>
      <name>GigabitEthernet2</name>
      <description>Link LAN Kelompok 6 - diatur via NETCONF</description>
    </interface>
    <interface>
      <name>Loopback6</name>
      <description>Loopback Kelompok 6 - Activity 5</description>
      <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
      <enabled>true</enabled>
      <{keluarga} xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
        <address>
          <ip>{ip}</ip>
          <prefix-length>{prefix}</prefix-length>
        </address>
      </{keluarga}>
    </interface>
  </interfaces>
</config>"""

# 2. Memeriksa IP memakai IP Checker lama, sebelum perangkat disentuh.
def periksa_ip(masukan):
    # Ini gerbangnya. validate_ip() dari Activity 3 yang memutuskan,
    # jadi aturan validnya tidak ditulis ulang di sini dan tidak bisa
    # beda dari yang sudah diuji unit test Activity 4.
    try:
        versi, ip = validate_ip(masukan)
    except ValueError:
        print(f"DITOLAK: {masukan!r} bukan alamat IPv4/IPv6 yang benar.")
        print("Program berhenti di sini. Perangkat tidak disentuh,")
        print("running-config tidak dibaca dan tidak diubah sama sekali.")
        return None
    print(f"Lolos validasi IP Checker: {ip} ({versi})")
    if ipaddress.ip_address(ip).is_private:
        # ip-api.com menolak IP private ("private range"), dan IP
        # Loopback memang biasanya private, jadi pengecekan lokasinya
        # dilewati. Validasi formatnya tetap sudah jalan di atas.
        print("IP private, jadi pengecekan lokasi ke ip-api.com dilewati")
        print("(API itu menolak IP private dengan pesan \"private range\").")
    else:
        try:
            info = fetch_ip_info(ip)
            print(f"IP publik, kata ip-api.com: {info.get('city')}, "
                  f"{info.get('country')} - {info.get('isp')}")
        except Exception as salah:
            print(f"Pengecekan lokasi gagal ({salah}), konfigurasi lanjut.")
    print()
    return versi, ip


# Isi awal datastore running pada server simulasi. Perhatikan
# GigabitEthernet2 belum punya description dan Loopback6 belum ada.
RUNNING_AWAL = """<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
  <interface>
    <name>GigabitEthernet1</name>
    <description>Management</description>
    <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:ethernetCsmacd</type>
    <enabled>true</enabled>
  </interface>
  <interface>
    <name>GigabitEthernet2</name>
    <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:ethernetCsmacd</type>
    <enabled>true</enabled>
  </interface>
</interfaces>"""


class ServerNetconfSimulasi:
    """Server NETCONF simulasi lokal dengan datastore running sungguhan.

    Kelas ini bukan perangkat Cisco asli. Yang disimulasikan adalah
    perilaku NETCONF-nya: datastore running disimpan sebagai XML
    ietf-interfaces, <get-config> mengembalikan isinya, dan
    <edit-config> benar-benar mem-parsing payload lalu menggabungkannya
    (merge) ke datastore, jadi perubahan sebelum/sesudahnya nyata.
    """

    # 3. Menyiapkan datastore running simulasi dari konfigurasi awal.
    def __init__(self):
        self.running = ET.fromstring(RUNNING_AWAL)

    # 4. Menjawab RPC get-config dengan isi datastore running saat ini.
    def get_config(self, source="running"):
        return ET.tostring(copy.deepcopy(self.running), encoding="unicode")

    # 5. Menerapkan payload edit-config ke datastore dengan cara merge.
    def edit_config(self, payload, target="running"):
        akar = ET.fromstring(payload)
        interfaces = akar.find(f"{{{NS_IF}}}interfaces")
        if interfaces is None:
            raise ValueError("Payload tidak berisi <interfaces> ietf-interfaces.")
        for interface_baru in interfaces.findall(f"{{{NS_IF}}}interface"):
            nama = interface_baru.findtext(f"{{{NS_IF}}}name")
            lama = self._cari_interface(nama)
            if lama is None:
                # Interface belum ada (Loopback6), jadi ditambahkan utuh.
                self.running.append(copy.deepcopy(interface_baru))
            else:
                # Interface sudah ada, jadi hanya elemen di payload
                # yang ditimpa atau ditambahkan, sisanya tidak disentuh.
                self._gabung(lama, interface_baru)
        return "<rpc-reply><ok/></rpc-reply>"

    # 6. Mencari satu interface di datastore berdasarkan namanya.
    def _cari_interface(self, nama):
        for interface in self.running.findall(f"{{{NS_IF}}}interface"):
            if interface.findtext(f"{{{NS_IF}}}name") == nama:
                return interface
        return None

    # 7. Menggabungkan elemen payload ke elemen lama secara rekursif.
    def _gabung(self, lama, baru):
        for anak_baru in baru:
            anak_lama = lama.find(anak_baru.tag)
            if anak_lama is None:
                lama.insert(1, copy.deepcopy(anak_baru))
            elif len(anak_baru):
                self._gabung(anak_lama, anak_baru)
            else:
                anak_lama.text = anak_baru.text


# 8. Membuka sesi NETCONF ke perangkat asli memakai ncclient.
def buka_sesi_perangkat():
    # ncclient diimpor di sini supaya mode simulasi cukup memakai
    # library bawaan Python, tanpa perlu install apa pun.
    from ncclient import manager

    host = os.environ.get("NETCONF_HOST")
    username = os.environ.get("NETCONF_USERNAME")
    password = os.environ.get("NETCONF_PASSWORD")
    if not (host and username and password):
        sys.exit("Isi dulu NETCONF_HOST, NETCONF_USERNAME, NETCONF_PASSWORD.")
    return manager.connect(
        host=host, port=830, username=username, password=password,
        hostkey_verify=False, device_params={"name": "iosxe"},
    )


# 9. Merapikan XML supaya enak dibaca di terminal dan di laporan.
def rapikan_xml(teks_xml):
    akar = ET.fromstring(teks_xml)
    ET.indent(akar, space="  ")
    return ET.tostring(akar, encoding="unicode")


# 10. Menampilkan running-config dengan judul bagian yang jelas.
def tampilkan_running(judul, teks_xml):
    print("=" * 66)
    print(judul)
    print("=" * 66)
    print(rapikan_xml(teks_xml))
    print()


# 11. Menyiapkan isi pesan notifikasi Webex tentang perubahan yang dibuat.
def buat_pesan_webex(versi, ip):
    return (
        "**Activity 5 Kelompok 6 - NETCONF berhasil**\n\n"
        "Running-config sudah diubah lewat NETCONF "
        "(ietf-interfaces + ietf-ip):\n"
        f"- Loopback6 dibuat baru, IP {ip}/{'32' if versi == 'IPv4' else '128'} "
        f"({versi}, lolos validasi IP Checker), "
        "description \"Loopback Kelompok 6 - Activity 5\"\n"
        "- Description GigabitEthernet2 diisi "
        "\"Link LAN Kelompok 6 - diatur via NETCONF\""
    )


# 12. Mengirim pesan ke Webex, atau dry-run kalau token belum ada.
def kirim_webex(pesan):
    token = os.environ.get("WEBEX_ACCESS_TOKEN")
    room_id = os.environ.get("WEBEX_ROOM_ID")
    payload = {"roomId": room_id or "<WEBEX_ROOM_ID>", "markdown": pesan}
    print("=" * 66)
    print("NOTIFIKASI WEBEX")
    print("=" * 66)
    if not (token and room_id):
        # Tanpa token, pesan memang tidak bisa terkirim, jadi yang
        # ditampilkan payload persisnya dan statusnya ditulis jujur.
        print("Status : BELUM TERKIRIM (dry-run, token Webex belum ada)")
        print("Tujuan : POST https://webexapis.com/v1/messages")
        print("Payload yang disiapkan:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return False
    permintaan = urllib.request.Request(
        "https://webexapis.com/v1/messages",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(permintaan, timeout=15) as respons:
        print(f"Status : TERKIRIM (HTTP {respons.status})")
        print(json.dumps(json.loads(respons.read()), indent=2)[:600])
    return True


# 13. Menjalankan alurnya: validasi, sebelum, edit-config, sesudah, Webex.
def main():
    parser = argparse.ArgumentParser(description="Activity 5 Kelompok 6")
    parser.add_argument("ip", nargs="?", default="10.6.6.1",
                        help="IP untuk Loopback6, contoh 10.6.6.1")
    parser.add_argument("--perangkat", action="store_true",
                        help="jalankan ke perangkat asli via ncclient")
    args = parser.parse_args()

    # Gerbang IP Checker jalan paling dulu. Sesi ke perangkat baru
    # dibuka setelah IP-nya terbukti valid.
    hasil = periksa_ip(args.ip)
    if hasil is None:
        return 1
    versi, ip = hasil
    payload = buat_payload(versi, ip)

    if args.perangkat:
        sesi = buka_sesi_perangkat()
        print("Terhubung ke perangkat asli lewat NETCONF port 830.\n")
        ambil = lambda: str(sesi.get_config(source="running").data_xml)
        terapkan = lambda: str(sesi.edit_config(target="running", config=payload))
    else:
        sesi = ServerNetconfSimulasi()
        print("Mode simulasi lokal: server NETCONF simulasi, "
              "bukan perangkat Cisco asli.\n")
        ambil = sesi.get_config
        terapkan = lambda: sesi.edit_config(payload)

    tampilkan_running("RUNNING-CONFIG SEBELUM PERUBAHAN", ambil())
    print("Balasan <edit-config> dari server:", terapkan().strip(), "\n")
    tampilkan_running("RUNNING-CONFIG SESUDAH PERUBAHAN", ambil())
    kirim_webex(buat_pesan_webex(versi, ip))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
