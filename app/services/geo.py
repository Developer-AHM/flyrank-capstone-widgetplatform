import ipaddress
import logging

import httpx

from app import config

log = logging.getLogger("uvicorn.error")


class IpApiProvider:
    name = "a"

    def lookup(self, ip):
        r = httpx.get(
            f"http://ip-api.com/json/{ip}?fields=status,country,city",
            timeout=config.GEO_TIMEOUT_SECONDS,
        )
        r.raise_for_status()
        j = r.json()
        if j.get("status") != "success":
            raise RuntimeError("ip-api returned no result")
        return {"country": j.get("country"), "city": j.get("city")}


class IpapiCoProvider:
    name = "b"

    def lookup(self, ip):
        r = httpx.get(f"https://ipapi.co/{ip}/json/", timeout=config.GEO_TIMEOUT_SECONDS)
        r.raise_for_status()
        j = r.json()
        if j.get("error"):
            raise RuntimeError("ipapi.co returned an error")
        return {"country": j.get("country_name"), "city": j.get("city")}


class MockProvider:
    def __init__(self, name, up, country, city):
        self.name = name
        self.up = up
        self.country = country
        self.city = city

    def lookup(self, ip):
        if not self.up:
            raise ConnectionError(f"mock provider {self.name} is down")
        return {"country": self.country, "city": self.city}


mock_a = MockProvider("a", True, "Pakistan", "Lahore")
mock_b = MockProvider("b", True, "Pakistan", "Karachi")


def providers():
    if config.GEO_MODE == "mock":
        return [mock_a, mock_b]
    return [IpApiProvider(), IpapiCoProvider()]


def is_public(ip):
    try:
        return ipaddress.ip_address(ip).is_global
    except (ValueError, TypeError):
        return False


def enrich(ip, chain=None):
    if config.GEO_MODE != "mock" and not is_public(ip):
        return {"country": None, "city": None, "geo_provider": None}

    for provider in (chain if chain is not None else providers()):
        try:
            result = provider.lookup(ip)
            return {
                "country": result.get("country"),
                "city": result.get("city"),
                "geo_provider": provider.name,
            }
        except Exception as e:
            log.warning("geo provider %s failed: %s: %s", provider.name, type(e).__name__, e)
    return {"country": None, "city": None, "geo_provider": None}