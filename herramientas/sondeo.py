"""Sondeo temporal: búsqueda JSF en la Gaceta (se borra después)."""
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
    return f["action"], datos, f, s

def mostrar(nombre, t):
    nac = re.findall(r"NAC-[A-Z]{4,9}\d{2}-\d{5,8}", t)
    des = re.findall(r'/o/sri-portlet-biblioteca-alfresco-internet/descargar/[^"\'\s<]+', t)
    print(f">> {nombre}: len={len(t)} NAC={len(set(nac))} {sorted(set(nac))[-8:]} descargas={len(set(des))}")
    for d in list(dict.fromkeys(des))[:10]:
        print("    ", d[:220])

t = S.get(B + "/doc-gaceta-tributaria?biblioteca=Resoluciones", timeout=60).text
accion, datos, f, s = formulario(t)
a = [x for x in f.find_all("a") if "Resoluciones" in x.get_text()][0]
oc = a.get("onclick", "").replace("\\'", "'")
params = dict(re.findall(r"'([^']+listaBibliotecas[^']*)':'([^']*)'", oc))
print(">> params", params)
d1 = dict(datos); d1[P + ":nombreCarpeta"] = "Resoluciones"; d1.update(params)
r1 = S.post(accion, data=d1, timeout=60)
mostrar("CLIC RESOLUCIONES", r1.text)
accion2, datos2, f2, s2 = formulario(r1.text)
for x in s2.find_all(onclick=re.compile("setOpciones"))[:6]:
    print("   HIST:", x.get_text(" ", strip=True)[:40], "|", x["onclick"][:250])
print("   n hist:", len(s2.find_all(onclick=re.compile("setOpciones"))))
txt = re.sub(r"\s+", " ", s2.get_text(" "))
j = txt.find("Categoría de Archivos")
print("   TEXTO:", txt[j: j + 2500])

# Búsqueda histórica: Resoluciones, 2026, mes 11 y 10
for mes in ["11", "10"]:
    accion3, datos3, f3, s3 = formulario(r1.text)
    d3 = dict(datos3)
    d3.update({P + ":nombreCarpeta": "Resoluciones", P + ":categoria": "Resoluciones",
               P + ":anioHistorico": "2026", P + ":mesHistorico": mes, P + ":buscarHistorico": "Buscar Historico"})
    r3 = S.post(accion3, data=d3, timeout=60)
    sp = BeautifulSoup(r3.text, "html.parser")
    nodos = [x for x in sp.find_all(string=re.compile(r"NAC-[A-Z]{4,9}\d{2}-\d{5,8}"))]
    print(f">> MES {mes}: {len(nodos)} nodos con NAC")
    if nodos:
        cont = nodos[0].parent
        for _ in range(6):
            if cont.name in ("table", "ul") or len(cont.find_all(string=re.compile("NAC-"))) > 1:
                break
            cont = cont.parent
        for tr in sp.select("table[id$=dtArchivosGacetaTributariaII] tr"):
            for a in tr.find_all("a", href=True):
                print("   A:", a["href"][:160])
            print("   FILA:", re.sub(r"\s+", " ", tr.get_text(" "))[:330])
    for x in sp.find_all(["a", "input", "button"], onclick=True):
        if "descarg" in x["onclick"].lower() or "pdf" in x["onclick"].lower():
            print("   ONCLICK:", x["onclick"][:300])
