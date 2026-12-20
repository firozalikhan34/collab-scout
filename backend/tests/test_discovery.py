from discovery import suggest, brave
def test_niche():
    assert suggest("travel tourism heritage")[0]=="Travel & History"
def test_unknown():
    assert suggest("xyz123")==[]
def test_no_api_key(monkeypatch):
    monkeypatch.delenv("BRAVE_API_KEY",raising=False)
    assert brave("unique offline test")==[]


def test_geography_evidence(monkeypatch):
    import discovery
    monkeypatch.setattr(discovery,"brave",lambda q:[
        {"url":"https://brand.example/contact","title":"Brand contact","description":"Mumbai, India. hello@brand.example"},
        {"url":"https://unknown.example/contact","title":"Unknown location","description":"hello@unknown.example"}])
    results=discovery.discover_web("Food & Cooking","Mumbai","India","national")
    assert len(results)==1
    assert results[0]["country"]=="India" and results[0]["city"]=="Mumbai"
    worldwide=discovery.discover_web("Food & Cooking","Mumbai","India","worldwide")
    assert len(worldwide)==2 and worldwide[1]["country"]==""
