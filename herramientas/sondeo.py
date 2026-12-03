"""Sondeo temporal: dónde está el PDF del boletín (se borra después)."""
import json, re
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.corteconstitucional.gob.ec/"

r = S.get(B + "wp-json/wp/v2/kilur-archivo-imagen/283852", timeout=40)
d = r.json()
for k in ("content", "excerpt", "guid", "_links", "yoast_head"):
    d.pop(k, None)
print(">> ITEM", json.dumps(d, ensure_ascii=False)[:2500])

r = S.get(B + "wp-json/wp/v2/kilur-archivo-imagen?per_page=8&_fields=id,date,title", timeout=40)
print("\n>> ULTIMOS", r.status_code, r.headers.get("X-WP-Total"))
for x in r.json():
    print("  ", x["id"], x["date"], x["title"]["rendered"])

t = S.get(B + "kilur-archivo-imagen/boletin-jurisprudencial-edicion-noviembre-2026/", timeout=40).text
print("\n>> PAGINA", len(t))
vistos = set()
for m in re.finditer(r"esacc|10_DWL_FL|\.pdf|wp-content/uploads|uuid|carpeta|kilur|og:image|flipbook|dflip|pdfjs", t, re.I):
    a, b = max(0, m.start() - 160), m.end() + 220
    frag = re.sub(r"\s+", " ", t[a:b])
    clave = frag[140:220]
    if clave in vistos or "Pol_Proteccion" in frag or "logo" in frag.lower():
        continue
    vistos.add(clave)
    print("  ..", frag)
    if len(vistos) > 25:
        break
