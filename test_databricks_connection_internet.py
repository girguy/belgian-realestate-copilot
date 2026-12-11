import requests

urls = [
    "https://wallonie.be/fr/vivre-en-wallonie/habitat-et-energie/fiscalite-immobiliere",
    "https://www.notaire.be/immobilier/les-droits-denregistrement-abattements-et-taux-reduits/droits-denregistrement-en-region-wallonne",
]

for url in urls:
    try:
        r = requests.get(url, timeout=15)
        print(r.status_code, len(r.content), url)

    except Exception as e:
        print("BLOCKED", type(e).__name__, url)
