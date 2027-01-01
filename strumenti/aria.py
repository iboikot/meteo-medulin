"""Aria e cielo: limpidezza verso le isole e il Velebit, polvere del Sahara, qualità dell'aria (due richieste, poche chiamate).

La portata visiva viene dalle polveri sottili e dall'umidità (formula IMPROVE semplificata). Confronto con la visibilità
osservata all'aeroporto di Pola, ottobre 2025 - dicembre 2026: con visibilità sotto 5 km la stima dà 10-12 km, da 9 in su circa 78.
"""
import datetime as dt
import json
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")


def chiedi(base, **p):
    with urllib.request.urlopen(f"{base}?{urllib.parse.urlencode(p)}", timeout=60) as r:
        return json.load(r)


def portata(fini, tutte, umido):
    r = min(max(umido, 30), 97) / 100
    f = min(12, 1 + .5 * r * r / (1 - r))
    return 3912 / (10 + 3.2 * f * fini + .6 * max(0, tutte - fini))


def giorni(aria, tempo, oggi):
    """Per ogni giorno: ore di luce (8-16) con isole e Velebit in vista, neve lassù, polvere, aria, pioggia."""
    qui, isole, velebit = (x["hourly"] for x in tempo)
    dove, G = {t: i for i, t in enumerate(aria["time"])}, {}
    for i, t in enumerate(qui["time"]):
        j = dove.get(t)
        if t < str(oggi) or j is None or aria["pm2_5"][j] is None or qui["relative_humidity_2m"][i] is None:
            continue
        g = G.setdefault(t[:10], dict(isole=[], velebit=[], neve=0, km=[], polvere=[], aria=0, velo=0, pioggia=0, ore=0))
        ora, p = int(t[11:13]), qui["precipitation"][i] or 0
        g["ore"] += 1
        g["polvere"].append(aria["dust"][j] or 0)
        g["aria"] = max(g["aria"], aria["european_aqi"][j] or 0)
        g["velo"] = max(g["velo"], aria["aerosol_optical_depth"][j] or 0)
        g["pioggia"] += p
        g["neve"] = max(g["neve"], velebit["snow_depth"][i] or 0)
        if 8 <= ora <= 16:
            km = portata(aria["pm2_5"][j], aria["pm10"][j], qui["relative_humidity_2m"][i])
            basse = lambda s: s["cloud_cover_low"][i] or 0
            g["km"].append(km)
            if p < .1 and km > 45 and basse(isole) < 60 and basse(qui) < 80:
                g["isole"].append(ora)
            if p < .1 and km > 85 and basse(velebit) < 40 and basse(isole) < 50 and basse(qui) < 80:
                g["velebit"].append(ora)
    return [dict(g=k, isole=v["isole"], velebit=v["velebit"], neve=v["neve"] >= .05, km=round(sorted(v["km"])[len(v["km"]) // 2]), polvere=round(sum(v["polvere"]) / len(v["polvere"]), 1),
                 velo=round(v["velo"], 2), aria=round(v["aria"]), pioggia=round(v["pioggia"], 1)) for k, v in sorted(G.items()) if v["ore"] >= 20 and v["km"]]


def scarica(adesso=None):
    oggi = (adesso or dt.datetime.now(ROMA)).date()
    a = chiedi("https://air-quality-api.open-meteo.com/v1/air-quality", latitude=44.82, longitude=13.93, forecast_days=5, timezone="Europe/Rome",
               hourly="pm10,pm2_5,dust,aerosol_optical_depth,european_aqi")["hourly"]
    t = chiedi("https://api.open-meteo.com/v1/forecast", latitude="44.82,44.70,44.81", longitude="13.93,14.40,14.97", forecast_days=5, timezone="Europe/Rome",
               hourly="relative_humidity_2m,cloud_cover_low,precipitation,snow_depth")
    return giorni(a, t, oggi)


if __name__ == "__main__":
    print("ESITO", json.dumps(scarica()))
