import os
import httpx
from urllib.parse import urlencode
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException

def config_keys(provider):
    prefix="YOUTUBE" if provider=="youtube" else "META"
    keys=[prefix+"_"+k for k in ("CLIENT_ID","CLIENT_SECRET","REDIRECT_URI")]
    if provider=="instagram": keys[2]="META_INSTAGRAM_REDIRECT_URI"
    return keys


def missing_config(provider):
    return [key for key in config_keys(provider) if not os.getenv(key)]


def config(provider):
    missing=missing_config(provider)
    if missing: raise HTTPException(503,"Social integration requires: "+", ".join(missing))
    return [os.getenv(key) for key in config_keys(provider)]

def graph():
    return "https://graph.facebook.com/"+os.getenv("META_GRAPH_VERSION","v27.0")

def call(url,token=None,params=None,body=None):
    try:
        with httpx.Client(timeout=20) as c:
            headers={"Authorization":"Bearer "+token} if token else {}
            r=c.post(url,data=body,headers=headers) if body is not None else c.get(url,params=params,headers=headers)
            r.raise_for_status()
            return r.json()
    except (httpx.HTTPError,ValueError): raise HTTPException(502,"Social provider request failed")

def authorization(provider,state):
    cid,_,redirect=config(provider)
    params=dict(client_id=cid,redirect_uri=redirect,response_type="code",state=state)
    if provider=="youtube":
        params.update(scope="https://www.googleapis.com/auth/youtube.readonly",access_type="offline",prompt="consent")
        base="https://accounts.google.com/o/oauth2/v2/auth"
    else:
        params["scope"]="pages_show_list,pages_read_engagement,read_insights"+(",instagram_basic,instagram_manage_insights" if provider=="instagram" else "")
        base="https://www.facebook.com/"+os.getenv("META_GRAPH_VERSION","v27.0")+"/dialog/oauth"
    return base+"?"+urlencode(params)

def exchange(provider,code):
    cid,secret,redirect=config(provider)
    params=dict(client_id=cid,client_secret=secret,redirect_uri=redirect,code=code)
    if provider=="youtube":
        return call("https://oauth2.googleapis.com/token",body={**params,"grant_type":"authorization_code"})
    short=call(graph()+"/oauth/access_token",params=params)["access_token"]
    return call(graph()+"/oauth/access_token",params={"grant_type":"fb_exchange_token","client_id":cid,"client_secret":secret,"fb_exchange_token":short})

def count(v):
    return int(v) if v is not None else None

def accounts(provider,token):
    now=datetime.now(timezone.utc)
    stamp=now.isoformat()
    if provider=="youtube":
        data=call("https://www.googleapis.com/youtube/v3/channels",token,{"part":"snippet,statistics","mine":"true","maxResults":50})
        return [dict(platform=provider,account_id=x["id"],name=x["snippet"]["title"],picture=x["snippet"].get("thumbnails",{}).get("default",{}).get("url"),subscribers=None if x["statistics"].get("hiddenSubscriberCount") else count(x["statistics"].get("subscriberCount")),views=count(x["statistics"].get("viewCount")),views_period="lifetime",synced_at=stamp) for x in data.get("items",[])]
    fields="id,name,access_token,followers_count,picture"
    if provider=="instagram": fields+=",instagram_business_account"
    pages=call(graph()+"/me/accounts",token,{"fields":fields,"limit":100}).get("data",[])
    result=[]
    for p in pages:
        pt=p.get("access_token")
        if not pt: continue
        if provider=="instagram":
            ig=p.get("instagram_business_account")
            if not ig: continue
            aid=ig["id"]
            x=call(graph()+"/"+aid,pt,{"fields":"id,username,followers_count,media_count,profile_picture_url"})
            item=dict(platform=provider,account_id=aid,name=x["username"],picture=x.get("profile_picture_url"),followers=count(x.get("followers_count")),posts=count(x.get("media_count")))
            params={"metric":"views","period":"day","metric_type":"total_value","since":int((now-timedelta(days=28)).timestamp()),"until":int(now.timestamp())}
        else:
            aid=p["id"]
            item=dict(platform=provider,account_id=aid,name=p["name"],picture=p.get("picture",{}).get("data",{}).get("url"),followers=count(p.get("followers_count")))
            params={"metric":"page_media_view","period":"days_28"}
        item.update(views=None,views_period="last 28 days",synced_at=stamp)
        try:
            rows=call(graph()+"/"+aid+"/insights",pt,params).get("data",[])
            if rows:
                row=rows[0]
                v=row.get("total_value",{}).get("value") if provider=="instagram" else (row.get("values") or [{}])[-1].get("value")
                item["views"]=count(v)
        except HTTPException: pass
        result.append(item)
    return result

def refresh_access(provider,credentials):
    if provider=="youtube":
        cid,secret,_=config(provider)
        if not credentials.get("refresh_token"): raise HTTPException(409,"Reconnect required")
        fresh=call("https://oauth2.googleapis.com/token",body={"client_id":cid,"client_secret":secret,"refresh_token":credentials["refresh_token"],"grant_type":"refresh_token"})
        return fresh["access_token"]
    return credentials["access_token"]

def cipher():
    from cryptography.fernet import Fernet
    key=os.getenv("SOCIAL_TOKEN_KEY")
    if not key: raise HTTPException(503,"Social token encryption not configured")
    return Fernet(key.encode())

def seal(credentials):
    import json
    return cipher().encrypt(json.dumps(credentials).encode()).decode()

def unseal(value):
    import json
    return json.loads(cipher().decrypt(value.encode()))
