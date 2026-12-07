"""Sondeo temporal: Gaceta Tributaria del SRI, parte 2 (se borra después)."""
import html, io, re
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.sri.gob.ec"
t = S.get(B + "/doc-gaceta-tributaria?biblioteca=Resoluciones", timeout=60).text
i = t.find("busquedaGacetaTributaria")
k = t.find('id="p_p_id_busquedaGacetaTributaria')
seg = t[k:k+9000] if k > 0 else t[i:i+9000]
seg = re.sub(r"<link[^>]+>|<style.*?</style>", "", seg, flags=re.S)
print(">> PORTLET", re.sub(r"\s+", " ", seg)[:5000])
urls = [html.unescape(u) for u in re.findall(r'"(https://www\.sri\.gob\.ec/web/intersri/doc-gaceta-tributaria\?[^"]+)"', t)]
for u in dict.fromkeys(urls):
    print("\n>> URL", u[:600])

import openpyxl
r = S.get(B + "/o/sri-portlet-biblioteca-alfresco-internet/descargar/28c3f114-1dde-4bc9-94c4-1435a1a16572/CATASTRO%20REGULATORIO%202026.xlsx", timeout=60)
print("\n>> CATASTRO", r.status_code, len(r.content), r.headers.get("last-modified"))
wb = openpyxl.load_workbook(io.BytesIO(r.content), read_only=True, data_only=True)
for ws in wb.worksheets:
    filas = [f for f in ws.iter_rows(values_only=True) if any(f)]
    print("  HOJA", ws.title, len(filas))
    for f in filas[:4] + filas[-6:]:
        print("   ", [str(x)[:60] for x in f if x is not None][:8])
