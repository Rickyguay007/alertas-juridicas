"""Sondeo temporal: ¿dónde lista la Corte Constitucional sus boletines jurisprudenciales? (se borra después)"""
import re
import requests
from urllib.parse import urljoin

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"

def get(u):
    try:
        return S.get(u, timeout=40)
    except Exception as e:
        print("ERROR", u, e); return None

r = get("https://www.corteconstitucional.gob.ec/")
enlaces = set()
if r is not None:
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
        t = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
        if re.search(r"bolet|jurisprud|relator|publicac|revista|gaceta", href + " " + t, re.I):
            enlaces.add((urljoin(r.url, href), t[:80]))
for u, t in sorted(enlaces):
    print("LINK:", t, "->", u)

candidatas = [u for u, t in enlaces if re.search(r"bolet", u + t, re.I)] + [
    "https://www.corteconstitucional.gob.ec/boletines-jurisprudenciales/",
    "https://www.corteconstitucional.gob.ec/boletin-jurisprudencial/",
    "https://www.corteconstitucional.gob.ec/?s=bolet%C3%ADn+jurisprudencial",
    "https://www.corteconstitucional.gob.ec/wp-json/wp/v2/pages?search=boletin&_fields=link,title",
    "https://www.corteconstitucional.gob.ec/wp-json/wp/v2/posts?search=boletin%20jurisprudencial&_fields=link,title,date&per_page=10",
]
for u in dict.fromkeys(candidatas):
    rr = get(u)
    if rr is None:
        continue
    print(f"\n>> {u} -> {rr.status_code} len={len(rr.text)}")
    if "json" in rr.headers.get("content-type", ""):
        print(rr.text[:1500]); continue
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', rr.text, re.S):
        t = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
        if re.search(r"bolet|10_DWL_FL|\.pdf", href + " " + t, re.I):
            print("   ", t[:90], "->", href[:200])
