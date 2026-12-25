"""Check DOIs against Crossref (title, journal, year, first author). Used in Session 2 to DOI-check
every reference before it enters report/references.bib. Writes logs/doi_check_<date>.tsv.

Usage: .venv\\Scripts\\python.exe code\\check_dois.py DOI [DOI ...]
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

out = []
for doi in sys.argv[1:]:
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")
    req = urllib.request.Request(url, headers={"User-Agent": "doi-check/1.0 (course project)"})
    try:
        m = json.load(urllib.request.urlopen(req, timeout=30))["message"]
        row = [doi, "FOUND", (m.get("title") or [""])[0][:150],
               (m.get("container-title") or [""])[0][:60],
               str((m.get("issued", {}).get("date-parts") or [[None]])[0][0]),
               ((m.get("author") or [{}])[0]).get("family", "")]
    except Exception as e:  # noqa: BLE001
        row = [doi, "NOT_FOUND", str(e)[:80], "", "", ""]
    out.append(row)
    print(" | ".join(row))
    time.sleep(0.3)
with open(f"logs/doi_check_{date.today().isoformat()}.tsv", "a", encoding="utf-8") as f:
    for r in out:
        f.write("\t".join(r) + "\n")
