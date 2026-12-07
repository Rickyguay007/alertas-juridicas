"""Sondeo temporal: Gaceta Tributaria del SRI (se borra después)."""
import re
import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.sri.gob.ec"
r = S.get(B + "/doc-gaceta-tributaria?biblioteca=Resoluciones", timeout=60)
t = r.text
print(">> GACETA", r.status_code, len(t))
nac = re.findall(r"NAC-[A-Z]{4,9}\d{2}-\d{5,8}", t)
print("   NAC:", len(nac), sorted(set(nac))[-8:])
for m in list(dict.fromkeys(re.findall(r'[^"\'\s]*descargar\?id=[^"\'\s<]+', t)))[:6]:
    print("   DESCARGA:", m[:250])
for m in list(dict.fromkeys(re.findall(r'(?:url|href|action|src)\s*[:=]\s*["\']([^"\']*(?:gaceta|biblioteca|alfresco|resource|p_p_id|serveResource)[^"\']*)', t, re.I)))[:25]:
    print("   RUTA:", m[:250])
for s in re.findall(r"<script[^>]*>(.*?)</script>", t, re.S):
    if re.search(r"gaceta|biblioteca|alfresco|ajax|fetch\(", s, re.I) and len(s) < 6000:
        print("   SCRIPT:", re.sub(r"\s+", " ", s)[:1500])
i = t.find("Resoluciones")
txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
txt = re.sub(r"<[^>]+>", " ", txt); txt = re.sub(r"\s+", " ", txt)
j = txt.find("NAC-")
print("   TEXTO:", txt[max(0, j-600): j+1500] if j >= 0 else txt[len(txt)//2: len(txt)//2+1500])
