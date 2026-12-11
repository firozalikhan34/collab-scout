import os, re, time, threading, socket, ipaddress
from urllib.parse import urljoin
from html.parser import HTMLParser
from collections import OrderedDict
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
    scores={n:sum(k in words for k in keys) for n,keys in NICHES.items()}
    return sorted((n for n in scores if scores[n]),key=lambda n:-scores[n])[:4]

_cache=OrderedDict()
_lock=threading.Lock()
_calls=[]
def brave(query):
    with _lock:
        now=time.monotonic()
        hit=_cache.get(query)
        if hit and now-hit[0]<3600: return hit[1]
        _calls[:]=[t for t in _calls if now-t<60]
        if len(_calls)>=int(os.getenv("BRAVE_REQUESTS_PER_MINUTE","10")): return []
        _calls.append(now)
    result=_brave(query)
    with _lock:
        _cache[query]=(now,result)
        while len(_cache)>256: _cache.popitem(last=False)
    return result

def _brave(query):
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

# Search-index contact discovery: only explicit business contacts in public snippets.
def discover_web(niche, city, country, region):
    location = city+" "+country if region=="local" else country if region=="national" else ""
    results=[]
    for term in NICHES.get(niche,[niche])[:3]:
        for item in brave(f'{term} business official contact email {location}'):
            url=item.get("url","")
            parsed=urlparse(url)
            if parsed.scheme!="https" or not parsed.hostname: continue
            if any(parsed.hostname==d or parsed.hostname.endswith("."+d) for d in ["facebook.com","instagram.com","linkedin.com","youtube.com","yelp.com","justdial.com"]): continue
            snippet=item.get("description","")
            emails=re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",snippet)
            host=parsed.hostname.removeprefix("www.")
            emails=[e for e in emails if e.split("@")[-1].lower()==host or host.endswith("."+e.split("@")[-1].lower())]
            if not emails:
                extracted=extract_contacts(url)
                if not extracted: continue
                emails=[extracted[0][0]]
                url=extracted[0][1]
            results.append(dict(name=item.get("title",host)[:200],niche=niche,city="",country="",website=("https://"+parsed.hostname)[:500],email=emails[0][:254],phone="",source=url[:500]))
    return results

class ContactParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.text=[]; self.links=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"): self.skip+=1
        if tag=="a":
            href=dict(attrs).get("href","")
            if href: self.links.append(href)
    def handle_endtag(self,tag):
        if tag in ("script","style"): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip: self.text.append(data)
def public_https(url):
    p=urlparse(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (None,443): return False
    try:
        ips=socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)
        return bool(ips) and all(ipaddress.ip_address(x[4][0]).is_global for x in ips)
    except (OSError,ValueError): return False
def extract_contacts(url):
    # Disabled by default until an isolated outbound proxy is configured.
    proxy=os.getenv("CRAWLER_PROXY")
    if not proxy or not public_https(url): return []
    origin=urlparse(url).hostname
    results=[]
    with httpx.Client(proxy=proxy,trust_env=False,timeout=8,follow_redirects=False,headers={"User-Agent":"CollabScoutContactDiscovery/1.0"}) as client:
        from urllib.robotparser import RobotFileParser
        robots=RobotFileParser()
        try:
            rr=client.get("https://"+origin+"/robots.txt")
            if rr.status_code==200: robots.parse(rr.text.splitlines())
            elif rr.status_code==404: robots.parse([])
            else: return []
        except httpx.HTTPError: return []
        queue=[url]
        seen=set()
        while queue and len(seen)<3:
            page=queue.pop(0)
            if page in seen or not robots.can_fetch("CollabScoutContactDiscovery",page) or not public_https(page): continue
            seen.add(page)
            try:
                with client.stream("GET",page) as resp:
                    if resp.status_code!=200 or "text/html" not in resp.headers.get("content-type",""): continue
                    chunks=[]; size=0
                    for chunk in resp.iter_bytes():
                        size+=len(chunk)
                        if size>500000: break
                        chunks.append(chunk)
                    if size>500000: continue
                parser=ContactParser();parser.feed(b"".join(chunks).decode("utf-8",errors="replace"))
                raw=" ".join(parser.text)+" "+" ".join(x[7:].split("?")[0] for x in parser.links if x.startswith("mailto:"))
                host=origin.removeprefix("www.")
                emails=sorted(set(e.lower() for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",raw) if e.split("@")[-1].lower()==host))
                for email in emails:
                    if email.split("@")[0] in ("info","contact","hello","sales","marketing","partnerships","business","support","collab","press"): results.append((email,page))
                for link in parser.links:
                    target=urljoin(page,link)
                    if urlparse(target).hostname==origin and any(k in urlparse(target).path.lower() for k in ("contact","about","partner")): queue.append(target)
            except (httpx.HTTPError,ValueError): continue
    return results
