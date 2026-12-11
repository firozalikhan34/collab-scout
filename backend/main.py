import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import JSONResponse
from urllib.parse import urlparse
from collections import defaultdict, deque
from threading import Lock
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, JSON, select, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from pwdlib import PasswordHash
import jwt
load_dotenv()
secret = os.environ["JWT_SECRET"]
if len(secret) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
class Base(DeclarativeBase): pass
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
app = FastAPI(title="CollabScout")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN","http://localhost:5173")], allow_methods=["*"], allow_headers=["*"])
_rate_lock=Lock()
_rate_buckets={}
@app.middleware("http")
async def security_middleware(request,call_next):
    import time
    path=request.url.path
    if request.method=="POST" and path in ("/auth/login","/auth/register","/auth/google","/niches","/searches","/payments/checkout","/auth/forgot","/auth/resend-verification","/auth/reset","/auth/verify"):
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
    if path.startswith(("/me","/searches","/auth","/payments","/admin")): response.headers["Cache-Control"]="no-store"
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
class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
class Profile(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    city: str = Field(min_length=1,max_length=100)
    country: str = Field(min_length=1,max_length=100)
    language: str = Field(max_length=50)
    social_links: list[str] = Field(max_length=10)
    niche: str = Field(min_length=1,max_length=100)
def token(user):
    return {"access_token":jwt.encode({"sub":str(user.id),"ver":user.auth_version,"exp":datetime.now(timezone.utc)+timedelta(hours=12)},secret,algorithm="HS256")}
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/auth/register",status_code=201)
def register(body:Credentials,s=Depends(db)):
    from sqlalchemy.exc import IntegrityError
    u=User(email=body.email.lower(),password=passwords.hash(body.password))
    s.add(u)
    try: s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409,"Email already registered")
    return token(u)
@app.post("/auth/login")
def login(body:Credentials,s=Depends(db)):
    u=s.scalar(select(User).where(User.email==body.email.lower()))
    if not u or not u.password or not passwords.verify(body.password,u.password): raise HTTPException(401,"Invalid credentials")
    return token(u)
@app.get("/me")
def me(u=Depends(current)): return {"email":u.email,"profile":u.profile,"plan":u.plan,"email_verified":u.email_verified}
@app.put("/me/profile")
def profile(body:Profile,u=Depends(current),s=Depends(db)):
    limits={"free":1,"starter":1,"growth":3,"professional":10}
    if len(body.social_links)>limits[u.plan]: raise HTTPException(403,"Social account limit exceeded")
    if body.niche not in NICHES: raise HTTPException(422,"Choose a supported niche")
    for link in body.social_links:
        parsed=urlparse(link)
        if len(link)>500 or parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password: raise HTTPException(422,"Enter valid HTTPS social links")
    u.profile=body.model_dump()
    s.commit()
    return u.profile
@app.get("/plans")
def plans():
    return [{"id":"free","price":0,"searches":1,"contacts":2},{"id":"starter","price":449,"searches":5,"contacts":50},{"id":"growth","price":799,"searches":15,"contacts":150},{"id":"professional","price":1499,"searches":40,"contacts":400}]

from discovery import suggest, brave, discover_local, discover_web, NICHES
from typing import Literal
import httpx
class NicheRequest(BaseModel):
    link: str = Field(max_length=500)
    name: str = Field(default="",max_length=100)
@app.post("/niches")
def niches(body:NicheRequest,u=Depends(current)):
    text=body.name+" "+body.link
    try:
        text+=" "+" ".join(x.get("title","")+" "+x.get("description","") for x in brave(text)[:5])
    except httpx.HTTPError: pass
    return {"suggestions":suggest(text),"all":list(NICHES)}
class SearchRequest(BaseModel):
    region: Literal["local","national","worldwide"]="local"
def visible(row):
    return {"id":row.id,"niche":row.niche,"results":[{"locked":True} if x.get("locked") else x for x in row.results],"created_at":row.created_at}
@app.get("/searches")
def history(u=Depends(current),s=Depends(db)):
    return [visible(x) for x in s.scalars(select(Search).where(Search.user_id==u.id).order_by(Search.id.desc()))]
@app.post("/searches")
def search(body:SearchRequest,u=Depends(current),s=Depends(db)):
    u=s.scalar(select(User).where(User.id==u.id).with_for_update().execution_options(populate_existing=True))
    p=u.profile
    if not p or not p.get("niche"): raise HTTPException(400,"Confirm your niche first")
    if body.region=="worldwide" and u.plan in ("free","starter"): raise HTTPException(403,"Upgrade for worldwide search")
    limits={"free":(1,2),"starter":(5,50),"growth":(15,150),"professional":(40,400)}
    max_search,max_contacts=limits[u.plan]
    all_rows=list(s.scalars(select(Search).where(Search.user_id==u.id)))
    month=datetime.now(timezone.utc).replace(day=1,hour=0,minute=0,second=0,microsecond=0,tzinfo=None)
    rows=[r for r in all_rows if u.plan=="free" or r.created_at>=month]
    if len(rows)>=max_search: raise HTTPException(403,"Search quota reached")
    known={x["brand_id"] for r in all_rows for x in r.results if not x.get("locked")}
    used={x["brand_id"] for r in all_rows for x in r.results if not x.get("locked") and (u.plan=="free" or x.get("unlocked_month",r.created_at.strftime("%Y-%m"))==month.strftime("%Y-%m"))}
    q=select(Brand).where(Brand.niche==p["niche"])
    if body.region!="worldwide": q=q.where(Brand.country==p["country"])
    if body.region=="local": q=q.where(Brand.city==p["city"])
    brands=list(s.scalars(q.limit(200)))
    if body.region=="local" and len(brands)<20:
        try:
            for item in discover_local(p["niche"],p["city"],p["country"]):
                if not s.scalar(select(Brand).where(Brand.source==item["source"])):
                    s.add(Brand(**item))
            s.flush()
            brands=list(s.scalars(q.limit(200)))
        except httpx.HTTPError:
            if not brands: raise HTTPException(503,"Discovery provider unavailable; retry later")
    if len(brands)<20 and os.getenv("BRAVE_API_KEY"):
        try:
            for item in discover_web(p["niche"],p["city"],p["country"],body.region):
                if not s.scalar(select(Brand).where(Brand.website==item["website"],Brand.email==item["email"],Brand.niche==item["niche"])):
                    s.add(Brand(**item))
            s.flush()
            brands=list(s.scalars(q.limit(200)))
        except httpx.HTTPError:
            if not brands: raise HTTPException(503,"Web discovery unavailable; retry later")
    brands=[b for b in brands if b.email or b.phone]
    if not brands: return {"results":[],"message":"No sourced contacts found; no search credit used"}
    brands.sort(key=lambda b:b.id in known)
    results=[]
    for b in brands[:20]:
        if b.id in known or len(used)<max_contacts:
            if b.id not in known: used.add(b.id)
            results.append(dict(brand_id=b.id,locked=False,name=b.name,email=b.email,phone=b.phone,website=b.website,source=b.source,city=b.city,country=b.country,unlocked_month=next((z.get("unlocked_month",r.created_at.strftime("%Y-%m")) for r in all_rows for z in r.results if not z.get("locked") and z.get("brand_id")==b.id),month.strftime("%Y-%m"))))
        else:
            results.append({"locked":True,"brand_id":b.id})
    row=Search(user_id=u.id,niche=p["niche"],results=results)
    s.add(row);s.commit();s.refresh(row)
    return visible(row)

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
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
PRICES={"starter":449,"growth":799,"professional":1499}
class Checkout(BaseModel):
    plan: Literal["starter","growth","professional"]
    phone: str = Field(pattern=r"^[6-9][0-9]{9}$")
def cashfree(method,path,body=None):
    cid=os.getenv("CASHFREE_CLIENT_ID")
    key=os.getenv("CASHFREE_CLIENT_SECRET")
    if not cid or not key: raise HTTPException(503,"Payment gateway not configured")
    base="https://api.cashfree.com/pg" if os.getenv("CASHFREE_MODE")=="production" else "https://sandbox.cashfree.com/pg"
    try:
        with httpx.Client(timeout=20) as client:
            r=client.request(method,base+path,json=body,headers={"x-client-id":cid,"x-client-secret":key,"x-api-version":"2023-08-01"})
            r.raise_for_status()
            return r.json()
    except (httpx.HTTPError,ValueError):
        raise HTTPException(502,"Cashfree request failed")
@app.post("/payments/checkout")
def checkout(body:Checkout,u=Depends(current),s=Depends(db)):
    order=Payment(id="cs_"+uuid.uuid4().hex,user_id=u.id,plan=body.plan,amount=PRICES[body.plan])
    s.add(order);s.commit()
    origin=os.getenv("FRONTEND_ORIGIN","http://localhost:5173").rstrip("/")
    data=cashfree("POST","/orders",{"order_id":order.id,"order_amount":order.amount,"order_currency":"INR","customer_details":{"customer_id":str(u.id),"customer_email":u.email,"customer_phone":body.phone},"order_meta":{"return_url":origin+"/dashboard?order_id="+order.id}})
    return {"order_id":order.id,"payment_session_id":data["payment_session_id"],"mode":"production" if os.getenv("CASHFREE_MODE")=="production" else "sandbox"}
@app.post("/payments/{order_id}/verify")
def verify_payment(order_id:str,u=Depends(current),s=Depends(db)):
    return reconcile(order_id,s,u.id)
def reconcile(order_id,s,user_id=None):
    q=select(Payment).where(Payment.id==order_id)
    if user_id is not None: q=q.where(Payment.user_id==user_id)
    order=s.scalar(q.with_for_update())
    if order: u=s.get(User,order.user_id)
    if not order: raise HTTPException(404,"Order not found")
    if order.status=="paid": return {"status":"paid","plan":u.plan}
    data=cashfree("GET","/orders/"+order.id)
    if data.get("order_status")!="PAID": return {"status":"pending"}
    if data.get("order_id")!=order.id or data.get("order_currency")!="INR" or Decimal(str(data.get("order_amount")))!=Decimal(order.amount):
        raise HTTPException(409,"Payment details mismatch")
    u=s.scalar(select(User).where(User.id==u.id).with_for_update())
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    u.paid_until=max(now,u.paid_until or now)+timedelta(days=30) if u.plan==order.plan else now+timedelta(days=30)
    u.plan=order.plan
    order.status="paid"
    s.commit()
    return {"status":"paid","plan":u.plan,"paid_until":u.paid_until}
@app.get("/payments")
def payment_history(u=Depends(current),s=Depends(db)):
    return [{"id":p.id,"plan":p.plan,"amount":p.amount,"status":p.status} for p in s.scalars(select(Payment).where(Payment.user_id==u.id).order_by(Payment.created_at.desc()))]

@app.post("/searches/{search_id}/unlock")
def unlock_search(search_id:int,u=Depends(current),s=Depends(db)):
    u=s.scalar(select(User).where(User.id==u.id).with_for_update())
    if u.plan=="free": raise HTTPException(403,"Paid membership required")
    row=s.scalar(select(Search).where(Search.id==search_id,Search.user_id==u.id))
    if not row: raise HTTPException(404,"Search not found")
    rows=list(s.scalars(select(Search).where(Search.user_id==u.id)))
    known={x["brand_id"] for r in rows for x in r.results if not x.get("locked")}
    # Record unlocks independently of original search date.
    month=datetime.now(timezone.utc).strftime("%Y-%m")
    used={x["brand_id"] for r in rows for x in r.results if not x.get("locked") and x.get("unlocked_month",r.created_at.strftime("%Y-%m"))==month}
    limit={"starter":50,"growth":150,"professional":400}[u.plan]
    result=[]
    for x in row.results:
        bid=x.get("brand_id")
        if not x.get("locked") or not bid or (bid not in known and len(used)>=limit):
            result.append(x);continue
        b=s.get(Brand,bid)
        if not b: result.append(x);continue
        if bid not in known: used.add(bid); known.add(bid)
        result.append(dict(brand_id=b.id,locked=False,name=b.name,email=b.email,phone=b.phone,website=b.website,source=b.source,city=b.city,country=b.country,unlocked_month=next((z.get("unlocked_month",r.created_at.strftime("%Y-%m")) for r in rows for z in r.results if not z.get("locked") and z.get("brand_id")==bid),month)))
    row.results=result
    s.commit()
    return visible(row)

from fastapi import Request
import hmac, hashlib, base64, time
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
class GoogleCredential(BaseModel):
    credential: str = Field(max_length=10000)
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
    u=User(email=email,password="",email_verified=True)
    s.add(u)
    try:
        s.flush()
        s.add(GoogleIdentity(subject=subject,user_id=u.id))
        s.commit()
    except IntegrityError:
        s.rollback()
        raise HTTPException(409,"Account already exists; retry login")
    return token(u)
@app.post("/payments/webhook")
async def cashfree_webhook(request:Request,s=Depends(db)):
    import json
    key=os.getenv("CASHFREE_CLIENT_SECRET")
    if not key: raise HTTPException(503,"Webhook not configured")
    timestamp=request.headers.get("x-webhook-timestamp","")
    signature=request.headers.get("x-webhook-signature","")
    raw=await request.body()
    expected=base64.b64encode(hmac.new(key.encode(),timestamp.encode()+raw,hashlib.sha256).digest()).decode()
    if not timestamp or not hmac.compare_digest(signature,expected): raise HTTPException(401,"Invalid signature")
    try: event=json.loads(raw)
    except ValueError: raise HTTPException(400,"Invalid payload")
    if event.get("type")!="PAYMENT_SUCCESS_WEBHOOK": return {"status":"ignored"}
    order_id=event.get("data",{}).get("order",{}).get("order_id")
    if not order_id: raise HTTPException(400,"Missing order")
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
    return {"users":s.scalar(select(func.count()).select_from(User)),"brands":s.scalar(select(func.count()).select_from(Brand)),"searches":s.scalar(select(func.count()).select_from(Search)),"paid_orders":s.scalar(select(func.count()).select_from(Payment).where(Payment.status=="paid")),"revenue_inr":s.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(Payment.status=="paid")),"recent_payments":[{"id":p.id,"plan":p.plan,"amount":p.amount,"status":p.status} for p in s.scalars(select(Payment).order_by(Payment.created_at.desc()).limit(50))]}

@app.get("/admin/users")
def admin_users(offset:int=0,u=Depends(admin),s=Depends(db)):
    return [{"id":x.id,"email":x.email,"plan":x.plan,"paid_until":x.paid_until} for x in s.scalars(select(User).order_by(User.id.desc()).offset(max(0,offset)).limit(50))]
@app.get("/admin/brands")
def admin_brands(offset:int=0,u=Depends(admin),s=Depends(db)):
    return [{"id":x.id,"name":x.name,"niche":x.niche,"source":x.source,"city":x.city,"country":x.country} for x in s.scalars(select(Brand).order_by(Brand.id.desc()).offset(max(0,offset)).limit(50))]
@app.get("/admin/searches")
def admin_searches(offset:int=0,u=Depends(admin),s=Depends(db)):
    return [{"id":x.id,"user_id":x.user_id,"niche":x.niche,"created_at":x.created_at,"count":len(x.results)} for x in s.scalars(select(Search).order_by(Search.id.desc()).offset(max(0,offset)).limit(50))]
@app.post("/admin/payments/{order_id}/reconcile")
def admin_reconcile(order_id:str,u=Depends(admin),s=Depends(db)):
    return reconcile(order_id,s)

from social_analytics import authorization, exchange, accounts, seal, unseal, refresh_access, cipher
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
@app.post("/social/{provider}/connect")
def social_connect(provider:Literal["youtube","facebook","instagram"],u=Depends(current),s=Depends(db)):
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
def social_list(u=Depends(current),s=Depends(db)):
    return [{"id":x.id,**x.metrics,"sync_error":x.sync_error} for x in s.scalars(select(SocialSnapshot).where(SocialSnapshot.user_id==u.id))]
@app.delete("/social/{snapshot_id}")
def social_delete(snapshot_id:int,u=Depends(current),s=Depends(db)):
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
def social_refresh(snapshot_id:int,u=Depends(current),s=Depends(db)):
    x=s.scalar(select(SocialSnapshot).where(SocialSnapshot.id==snapshot_id,SocialSnapshot.user_id==u.id).with_for_update())
    if not x: raise HTTPException(404,"Account not found")
    if datetime.now(timezone.utc)-datetime.fromisoformat(x.metrics["synced_at"])<timedelta(minutes=15): return {"id":x.id,**x.metrics}
    sync_social(s,x);s.commit()
    return {"id":x.id,**x.metrics}
@app.get("/social/{snapshot_id}/history")
def social_history(snapshot_id:int,u=Depends(current),s=Depends(db)):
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
    host=os.getenv("SMTP_HOST")
    if not host: raise HTTPException(503,"Email delivery not configured")
    raw=secrets.token_urlsafe(32)
    s.execute(delete(EmailAction).where(EmailAction.user_id==u.id,EmailAction.purpose==purpose))
    s.add(EmailAction(digest=hashlib.sha256(raw.encode()).hexdigest(),user_id=u.id,purpose=purpose,expires=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(minutes=30)))
    s.commit()
    url=os.getenv("FRONTEND_ORIGIN","http://localhost:5173").rstrip("/")+"/"+("reset-password" if purpose=="reset" else "verify-email")+"#"+raw
    msg=EmailMessage()
    msg["From"]=os.environ["SMTP_FROM"]
    msg["To"]=u.email
    msg["Subject"]="CollabScout: "+("Reset password" if purpose=="reset" else "Verify email")
    msg.set_content("Open this link within 30 minutes: "+url+"\nIgnore this email if you did not request it.")
    try:
        with smtplib.SMTP(host,int(os.getenv("SMTP_PORT","587")),timeout=15) as smtp:
            smtp.starttls()
            if os.getenv("SMTP_USER"): smtp.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"])
            smtp.send_message(msg)
    except (OSError,smtplib.SMTPException): raise HTTPException(503,"Email delivery unavailable")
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
    return {"status":"ok"}
@app.post("/auth/verify")
def verify_email(body:ActionRequest,s=Depends(db)):
    u=consume_action(s,body.token,"verify")
    u.email_verified=True;s.commit()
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
