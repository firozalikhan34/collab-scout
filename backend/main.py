import os
from typing import Literal
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from urllib.parse import urlparse
from collections import defaultdict, deque
from threading import Lock
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, BigInteger, JSON, select, DateTime, Text, func, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from pwdlib import PasswordHash
import jwt
load_dotenv()
secret = os.environ["JWT_SECRET"]
if len(secret) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
class Base(DeclarativeBase): pass
class IntegrationSetting(Base):
    __tablename__ = "integration_settings"
    name: Mapped[str] = mapped_column(String(50), primary_key=True)
    payload: Mapped[str] = mapped_column(Text)
from integration_settings import IntegrationStore, deliver_email
integrations = IntegrationStore(IntegrationSetting)
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password: Mapped[str] = mapped_column(String(255))
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
    plan: Mapped[str] = mapped_column(String(20), default="free")
    email_verified: Mapped[bool]=mapped_column(default=False)
    auth_version: Mapped[int]=mapped_column(default=0)
    paid_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    account_type: Mapped[str] = mapped_column(String(20), default="creator")
    referral_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    referral_reward_count: Mapped[int] = mapped_column(Integer,default=0)
    referral_bonus_earned: Mapped[int] = mapped_column(Integer,default=0)
    referral_bonus_used: Mapped[int] = mapped_column(Integer,default=0)

class CreatorReferral(Base):
    __tablename__ = "creator_referrals"
    invitee_id: Mapped[int] = mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    referrer_id: Mapped[int] = mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    status: Mapped[str] = mapped_column(String(20),default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime,default=lambda:datetime.now(timezone.utc).replace(tzinfo=None))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime,nullable=True)

class BrandAccountProfile(Base):
    __tablename__ = "brand_account_profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20),default="pending",index=True)
    review_note: Mapped[str] = mapped_column(String(500),default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime)
class CreatorMediaKit(Base):
    __tablename__ = "creator_media_kits"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

class CreatorPortfolio(Base):
    __tablename__ = "creator_portfolios"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    slug: Mapped[str] = mapped_column(String(50), unique=True)
    published: Mapped[bool] = mapped_column(default=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    options: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime)

class Campaign(Base):
    __tablename__="campaigns"
    id: Mapped[int]=mapped_column(primary_key=True)
    brand_user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    payload: Mapped[dict]=mapped_column(JSON)
    niche: Mapped[str]=mapped_column(String(100),index=True)
    platform: Mapped[str]=mapped_column(String(20))
    deadline: Mapped[str]=mapped_column(String(10),index=True)
    status: Mapped[str]=mapped_column(String(20),default="pending",index=True)
    review_note: Mapped[str]=mapped_column(String(500),default="")
    updated_at: Mapped[datetime]=mapped_column(DateTime)

class CampaignApplication(Base):
    __tablename__="campaign_applications"
    campaign_id: Mapped[int]=mapped_column(ForeignKey("campaigns.id",ondelete="CASCADE"),primary_key=True)
    creator_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True,index=True)
    payload: Mapped[dict]=mapped_column(JSON)
    status: Mapped[str]=mapped_column(String(20),default="submitted")
    created_at: Mapped[datetime]=mapped_column(DateTime)
    updated_at: Mapped[datetime]=mapped_column(DateTime)

class ProviderBudget(Base):
    __tablename__="provider_budget"
    id: Mapped[int]=mapped_column(primary_key=True)
    policy: Mapped[dict]=mapped_column(JSON)

class ProviderUsage(Base):
    __tablename__="provider_usage"
    provider: Mapped[str]=mapped_column(String(20),primary_key=True)
    period: Mapped[str]=mapped_column(String(10),primary_key=True)
    scope: Mapped[str]=mapped_column(String(40),primary_key=True)
    requests: Mapped[int]=mapped_column(Integer,default=0)
    estimated_milli_inr: Mapped[int]=mapped_column(BigInteger,default=0)

class Search(Base):
    __tablename__ = "searches"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    niche: Mapped[str] = mapped_column(String(100))
    results: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
class Brand(Base):
    __tablename__ = "brands"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    niche: Mapped[str] = mapped_column(String(100), index=True)
    country: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100))
    website: Mapped[str] = mapped_column(String(500))
    email: Mapped[str] = mapped_column(String(254), default="")
    phone: Mapped[str] = mapped_column(String(50), default="")
    source: Mapped[str] = mapped_column(String(500))
    curated: Mapped[bool] = mapped_column(default=False)
    sourced_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
class SavedBrand(Base):
    __tablename__ = "saved_brands"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(20), default="saved")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
app = FastAPI(title="CollabScout")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN","http://localhost:5173")], allow_methods=["*"], allow_headers=["*"])
_rate_lock=Lock()
_rate_buckets={}
@app.middleware("http")
async def security_middleware(request,call_next):
    import time
    path=request.url.path
    if request.method=="POST" and (path.endswith("/apply") or path in ("/auth/login","/auth/register","/auth/google","/niches","/searches","/payments/checkout","/auth/forgot","/auth/resend-verification","/auth/reset","/auth/verify","/admin/brands/discover","/admin/settings/smtp/test","/brand/campaigns")):
        key=(request.client.host if request.client else "unknown",path)
        now=time.monotonic()
        with _rate_lock:
            for k in list(_rate_buckets):
                if not _rate_buckets[k] or now-_rate_buckets[k][-1]>=60: del _rate_buckets[k]
            if key not in _rate_buckets and len(_rate_buckets)>=10000:
                return JSONResponse({"detail":"Server busy"},status_code=429)
            bucket=_rate_buckets.setdefault(key,deque())
            while bucket and now-bucket[0]>=60: bucket.popleft()
            if len(bucket)>=10: return JSONResponse({"detail":"Too many requests"},status_code=429,headers={"Retry-After":"60"})
            bucket.append(now)
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="no-referrer"
    if path.startswith(("/me","/searches","/saved-brands","/auth","/payments","/admin")): response.headers["Cache-Control"]="no-store"
    return response
def db():
    with Session(engine) as session: yield session
passwords = PasswordHash.recommended()
bearer = HTTPBearer()
def current(auth=Depends(bearer), s=Depends(db)):
    try:
        claims=jwt.decode(auth.credentials,secret,algorithms=["HS256"])
        uid = int(claims["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401,"Invalid session")
    user = s.get(User,uid)
    if not user or claims.get("ver",0)!=user.auth_version: raise HTTPException(401,"Invalid session")
    if user.plan != "free" and (not user.paid_until or user.paid_until <= datetime.now(timezone.utc).replace(tzinfo=None)):
        user.plan = "free"
        s.commit()
    return user
def creator(u=Depends(current)):
    if u.account_type!="creator": raise HTTPException(403,"Creator account required")
    return u

def brand_account(u=Depends(current)):
    if u.account_type!="brand": raise HTTPException(403,"Brand account required")
    return u

from growth_accounts import REFERRAL_REWARD, REFERRAL_CAP, profile_complete, BrandProfileInput, BrandReviewInput

class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
class RegisterCredentials(Credentials):
    account_type: Literal["creator","brand"]="creator"
    referral_code: str = Field(default="",max_length=32)

class Profile(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    city: str = Field(min_length=1,max_length=100)
    country: str = Field(min_length=1,max_length=100)
    language: str = Field(max_length=50)
    social_links: list[str] = Field(max_length=10)
    niche: str = Field(min_length=1,max_length=100)
def token(user):
    return {"access_token":jwt.encode({"sub":str(user.id),"ver":user.auth_version,"exp":datetime.now(timezone.utc)+timedelta(hours=12)},secret,algorithm="HS256"),"account_type":user.account_type}
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/auth/register",status_code=201)
def register(body:RegisterCredentials,background_tasks:BackgroundTasks,s=Depends(db)):
    from sqlalchemy.exc import IntegrityError
    referrer=lookup_referrer(s,body.referral_code,body.account_type)
    u=User(email=body.email.lower(),password=passwords.hash(body.password),account_type=body.account_type)
    s.add(u)
    try:
        s.flush()
        attach_referral(s,u,referrer)
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409,"Email already registered")
    background_tasks.add_task(send_registration_verification,u.id)
    return token(u)
@app.post("/auth/login")
def login(body:Credentials,s=Depends(db)):
    u=s.scalar(select(User).where(User.email==body.email.lower()))
    if not u or not u.password or not passwords.verify(body.password,u.password): raise HTTPException(401,"Invalid credentials")
    return token(u)
@app.get("/me")
def me(u=Depends(current),s=Depends(db)):
    try: available=integrations.smtp_ready(integrations.smtp(s))
    except HTTPException: available=False
    return {"email":u.email,"profile":u.profile,"plan":u.plan,"email_verified":u.email_verified,"email_verification_available":available,"account_type":u.account_type,"referral_bonus_remaining":max(0,u.referral_bonus_earned-u.referral_bonus_used)}
@app.put("/me/profile")
def profile(body:Profile,u=Depends(creator),s=Depends(db)):
    limits={"free":1,"starter":1,"growth":3,"professional":10}
    if len(body.social_links)>limits[u.plan]: raise HTTPException(403,"Social account limit exceeded")
    if body.niche not in NICHES: raise HTTPException(422,"Choose a supported niche")
    for link in body.social_links:
        parsed=urlparse(link)
        if len(link)>500 or parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password: raise HTTPException(422,"Enter valid HTTPS social links")
    u=s.scalar(select(User).where(User.id==u.id).with_for_update().execution_options(populate_existing=True))
    u.profile=body.model_dump()
    qualify_referral(s,u)
    s.commit()
    return u.profile
@app.get("/plans")
def plans():
    return [{"id":"free","price":0,"searches":1,"contacts":2},{"id":"starter","price":449,"searches":5,"contacts":50},{"id":"growth","price":799,"searches":15,"contacts":150},{"id":"professional","price":1499,"searches":40,"contacts":400}]

from discovery import suggest, brave, discover_local, discover_web, web_candidates, NICHES
from provider_budget import BudgetPolicy,budget_scope,reserve_request,budget_summary

def discovery_budget(u,administrator=False):
    tier="admin" if administrator else "free" if u.plan=="free" else "paid"
    uid=u.id
    return budget_scope(lambda provider:reserve_request(engine,ProviderBudget,ProviderUsage,provider,uid,tier))
from typing import Literal
import httpx
class NicheRequest(BaseModel):
    link: str = Field(max_length=500)
    name: str = Field(default="",max_length=100)
@app.post("/niches")
def niches(body:NicheRequest,u=Depends(creator)):
    text=body.name+" "+body.link
    try:
        with discovery_budget(u):
            text+=" "+" ".join(x.get("title","")+" "+x.get("description","") for x in brave(text)[:5])
    except httpx.HTTPError: pass
    return {"suggestions":suggest(text),"all":list(NICHES)}
class SearchRequest(BaseModel):
    region: Literal["local","national","worldwide"]="local"
def brand_card(brand, unlocked=False):
    source_host=urlparse(brand.source).hostname or "Public listing"
    card={"brand_id":brand.id,"name":brand.name,"niche":brand.niche,"city":brand.city,"country":brand.country,"website":brand.website,"source_host":source_host,"sourced_at":brand.sourced_at,"contact_types":[kind for kind,value in (("email",brand.email),("phone",brand.phone)) if value],"locked":not unlocked}
    if unlocked: card.update(email=brand.email,phone=brand.phone,source=brand.source)
    return card
def visible(row,s):
    ids=[x.get("brand_id") for x in row.results if x.get("brand_id")]
    brands={b.id:b for b in s.scalars(select(Brand).where(Brand.id.in_(ids)))} if ids else {}
    results=[]
    for x in row.results:
        brand=brands.get(x.get("brand_id"))
        if brand: results.append(brand_card(brand,not x.get("locked",True)))
        else: results.append({"brand_id":x.get("brand_id"),"name":x.get("name","Brand unavailable"),"locked":True})
    return {"id":row.id,"niche":row.niche,"results":results,"created_at":row.created_at}
@app.get("/searches")
def history(u=Depends(creator),s=Depends(db)):
    return [visible(x,s) for x in s.scalars(select(Search).where(Search.user_id==u.id).order_by(Search.id.desc()))]
def upsert_brand(s,item,curated=False):
    # Preserve existing brand IDs and their user history. Only enrich unknown geography
    # from provider evidence; an administrator can explicitly confirm/correct it.
    q=select(Brand).where(Brand.niche==item["niche"])
    source_match=(Brand.source==item["source"])
    contact_match=(Brand.website==item["website"]) & (Brand.email==item["email"])
    if not item["email"]:
        contact_match=(Brand.website==item["website"]) & (Brand.phone==item["phone"])
    if not item["website"]:
        contact_match=source_match
    existing=s.scalar(q.where(source_match | contact_match).order_by(Brand.id))
    if existing:
        if curated:
            for key,value in item.items(): setattr(existing,key,value)
            existing.curated=True
            existing.sourced_at=datetime.now(timezone.utc).replace(tzinfo=None)
        elif not existing.curated:
            if item["country"] and not existing.country:
                existing.country=item["country"]
            if item["city"] and not existing.city and existing.country.casefold()==item["country"].casefold():
                existing.city=item["city"]
        return existing
    brand=Brand(**item,curated=curated)
    s.add(brand)
    return brand


def blended_brands(s,q):
    # Keep curated entries and externally discovered entries in the same results.
    curated=list(s.scalars(q.where(Brand.curated.is_(True)).order_by(Brand.id.desc()).limit(20)))
    external=list(s.scalars(q.where(Brand.curated.is_(False)).order_by(Brand.id.desc()).limit(20)))
    result=[]
    for i in range(max(len(curated),len(external))):
        if i<len(curated): result.append(curated[i])
        if i<len(external): result.append(external[i])
    return result[:20]


@app.post("/searches")
def search(body:SearchRequest,u=Depends(creator),s=Depends(db)):
    u=s.scalar(select(User).where(User.id==u.id).with_for_update().execution_options(populate_existing=True))
    p=u.profile
    if not p or not p.get("niche"): raise HTTPException(400,"Confirm your niche first")
    if body.region=="worldwide" and u.plan in ("free","starter"): raise HTTPException(403,"Upgrade for worldwide search")
    limits={"free":1,"starter":5,"growth":15,"professional":40}
    max_search=limits[u.plan]
    all_rows=list(s.scalars(select(Search).where(Search.user_id==u.id)))
    month=datetime.now(timezone.utc).replace(day=1,hour=0,minute=0,second=0,microsecond=0,tzinfo=None)
    rows=[r for r in all_rows if u.plan=="free" or r.created_at>=month]
    if len(rows)>=max_search: raise HTTPException(403,"Search quota reached")
    q=select(Brand).where(Brand.niche==p["niche"]).where((Brand.email!="") | (Brand.phone!=""))
    if body.region!="worldwide": q=q.where(func.lower(func.trim(Brand.country))==p["country"].strip().lower())
    if body.region=="local": q=q.where(func.lower(func.trim(Brand.city))==p["city"].strip().lower())
    provider_failed=False
    # Reuse stored contacts first. A sufficient cache avoids all external calls.
    cached_count=lambda: len(list(s.scalars(q.limit(20))))
    with discovery_budget(u) as budget:
        if body.region=="local" and cached_count()<20:
            try:
                for item in discover_local(p["niche"],p["city"].strip(),p["country"].strip()):
                    upsert_brand(s,item)
                s.flush()
            except httpx.HTTPError:
                provider_failed=True
        if cached_count()<20 and os.getenv("BRAVE_API_KEY"):
            try:
                for item in discover_web(p["niche"],p["city"].strip(),p["country"].strip(),body.region):
                    upsert_brand(s,item)
                s.flush()
            except httpx.HTTPError:
                provider_failed=True
    brands=blended_brands(s,q)
    if not brands:
        if provider_failed: raise HTTPException(503,"Discovery provider unavailable; retry later")
        if budget.blocked:
            return {"results":[],"message":"External discovery limit reached; no search credit used. Try again later."}
        return {"results":[],"message":"No sourced contacts found; no search credit used"}
    results=[{"locked":True,"brand_id":b.id} for b in brands[:20]]
    row=Search(user_id=u.id,niche=p["niche"],results=results)
    s.add(row);s.commit();s.refresh(row)
    return visible(row,s)

# Cashfree hosted checkout; entitlement granted only after server-side verification.
import uuid
from decimal import Decimal
class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    plan: Mapped[str] = mapped_column(String(20))
    amount: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    gateway_mode: Mapped[str] = mapped_column(String(20), default="sandbox")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
PRICES={"starter":449,"growth":799,"professional":1499}
class Checkout(BaseModel):
    plan: Literal["starter","growth","professional"]
    phone: str = Field(pattern=r"^[6-9][0-9]{9}$")
def cashfree(method,path,body=None,*,s,mode):
    cfg=integrations.cashfree(s,mode)
    cid,key=cfg.get("client_id"),cfg.get("client_secret")
    if not cid or not key: raise HTTPException(503,"Payment gateway not configured for "+mode)
    base="https://api.cashfree.com/pg" if mode=="production" else "https://sandbox.cashfree.com/pg"
    try:
        with httpx.Client(timeout=20) as client:
            r=client.request(method,base+path,json=body,headers={"x-client-id":cid,"x-client-secret":key,"x-api-version":"2023-08-01"})
            r.raise_for_status()
            return r.json()
    except (httpx.HTTPError,ValueError):
        raise HTTPException(502,"Cashfree request failed")
@app.post("/payments/checkout")
def checkout(body:Checkout,u=Depends(creator),s=Depends(db)):
    mode=integrations.mode(s)
    order=Payment(id="cs_"+uuid.uuid4().hex,user_id=u.id,plan=body.plan,amount=PRICES[body.plan],gateway_mode=mode)
    s.add(order);s.commit()
    origin=os.getenv("FRONTEND_ORIGIN","http://localhost:5173").rstrip("/")
    data=cashfree("POST","/orders",{"order_id":order.id,"order_amount":order.amount,"order_currency":"INR","customer_details":{"customer_id":str(u.id),"customer_email":u.email,"customer_phone":body.phone},"order_meta":{"return_url":origin+"/dashboard?order_id="+order.id}},s=s,mode=mode)
    return {"order_id":order.id,"payment_session_id":data["payment_session_id"],"mode":mode}
@app.post("/payments/{order_id}/verify")
def verify_payment(order_id:str,u=Depends(creator),s=Depends(db)):
    return reconcile(order_id,s,u.id)
def reconcile(order_id,s,user_id=None):
    q=select(Payment).where(Payment.id==order_id)
    if user_id is not None: q=q.where(Payment.user_id==user_id)
    order=s.scalar(q.with_for_update())
    if order: u=s.get(User,order.user_id)
    if not order: raise HTTPException(404,"Order not found")
    if order.status=="paid": return {"status":"paid","plan":u.plan,"mode":order.gateway_mode,"entitlement_granted":order.gateway_mode=="production"}
    data=cashfree("GET","/orders/"+order.id,s=s,mode=order.gateway_mode)
    if data.get("order_status")!="PAID": return {"status":"pending"}
    if data.get("order_id")!=order.id or data.get("order_currency")!="INR" or Decimal(str(data.get("order_amount")))!=Decimal(order.amount):
        raise HTTPException(409,"Payment details mismatch")
    if order.gateway_mode=="sandbox":
        order.status="paid";s.commit()
        return {"status":"paid","plan":u.plan,"mode":"sandbox","entitlement_granted":False}
    u=s.scalar(select(User).where(User.id==u.id).with_for_update())
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    u.paid_until=max(now,u.paid_until or now)+timedelta(days=30) if u.plan==order.plan else now+timedelta(days=30)
    u.plan=order.plan
    order.status="paid"
    s.commit()
    return {"status":"paid","plan":u.plan,"paid_until":u.paid_until,"mode":"production","entitlement_granted":True}
@app.get("/payments")
def payment_history(u=Depends(creator),s=Depends(db)):
    return [{"id":p.id,"plan":p.plan,"amount":p.amount,"status":p.status,"mode":p.gateway_mode} for p in s.scalars(select(Payment).where(Payment.user_id==u.id).order_by(Payment.created_at.desc()))]

@app.post("/searches/{search_id}/unlock/{brand_id}")
def unlock_search(search_id:int,brand_id:int,u=Depends(creator),s=Depends(db)):
    u=s.scalar(select(User).where(User.id==u.id).with_for_update().execution_options(populate_existing=True))
    row=s.scalar(select(Search).where(Search.id==search_id,Search.user_id==u.id).with_for_update())
    if not row: raise HTTPException(404,"Search not found")
    if not any(x.get("brand_id")==brand_id for x in row.results): raise HTTPException(404,"Brand not found in search")
    brand=s.get(Brand,brand_id)
    if not brand: raise HTTPException(404,"Brand no longer available")
    rows=list(s.scalars(select(Search).where(Search.user_id==u.id)))
    known={x["brand_id"] for r in rows for x in r.results if not x.get("locked") and x.get("brand_id")}
    month=datetime.now(timezone.utc).strftime("%Y-%m")
    used={x["brand_id"] for r in rows for x in r.results if not x.get("locked") and x.get("brand_id") and (u.plan=="free" or x.get("unlocked_month",r.created_at.strftime("%Y-%m"))==month)}
    limit={"free":2,"starter":50,"growth":150,"professional":400}[u.plan]
    if brand_id not in known and len(used)>=limit:
        if u.referral_bonus_used>=u.referral_bonus_earned:
            raise HTTPException(403,"Contact credit limit reached")
        u.referral_bonus_used+=1
    row.results=[{**x,"locked":False,"unlocked_month":month} if x.get("brand_id")==brand_id else x for x in row.results]
    s.commit()
    return visible(row,s)

class SaveBrandRequest(BaseModel):
    brand_id: int = Field(gt=0)
class SavedStatusRequest(BaseModel):
    status: Literal["saved","contacted","replied","negotiating","won","lost"]
def saved_view(item,brand,unlocked,search_id):
    return {**brand_card(brand,unlocked),"search_id":search_id,"status":item.status,"saved_at":item.created_at,"updated_at":item.updated_at}
@app.get("/saved-brands")
def saved_brands(u=Depends(creator),s=Depends(db)):
    rows=list(s.scalars(select(SavedBrand).where(SavedBrand.user_id==u.id).order_by(SavedBrand.updated_at.desc())))
    if not rows: return []
    brands={b.id:b for b in s.scalars(select(Brand).where(Brand.id.in_([item.brand_id for item in rows])))}
    searches=list(s.scalars(select(Search).where(Search.user_id==u.id).order_by(Search.id.desc())))
    unlocked={x.get("brand_id") for search in searches for x in search.results if not x.get("locked")}
    search_ids={x.get("brand_id"):search.id for search in searches for x in search.results if x.get("brand_id")}
    return [saved_view(item,brands[item.brand_id],item.brand_id in unlocked,search_ids.get(item.brand_id)) for item in rows if item.brand_id in brands]
@app.post("/saved-brands",status_code=201)
def save_brand(body:SaveBrandRequest,u=Depends(creator),s=Depends(db)):
    brand=s.get(Brand,body.brand_id)
    if not brand: raise HTTPException(404,"Brand not found")
    searches=list(s.scalars(select(Search).where(Search.user_id==u.id).order_by(Search.id.desc())))
    matching_search=next((row for row in searches if any(x.get("brand_id")==body.brand_id for x in row.results)),None)
    if not matching_search: raise HTTPException(404,"Brand not found in your searches")
    item=s.get(SavedBrand,(u.id,body.brand_id))
    if not item:
        item=SavedBrand(user_id=u.id,brand_id=body.brand_id,status="saved")
        s.add(item);s.commit();s.refresh(item)
    unlocked=any(not x.get("locked") and x.get("brand_id")==body.brand_id for row in searches for x in row.results)
    return saved_view(item,brand,unlocked,matching_search.id)
@app.patch("/saved-brands/{brand_id}")
def update_saved_brand(brand_id:int,body:SavedStatusRequest,u=Depends(creator),s=Depends(db)):
    item=s.get(SavedBrand,(u.id,brand_id))
    if not item: raise HTTPException(404,"Saved brand not found")
    item.status=body.status
    item.updated_at=datetime.now(timezone.utc).replace(tzinfo=None)
    s.commit()
    return {"brand_id":brand_id,"status":item.status,"updated_at":item.updated_at}
@app.delete("/saved-brands/{brand_id}")
def remove_saved_brand(brand_id:int,u=Depends(creator),s=Depends(db)):
    item=s.get(SavedBrand,(u.id,brand_id))
    if not item: raise HTTPException(404,"Saved brand not found")
    s.delete(item);s.commit()
    return {"status":"removed"}

from fastapi import Request
import hmac, hashlib, base64, time
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
class GoogleCredential(BaseModel):
    credential: str = Field(max_length=10000)
    account_type: Literal["creator","brand"]="creator"
    referral_code: str = Field(default="",max_length=32)
class GoogleIdentity(Base):
    __tablename__="google_identities"
    subject: Mapped[str]=mapped_column(String(255),primary_key=True)
    user_id: Mapped[int]=mapped_column(unique=True)
@app.post("/auth/google")
def google_login(body:GoogleCredential,s=Depends(db)):
    client=os.getenv("GOOGLE_CLIENT_ID")
    if not client: raise HTTPException(503,"Google login not configured")
    try:
        claims=id_token.verify_oauth2_token(body.credential,google_requests.Request(),client)
        if not claims.get("email_verified"): raise ValueError("Unverified email")
        subject=claims["sub"]
        email=claims["email"].lower()
    except (ValueError,KeyError): raise HTTPException(401,"Invalid Google credential")
    identity=s.get(GoogleIdentity,subject)
    if identity:
        u=s.get(User,identity.user_id)
        if not u: raise HTTPException(401,"Account unavailable")
        return token(u)
    if s.scalar(select(User).where(User.email==email)):
        raise HTTPException(409,"Email already registered; use password login")
    from sqlalchemy.exc import IntegrityError
    referrer=lookup_referrer(s,body.referral_code,body.account_type)
    u=User(email=email,password="",email_verified=True,account_type=body.account_type)
    s.add(u)
    try:
        s.flush()
        s.add(GoogleIdentity(subject=subject,user_id=u.id))
        attach_referral(s,u,referrer)
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409,"Account already exists; retry login")
    return token(u)
@app.post("/payments/webhook")
async def cashfree_webhook(request:Request,s=Depends(db)):
    import json
    timestamp=request.headers.get("x-webhook-timestamp","")
    signature=request.headers.get("x-webhook-signature","")
    raw=await request.body()
    if not timestamp or not signature: raise HTTPException(401,"Invalid signature")
    valid_modes=set()
    for mode in ("sandbox","production"):
        key=integrations.cashfree(s,mode).get("client_secret")
        if key:
            expected=base64.b64encode(hmac.new(key.encode(),timestamp.encode()+raw,hashlib.sha256).digest()).decode()
            if hmac.compare_digest(signature,expected): valid_modes.add(mode)
    if not valid_modes: raise HTTPException(401,"Invalid signature")
    try: event=json.loads(raw)
    except ValueError: raise HTTPException(400,"Invalid payload")
    if event.get("type")!="PAYMENT_SUCCESS_WEBHOOK": return {"status":"ignored"}
    order_id=event.get("data",{}).get("order",{}).get("order_id")
    if not order_id: raise HTTPException(400,"Missing order")
    order=s.get(Payment,order_id)
    if not order or order.gateway_mode not in valid_modes: raise HTTPException(401,"Invalid order or signature")
    return reconcile(order_id,s)
def admin(u=Depends(current),s=Depends(db)):
    allowed={x.strip().lower() for x in os.getenv("ADMIN_EMAILS","").split(",") if x.strip()}
    # Require verified Google identity for administrative access.
    if u.email not in allowed: raise HTTPException(403,"Admin access required")
    if not s.scalar(select(GoogleIdentity).where(GoogleIdentity.user_id==u.id)):
        raise HTTPException(403,"Verified administrator identity required")
    return u
@app.get("/admin/overview")
def admin_overview(u=Depends(admin),s=Depends(db)):
    from sqlalchemy import func
    if not s.scalar(select(GoogleIdentity).where(GoogleIdentity.user_id==u.id)):
        raise HTTPException(403,"Verified administrator identity required")
    return {"users":s.scalar(select(func.count()).select_from(User)),"brands":s.scalar(select(func.count()).select_from(Brand)),"searches":s.scalar(select(func.count()).select_from(Search)),"paid_orders":s.scalar(select(func.count()).select_from(Payment).where(Payment.status=="paid",Payment.gateway_mode=="production")),"revenue_inr":s.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(Payment.status=="paid",Payment.gateway_mode=="production")),"recent_payments":[{"id":p.id,"plan":p.plan,"amount":p.amount,"status":p.status,"mode":p.gateway_mode} for p in s.scalars(select(Payment).order_by(Payment.created_at.desc()).limit(50))]}

@app.get("/admin/users")
def admin_users(offset:int=0,u=Depends(admin),s=Depends(db)):
    return [{"id":x.id,"email":x.email,"account_type":x.account_type,"plan":x.plan,"paid_until":x.paid_until} for x in s.scalars(select(User).order_by(User.id.desc()).offset(max(0,offset)).limit(50))]
@app.get("/admin/brands")
def admin_brands(offset:int=0,u=Depends(admin),s=Depends(db)):
    return [{"id":x.id,"name":x.name,"niche":x.niche,"source":x.source,"city":x.city,"country":x.country,"curated":x.curated} for x in s.scalars(select(Brand).order_by(Brand.id.desc()).offset(max(0,offset)).limit(50))]
@app.get("/admin/searches")
def admin_searches(offset:int=0,u=Depends(admin),s=Depends(db)):
    return [{"id":x.id,"user_id":x.user_id,"niche":x.niche,"created_at":x.created_at,"count":len(x.results)} for x in s.scalars(select(Search).order_by(Search.id.desc()).offset(max(0,offset)).limit(50))]
@app.post("/admin/payments/{order_id}/reconcile")
def admin_reconcile(order_id:str,u=Depends(admin),s=Depends(db)):
    return reconcile(order_id,s)

class CashfreeSettings(BaseModel):
    mode: Literal["sandbox","production"]
    client_id: str = Field(default="",max_length=500)
    client_secret: str = Field(default="",max_length=500)
    activate: bool = False


class SMTPSettings(BaseModel):
    host: str = Field(min_length=1,max_length=253,pattern=r"^[A-Za-z0-9][A-Za-z0-9.-]*$")
    port: int = Field(ge=1,le=65535)
    username: str = Field(default="",max_length=254)
    password: str = Field(default="",max_length=1000)
    from_email: EmailStr
    security: Literal["starttls","ssl"]="starttls"


@app.get("/admin/settings")
def admin_settings(u=Depends(admin),s=Depends(db)):
    return {**integrations.summary(s),"niches":list(NICHES)}


@app.put("/admin/settings/cashfree")
def admin_cashfree(body:CashfreeSettings,u=Depends(admin),s=Depends(db)):
    old=integrations.cashfree(s,body.mode)
    cfg={"client_id":body.client_id.strip() or old.get("client_id",""),
         "client_secret":body.client_secret.strip() or old.get("client_secret","")}
    if not all(cfg.values()): raise HTTPException(422,"Both Cashfree credentials are required")
    integrations.save(s,"cashfree_"+body.mode,cfg)
    if body.activate: integrations.save(s,"cashfree_active",{"mode":body.mode})
    s.commit()
    return integrations.summary(s)


@app.put("/admin/settings/smtp")
def admin_smtp(body:SMTPSettings,u=Depends(admin),s=Depends(db)):
    old=integrations.smtp(s)
    cfg=body.model_dump()
    cfg["host"]=cfg["host"].lower()
    cfg["username"]=cfg["username"].strip()
    if cfg["username"] and not cfg["password"]:
        if cfg["username"]==old.get("username"): cfg["password"]=old.get("password","")
    if not cfg["username"]: cfg["password"]=""
    if not integrations.smtp_ready(cfg): raise HTTPException(422,"SMTP password is required for the configured username")
    integrations.save(s,"smtp",cfg)
    s.commit()
    return integrations.summary(s)


@app.post("/admin/settings/smtp/test")
def admin_smtp_test(u=Depends(admin),s=Depends(db)):
    cfg=integrations.smtp(s)
    if not integrations.smtp_ready(cfg): raise HTTPException(503,"Email delivery not configured")
    msg=EmailMessage()
    msg["From"]=cfg["from_email"]
    msg["To"]=u.email
    msg["Subject"]="CollabScout SMTP test"
    msg.set_content("This message confirms that your CollabScout SMTP configuration can send email.")
    deliver_email(cfg,msg)
    return {"status":"Test email sent to your administrator email address"}


class BrandDiscoveryRequest(BaseModel):
    query: str=Field(min_length=2,max_length=200)
    niche: str=Field(min_length=1,max_length=100)
    city: str=Field(default="",max_length=100)
    country: str=Field(default="",max_length=100)


class AdminBrandInput(BaseModel):
    name: str=Field(min_length=1,max_length=200)
    niche: str=Field(min_length=1,max_length=100)
    city: str=Field(default="",max_length=100)
    country: str=Field(default="",max_length=100)
    website: str=Field(default="",max_length=500)
    email: EmailStr | Literal[""]=""
    phone: str=Field(default="",max_length=50)
    source: str=Field(min_length=1,max_length=500)
    location_confirmed: bool=False


@app.post("/admin/brands/discover")
def admin_discover_brands(body:BrandDiscoveryRequest,u=Depends(admin),s=Depends(db)):
    if body.niche not in NICHES: raise HTTPException(422,"Choose a supported niche")
    if not os.getenv("BRAVE_API_KEY"): raise HTTPException(503,"Brave Search API is not configured")
    try:
        query=" ".join((body.query.strip(),body.city.strip(),body.country.strip(),"official business contact email"))
        with discovery_budget(u,administrator=True) as budget:
            results=web_candidates(query,body.niche,body.city.strip(),body.country.strip(),"worldwide")
        return {"results":results,"budget_limited":bool(budget.blocked)}
    except httpx.HTTPError:
        raise HTTPException(503,"Brave Search unavailable; retry later")


@app.post("/admin/brands",status_code=201)
def admin_add_brand(body:AdminBrandInput,u=Depends(admin),s=Depends(db)):
    item={k:v.strip() for k,v in body.model_dump(exclude={"location_confirmed"}).items()}
    if not item["name"] or item["niche"] not in NICHES: raise HTTPException(422,"Name and supported niche are required")
    if not item["email"] and not item["phone"]: raise HTTPException(422,"At least one public business contact is required")
    if item["city"] and not item["country"]: raise HTTPException(422,"Country is required with city")
    if (item["city"] or item["country"]) and not body.location_confirmed:
        raise HTTPException(422,"Confirm the location against a public source")
    for value in (item["source"],item["website"]):
        if not value and value==item["website"]: continue
        try:
            parsed=urlparse(value)
            if parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError()
        except ValueError:
            raise HTTPException(422,"Enter public HTTP(S) source and website URLs")
    if not item["source"]: raise HTTPException(422,"Public source URL is required")
    item["email"]=item["email"].lower()
    brand=upsert_brand(s,item,curated=True)
    s.commit();s.refresh(brand)
    return {**brand_card(brand,True),"curated":True}


from social_analytics import authorization, exchange, accounts, seal, unseal, refresh_access, cipher, missing_config
from fastapi.responses import RedirectResponse
class SocialSnapshot(Base):
    __tablename__="social_snapshots"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(index=True)
    platform: Mapped[str]=mapped_column(String(20))
    account_id: Mapped[str]=mapped_column(String(255))
    metrics: Mapped[dict]=mapped_column(JSON)
    encrypted_token: Mapped[str | None]=mapped_column(String(8192),nullable=True)
    sync_error: Mapped[str | None]=mapped_column(String(200),nullable=True)
class SocialState(Base):
    __tablename__="social_states"
    nonce: Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id: Mapped[int]=mapped_column(index=True)
    provider: Mapped[str]=mapped_column(String(20))
    expires: Mapped[datetime]=mapped_column(DateTime)
@app.get("/social/config")
def social_config(u=Depends(creator)):
    try:
        cipher()
        encryption_missing=[]
    except (HTTPException,ValueError):
        encryption_missing=["SOCIAL_TOKEN_KEY"]
    result={}
    for provider in ("youtube","facebook","instagram"):
        missing=encryption_missing+missing_config(provider)
        result[provider]={"ready":not missing,"missing":missing}
    return result
@app.post("/social/{provider}/connect")
def social_connect(provider:Literal["youtube","facebook","instagram"],u=Depends(creator),s=Depends(db)):
    cipher()
    nonce=uuid.uuid4().hex
    url=authorization(provider,nonce)
    s.add(SocialState(nonce=nonce,user_id=u.id,provider=provider,expires=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(minutes=10)))
    s.commit()
    return {"url":url}
@app.get("/social/callback/{provider}")
def social_callback(provider:Literal["youtube","facebook","instagram"],state:str,code:str="",s=Depends(db)):
    row=s.scalar(select(SocialState).where(SocialState.nonce==state).with_for_update())
    if not row or row.provider!=provider or row.expires<datetime.now(timezone.utc).replace(tzinfo=None): raise HTTPException(400,"Invalid or expired authorization")
    uid=row.user_id
    s.delete(row);s.commit()
    target=os.getenv("FRONTEND_ORIGIN","http://localhost:5173").rstrip("/")+"/dashboard"
    try:
        if not code: raise HTTPException(400,"Authorization cancelled")
        credentials=exchange(provider,code)
        encrypted=seal(credentials)
        items=accounts(provider,credentials["access_token"])
        if not items: raise HTTPException(400,"No eligible accounts")
        u=s.scalar(select(User).where(User.id==uid).with_for_update())
        if not u: raise HTTPException(404,"Account missing")
        existing=list(s.scalars(select(SocialSnapshot).where(SocialSnapshot.user_id==uid)))
        limit={"free":1,"starter":1,"growth":3,"professional":10}[u.plan]
        for item in items:
            old=next((x for x in existing if x.platform==provider and x.account_id==item["account_id"]),None)
            if old: old.metrics=item
            elif len(existing)<limit:
                old=SocialSnapshot(user_id=uid,platform=provider,account_id=item["account_id"],metrics=item)
                s.add(old);existing.append(old)
            else: continue
            old.encrypted_token=encrypted
            old.sync_error=None
            s.flush()
            record_social(s,old)
        s.commit()
        return RedirectResponse(target+"?social=updated")
    except HTTPException:
        return RedirectResponse(target+"?social=failed")
@app.get("/social")
def social_list(u=Depends(creator),s=Depends(db)):
    return [{"id":x.id,**x.metrics,"sync_error":x.sync_error} for x in s.scalars(select(SocialSnapshot).where(SocialSnapshot.user_id==u.id))]
@app.delete("/social/{snapshot_id}")
def social_delete(snapshot_id:int,u=Depends(creator),s=Depends(db)):
    x=s.scalar(select(SocialSnapshot).where(SocialSnapshot.id==snapshot_id,SocialSnapshot.user_id==u.id))
    if not x: raise HTTPException(404,"Account not found")
    from sqlalchemy import delete
    s.execute(delete(SocialHistory).where(SocialHistory.snapshot_id==x.id))
    s.delete(x);s.commit()
    return {"status":"disconnected"}

class SocialHistory(Base):
    __tablename__="social_history"
    snapshot_id: Mapped[int]=mapped_column(primary_key=True)
    day: Mapped[str]=mapped_column(String(10),primary_key=True)
    metrics: Mapped[dict]=mapped_column(JSON)
def record_social(s,x):
    day=datetime.now(timezone.utc).date().isoformat()
    h=s.get(SocialHistory,(x.id,day))
    if h: h.metrics=x.metrics
    else: s.add(SocialHistory(snapshot_id=x.id,day=day,metrics=x.metrics))
def sync_social(s,x):
    if not x.encrypted_token: raise HTTPException(409,"Reconnect required")
    credentials=unseal(x.encrypted_token)
    items=accounts(x.platform,refresh_access(x.platform,credentials))
    item=next((i for i in items if i["account_id"]==x.account_id),None)
    if not item: raise HTTPException(409,"Reconnect required")
    x.metrics=item
    x.sync_error=None
    record_social(s,x)
@app.post("/social/{snapshot_id}/refresh")
def social_refresh(snapshot_id:int,u=Depends(creator),s=Depends(db)):
    x=s.scalar(select(SocialSnapshot).where(SocialSnapshot.id==snapshot_id,SocialSnapshot.user_id==u.id).with_for_update())
    if not x: raise HTTPException(404,"Account not found")
    if datetime.now(timezone.utc)-datetime.fromisoformat(x.metrics["synced_at"])<timedelta(minutes=15): return {"id":x.id,**x.metrics}
    sync_social(s,x);s.commit()
    return {"id":x.id,**x.metrics}
@app.get("/social/{snapshot_id}/history")
def social_history(snapshot_id:int,u=Depends(creator),s=Depends(db)):
    x=s.scalar(select(SocialSnapshot).where(SocialSnapshot.id==snapshot_id,SocialSnapshot.user_id==u.id))
    if not x: raise HTTPException(404,"Account not found")
    return [{"day":h.day,**h.metrics} for h in reversed(list(s.scalars(select(SocialHistory).where(SocialHistory.snapshot_id==x.id).order_by(SocialHistory.day.desc()).limit(90))))]

import secrets, smtplib
from email.message import EmailMessage
class EmailAction(Base):
    __tablename__="email_actions"
    digest: Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id: Mapped[int]=mapped_column(index=True)
    purpose: Mapped[str]=mapped_column(String(20))
    expires: Mapped[datetime]=mapped_column(DateTime)
class EmailRequest(BaseModel):
    email: EmailStr
class ActionRequest(BaseModel):
    token: str=Field(min_length=20,max_length=200)
class ResetRequest(ActionRequest):
    password: str=Field(min_length=8,max_length=128)
def send_action(s,u,purpose):
    from sqlalchemy import delete
    cfg=integrations.smtp(s)
    if not integrations.smtp_ready(cfg): raise HTTPException(503,"Email delivery not configured")
    raw=secrets.token_urlsafe(32)
    s.execute(delete(EmailAction).where(EmailAction.user_id==u.id,EmailAction.purpose==purpose))
    s.add(EmailAction(digest=hashlib.sha256(raw.encode()).hexdigest(),user_id=u.id,purpose=purpose,expires=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(minutes=30)))
    s.commit()
    url=os.getenv("FRONTEND_ORIGIN","http://localhost:5173").rstrip("/")+"/"+("reset-password" if purpose=="reset" else "verify-email")+"#"+raw
    msg=EmailMessage()
    msg["From"]=cfg["from_email"]
    msg["To"]=u.email
    msg["Subject"]="CollabScout: "+("Reset password" if purpose=="reset" else "Verify email")
    msg.set_content("Open this link within 30 minutes: "+url+"\nIgnore this email if you did not request it.")
    deliver_email(cfg,msg)


def send_registration_verification(user_id):
    # Registration succeeds even if mail is temporarily unavailable; resend is available.
    import logging
    with Session(engine) as s:
        try:
            u=s.get(User,user_id)
            if u and not u.email_verified and integrations.smtp_ready(integrations.smtp(s)):
                send_action(s,u,"verify")
        except Exception:
            s.rollback()
            logging.getLogger(__name__).warning("Registration verification email could not be delivered")


def consume_action(s,raw,purpose):
    row=s.scalar(select(EmailAction).where(EmailAction.digest==hashlib.sha256(raw.encode()).hexdigest()).with_for_update())
    if not row or row.purpose!=purpose or row.expires<datetime.now(timezone.utc).replace(tzinfo=None): raise HTTPException(400,"Invalid or expired link")
    u=s.scalar(select(User).where(User.id==row.user_id).with_for_update())
    if not u: raise HTTPException(400,"Invalid link")
    s.delete(row)
    return u
@app.post("/auth/resend-verification")
def resend_verification(u=Depends(current),s=Depends(db)):
    if not u.email_verified: send_action(s,u,"verify")
    return {"status":"verified" if u.email_verified else "sent"}
@app.post("/auth/verify")
def verify_email(body:ActionRequest,s=Depends(db)):
    u=consume_action(s,body.token,"verify")
    u.email_verified=True
    qualify_referral(s,u)
    s.commit()
    return {"status":"verified"}
@app.post("/auth/forgot")
def forgot(body:EmailRequest,s=Depends(db)):
    u=s.scalar(select(User).where(User.email==body.email.lower()))
    if u and u.password:
        try: send_action(s,u,"reset")
        except HTTPException: pass
    return {"status":"If eligible, a reset link will be sent"}
@app.post("/auth/reset")
def reset(body:ResetRequest,s=Depends(db)):
    u=consume_action(s,body.token,"reset")
    u.password=passwords.hash(body.password);u.auth_version+=1;s.commit()
    return {"status":"Password updated"}


# Private media kit drafts. Authentication and ownership are enforced server-side.
from media_kit import MediaKitInput

@app.get("/me/media-kit")
def get_media_kit(u=Depends(creator),s=Depends(db)):
    row=s.get(CreatorMediaKit,u.id)
    if row is None:
        return {"draft":None,"updated_at":None}
    data=dict(row.payload)
    owned=set(s.scalars(select(SocialSnapshot.id).where(SocialSnapshot.user_id==u.id)))
    data["selected_account_ids"]=[i for i in data.get("selected_account_ids",[]) if i in owned]
    return {"draft":data,"updated_at":row.updated_at}

@app.put("/me/media-kit")
def put_media_kit(body:MediaKitInput,u=Depends(creator),s=Depends(db)):
    # Serialize concurrent updates for the same creator.
    s.scalar(select(User).where(User.id==u.id).with_for_update())
    owned=set(s.scalars(select(SocialSnapshot.id).where(SocialSnapshot.user_id==u.id)))
    if not set(body.selected_account_ids).issubset(owned):
        raise HTTPException(422,"Select only your connected social accounts")
    data=body.model_dump(mode="json")
    row=s.get(CreatorMediaKit,u.id)
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    if row:
        row.payload=data
        row.updated_at=now
    else:
        row=CreatorMediaKit(user_id=u.id,payload=data,updated_at=now)
        s.add(row)
    s.commit()
    return {"draft":data,"updated_at":now}

@app.delete("/me/media-kit")
def delete_media_kit(u=Depends(creator),s=Depends(db)):
    s.scalar(select(User).where(User.id==u.id).with_for_update())
    row=s.get(CreatorMediaKit,u.id)
    if row:
        s.delete(row)
    portfolio=s.get(CreatorPortfolio,u.id)
    if portfolio:
        portfolio.published=False
        portfolio.payload={}
        portfolio.updated_at=datetime.now(timezone.utc).replace(tzinfo=None)
    s.commit()
    return {"status":"deleted"}


# Public creator portfolio: no external services, no implicit publishing.
from creator_portfolio import PortfolioPublish, public_snapshot


def portfolio_owner_response(row):
    if not row:
        return {"slug":None,"published":False,"options":{},"portfolio":None,"updated_at":None}
    return {"slug":row.slug,"published":row.published,"options":row.options,
            "portfolio":row.payload if row.published else None,"updated_at":row.updated_at}


@app.get("/me/portfolio")
def get_portfolio(u=Depends(creator),s=Depends(db)):
    return portfolio_owner_response(s.get(CreatorPortfolio,u.id))


@app.put("/me/portfolio")
def publish_portfolio(body:PortfolioPublish,u=Depends(creator),s=Depends(db)):
    from sqlalchemy.exc import IntegrityError
    if not body.confirm_public:
        raise HTTPException(422,"Confirm that the selected information will be public")
    s.scalar(select(User).where(User.id==u.id).with_for_update())
    kit=s.get(CreatorMediaKit,u.id)
    if not kit:
        raise HTTPException(409,"Save a media kit draft before publishing")
    row=s.get(CreatorPortfolio,u.id)
    if row and row.slug!=body.slug:
        raise HTTPException(409,"Your reserved portfolio URL cannot be changed")
    if body.include_contact and not kit.payload.get("contact_email"):
        raise HTTPException(422,"Add a collaboration email to your media kit first")
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    snapshot=public_snapshot(kit.payload,body)
    options=body.model_dump(exclude={"slug","confirm_public"})
    if row:
        row.payload=snapshot
        row.options=options
        row.published=True
        row.updated_at=now
    else:
        row=CreatorPortfolio(user_id=u.id,slug=body.slug,published=True,payload=snapshot,options=options,updated_at=now)
        s.add(row)
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409,"This portfolio URL is already taken")
    return portfolio_owner_response(row)


@app.delete("/me/portfolio")
def unpublish_portfolio(u=Depends(creator),s=Depends(db)):
    s.scalar(select(User).where(User.id==u.id).with_for_update())
    row=s.get(CreatorPortfolio,u.id)
    if row:
        row.published=False
        row.payload={}
        row.updated_at=datetime.now(timezone.utc).replace(tzinfo=None)
        s.commit()
    return {"status":"unpublished"}


@app.get("/public/creators/{slug}")
def public_portfolio(slug:str,s=Depends(db)):
    from fastapi.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    if len(slug)>50:
        raise HTTPException(404,"Portfolio not found")
    row=s.scalar(select(CreatorPortfolio).where(CreatorPortfolio.slug==slug,CreatorPortfolio.published.is_(True)))
    if not row or row.slug!=slug:
        raise HTTPException(404,"Portfolio not found")
    return JSONResponse(
        content=jsonable_encoder({"slug":row.slug,"portfolio":row.payload,"updated_at":row.updated_at}),
        headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex"},
    )


# Referral links are attached only at creation of a new creator account.
def lookup_referrer(s,code,account_type):
    code=code.strip().lower()
    if not code:
        return None
    if account_type!="creator":
        raise HTTPException(422,"Referral rewards apply only to new creator accounts")
    uid=s.scalar(select(User.id).where(User.referral_code==code,User.account_type=="creator"))
    if uid is None:
        raise HTTPException(422,"Invalid creator referral code")
    return uid

def attach_referral(s,user,referrer_id):
    if referrer_id is not None:
        s.add(CreatorReferral(invitee_id=user.id,referrer_id=referrer_id,status="pending"))

def qualify_referral(s,user):
    # Caller locks the invitee row before modifying profile or verification.
    # Every edge points to an existing, older account; the referrer row lock
    # serializes its cap and bonus balance across concurrent qualifications.
    if user.account_type!="creator" or not user.email_verified or not profile_complete(user.profile):
        return
    relation=s.get(CreatorReferral,user.id)
    if not relation or relation.status!="pending":
        return
    referrer=s.scalar(select(User).where(User.id==relation.referrer_id).with_for_update().execution_options(populate_existing=True))
    if not referrer or referrer.account_type!="creator" or referrer.id==user.id:
        return
    relation.completed_at=datetime.now(timezone.utc).replace(tzinfo=None)
    if referrer.referral_reward_count>=REFERRAL_CAP:
        relation.status="capped"
        return
    relation.status="rewarded"
    referrer.referral_reward_count+=1
    referrer.referral_bonus_earned+=REFERRAL_REWARD
    user.referral_bonus_earned+=REFERRAL_REWARD

def referral_summary(s,user):
    outgoing=dict(s.execute(select(CreatorReferral.status,func.count()).where(CreatorReferral.referrer_id==user.id).group_by(CreatorReferral.status)).all())
    incoming=s.get(CreatorReferral,user.id)
    return {"code":user.referral_code,"eligible_to_invite":bool(user.email_verified and profile_complete(user.profile)),
            "reward_contacts":REFERRAL_REWARD,"invite_cap":REFERRAL_CAP,"rewarded_invites":user.referral_reward_count,
            "pending_invites":outgoing.get("pending",0),"capped_invites":outgoing.get("capped",0),
            "incoming_status":incoming.status if incoming else None,
            "earned":user.referral_bonus_earned,"spent":user.referral_bonus_used,
            "remaining":max(0,user.referral_bonus_earned-user.referral_bonus_used)}

@app.get("/me/referrals")
def get_referrals(u=Depends(creator),s=Depends(db)):
    return referral_summary(s,u)

@app.post("/me/referrals/link")
def create_referral_link(u=Depends(creator),s=Depends(db)):
    u=s.scalar(select(User).where(User.id==u.id).with_for_update().execution_options(populate_existing=True))
    if not u.email_verified or not profile_complete(u.profile):
        raise HTTPException(403,"Verify your email and complete your creator profile with a social link first")
    if not u.referral_code:
        u.referral_code=uuid.uuid4().hex
        s.commit()
    return referral_summary(s,u)


# Brand workspace is isolated from creator tools.
def brand_account_view(user,row):
    return {"account_type":user.account_type,"email":user.email,"email_verified":user.email_verified,
            "profile":row.payload if row else None,"status":row.status if row else "draft",
            "review_note":row.review_note if row else "","updated_at":row.updated_at if row else None}

@app.get("/brand/profile")
def get_brand_profile(u=Depends(brand_account),s=Depends(db)):
    return {**brand_account_view(u,s.get(BrandAccountProfile,u.id)),"niches":list(NICHES)}

@app.put("/brand/profile")
def submit_brand_profile(body:BrandProfileInput,u=Depends(brand_account),s=Depends(db)):
    if body.niche not in NICHES:
        raise HTTPException(422,"Choose a supported niche")
    u=s.scalar(select(User).where(User.id==u.id).with_for_update().execution_options(populate_existing=True))
    if not u.email_verified:
        raise HTTPException(403,"Verify your account email before submitting your business")
    data=body.model_dump(mode="json")
    row=s.get(BrandAccountProfile,u.id)
    if row and row.payload==data and row.status in ("pending","approved"):
        return brand_account_view(u,row)
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    if row:
        row.payload=data
        row.status="pending"
        row.review_note=""
        row.updated_at=now
    else:
        row=BrandAccountProfile(user_id=u.id,payload=data,status="pending",review_note="",updated_at=now)
        s.add(row)
    s.commit()
    return brand_account_view(u,row)

@app.get("/admin/brand-accounts")
def admin_brand_accounts(offset:int=0,status:Literal["all","pending","approved","rejected"]="pending",u=Depends(admin),s=Depends(db)):
    q=select(BrandAccountProfile,User).join(User,User.id==BrandAccountProfile.user_id).where(User.account_type=="brand")
    if status!="all": q=q.where(BrandAccountProfile.status==status)
    return [{"id":user.id,**brand_account_view(user,row)} for row,user in s.execute(q.order_by(BrandAccountProfile.updated_at.desc(),User.id.desc()).offset(max(0,offset)).limit(50))]

@app.post("/admin/brand-accounts/{user_id}/review")
def review_brand_account(user_id:int,body:BrandReviewInput,u=Depends(admin),s=Depends(db)):
    user=s.scalar(select(User).where(User.id==user_id,User.account_type=="brand").with_for_update().execution_options(populate_existing=True))
    if not user: raise HTTPException(404,"Brand account not found")
    row=s.get(BrandAccountProfile,user_id)
    if not row: raise HTTPException(404,"Business profile not submitted")
    if body.decision=="approved" and not user.email_verified:
        raise HTTPException(409,"Verify business account email first")
    if body.decision=="rejected" and not body.note:
        raise HTTPException(422,"Enter a reason for rejection")
    row.status=body.decision
    row.review_note=body.note
    row.updated_at=datetime.now(timezone.utc).replace(tzinfo=None)
    s.commit()
    return {"id":user.id,**brand_account_view(user,row)}


@app.get("/admin/api-budget")
def get_api_budget(u=Depends(admin),s=Depends(db)):
    data=budget_summary(s,ProviderBudget,ProviderUsage)
    if data is None: raise HTTPException(503,"Apply the provider budget database migration")
    return data

@app.put("/admin/api-budget")
def save_api_budget(body:BudgetPolicy,u=Depends(admin),s=Depends(db)):
    row=s.scalar(select(ProviderBudget).where(ProviderBudget.id==1).with_for_update())
    if not row: raise HTTPException(503,"Apply the provider budget database migration")
    row.policy=body.model_dump(mode="json")
    s.commit()
    return budget_summary(s,ProviderBudget,ProviderUsage)


# Moderated, direct brand-creator marketplace. No platform payment or escrow.
from marketplace import CampaignInput,ApplicationInput,CampaignReview,ApplicationDecision,today as campaign_today

def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def lock_brand(s,uid,require_approved=True):
    user=s.scalar(select(User).where(User.id==uid,User.account_type=="brand").with_for_update().execution_options(populate_existing=True))
    profile=s.scalar(select(BrandAccountProfile).where(BrandAccountProfile.user_id==uid).with_for_update().execution_options(populate_existing=True))
    if not user or not profile: raise HTTPException(404,"Brand profile not found")
    if require_approved and (not user.email_verified or profile.status!="approved"):
        raise HTTPException(403,"Approved brand account required")
    return profile

def campaign_view(row,brand,private=False):
    result={"id":row.id,**row.payload,"brand_name":brand.payload["company_name"],
            "deadline":row.deadline,"status":row.status,"updated_at":row.updated_at}
    if private: result["review_note"]=row.review_note
    return result

def active_campaigns():
    return select(Campaign,BrandAccountProfile).join(BrandAccountProfile,BrandAccountProfile.user_id==Campaign.brand_user_id).join(User,User.id==Campaign.brand_user_id).where(
        Campaign.status=="approved",Campaign.deadline>=campaign_today().isoformat(),
        BrandAccountProfile.status=="approved",User.email_verified.is_(True),User.account_type=="brand")

@app.get("/public/campaigns")
def public_campaigns(niche:str="",platform:str="",offset:int=0,s=Depends(db)):
    q=active_campaigns()
    if niche: q=q.where(Campaign.niche==niche)
    if platform: q=q.where(Campaign.platform==platform)
    return [campaign_view(row,brand) for row,brand in s.execute(q.order_by(Campaign.id.desc()).offset(max(0,offset)).limit(30))]

@app.get("/public/campaigns/{campaign_id}")
def public_campaign(campaign_id:int,s=Depends(db)):
    result=s.execute(active_campaigns().where(Campaign.id==campaign_id)).first()
    if not result: raise HTTPException(404,"Campaign unavailable")
    return campaign_view(*result)

@app.get("/brand/campaigns")
def brand_campaigns(offset:int=0,u=Depends(brand_account),s=Depends(db)):
    profile=s.get(BrandAccountProfile,u.id)
    if not profile: return []
    rows=s.scalars(select(Campaign).where(Campaign.brand_user_id==u.id).order_by(Campaign.id.desc()).offset(max(0,offset)).limit(30))
    return [campaign_view(row,profile,True) for row in rows]

@app.post("/brand/campaigns",status_code=201)
def create_campaign(body:CampaignInput,u=Depends(brand_account),s=Depends(db)):
    profile=lock_brand(s,u.id)
    if body.niche not in NICHES: raise HTTPException(422,"Choose a supported niche")
    count=len(list(s.scalars(select(Campaign.id).where(Campaign.brand_user_id==u.id,Campaign.status.in_(["pending","approved"]),Campaign.deadline>=campaign_today().isoformat()).with_for_update())))
    if count>=10: raise HTTPException(403,"Up to ten open or pending campaigns per brand")
    row=Campaign(brand_user_id=u.id,payload=body.model_dump(mode="json",exclude={"confirm_public"}),niche=body.niche,platform=body.platform,deadline=body.deadline.isoformat(),status="pending",review_note="",updated_at=utc_now())
    s.add(row);s.commit();s.refresh(row)
    return campaign_view(row,profile,True)

def owned_campaign(s,cid,uid):
    row=s.scalar(select(Campaign).where(Campaign.id==cid,Campaign.brand_user_id==uid).with_for_update().execution_options(populate_existing=True))
    if not row: raise HTTPException(404,"Campaign not found")
    return row

@app.put("/brand/campaigns/{campaign_id}")
def edit_campaign(campaign_id:int,body:CampaignInput,u=Depends(brand_account),s=Depends(db)):
    profile=lock_brand(s,u.id)
    row=owned_campaign(s,campaign_id,u.id)
    if row.status=="closed": raise HTTPException(409,"Closed campaigns cannot be edited")
    if body.niche not in NICHES: raise HTTPException(422,"Choose a supported niche")
    if s.scalar(select(CampaignApplication.campaign_id).where(CampaignApplication.campaign_id==row.id).limit(1).with_for_update()) is not None:
        raise HTTPException(409,"Campaigns with applications cannot be edited; close and create a new campaign")
    count=len(list(s.scalars(select(Campaign.id).where(Campaign.brand_user_id==u.id,Campaign.id!=row.id,Campaign.status.in_(["pending","approved"]),Campaign.deadline>=campaign_today().isoformat()).with_for_update())))
    if count>=10: raise HTTPException(403,"Up to ten open or pending campaigns per brand")
    row.payload=body.model_dump(mode="json",exclude={"confirm_public"})
    row.niche=body.niche;row.platform=body.platform;row.deadline=body.deadline.isoformat()
    row.status="pending";row.review_note="";row.updated_at=utc_now()
    s.commit()
    return campaign_view(row,profile,True)

@app.post("/brand/campaigns/{campaign_id}/close")
def close_campaign(campaign_id:int,u=Depends(brand_account),s=Depends(db)):
    profile=lock_brand(s,u.id,False)
    row=owned_campaign(s,campaign_id,u.id)
    row.status="closed";row.updated_at=utc_now();s.commit()
    return campaign_view(row,profile,True)

@app.get("/admin/campaigns")
def admin_campaigns(status:Literal["all","pending","approved","rejected","closed"]="pending",offset:int=0,u=Depends(admin),s=Depends(db)):
    q=select(Campaign,BrandAccountProfile).join(BrandAccountProfile,BrandAccountProfile.user_id==Campaign.brand_user_id)
    if status!="all": q=q.where(Campaign.status==status)
    return [campaign_view(row,brand,True) for row,brand in s.execute(q.order_by(Campaign.id.desc()).offset(max(0,offset)).limit(30))]

@app.post("/admin/campaigns/{campaign_id}/review")
def review_campaign(campaign_id:int,body:CampaignReview,u=Depends(admin),s=Depends(db)):
    owner=s.scalar(select(Campaign.brand_user_id).where(Campaign.id==campaign_id))
    if owner is None: raise HTTPException(404,"Campaign not found")
    profile=lock_brand(s,owner,body.decision=="approved")
    row=owned_campaign(s,campaign_id,owner)
    if row.status=="closed": raise HTTPException(409,"Closed campaign cannot be reviewed")
    if body.decision=="approved" and row.deadline<campaign_today().isoformat(): raise HTTPException(409,"Campaign deadline passed")
    if body.decision=="rejected" and not body.note: raise HTTPException(422,"Enter a reason for rejection")
    row.status=body.decision;row.review_note=body.note;row.updated_at=utc_now();s.commit()
    return campaign_view(row,profile,True)

def application_view(row):
    return {"campaign_id":row.campaign_id,"creator_id":row.creator_id,**row.payload,"status":row.status,
            "created_at":row.created_at,"updated_at":row.updated_at}

@app.post("/campaigns/{campaign_id}/apply",status_code=201)
def apply_campaign(campaign_id:int,body:ApplicationInput,u=Depends(creator),s=Depends(db)):
    if not u.email_verified: raise HTTPException(403,"Verify your email before applying")
    owner=s.scalar(select(Campaign.brand_user_id).where(Campaign.id==campaign_id))
    if owner is None: raise HTTPException(404,"Campaign unavailable")
    lock_brand(s,owner)
    campaign=owned_campaign(s,campaign_id,owner)
    if campaign.status!="approved" or campaign.deadline<campaign_today().isoformat():
        raise HTTPException(409,"Campaign is no longer accepting applications")
    if s.scalar(select(CampaignApplication.campaign_id).where(CampaignApplication.campaign_id==campaign_id,CampaignApplication.creator_id==u.id).with_for_update()) is not None: raise HTTPException(409,"You already applied to this campaign")
    if len(list(s.scalars(select(CampaignApplication.creator_id).where(CampaignApplication.campaign_id==campaign_id).limit(500).with_for_update())))>=500:
        raise HTTPException(409,"Campaign application limit reached")
    now=utc_now()
    row=CampaignApplication(campaign_id=campaign_id,creator_id=u.id,payload=body.model_dump(mode="json",exclude={"confirm_share"}),status="submitted",created_at=now,updated_at=now)
    s.add(row);s.commit()
    return application_view(row)

@app.get("/me/campaign-applications")
def my_campaign_applications(offset:int=0,u=Depends(creator),s=Depends(db)):
    q=select(CampaignApplication,Campaign,BrandAccountProfile).join(Campaign,Campaign.id==CampaignApplication.campaign_id).join(BrandAccountProfile,BrandAccountProfile.user_id==Campaign.brand_user_id).where(CampaignApplication.creator_id==u.id)
    return [{**application_view(row),"campaign_title":campaign.payload["title"],"brand_name":brand.payload["company_name"]} for row,campaign,brand in s.execute(q.order_by(CampaignApplication.created_at.desc()).offset(max(0,offset)).limit(30))]

@app.post("/campaigns/{campaign_id}/withdraw")
def withdraw_application(campaign_id:int,u=Depends(creator),s=Depends(db)):
    row=s.scalar(select(CampaignApplication).where(CampaignApplication.campaign_id==campaign_id,CampaignApplication.creator_id==u.id).with_for_update())
    if not row: raise HTTPException(404,"Application not found")
    if row.status not in ("submitted","shortlisted"): raise HTTPException(409,"Only pending applications can be withdrawn")
    row.status="withdrawn";row.updated_at=utc_now();s.commit()
    return {"status":"withdrawn"}

@app.get("/brand/campaigns/{campaign_id}/applications")
def brand_applications(campaign_id:int,offset:int=0,u=Depends(brand_account),s=Depends(db)):
    if not s.scalar(select(Campaign.id).where(Campaign.id==campaign_id,Campaign.brand_user_id==u.id)):
        raise HTTPException(404,"Campaign not found")
    return [application_view(row) for row in s.scalars(select(CampaignApplication).where(CampaignApplication.campaign_id==campaign_id,CampaignApplication.status!="withdrawn").order_by(CampaignApplication.created_at.desc()).offset(max(0,offset)).limit(30))]

@app.patch("/brand/campaigns/{campaign_id}/applications/{creator_id}")
def decide_application(campaign_id:int,creator_id:int,body:ApplicationDecision,u=Depends(brand_account),s=Depends(db)):
    lock_brand(s,u.id)
    campaign=owned_campaign(s,campaign_id,u.id)
    if campaign.status not in ("approved","closed"): raise HTTPException(409,"Campaign is not approved")
    row=s.scalar(select(CampaignApplication).where(CampaignApplication.campaign_id==campaign_id,CampaignApplication.creator_id==creator_id).with_for_update())
    if not row: raise HTTPException(404,"Application not found")
    if row.status not in ("submitted","shortlisted"): raise HTTPException(409,"Application decision is final")
    row.status=body.status;row.updated_at=utc_now();s.commit()
    return application_view(row)
