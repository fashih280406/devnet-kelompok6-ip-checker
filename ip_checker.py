"""Cek informasi IPv4/IPv6 lewat REST API (ip-api.com, tanpa API key).

Activity 3 (Social Coding) - DevNet Kelompok 6.
Jalankan:  python ip_checker.py 8.8.8.8
           python ip_checker.py 2001:4860:4860::8888
Tanpa argumen: mengecek IP publik perangkat ini.
"""
import ipaddress
import json
import sys
import urllib.error
import urllib.request

API_URL = "http://ip-api.com/json/{query}?fields=status,message,query,country,regionName,city,isp,org,as,lat,lon,timezone"


def validate_ip(value):
    """Kembalikan ('IPv4'|'IPv6', ip ternormalisasi) atau lempar ValueError."""
    ip = ipaddress.ip_address(value.strip())
    return ("IPv4" if ip.version == 4 else "IPv6"), str(ip)


def fetch_ip_info(query, opener=urllib.request.urlopen, timeout=10):
    """Ambil info IP dari REST API. Kembalikan dict hasil JSON."""
    url = API_URL.format(query=query)
    request = urllib.request.Request(url, headers={"User-Agent": "devnet-kelompok6-ip-checker/1.0"})
    with opener(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    if data.get("status") != "success":
        raise RuntimeError(data.get("message", "API mengembalikan status gagal"))
    return data


def format_result(version, data):
    lines = [
        f"IP        : {data.get('query', '-')}",
        f"Versi     : {version}",
        f"Negara    : {data.get('country', '-')}",
        f"Wilayah   : {data.get('regionName', '-')}",
        f"Kota      : {data.get('city', '-')}",
        f"ISP       : {data.get('isp', '-')}",
        f"Organisasi: {data.get('org', '-')}",
        f"AS        : {data.get('as', '-')}",
        f"Koordinat : {data.get('lat', '-')}, {data.get('lon', '-')}",
        f"Zona waktu: {data.get('timezone', '-')}",
    ]
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    query = argv[0] if argv else ""
    try:
        if query:
            version, query = validate_ip(query)
        else:
            version = "publik (otomatis)"
        data = fetch_ip_info(query)
    except ValueError:
        print(f"Input tidak valid: {query!r} bukan alamat IPv4/IPv6 yang benar.")
        return 1
    except (urllib.error.URLError, RuntimeError, TimeoutError) as exc:
        print(f"Gagal mengambil data dari API: {exc}")
        return 1
    print(format_result(version, data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
