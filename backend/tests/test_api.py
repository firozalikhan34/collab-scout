import os
os.environ["DATABASE_URL"]="sqlite:///./test_collabscout.db"
os.environ["JWT_SECRET"]="test-only-secret-at-least-32-characters"
from main import app, Base, engine
from fastapi.testclient import TestClient
import pytest
@pytest.fixture
def client():
    # Isolate the in-memory rate limiter just as we isolate the database.
    # Production rate-limit behavior is unchanged.
    from main import _rate_buckets, _rate_lock
    with _rate_lock:
        _rate_buckets.clear()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    try:
        with TestClient(app) as c:
            yield c
    finally:
        Base.metadata.drop_all(engine)
        with _rate_lock:
            _rate_buckets.clear()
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

def test_email_verification_without_smtp(client, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    r=client.post("/auth/register",json={"email":"paused@example.com","password":"strong-test-password"})
    assert r.status_code==201
    headers={"Authorization":"Bearer "+r.json()["access_token"]}
    assert client.post("/auth/resend-verification",headers=headers).status_code==503
    assert client.post("/auth/verify",json={"token":"x"*20}).status_code==400

def test_registration_verification(client, monkeypatch):
    import main
    messages=[]
    monkeypatch.setenv("SMTP_HOST","smtp.example.com")
    monkeypatch.setenv("SMTP_FROM","support@example.com")
    monkeypatch.setattr(main,"deliver_email",lambda cfg,msg:messages.append(msg))
    r=client.post("/auth/register",json={"email":"verify@example.com","password":"strong-test-password"})
    assert r.status_code==201
    assert len(messages)==1
    raw=messages[0].get_content().split("#",1)[1].split()[0]
    assert client.post("/auth/verify",json={"token":raw}).status_code==200
    assert client.post("/auth/verify",json={"token":raw}).status_code==400

def test_admin_settings_and_curated_brand(client, monkeypatch):
    import main
    from sqlalchemy.orm import Session
    from cryptography.fernet import Fernet
    monkeypatch.setenv("INTEGRATION_SETTINGS_KEY",Fernet.generate_key().decode())
    r=client.post("/auth/register",json={"email":"admin@example.com","password":"strong-test-password"})
    headers={"Authorization":"Bearer "+r.json()["access_token"]}
    assert client.get("/admin/settings",headers=headers).status_code==403
    monkeypatch.setitem(main.app.dependency_overrides,main.admin,lambda:object())
    r=client.put("/admin/settings/cashfree",headers=headers,json={"mode":"production","client_id":"merchant","client_secret":"secret-value","activate":True})
    assert r.status_code==200 and "secret-value" not in r.text
    assert r.json()["cashfree"]["active_mode"]=="production"
    with Session(engine) as s:
        assert "secret-value" not in s.get(main.IntegrationSetting,"cashfree_production").payload
    brand={"name":"Local Brand","niche":"Food & Cooking","city":"Mumbai","country":"India","email":"hello@example.com","website":"https://example.com","source":"https://example.com/contact"}
    assert client.post("/admin/brands",headers=headers,json=brand).status_code==422
    assert client.post("/admin/brands",headers=headers,json={**brand,"location_confirmed":True}).status_code==201
    assert client.post("/admin/brands",headers=headers,json={**brand,"location_confirmed":True}).status_code==201
    with Session(engine) as s:
        assert len(list(s.scalars(main.select(main.Brand))))==1

def test_social_connection_configuration(client, monkeypatch):
    from cryptography.fernet import Fernet
    monkeypatch.setenv("SOCIAL_TOKEN_KEY",Fernet.generate_key().decode())
    monkeypatch.setenv("YOUTUBE_CLIENT_ID","test-youtube-client")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET","test-youtube-secret")
    monkeypatch.setenv("YOUTUBE_REDIRECT_URI","http://localhost:8000/social/callback/youtube")
    monkeypatch.setenv("META_CLIENT_ID","test-meta-client")
    monkeypatch.setenv("META_REDIRECT_URI","http://localhost:8000/social/callback/facebook")
    monkeypatch.setenv("META_INSTAGRAM_REDIRECT_URI","http://localhost:8000/social/callback/instagram")
    monkeypatch.delenv("META_CLIENT_SECRET",raising=False)
    r=client.post("/auth/register",json={"email":"social@example.com","password":"strong-test-password"})
    headers={"Authorization":"Bearer "+r.json()["access_token"]}
    status=client.get("/social/config",headers=headers)
    assert status.status_code==200
    assert status.json()["youtube"]=={"ready":True,"missing":[]}
    assert status.json()["facebook"]=={"ready":False,"missing":["META_CLIENT_SECRET"]}
    assert status.json()["instagram"]=={"ready":False,"missing":["META_CLIENT_SECRET"]}
    youtube=client.post("/social/youtube/connect",headers=headers)
    assert youtube.status_code==200
    assert youtube.json()["url"].startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    for provider in ("facebook","instagram"):
        response=client.post(f"/social/{provider}/connect",headers=headers)
        assert response.status_code==503
        assert "META_CLIENT_SECRET" in response.json()["detail"]

def test_shortlist_and_contact_unlocks(client, monkeypatch):
    import main
    from sqlalchemy.orm import Session
    monkeypatch.setattr(main,"discover_local",lambda *_: [])
    monkeypatch.delenv("BRAVE_API_KEY",raising=False)
    with Session(engine) as session:
        session.add_all([main.Brand(name=f"Brand {i}",niche="Food & Cooking",city="Mumbai",country="India",website=f"https://brand{i}.example",email=f"hello@brand{i}.example",phone="",source=f"https://brand{i}.example/contact") for i in range(3)])
        session.commit()
    registered=client.post("/auth/register",json={"email":"shortlist@example.com","password":"strong-test-password"})
    headers={"Authorization":"Bearer "+registered.json()["access_token"]}
    profile={"name":"Creator","city":"Mumbai","country":"India","language":"English","social_links":[],"niche":"Food & Cooking"}
    assert client.put("/me/profile",headers=headers,json=profile).status_code==200
    search=client.post("/searches",headers=headers,json={"region":"local"})
    assert search.status_code==200
    data=search.json()
    assert len(data["results"])==3
    assert all(x["locked"] and "email" not in x and "source" not in x for x in data["results"])
    assert all(x["name"] and x["niche"] and x["source_host"] and x["sourced_at"] for x in data["results"])
    first,second,third=[x["brand_id"] for x in data["results"]]
    saved=client.post("/saved-brands",headers=headers,json={"brand_id":third})
    assert saved.status_code==201
    assert saved.json()["locked"] and "email" not in saved.json()
    assert client.patch(f"/saved-brands/{third}",headers=headers,json={"status":"contacted"}).json()["status"]=="contacted"
    assert client.get("/saved-brands",headers=headers).json()[0]["status"]=="contacted"
    other=client.post("/auth/register",json={"email":"other@example.com","password":"strong-test-password"})
    other_headers={"Authorization":"Bearer "+other.json()["access_token"]}
    assert client.post("/saved-brands",headers=other_headers,json={"brand_id":first}).status_code==404
    assert client.post(f"/searches/{data['id']}/unlock/{first}",headers=other_headers).status_code==404
    assert client.patch(f"/saved-brands/{third}",headers=other_headers,json={"status":"won"}).status_code==404
    for brand_id in (first,second):
        unlocked=client.post(f"/searches/{data['id']}/unlock/{brand_id}",headers=headers)
        assert unlocked.status_code==200
    assert client.post(f"/searches/{data['id']}/unlock/{first}",headers=headers).status_code==200
    assert client.post("/saved-brands",headers=headers,json={"brand_id":first}).json()["email"].startswith("hello@")
    assert client.post(f"/searches/{data['id']}/unlock/{third}",headers=headers).status_code==403
    assert next(x for x in client.get("/saved-brands",headers=headers).json() if x["brand_id"]==third)["locked"]
    assert client.delete(f"/saved-brands/{third}",headers=headers).status_code==200
    assert len(client.get("/saved-brands",headers=headers).json())==1


def test_media_kit_private_draft_and_owned_accounts(client):
    import main
    from sqlalchemy.orm import Session
    def headers(email):
        result=client.post("/auth/register",json={"email":email,"password":"strong-test-password"})
        assert result.status_code==201
        return {"Authorization":"Bearer "+result.json()["access_token"]}
    first=headers("kit-first@example.com")
    second=headers("kit-second@example.com")
    assert client.get("/me/media-kit").status_code in (401,403)
    assert client.get("/me/media-kit",headers=first).json()["draft"] is None
    with Session(engine) as s:
        user=s.scalar(main.select(main.User).where(main.User.email=="kit-first@example.com"))
        account=main.SocialSnapshot(user_id=user.id,platform="youtube",account_id="channel-one",metrics={"subscribers":100},encrypted_token="private-token")
        s.add(account);s.commit();aid=account.id
    draft={"display_name":"Creator One","bio":"Travel stories","theme":"editorial","selected_account_ids":[aid],
           "social_links":["https://example.com/creator"],"manual_metrics":[{"platform":"facebook","name":"My page","audience":0}],
           "offerings":[{"service":"Sponsored reel","rate":"INR 5000"}]}
    assert client.put("/me/media-kit",headers=second,json=draft).status_code==422
    response=client.put("/me/media-kit",headers=first,json=draft)
    assert response.status_code==200
    assert response.json()["draft"]["display_name"]=="Creator One"
    assert "private-token" not in response.text
    assert client.get("/me/media-kit",headers=second).json()["draft"] is None
    assert client.put("/me/media-kit",headers=first,json={**draft,"social_links":["javascript:alert(1)"]}).status_code==422
    assert client.put("/me/media-kit",headers=first,json={**draft,"manual_metrics":[{"platform":"instagram","audience":-1}]}).status_code==422
    assert client.put("/me/media-kit",headers=first,json={**draft,"user_id":999}).status_code==422
    with Session(engine) as s:
        s.delete(s.get(main.SocialSnapshot,aid));s.commit()
    assert client.get("/me/media-kit",headers=first).json()["draft"]["selected_account_ids"]==[]
    assert client.delete("/me/media-kit",headers=second).status_code==200
    assert client.get("/me/media-kit",headers=first).json()["draft"] is not None
    assert client.delete("/me/media-kit",headers=first).status_code==200
    assert client.get("/me/media-kit",headers=first).json()["draft"] is None


def test_portfolio_publish_privacy_and_lifecycle(client):
    import main
    from sqlalchemy.orm import Session
    def headers(email):
        r=client.post("/auth/register",json={"email":email,"password":"strong-test-password"})
        assert r.status_code==201
        return {"Authorization":"Bearer "+r.json()["access_token"]}
    owner=headers("portfolio-owner@example.com")
    other=headers("portfolio-other@example.com")
    with Session(engine) as s:
        u=s.scalar(main.select(main.User).where(main.User.email=="portfolio-owner@example.com"))
        snapshot=main.SocialSnapshot(user_id=u.id,platform="youtube",account_id="private-channel",metrics={"subscribers":99},encrypted_token="private-token")
        s.add(snapshot);s.commit();sid=snapshot.id
    draft={"display_name":"Test Creator","bio":"Making videos","niche":"Travel","location":"Indore",
           "contact_email":"business@example.com","social_links":["https://example.com/channel"],
           "selected_account_ids":[sid],"manual_metrics":[{"platform":"instagram","audience":100}],
           "offerings":[{"service":"Reel","rate":"INR 1000"}]}
    assert client.put("/me/media-kit",headers=owner,json=draft).status_code==200
    assert client.get("/public/creators/test-creator").status_code==404
    assert client.get("/me/portfolio").status_code in (401,403)
    assert client.put("/me/portfolio",headers=owner,json={"slug":"admin","confirm_public":True}).status_code==422
    assert client.put("/me/portfolio",headers=owner,json={"slug":"test-creator"}).status_code==422
    publish={"slug":"test-creator","confirm_public":True}
    assert client.put("/me/portfolio",headers=owner,json=publish).status_code==200
    public=client.get("/public/creators/test-creator")
    assert public.status_code==200 and public.headers["Cache-Control"]=="no-store"
    data=public.json()["portfolio"]
    assert data["display_name"]=="Test Creator"
    assert data["contact_email"]==data["location"]==""
    assert not data["manual_metrics"] and data["offerings"][0]["rate"]==""
    assert "selected_account_ids" not in public.text and "private-token" not in public.text
    assert "private-channel" not in public.text and "portfolio-owner@example.com" not in public.text
    assert client.get("/me/portfolio",headers=other).json()["slug"] is None
    assert client.put("/me/media-kit",headers=other,json={"display_name":"Other"}).status_code==200
    assert client.put("/me/portfolio",headers=other,json=publish).status_code==409
    assert client.put("/me/portfolio",headers=owner,json={**publish,"slug":"new-name"}).status_code==409
    assert client.put("/me/portfolio",headers=owner,json={**publish,"include_contact":True,"include_location":True,"include_metrics":True,"include_rates":True}).status_code==200
    data=client.get("/public/creators/test-creator").json()["portfolio"]
    assert data["contact_email"]=="business@example.com" and data["location"]=="Indore"
    assert data["manual_metrics"][0]["audience"]==100 and data["offerings"][0]["rate"]=="INR 1000"
    assert client.delete("/me/portfolio",headers=other).status_code==200
    assert client.get("/public/creators/test-creator").status_code==200
    assert client.delete("/me/portfolio",headers=owner).status_code==200
    assert client.get("/public/creators/test-creator").status_code==404
    assert client.put("/me/portfolio",headers=other,json=publish).status_code==409
    assert client.put("/me/portfolio",headers=owner,json=publish).status_code==200
    assert client.delete("/me/media-kit",headers=owner).status_code==200
    assert client.get("/public/creators/test-creator").status_code==404


def test_auth_rate_limit_remains_enabled(client):
    # Invalid requests still consume the route's per-minute budget.
    for _ in range(10):
        assert client.post("/auth/register",json={}).status_code==422
    assert client.post("/auth/register",json={}).status_code==429


def test_referral_rewards_and_contact_balance(client,monkeypatch):
    import main
    from sqlalchemy.orm import Session
    monkeypatch.setattr(main,"discover_local",lambda *_:[])
    monkeypatch.delenv("BRAVE_API_KEY",raising=False)
    def register(email,**kwargs):
        r=client.post("/auth/register",json={"email":email,"password":"strong-test-password",**kwargs})
        assert r.status_code==201,r.text
        return {"Authorization":"Bearer "+r.json()["access_token"]}
    def verify(email):
        with Session(engine) as s:
            u=s.scalar(main.select(main.User).where(main.User.email==email))
            u.email_verified=True;s.commit()
    profile={"name":"Creator","city":"Mumbai","country":"India","language":"English","social_links":["https://example.com/creator"],"niche":"Food & Cooking"}
    owner=register("ref-owner@example.com")
    assert client.post("/me/referrals/link",headers=owner).status_code==403
    verify("ref-owner@example.com")
    assert client.put("/me/profile",headers=owner,json=profile).status_code==200
    code=client.post("/me/referrals/link",headers=owner).json()["code"]
    assert code and client.post("/me/referrals/link",headers=owner).json()["code"]==code
    assert client.post("/auth/register",json={"email":"invalid@example.com","password":"strong-test-password","referral_code":"invalid"}).status_code==422
    invited=register("ref-invitee@example.com",referral_code=code)
    assert client.put("/me/profile",headers=invited,json=profile).status_code==200
    assert client.get("/me/referrals",headers=invited).json()["incoming_status"]=="pending"
    verify("ref-invitee@example.com")
    for _ in range(2):
        assert client.put("/me/profile",headers=invited,json=profile).status_code==200
    assert client.get("/me/referrals",headers=owner).json()["remaining"]==2
    assert client.get("/me/referrals",headers=invited).json()["remaining"]==2
    with Session(engine) as s:
        for i in range(5):
            s.add(main.Brand(name=f"Reward Brand {i}",niche="Food & Cooking",city="Mumbai",country="India",website=f"https://reward{i}.example",email=f"hi@reward{i}.example",phone="",source=f"https://reward{i}.example/contact"))
        s.commit()
    search=client.post("/searches",headers=owner,json={"region":"local"}).json()
    ids=[x["brand_id"] for x in search["results"]]
    for bid in ids[:4]:
        assert client.post(f"/searches/{search['id']}/unlock/{bid}",headers=owner).status_code==200
    assert client.post(f"/searches/{search['id']}/unlock/{ids[3]}",headers=owner).status_code==200
    assert client.post(f"/searches/{search['id']}/unlock/{ids[4]}",headers=owner).status_code==403
    summary=client.get("/me/referrals",headers=owner).json()
    assert summary["spent"]==2 and summary["remaining"]==0 and summary["rewarded_invites"]==1
    assert client.post("/searches",headers=owner,json={"region":"local"}).status_code==403

def test_brand_registration_review_and_role_separation(client,monkeypatch):
    import main
    from sqlalchemy.orm import Session
    body={"email":"brand-owner@example.com","password":"strong-test-password","account_type":"brand"}
    r=client.post("/auth/register",json=body)
    assert r.status_code==201 and r.json()["account_type"]=="brand"
    headers={"Authorization":"Bearer "+r.json()["access_token"]}
    assert client.get("/me",headers=headers).json()["account_type"]=="brand"
    assert client.get("/searches",headers=headers).status_code==403
    assert client.get("/me/media-kit",headers=headers).status_code==403
    assert client.get("/me/referrals",headers=headers).status_code==403
    assert client.get("/social",headers=headers).status_code==403
    assert client.post("/auth/login",json={"email":body["email"],"password":body["password"]}).json()["account_type"]=="brand"
    data={"company_name":"Example Company","contact_name":"Business Owner","website":"https://example.com","city":"Indore","country":"India","niche":"Food & Cooking"}
    assert client.get("/brand/profile",headers=headers).json()["status"]=="draft"
    assert client.put("/brand/profile",headers=headers,json=data).status_code==403
    with Session(engine) as s:
        user=s.scalar(main.select(main.User).where(main.User.email==body["email"]))
        user.email_verified=True;s.commit();uid=user.id
    assert client.put("/brand/profile",headers=headers,json={**data,"website":"javascript:alert(1)"}).status_code==422
    assert client.put("/brand/profile",headers=headers,json=data).json()["status"]=="pending"
    assert client.get("/admin/brand-accounts",headers=headers).status_code==403
    other=client.post("/auth/register",json={"email":"creator-only@example.com","password":"strong-test-password"})
    other_headers={"Authorization":"Bearer "+other.json()["access_token"]}
    assert client.get("/brand/profile",headers=other_headers).status_code==403
    monkeypatch.setitem(main.app.dependency_overrides,main.admin,lambda:object())
    assert client.get("/admin/brand-accounts",headers=headers).json()[0]["id"]==uid
    assert client.post(f"/admin/brand-accounts/{uid}/review",headers=headers,json={"decision":"rejected"}).status_code==422
    assert client.post(f"/admin/brand-accounts/{uid}/review",headers=headers,json={"decision":"approved"}).json()["status"]=="approved"
    assert client.put("/brand/profile",headers=headers,json=data).json()["status"]=="approved"
    assert client.put("/brand/profile",headers=headers,json={**data,"company_name":"Changed Company"}).json()["status"]=="pending"


def test_persistent_provider_budget(client,monkeypatch):
    import main,discovery
    from provider_budget import DEFAULT_POLICY,reserve_request,budget_scope
    from sqlalchemy.orm import Session
    from copy import deepcopy
    policy=deepcopy(DEFAULT_POLICY)
    policy["brave"].update(daily=3,monthly=4)
    policy["free_daily"]=1
    policy["monthly_budget_inr"]=1
    policy["brave_inr_per_1000"]=500
    with Session(engine) as s:
        s.add(main.ProviderBudget(id=1,policy=policy));s.commit()
    def reserve(provider,uid=1,tier="free"):
        return reserve_request(engine,main.ProviderBudget,main.ProviderUsage,provider,uid,tier)
    assert reserve("brave",1)
    assert not reserve("brave",1)
    assert reserve("brave",2)
    assert not reserve("brave",3,"admin")
    assert not reserve("crawler",3,"admin")
    monkeypatch.setenv("BRAVE_API_KEY","dummy")
    monkeypatch.setattr(discovery,"_brave",lambda q:[{"title":"cached"}])
    with discovery._lock:
        discovery._cache.clear();discovery._calls.clear()
        discovery._cache["cached-only"]=(discovery.time.monotonic(),[{"title":"cached"}])
    with budget_scope(lambda provider:reserve(provider,3,"admin")) as scope:
        assert discovery.brave("cached-only")==[{"title":"cached"}]
        assert discovery.brave("uncached")==[]
        assert "brave" in scope.blocked
    assert client.get("/admin/api-budget").status_code in (401,403)
    monkeypatch.setitem(main.app.dependency_overrides,main.admin,lambda:object())
    data=client.get("/admin/api-budget").json()
    assert data["usage"]["brave"]["month"]==2 and data["usage"]["brave"]["estimated_month_inr"]==1
    assert client.put("/admin/api-budget",json={**policy,"monthly_budget_inr":2}).status_code==200
    assert reserve("brave",3,"admin")
    assert not reserve("brave",4,"admin")

def test_campaign_marketplace_privacy_and_lifecycle(client,monkeypatch):
    import main
    from datetime import datetime,timezone,timedelta
    from sqlalchemy.orm import Session
    def register(email,role):
        r=client.post("/auth/register",json={"email":email,"password":"strong-test-password","account_type":role})
        assert r.status_code==201
        with Session(engine) as s:
            u=s.scalar(main.select(main.User).where(main.User.email==email));u.email_verified=True;s.commit();uid=u.id
        return {"Authorization":"Bearer "+r.json()["access_token"]},uid
    brand,bid=register("market-brand@example.com","brand")
    other,oid=register("market-other@example.com","brand")
    creator,cid=register("market-creator@example.com","creator")
    stranger,sid=register("market-stranger@example.com","creator")
    p={"company_name":"Market Company","contact_name":"Private Owner","website":"https://example.com","city":"Indore","country":"India","niche":"Food & Cooking"}
    for headers in (brand,other):
        assert client.put("/brand/profile",headers=headers,json=p).status_code==200
    campaign={"title":"Food creator collaboration","niche":"Food & Cooking","platform":"instagram","location":"India","description":"Create an original recipe reel for our upcoming product launch.","deliverables":"One sponsored reel","budget_min":1000,"budget_max":3000,"deadline":(datetime.now(timezone.utc).date()+timedelta(days=10)).isoformat(),"confirm_public":True}
    assert client.post("/brand/campaigns",headers=brand,json=campaign).status_code==403
    assert client.post("/brand/campaigns",headers=creator,json=campaign).status_code==403
    monkeypatch.setitem(main.app.dependency_overrides,main.admin,lambda:object())
    assert client.post(f"/admin/brand-accounts/{bid}/review",json={"decision":"approved"}).status_code==200
    assert client.post(f"/admin/brand-accounts/{oid}/review",json={"decision":"approved"}).status_code==200
    r=client.post("/brand/campaigns",headers=brand,json=campaign)
    assert r.status_code==201,r.text
    campaign_id=r.json()["id"]
    assert client.get("/public/campaigns").json()==[]
    assert client.post(f"/admin/campaigns/{campaign_id}/review",json={"decision":"approved"}).status_code==200
    public=client.get("/public/campaigns")
    assert len(public.json())==1 and "Private Owner" not in public.text and "market-brand@example.com" not in public.text
    application={"creator_name":"Creator","contact_email":"business@example.com","pitch":"I can make an original recipe video.","portfolio_url":"https://example.com/creator","quote_inr":2000,"confirm_share":True}
    assert client.post(f"/campaigns/{campaign_id}/apply",headers=creator,json={**application,"confirm_share":False}).status_code==422
    assert client.post(f"/campaigns/{campaign_id}/apply",headers=creator,json=application).status_code==201
    assert client.post(f"/campaigns/{campaign_id}/apply",headers=creator,json=application).status_code==409
    assert client.get("/me/campaign-applications",headers=stranger).json()==[]
    assert client.get(f"/brand/campaigns/{campaign_id}/applications",headers=other).status_code==404
    assert client.get(f"/brand/campaigns/{campaign_id}/applications",headers=brand).json()[0]["contact_email"]=="business@example.com"
    assert client.put(f"/brand/campaigns/{campaign_id}",headers=brand,json=campaign).status_code==409
    assert client.patch(f"/brand/campaigns/{campaign_id}/applications/{cid}",headers=other,json={"status":"accepted"}).status_code==404
    assert client.patch(f"/brand/campaigns/{campaign_id}/applications/{cid}",headers=brand,json={"status":"shortlisted"}).status_code==200
    assert client.post(f"/campaigns/{campaign_id}/withdraw",headers=creator).status_code==200
    assert client.get(f"/brand/campaigns/{campaign_id}/applications",headers=brand).json()==[]
    assert client.patch(f"/brand/campaigns/{campaign_id}/applications/{cid}",headers=brand,json={"status":"accepted"}).status_code==409
    assert client.post(f"/brand/campaigns/{campaign_id}/close",headers=brand).status_code==200
    assert client.get(f"/public/campaigns/{campaign_id}").status_code==404
    assert client.post(f"/campaigns/{campaign_id}/apply",headers=stranger,json=application).status_code==409


def test_budget_counts_outbound_attempt_and_not_cache(client,monkeypatch):
    import main,discovery,httpx
    from provider_budget import DEFAULT_POLICY,reserve_request,budget_scope
    from sqlalchemy.orm import Session
    from copy import deepcopy
    policy=deepcopy(DEFAULT_POLICY)
    policy["brave"].update(daily=2,monthly=2)
    with Session(engine) as s:
        s.add(main.ProviderBudget(id=1,policy=policy));s.commit()
    monkeypatch.setenv("BRAVE_API_KEY","dummy")
    attempts=[]
    def fake(query):
        attempts.append(query)
        if query=="fails":
            raise httpx.ConnectError("test network failure")
        return [{"title":"Brand"}]
    monkeypatch.setattr(discovery,"_brave",fake)
    with discovery._lock:
        discovery._cache.clear();discovery._calls.clear()
    with budget_scope(lambda p:reserve_request(engine,main.ProviderBudget,main.ProviderUsage,p,42,"free")) as scope:
        assert discovery.brave("one")==[{"title":"Brand"}]
        assert discovery.brave("one")==[{"title":"Brand"}]
        with pytest.raises(httpx.ConnectError):
            discovery.brave("fails")
        assert discovery.brave("blocked")==[]
        assert "brave" in scope.blocked
    assert attempts==["one","fails"]
    with Session(engine) as s:
        data=main.budget_summary(s,main.ProviderBudget,main.ProviderUsage)
        assert data["usage"]["brave"]["today"]==2
        assert data["usage"]["brave"]["estimated_month_inr"]==1
