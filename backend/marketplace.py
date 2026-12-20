"""Validation and allowlisted campaign/application payloads."""
from datetime import date,datetime,timezone,timedelta
from typing import Literal
from urllib.parse import urlsplit
from pydantic import EmailStr,Field,field_validator,model_validator
from media_kit import StrictModel

def today():
    return datetime.now(timezone.utc).date()

class CampaignInput(StrictModel):
    title: str=Field(min_length=5,max_length=150)
    niche: str=Field(min_length=1,max_length=100)
    platform: Literal["instagram","youtube","facebook","ugc","any"]
    location: str=Field(default="",max_length=150)
    description: str=Field(min_length=20,max_length=2500)
    deliverables: str=Field(min_length=5,max_length=1000)
    budget_min: int=Field(ge=0,le=100000000)
    budget_max: int=Field(ge=0,le=100000000)
    min_followers: int=Field(default=0,ge=0,le=1000000000)
    deadline: date
    confirm_public: bool=False

    @model_validator(mode="after")
    def check_values(self):
        if self.budget_min>self.budget_max: raise ValueError("Maximum budget must be at least minimum budget")
        if not today()<=self.deadline<=today()+timedelta(days=180): raise ValueError("Choose a deadline within the next 180 days")
        if not self.confirm_public: raise ValueError("Confirm campaign details may be public")
        return self

class ApplicationInput(StrictModel):
    creator_name: str=Field(min_length=2,max_length=100)
    contact_email: EmailStr
    pitch: str=Field(min_length=10,max_length=1500)
    portfolio_url: str=Field(default="",max_length=500)
    quote_inr: int | None=Field(default=None,ge=0,le=100000000)
    confirm_share: bool=False

    @field_validator("portfolio_url")
    @classmethod
    def valid_url(cls,v):
        if not v: return v
        try:
            u=urlsplit(v)
            if u.scheme!="https" or not u.hostname or u.username or u.password or any(c.isspace() for c in v): raise ValueError()
        except ValueError: raise ValueError("Use a valid HTTPS portfolio URL") from None
        return v

    @model_validator(mode="after")
    def consent(self):
        if not self.confirm_share: raise ValueError("Confirm sharing your application with the posting brand")
        return self

class CampaignReview(StrictModel):
    decision: Literal["approved","rejected"]
    note: str=Field(default="",max_length=500)

class ApplicationDecision(StrictModel):
    status: Literal["shortlisted","accepted","declined"]
