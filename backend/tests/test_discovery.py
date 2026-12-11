from discovery import suggest, brave
def test_niche():
    assert suggest("travel tourism heritage")[0]=="Travel & History"
def test_unknown():
    assert suggest("xyz123")==[]
def test_no_api_key(monkeypatch):
    monkeypatch.delenv("BRAVE_API_KEY",raising=False)
    assert brave("unique offline test")==[]
