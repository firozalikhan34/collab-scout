import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, JSON, select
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
class Search(Base):
    __tablename__ = "searches"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    niche: Mapped[str] = mapped_column(String(100))
    results: Mapped[list] = mapped_column(JSON)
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
def db():
    with Session(engine) as session: yield session
passwords = PasswordHash.recommended()
bearer = HTTPBearer()
def current(auth=Depends(bearer), s=Depends(db)):
    try:
        uid = int(jwt.decode(auth.credentials,secret,algorithms=["HS256"])["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401,"Invalid session")
    user = s.get(User,uid)
    if not user: raise HTTPException(401,"Invalid session")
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
    return {"access_token":jwt.encode({"sub":str(user.id),"exp":datetime.now(timezone.utc)+timedelta(hours=12)},secret,algorithm="HS256")}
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
    if not u or not passwords.verify(body.password,u.password): raise HTTPException(401,"Invalid credentials")
    return token(u)
@app.get("/me")
def me(u=Depends(current)): return {"email":u.email,"profile":u.profile,"plan":u.plan}
@app.put("/me/profile")
def profile(body:Profile,u=Depends(current),s=Depends(db)):
    limits={"free":1,"starter":1,"growth":3,"professional":10}
    if len(body.social_links)>limits[u.plan]: raise HTTPException(403,"Social account limit exceeded")
    u.profile=body.model_dump()
    s.commit()
    return u.profile
@app.get("/plans")
def plans():
    return [{"id":"free","price":0,"searches":1,"contacts":2},{"id":"starter","price":449,"searches":5,"contacts":50},{"id":"growth","price":799,"searches":15,"contacts":150},{"id":"professional","price":1499,"searches":40,"contacts":400}]
