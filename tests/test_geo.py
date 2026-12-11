from app.services import geo


def chain(a_up, b_up):
    a = geo.MockProvider("a", a_up, "Pakistan", "Lahore")
    b = geo.MockProvider("b", b_up, "Pakistan", "Karachi")
    return [a, b]


def test_provider_a_answers(monkeypatch):
    monkeypatch.setattr(geo.config, "GEO_MODE", "mock")
    assert geo.enrich("8.8.8.8", chain(True, True))["geo_provider"] == "a"


def test_falls_back_to_b(monkeypatch):
    monkeypatch.setattr(geo.config, "GEO_MODE", "mock")
    result = geo.enrich("8.8.8.8", chain(False, True))
    assert result["geo_provider"] == "b" and result["city"] == "Karachi"


def test_all_down_degrades_without_raising(monkeypatch):
    monkeypatch.setattr(geo.config, "GEO_MODE", "mock")
    assert geo.enrich("8.8.8.8", chain(False, False)) == {
        "country": None, "city": None, "geo_provider": None
    }


def test_private_ip_is_skipped_in_real_mode(monkeypatch):
    monkeypatch.setattr(geo.config, "GEO_MODE", "real")
    assert geo.enrich("192.168.1.5", chain(True, True))["geo_provider"] is None