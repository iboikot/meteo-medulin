"""Giardino: notti fredde, vento scomodo e acqua per le piante, da Open-Meteo (due richieste, poche chiamate)."""
import datetime as dt
import json
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
QUI = dict(latitude=44.82, longitude=13.93, timezone="Europe/Rome")


def chiedi(base, **p):
    with urllib.request.urlopen(f"{base}?{urllib.parse.urlencode({**QUI, **p})}", timeout=60) as r:
        return json.load(r)


def notti(ore, serie, oggi):
    """Minima di ogni notte, dalle 18 alle 9 del mattino dopo; la chiave è il giorno in cui la notte comincia."""
    o = {}
    for t, x in zip(ore, serie):
        d = dt.datetime.fromisoformat(t)
        if x is None or 9 < d.hour < 18:
            continue
        g = d.date() if d.hour >= 18 else d.date() - dt.timedelta(1)
        if g >= oggi - dt.timedelta(1):
            o.setdefault(str(g), []).append(x)
    return {g: min(v) for g, v in o.items() if len(v) >= 9}


def scarica(adesso=None):
    oggi = (adesso or dt.datetime.now(ROMA)).date()
    a = chiedi("https://api.open-meteo.com/v1/forecast", past_days=21, forecast_days=7,
               hourly="temperature_2m,wind_gusts_10m,wind_direction_10m,precipitation,snowfall", daily="precipitation_sum,et0_fao_evapotranspiration")
    h, g = a["hourly"], a["daily"]
    base = notti(h["time"], h["temperature_2m"], oggi)
    N = {k: [v, v, v] for k, v in base.items()}
    try:                                # le 51 previsioni di ECMWF dicono quanto è sicuro il gelo
        e = chiedi("https://ensemble-api.open-meteo.com/v1/ensemble", forecast_days=8, hourly="temperature_2m", models="ecmwf_ifs025")["hourly"]
        ore, tutte = e.pop("time"), {}
        for v in e.values():
            for k, x in notti(ore, v, oggi).items():
                tutte.setdefault(k, []).append(x)
        for k, v in tutte.items():
            v.sort()
            q = [v[len(v) // 10], v[len(v) // 2], v[len(v) * 9 // 10]]
            N[k] = [round((x + base[k]) / 2, 1) if k in base else round(x, 1) for x in q]
    except Exception as x:
        print(f"  giardino, senza le 51 previsioni: {x}")
    G = [dict(g=t, pioggia=round(p or 0, 1), et=round(q or 0, 2)) for t, p, q in zip(g["time"], g["precipitation_sum"], g["et0_fao_evapotranspiration"])]
    secco = 0                           # acqua che manca al terreno, in mm: consumo delle piante meno pioggia
    for x in G:
        if x["g"] < str(oggi):
            secco = max(0, secco + .7 * x["et"] - x["pioggia"])
    V = {}
    for t, r, d, p in zip(h["time"], h["wind_gusts_10m"], h["wind_direction_10m"], h["precipitation"]):
        k = V.setdefault(t[:10], [0, 0, 0, 0, 0, 0])
        if t[:10] >= str(oggi) and r is not None and d is not None:
            lato = 0 if 200 <= d <= 335 else 2          # lato aperto sul mare, a ovest, oppure gli altri
            if r > k[lato]:
                k[lato], k[lato + 1] = round(r), int(t[11:13])
                if lato:
                    k[5] = round(d)             # direzione, per dargli il nome
            if 8 <= int(t[11:13]) < 17:
                k[4] = round(k[4] + (p or 0), 1)
    neve = [[t, s] for t, s in zip(h["time"], h["snowfall"]) if s and t >= str(oggi - dt.timedelta(1))]      # cm ogni ora
    return {"neve": neve, "notti": {k: N[k] for k in sorted(N) if k >= str(oggi - dt.timedelta(1))}, "secco": round(secco), "pioggia": {x["g"]: x["pioggia"] for x in G if x["g"] >= str(oggi)},
            "vento": {k: v for k, v in V.items() if k >= str(oggi)}}


if __name__ == "__main__":
    print("ESITO", json.dumps(scarica()))
