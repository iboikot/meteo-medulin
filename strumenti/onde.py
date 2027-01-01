"""Onde previste e temperatura del mare, da Open-Meteo Marine (circa 222 chiamate).

Scrive onde.png (tutta l'area) e istria-onde.png (riquadro dell'Istria): cinque
colonne per ora, cioè altezza, direzione (due componenti), periodo, temperatura.
È un di più: se manca, la mappa mostra il mare come prima.
"""
import datetime as dt
import json
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image

VAR = ["wave_height", "wave_direction", "wave_period", "sea_surface_temperature"]
# Punti di mare della griglia generale (sud in basso) e di quella dell'Istria
GEN = (np.linspace(40.5, 49.5, 19), np.linspace(7.5, 20.5, 27))
IST = (np.linspace(44.2, 45.7, 11), np.linspace(13, 15, 13))
# Quali punti sono mare (un bit ciascuno, dopo il primo): gli altri non hanno dati e non si chiedono
MARE = {"onde": 0x38ffc2639fe03e77f03fcef80ff1ce07f83f81fc07e03c003c1f000007e00000e800000c000000000000000000000000000000000000000000000000000000000,
        "istria-onde": 0xffffffffffffb7ffbe7de36f0c7803c00f00}


def chiedi(params):
    url = "https://marine-api.open-meteo.com/v1/marine?" + urllib.parse.urlencode(params, safe=",:")
    for prova in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "meteo-medulin"}), timeout=60) as f:
                j = json.loads(f.read())
                return j if isinstance(j, list) else [j]
        except urllib.error.HTTPError as e:
            errore = f"{e.code} {e.read()[:150]}"
            if e.code != 429 and e.code < 500:
                break
        except (OSError, ValueError) as e:
            errore = str(e)
        time.sleep(min(60, 4 * 2 ** prova))
    raise RuntimeError(f"onde: {errore}")


def scarica(griglia, inizio, ore, mare):
    la, lo = (a.ravel() for a in np.meshgrid(*griglia, indexing="ij"))
    D = np.full((len(VAR), ore, len(la)), np.nan)
    f = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    idx = [i for i, b in enumerate(bin(mare)[3:]) if b == "1"]
    for s in range(0, len(idx), 45):
        q = idx[s:s + 45]
        r = chiedi(dict(latitude=",".join(f"{la[i]:.4f}" for i in q), longitude=",".join(f"{lo[i]:.4f}" for i in q),
                        hourly=",".join(VAR), timezone="GMT", cell_selection="nearest",
                        start_hour=f(inizio), end_hour=f(inizio + dt.timedelta(hours=ore - 1))))
        for i, p in zip(q, r, strict=True):
            for k, v in enumerate(VAR):
                D[k, :, i] = np.array(p["hourly"][v], float)[:ore]
        time.sleep(5)
    return D, la, lo


def completa(a, la, lo):
    """Sulla terraferma ripete il punto di mare più vicino, così la costa non ha buchi."""
    ok = ~np.isnan(a).any(0)
    if ok.sum() < 20:
        raise RuntimeError("onde: troppo pochi punti validi")
    d = (la[:, None] - la[None, ok]) ** 2 + ((lo[:, None] - lo[None, ok]) * .71) ** 2
    return a[:, np.flatnonzero(ok)[d.argmin(1)]]


def crea(dest, inizio, ore):
    B = lambda x: np.clip(np.rint(x), 0, 255).astype(np.uint8)
    for nome, g in (("onde", GEN), ("istria-onde", IST)):
        D, la, lo = scarica(g, inizio, ore, MARE[nome])
        print(f"  {nome}: {int((~np.isnan(D[0, 5])).sum())} punti di mare su {len(la)}, onda massima {np.nanmax(D[0]):.1f} m")
        h, d, p, t = (completa(x, la, lo) for x in D)
        a = np.radians(d)
        campi = [B(np.sqrt(h) * 80), B(np.sin(a) * 120 + 128), B(np.cos(a) * 120 + 128), B(p * 12), B(t * 8)]
        ny, nx = len(g[0]), len(g[1])
        im = np.concatenate([c.reshape(ore, ny, nx)[:, ::-1] for c in campi], 2).reshape(-1, 5 * nx)
        Image.fromarray(im, "L").save(pathlib.Path(dest) / f"{nome}.png", optimize=True)


NORMALE = -.48      # livello medio del modello davanti a Medulin negli ultimi 14 mesi, in metri


def marea(inizio, ore):
    """Livello del mare a Medulin ora per ora, in cm rispetto al normale (luna, vento e pressione insieme)."""
    f = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    v = chiedi(dict(latitude=44.75, longitude=13.9, hourly="sea_level_height_msl", timezone="GMT", cell_selection="sea",
                    start_hour=f(inizio), end_hour=f(inizio + dt.timedelta(hours=ore - 1))))[0]["hourly"]["sea_level_height_msl"]
    if len(v) != ore or any(x is None or abs(x) > 3 for x in v):
        raise RuntimeError("marea: dati incompleti")
    return [round((x - NORMALE) * 100) for x in v]
