"""Sondeo temporal: JS de la Gaceta Tributaria (se borra después)."""
import html, re
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.sri.gob.ec"
t = S.get(B + "/doc-gaceta-tributaria?biblioteca=Resoluciones", timeout=60).text
urls = [html.unescape(u) for u in re.findall(r'"(https://www\.sri\.gob\.ec/web/intersri/doc-gaceta-tributaria\?[^"]+)"', t)]
js = [u for u in urls if "gacetaTributaria.js" in u][0]
c = S.get(js, timeout=60).text
print(">> JS", len(c))
print(c[:7000])
k = t.find('id="p_p_id_busquedaGacetaTributaria')
seg = re.sub(r"<script.*?</script>|<link[^>]+>|<style.*?</style>", "", t[k:k+40000], flags=re.S)
print("\n>> CUERPO", re.sub(r"\s+", " ", seg)[:4000])
