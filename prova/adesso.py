"""Raccoglie misure, temperatura del mare e allerte ufficiali del DHMZ.

Uso:  python strumenti/adesso.py sito
Scrive sito/adesso.json. Non usa Open-Meteo: può girare ogni ora.
Il radar non passa da qui: la mappa lo legge direttamente da EUMETNET OPERA.
"""
import datetime as dt
import json
import pathlib
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

ZAGABRIA = ZoneInfo("Europe/Zagreb")
MS = 3.6                                      # m/s -> km/h
GRADI = dict(N=0, NE=45, E=90, SE=135, S=180, SW=225, W=270, NW=315)

# In ordine di importanza: quando le etichette si toccano vince la prima
STAZIONI = {
    "Monte Kope": "Monte Kope", "Porer - svjetionik": "Faro di Porer", "Pula-aerodrom": "Pola aeroporto",
    "Sv. Ivan na pučini - svjetionik": "San Giovanni in Pelago", "Pazin": "Pisino", "Poreč": "Parenzo",
    "Opatija": "Abbazia", "Rijeka": "Fiume", "Senj": "Segna", "Rab": "Arbe", "Mali Lošinj": "Lussinpiccolo",
    "Malinska": "Malinska", "Zavižan": "Zavižan", "Gospić": "Gospić", "Ogulin": "Ogulin", "Zadar": "Zara",
    "Karlovac": "Karlovac", "Delnice": "Delnice", "Crikvenica": "Crikvenica"}
MARE = {"Pula": ("Pola", 13.83, 44.86), "Rovinj-Sv.Ivan n/p": ("Rovigno", 13.61, 45.04),
        "Mali Losinj": ("Lussino", 14.47, 44.53), "Rab": ("Arbe", 14.76, 44.75),
        "Opatija": ("Abbazia", 14.31, 45.33), "Zadar": ("Zara", 15.20, 44.12)}
ZONE = {"Istarska": "Istria", "West Istrian coast": "Costa ovest dell'Istria",
        "Kvarner i Kvarneric": "Quarnaro e Quarnerolo", "Velebit channel": "Canale del Velebit"}
COLORI = {"yellow": "gialla", "orange": "arancione", "red": "rossa"}
FENOMENI = {"1": "vento", "2": "neve e ghiaccio", "3": "temporali", "4": "nebbia", "5": "caldo", "6": "freddo",
            "7": "mare", "8": "incendi", "10": "pioggia", "12": "allagamenti"}
CAP = "{urn:oasis:names:tc:emergency:cap:1.2}"


def leggi(url):
    for prova in range(4):
        try:
            q = urllib.request.Request(url, headers={"User-Agent": "meteo-medulin"})
            with urllib.request.urlopen(q, timeout=30) as f:
                return ET.fromstring(f.read())
        except (OSError, ET.ParseError) as e:
            errore = e
            time.sleep(4 * (prova + 1))
    raise errore


def testo(e, nome):
    return (e.findtext(".//" + nome) or "").strip()


def numero(t):
    try:
        return float(t)
    except ValueError:
        return None


def misure(radice):
    quando = dt.datetime.strptime(testo(radice, "Datum") + testo(radice, "Termin"), "%d.%m.%Y%H").replace(tzinfo=ZAGABRIA)
    out = {}
    for g in radice.iter("Grad"):
        nome = STAZIONI.get(testo(g, "GradIme"))
        t, v = numero(testo(g, "Temp")), numero(testo(g, "VjetarBrzina"))
        if nome and t is not None and nome not in out:
            out[nome] = [nome, float(testo(g, "Lon")), float(testo(g, "Lat")), t,
                         None if v is None else round(v * MS, 1), GRADI.get(testo(g, "VjetarSmjer"))]
    return quando, [out[n] for n in STAZIONI.values() if n in out]


def pressione(radice):
    """Pressione al livello del mare a Pola aeroporto e variazione nelle ultime tre ore."""
    for g in radice.iter("Grad"):
        if testo(g, "GradIme") == "Pula-aerodrom":
            p, d = numero(testo(g, "Tlak").rstrip("*")), numero(testo(g, "TlakTend"))
            return [p, d] if p is not None and d is not None and 900 < p < 1080 else None
    return None


def mare(radice):
    righe = [[c.text for c in p] for p in radice.iter("Podatci")]
    ore, out = righe[0], []
    for chiave, (nome, lon, lat) in MARE.items():
        for r in righe[1:]:
            if r[0].rstrip("*") == chiave:
                v = [(i, numero(x or "")) for i, x in enumerate(r) if i]
                v = [(i, x) for i, x in v if x is not None]
                if v:
                    out.append([nome, lon, lat, v[-1][1], int(ore[v[-1][0]])])
    return out


def allerte(radici):
    out = []
    for radice in radici:
        for i in radice.iter(CAP + "info"):
            if i.findtext(CAP + "language") != "en":
                continue
            par = {p.findtext(CAP + "valueName"): p.findtext(CAP + "value") for p in i.iter(CAP + "parameter")}
            colore = COLORI.get(par["awareness_level"].split(";")[1].strip())
            cosa = FENOMENI.get(par["awareness_type"].split(";")[0].strip(), par["awareness_type"].split(";")[-1].strip())
            da, a = (dt.datetime.fromisoformat(i.findtext(CAP + k)) for k in ("onset", "expires"))
            if (a.minute, a.second) == (59, 59):
                a += dt.timedelta(seconds=1)
            raf = re.search(r"\((\d+)\s*-\s*(\d+) km/h\)", i.findtext(CAP + "description") or "")
            raf = [int(raf[1]), int(raf[2])] if raf else None
            for z in i.iter(CAP + "area"):
                zona = ZONE.get(z.findtext(CAP + "areaDesc"))
                if not (zona and colore):
                    continue
                prima = next((x for x in out if (x["zona"], x["colore"], x["cosa"]) == (zona, colore, cosa) and x["a"] >= da), None)
                if prima:                    # stessa allerta che continua dopo mezzanotte
                    prima["a"] = max(prima["a"], a)
                    if raf:
                        prima["raf"] = [min(raf[0], (prima["raf"] or raf)[0]), max(raf[1], (prima["raf"] or raf)[1])]
                else:
                    out.append(dict(colore=colore, cosa=cosa, zona=zona, da=da, a=a, raf=raf))
    ordine = list(ZONE.values())
    out.sort(key=lambda x: (ordine.index(x["zona"]), x["da"]))
    return [{**x, "da": x["da"].isoformat(), "a": x["a"].isoformat(),
             "raf": "–".join(map(str, x["raf"])) if x["raf"] else None} for x in out]


def main(dest):
    radice = leggi("https://vrijeme.hr/hrvatska1_n.xml")
    quando, stazioni = misure(radice)
    if not stazioni:
        raise SystemExit("Nessuna stazione riconosciuta.")
    dati = dict(misure=quando.isoformat(), stazioni=stazioni, pressione=pressione(radice), mare=[], allerte=None)     # None: allerte non leggibili
    for nome, f in (("mare", lambda: mare(leggi("https://vrijeme.hr/more_n.xml"))),
                    ("allerte", lambda: allerte([leggi(f"https://meteo.hr/upozorenja/cap_hr_{g}.xml") for g in ("today", "tomorrow")]))):
        try:
            dati[nome] = f()
        except Exception as e:
            print(f"{nome}: non disponibile ({e})")
    (pathlib.Path(dest) / "adesso.json").write_text(json.dumps([dati], ensure_ascii=False), encoding="utf-8")
    print(f"Misure delle {quando:%d/%m %H}: {len(stazioni)} stazioni, {len(dati['mare'])} punti in mare, {'?' if dati['allerte'] is None else len(dati['allerte'])} allerte")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sito")
