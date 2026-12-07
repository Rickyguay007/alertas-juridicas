"""Sondeo temporal: simular búsqueda en la Gaceta (se borra después)."""
import re
import requests
from bs4 import BeautifulSoup

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.sri.gob.ec"
P = "_busquedaGacetaTributaria_WAR_sriportletbibliotecaalfrescointernet_:frmBusquedaGaceta"

def formulario(t):
    s = BeautifulSoup(t, "html.parser")
    f = s.find("form", id=P)
    datos = {}
    for e in f.find_all("input"):
        if e.get("type") in ("hidden", "text") and e.get("name"):
            datos[e["name"]] = e.get("value") or ""
    for e in f.find_all("select"):
        datos[e["name"]] = ""
    return f["action"], datos, f

def mostrar(nombre, t):
    nac = re.findall(r"NAC-[A-Z]{4,9}\d{2}-\d{5,8}", t)
    des = re.findall(r'/o/sri-portlet-biblioteca-alfresco-internet/descargar/[^"\'\s<]+', t)
    print(f">> {nombre}: len={len(t)} NAC={len(set(nac))} {sorted(set(nac))[-6:]} descargas={len(set(des))}")
    for d in list(dict.fromkeys(des))[:8]:
        print("    ", d[:200])

t = S.get(B + "/doc-gaceta-tributaria?biblioteca=Resoluciones", timeout=60).text
accion, datos, f = formulario(t)
a = [x for x in f.find_all("a") if "Resoluciones" in x.get_text()][0]
oc = a.get("onclick", "")
print(">> ONCLICK", oc[:900])
params = dict(re.findall(r"'([^']+:listaBibl[^']*)':'([^']*)'", oc))
print("   params", params)

# 1) Clic en "Resoluciones"
d1 = dict(datos); d1[P + ":nombreCarpeta"] = "Resoluciones"; d1.update(params)
r1 = S.post(accion, data=d1, timeout=60)
mostrar("CLIC RESOLUCIONES", r1.text)

# 2) Buscar año 2026
accion2, datos2, f2 = formulario(r1.text)
sel = f2.find_all("select")
d2 = dict(datos2); d2[P + ":nombreCarpeta"] = "Resoluciones"
d2[sel[0]["name"]] = "2026"
d2[[i["name"] for i in f2.find_all("input", type="submit") if i.get("value") == "Buscar"][0]] = "Buscar"
for o in sel[0].find_all("option")[-2:]:
    print("   opcion año:", o.get("value"), o.get_text())
r2 = S.post(accion2, data=d2, timeout=60)
mostrar("BUSCAR 2026", r2.text)
txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", r2.text, flags=re.S)
txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt))
j = txt.find("NAC-")
print("   TEXTO:", txt[max(0, j - 400): j + 2500] if j >= 0 else "(sin NAC)")
