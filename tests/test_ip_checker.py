"""Unit test Activity 4: input valid, API bermasalah, input tidak valid.
Jalankan: python -m unittest discover -s tests -v   (tanpa internet, API di-mock)
"""
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ip_checker


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        self.close()


def fake_opener(payload):
    def _open(request, timeout=10):
        return FakeResponse(json.dumps(payload).encode("utf-8"))
    return _open


class TestValidateIp(unittest.TestCase):
    def test_ipv4_valid(self):
        self.assertEqual(ip_checker.validate_ip("8.8.8.8"), ("IPv4", "8.8.8.8"))

    def test_ipv6_valid(self):
        version, ip = ip_checker.validate_ip("2001:4860:4860::8888")
        self.assertEqual(version, "IPv6")
        self.assertEqual(ip, "2001:4860:4860::8888")

    def test_input_tidak_valid(self):
        with self.assertRaises(ValueError):
            ip_checker.validate_ip("bukan-ip-123")


class TestFetchIpInfo(unittest.TestCase):
    def test_api_sukses(self):
        payload = {"status": "success", "query": "8.8.8.8", "country": "United States"}
        data = ip_checker.fetch_ip_info("8.8.8.8", opener=fake_opener(payload))
        self.assertEqual(data["country"], "United States")

    def test_api_gagal(self):
        payload = {"status": "fail", "message": "invalid query"}
        with self.assertRaises(RuntimeError):
            ip_checker.fetch_ip_info("x", opener=fake_opener(payload))

    def test_jaringan_bermasalah(self):
        def broken(request, timeout=10):
            raise urllib.error.URLError("no connection")
        with self.assertRaises(urllib.error.URLError):
            ip_checker.fetch_ip_info("8.8.8.8", opener=broken)


if __name__ == "__main__":
    unittest.main()
