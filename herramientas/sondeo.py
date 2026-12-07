"""Sondeo temporal: dónde publica el SRI sus resoluciones NAC (se borra después)."""
import re
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.sri.gob.ec"
cands = ["/", "/normativa-tributaria", "/resoluciones", "/normativa", "/base-legal", "/web/intersri/resoluciones",
         "/resoluciones-de-caracter-general", "/normativa-vigente", "/circulares", "/leyes-y-reglamentos",
         "/web/guest/resoluciones", "/transparencia"]
menu = set()
for c in cands:
    try:
        r = S.get(B + c, timeout=40)
    except Exception as e:
        print(">>", c, "ERROR", e); continue
    t = r.text
    nac = re.findall(r"NAC-[A-Z]{4,9}\d{2}-\d{5,8}", t)
    print(f">> {c} -> {r.status_code} {r.url} len={len(t)} NAC={len(nac)} {sorted(set(nac))[-5:]}")
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
        tt = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
        if re.search(r"normativ|resoluci|circular|base legal|ley", href + " " + tt, re.I):
            menu.add((tt[:70], href[:200]))
    for m in re.findall(r'descargar\?id=[^"\'\s]+', t)[:5]:
        print("   DESCARGA:", m[:200])
print("\n>> ENLACES DE MENÚ")
for tt, h in sorted(menu)[:60]:
    print("  ", tt, "->", h)
