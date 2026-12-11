import os, re
from urllib.parse import urlparse
import httpx

NICHES = {
    "Travel & History": ["travel","tourism","history","heritage","hotel","tour"],
    "Fashion & Lifestyle": ["fashion","style","saree","clothing","boutique"],
    "Food & Cooking": ["food","cook","recipe","restaurant","cafe"],
    "Technology": ["tech","software","coding","computer","gadgets"],
    "Fitness": ["fitness","gym","workout","sports"],
    "Beauty": ["beauty","makeup","skincare","salon"],
    "Education": ["education","study","learning","coaching"],
    "Gaming": ["gaming","game","esports"],
}
def suggest(text):
    words = text.lower()
    return sorted(NICHES, key=lambda n: -sum(k in words for k in NICHES[n]))[:4]

def brave(query):
    key=os.getenv("BRAVE_API_KEY")
    if not key: return []
    with httpx.Client(timeout=12) as client:
        r=client.get("https://api.search.brave.com/res/v1/web/search",params={"q":query,"count":20},headers={"X-Subscription-Token":key})
        r.raise_for_status()
        return r.json().get("web",{}).get("results",[])

def discover_local(niche,city,country):
    # OpenStreetMap contact tags only; no fabricated contact details.
    tags={"Travel & History":("tourism","hotel|guest_house|hostel"),"Fashion & Lifestyle":("shop","clothes|boutique"),"Food & Cooking":("amenity","restaurant|cafe"),"Technology":("shop","computer|electronics"),"Fitness":("leisure","fitness_centre"),"Beauty":("shop","beauty|hairdresser"),"Education":("amenity","college|language_school"),"Gaming":("shop","video_games")}
    if niche not in tags: return []
    key,value=tags[niche]
    def quote(v): return v.replace("\\","\\\\").replace('"','\\"').replace("\n"," ")
    query=f'[out:json][timeout:20];area["name"="{quote(country)}"]["boundary"="administrative"]->.country;area(area.country)["name"="{quote(city)}"]->.city;nwr(area.city)["{key}"~"^({value})$"]["name"];out tags 100;'
    with httpx.Client(timeout=30) as client:
        r=client.post(os.getenv("OVERPASS_URL","https://overpass.private.coffee/api/interpreter"),data={"data":query})
        r.raise_for_status()
    results=[]
    for e in r.json().get("elements",[]):
        t=e.get("tags",{})
        email=t.get("contact:email",t.get("email",""))
        phone=t.get("contact:phone",t.get("phone",""))
        website=t.get("contact:website",t.get("website",""))
        if not (email or phone): continue
        results.append(dict(name=t["name"][:200],niche=niche,city=city,country=country,email=email[:254],phone=phone[:50],website=website[:500],source=f'https://www.openstreetmap.org/{e["type"]}/{e["id"]}'))
    return results
