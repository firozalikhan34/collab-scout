import os
os.environ["DATABASE_URL"]="sqlite:///./test_collabscout.db"
os.environ["JWT_SECRET"]="test-only-secret-at-least-32-characters"
from main import app, Base, engine
from fastapi.testclient import TestClient
import pytest
@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c: yield c
    Base.metadata.drop_all(engine)
def test_auth(client):
    body={"email":"creator@example.com","password":"strong-test-password"}
    r=client.post("/auth/register",json=body)
    assert r.status_code==201
    headers={"Authorization":"Bearer "+r.json()["access_token"]}
    assert client.get("/me",headers=headers).json()["plan"]=="free"
    assert client.post("/auth/register",json=body).status_code==409
    assert client.get("/admin/overview",headers=headers).status_code==403
    assert client.post("/searches",headers=headers,json={"region":"local"}).status_code==400
def test_prices(client):
    assert [p["price"] for p in client.get("/plans").json()]==[0,449,799,1499]
