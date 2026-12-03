"""Sondeo temporal: estructura de un boletín jurisprudencial (se borra después)."""
import re
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.corteconstitucional.gob.ec/"

for u in [B + "wp-json/wp/v2/types?_fields=slug,rest_base,name",
          B + "wp-json/wp/v2/kilur-archivo-imagen?search=bolet%C3%ADn%20jurisprudencial&per_page=5&_fields=id,date,link,title,content,excerpt"]:
    r = S.get(u, timeout=40)
    print(f"\n>> {u} -> {r.status_code}")
    print(r.text[:2500])

r = S.get(B + "kilur-archivo-imagen/boletin-jurisprudencial-edicion-noviembre-2026/", timeout=40)
t = r.text
print("\n>> PAGINA NOVIEMBRE", r.status_code, len(t))
for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
    if re.search(r"10_DWL_FL|\.pdf|descarg|ver", href + txt, re.I) and "Pol_Proteccion" not in href:
        print("  A:", re.sub(r"<[^>]+>|\s+", " ", txt).strip()[:80], "->", href[:220])
for src in re.findall(r'<(?:iframe|embed|object)[^>]+(?:src|data)="([^"]+)"', t):
    print("  EMBED:", src[:220])
i = t.find("entry-content")
cuerpo = re.sub(r"<script.*?</script>|<style.*?</style>", "", t[i:i+20000], flags=re.S)
print("  TEXTO:", re.sub(r"<[^>]+>|\s+", " ", cuerpo)[:1500])
m = re.search(r'<meta property="article:published_time" content="([^"]+)"', t)
print("  FECHA:", m.group(1) if m else None)

r = S.get(B + "novedades-jurisprudenciales/", timeout=40)
print("\n>> NOVEDADES", r.status_code, len(r.text))
for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
    tt = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
    if re.search(r"novedad|10_DWL_FL|\.pdf|kilur", href + tt, re.I) and "Pol_Proteccion" not in href:
        print("  A:", tt[:90], "->", href[:200])
