"""Persistent external discovery request budgets, reserved before outbound requests."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Literal
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from media_kit import StrictModel

PROVIDERS=("brave","overpass","crawler")
class ProviderPolicy(StrictModel):
    enabled: bool=True
    daily: int=Field(ge=0,le=100000)
    monthly: int=Field(ge=0,le=3000000)

class BudgetPolicy(StrictModel):
    brave: ProviderPolicy
    overpass: ProviderPolicy
    crawler: ProviderPolicy
    free_daily: int=Field(ge=0,le=10000)
    free_monthly: int=Field(ge=0,le=300000)
    paid_daily: int=Field(ge=0,le=10000)
    paid_monthly: int=Field(ge=0,le=300000)
    admin_daily: int=Field(ge=0,le=10000)
    admin_monthly: int=Field(ge=0,le=300000)
    brave_inr_per_1000: int=Field(ge=1,le=1000000)
    monthly_budget_inr: int=Field(ge=0,le=10000000)

DEFAULT_POLICY={
    "brave":{"enabled":True,"daily":20,"monthly":300},
    "overpass":{"enabled":True,"daily":60,"monthly":1000},
    "crawler":{"enabled":False,"daily":80,"monthly":1500},
    "free_daily":3,"free_monthly":10,"paid_daily":12,"paid_monthly":60,
    "admin_daily":30,"admin_monthly":200,
    "brave_inr_per_1000":500,"monthly_budget_inr":150,
}
_scope=ContextVar("discovery_budget",default=None)

class Scope:
    def __init__(self,reserve):
        self.reserve=reserve
        self.blocked=set()
    def allow(self,provider):
        if self.reserve(provider): return True
        self.blocked.add(provider)
        return False

@contextmanager
def budget_scope(reserve):
    scope=Scope(reserve)
    token=_scope.set(scope)
    try: yield scope
    finally: _scope.reset(token)

def allow_provider(provider):
    scope=_scope.get()
    return bool(scope and scope.allow(provider))

def periods(now=None):
    now=now or datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d"),now.strftime("%Y-%m")

def reserve_request(engine,config_model,usage_model,provider,user_id,tier,now=None):
    """MySQL row lock serializes reservations across API workers.
    A separate transaction commits usage before the HTTP call, including failed attempts.
    Missing configuration or database errors fail closed.
    """
    if provider not in PROVIDERS or tier not in ("free","paid","admin"): return False
    day,month=periods(now)
    try:
        with Session(engine) as s:
            config=s.scalar(select(config_model).where(config_model.id==1).with_for_update())
            if not config: return False
            policy=BudgetPolicy.model_validate(config.policy).model_dump()
            limits=policy[provider]
            if not limits["enabled"]: return False
            checks=[(day,"global",limits["daily"]),(month,"global",limits["monthly"]),
                    (day,"u:"+str(user_id),policy[tier+"_daily"]),
                    (month,"u:"+str(user_id),policy[tier+"_monthly"])]
            rows=[]
            cost=policy["brave_inr_per_1000"] if provider=="brave" else 0
            for period,scope,limit in checks:
                row=s.get(usage_model,(provider,period,scope))
                if (row.requests if row else 0)>=limit: return False
                if provider=="brave" and period==month and scope=="global":
                    if (row.estimated_milli_inr if row else 0)+cost>policy["monthly_budget_inr"]*1000:
                        return False
                rows.append((row,period,scope))
            for row,period,scope in rows:
                if row is None:
                    row=usage_model(provider=provider,period=period,scope=scope,requests=0,estimated_milli_inr=0)
                    s.add(row)
                row.requests+=1
                row.estimated_milli_inr+=cost
            s.commit()
            return True
    except (SQLAlchemyError,ValueError,TypeError):
        return False

def budget_summary(s,config_model,usage_model):
    config=s.get(config_model,1)
    if not config: return None
    day,month=periods()
    usage={}
    for provider in PROVIDERS:
        d=s.get(usage_model,(provider,day,"global"))
        m=s.get(usage_model,(provider,month,"global"))
        usage[provider]={"today":d.requests if d else 0,"month":m.requests if m else 0,
                         "estimated_month_inr":(m.estimated_milli_inr if m else 0)/1000}
    return {"policy":config.policy,"usage":usage,"day":day,"month":month,"currency":"INR",
            "pricing_note":"Estimated Brave request cost only, using the configured assumption. Not a provider invoice or a total infrastructure bill."}
