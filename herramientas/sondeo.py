"""Sondeo temporal: formulario JSF de la Gaceta (se borra después)."""
import re
import requests
from bs4 import BeautifulSoup

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
B = "https://www.sri.gob.ec"
t = S.get(B + "/doc-gaceta-tributaria?biblioteca=Resoluciones", timeout=60).text
s = BeautifulSoup(t, "html.parser")
for f in s.find_all("form"):
    if "Gaceta" not in (f.get("id") or "") + (f.get("action") or ""):
        continue
    print(">> FORM", f.get("id"), f.get("method"), f.get("action")[:400])
    for e in f.find_all(["input", "button", "select"]):
        print("   ", e.name, e.get("type"), e.get("name"), (e.get("value") or "")[:60], (e.get("onclick") or "")[:300])
    for a in f.find_all("a")[:40]:
        print("   A", a.get_text(" ", strip=True)[:50], "|", (a.get("onclick") or "")[:300], "|", (a.get("href") or "")[:80], a.get("class"))
    print("   TEXTO:", re.sub(r"\s+", " ", f.get_text(" "))[:1500])
