"""Sondeo temporal: Gaceta del SRI con navegador real (se borra después)."""
import re
from playwright.sync_api import sync_playwright

P = "_busquedaGacetaTributaria_WAR_sriportletbibliotecaalfrescointernet_:frmBusquedaGaceta"

def mostrar(nombre, t):
    nac = re.findall(r"NAC-[A-Z]{4,9}\d{2}-\d{5,8}", t)
    des = re.findall(r'/o/sri-portlet-biblioteca-alfresco-internet/descargar/[^"\'\s<]+', t)
    print(f">> {nombre}: len={len(t)} NAC={len(set(nac))} {sorted(set(nac))[-8:]} descargas={len(set(des))}")
    for d in list(dict.fromkeys(des))[:12]:
        print("    ", d[:220])

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    peticiones = []
    pg.on("request", lambda r: peticiones.append((r.method, r.url[:200], (r.post_data or "")[:600])) if r.method == "POST" else None)
    pg.goto("https://www.sri.gob.ec/doc-gaceta-tributaria?biblioteca=Resoluciones", wait_until="domcontentloaded", timeout=90000)
    pg.wait_for_timeout(6000)
    pg.wait_for_timeout(4000)
    mostrar("AL ABRIR", pg.content())
    texto = pg.inner_text("body")
    j = texto.find("NAC-")
    print("   TEXTO:", re.sub(r"\s+", " ", texto[max(0, j-300): j+1500]) if j >= 0 else re.sub(r"\s+", " ", texto)[:600])
    try:
        pg.select_option(f"select[name='{P}:j_idt36']", "2026")
        pg.click(f"input[name='{P}:j_idt53']")
        pg.wait_for_load_state("domcontentloaded", timeout=60000)
        pg.wait_for_timeout(6000)
        pg.wait_for_timeout(3000)
        mostrar("BUSCAR 2026", pg.content())
        texto = pg.inner_text("body")
        j = texto.find("NAC-")
        print("   TEXTO:", re.sub(r"\s+", " ", texto[max(0, j-300): j+2500]) if j >= 0 else "(sin NAC)")
    except Exception as e:
        print("   ERROR búsqueda", e)
    print(">> POSTS")
    for m, u, d in peticiones:
        print("   ", m, u, "\n      ", d)
    b.close()
