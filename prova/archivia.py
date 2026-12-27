"""Macchina del tempo: conserva le giornate passate in sito/archivio.

Uso:  python strumenti/archivia.py sito
Per ogni giornata salva previsione, radar, misure di Pola e allerte. Restano
gli ultimi 7 giorni e, per sempre, le giornate particolari. Non usa Open-Meteo.
"""
import concurrent.futures as cf
import datetime as dt
import json
import math
import pathlib
import re
import shutil
import struct
import sys
import time
import urllib.parse
import urllib.request
import zlib
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image

ROMA, UTC = ZoneInfo("Europe/Rome"), dt.timezone.utc
RADAR = "https://s3.r1.cloud.eumetsat.int/openradar-24h/"
O, E, S, N = 7.5, 20.5, 40.5, 49.5            # area della mappa
RW, RH = 650, 450
PASSO = 30                                    # minuti fra due immagini radar
ORE = 25                                      # da mezzanotte a mezzanotte, comprese
GIORNI = 7
MED = (44.82, 13.93)


def prendi(url, intervallo=None, prove=4):
    for k in range(prove):
        try:
            h = {"User-Agent": "meteo-medulin"}
            if intervallo:
                h["Range"] = "bytes=%d-%d" % intervallo
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=40) as f:
                return f.read()
        except OSError as e:
            errore = e
            time.sleep(2 * (k + 1))
    raise errore


def griglia():
    """Punti della mappa in metri nella proiezione del mosaico OPERA (Lambert equivalente, 55N 10E)."""
    e2 = .00669437999014
    e = math.sqrt(e2)
    q = lambda f: (1 - e2) * (np.sin(f) / (1 - e2 * np.sin(f) ** 2) - np.log((1 - e * np.sin(f)) / (1 + e * np.sin(f))) / (2 * e))
    qp = q(math.pi / 2)
    f1 = math.radians(55)
    b1 = math.asin(q(f1) / qp)
    R = 6378137 * math.sqrt(qp / 2)
    D = 6378137 * math.cos(f1) / math.sqrt(1 - e2 * math.sin(f1) ** 2) / (R * math.cos(b1))
    b = np.arcsin(q(np.radians(np.linspace(N, S, RH))) / qp)[:, None]
    l = np.radians(np.linspace(O, E, RW) - 10)[None]
    B = R * np.sqrt(2 / (1 + math.sin(b1) * np.sin(b) + math.cos(b1) * np.cos(b) * np.cos(l)))
    return 1950000 + B * D * np.cos(b) * np.sin(l), 2100000 - B / D * (math.cos(b1) * np.sin(b) - math.sin(b1) * np.cos(b) * np.cos(l))


def immagine(chiave, X, Y):
    """Un istante del radar sull'area: dBZ/2, 255 dove il radar non copre."""
    u = RADAR + chiave
    d = prendi(u, (0, 65535))
    o = "<" if d[:2] == b"II" else ">"
    p = struct.unpack_from(o + "I", d, 4)[0]
    for _ in range(2):                        # la seconda immagine del file è quella a 2 km
        T = {}
        c = struct.unpack_from(o + "H", d, p)[0]
        for i in range(c):
            q = p + 2 + i * 12
            tag, tipo, m = struct.unpack_from(o + "HHI", d, q)
            if tipo in (3, 4):
                z = 2 if tipo == 3 else 4
                da = struct.unpack_from(o + "I", d, q + 8)[0] if m * z > 4 else q + 8
                T[tag] = struct.unpack_from(f"{o}{m}{'H' if tipo == 3 else 'I'}", d, da)
        p = struct.unpack_from(o + "I", d, p + 2 + c * 12)[0]
    w, tw, th, bs = T[256][0], T[322][0], T[323][0], T[277][0]
    if T[259][0] != 8 or T.get(317, (1,))[0] != 1:
        raise ValueError("formato radar inatteso")
    ps, nx = 3800000 / w, math.ceil(w / tw)
    x, y = (X / ps).astype(int), (Y / ps).astype(int)
    k = (y // th) * nx + x // tw
    v = np.empty(X.shape, np.float32)
    for t in np.unique(k):
        a, n = T[324][t], T[325][t]
        r = np.frombuffer(zlib.decompress(prendi(u, (a, a + n - 1))), o + "f4").reshape(th, tw, bs)[..., 0]
        s = k == t
        v[s] = r[y[s] % th, x[s] % tw]
    fuori = v <= -9e6
    out = np.where(np.isnan(v) | (v < 6), 0, np.clip(np.rint(np.nan_to_num(v) / 2), 0, 120)).astype(np.uint8)
    out[fuori] = 255
    return out


def radar(dove, giorno):
    """Aggiunge le immagini che mancano: il mosaico resta in rete solo 24 ore."""
    f, j = dove / "radar.png", dove / "radar.json"
    tempi = json.loads(j.read_text()) if j.exists() else []
    vecchie = np.asarray(Image.open(f)).reshape(-1, RH, RW) if tempi else np.zeros((0, RH, RW), np.uint8)
    inizio = dt.datetime.combine(giorno, dt.time(), ROMA).astimezone(UTC)
    fine = dt.datetime.combine(giorno + dt.timedelta(1), dt.time(), ROMA).astimezone(UTC)
    ora = dt.datetime.now(UTC)
    vuole, t = [], inizio
    while t <= fine:
        if int(t.timestamp()) not in tempi and ora - dt.timedelta(hours=23, minutes=50) < t < ora - dt.timedelta(minutes=12):
            vuole.append(t)
        t += dt.timedelta(minutes=PASSO)
    if not vuole:
        return tempi, vecchie
    X, Y = griglia()

    def una(t):
        k = t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff")
        try:
            return int(t.timestamp()), immagine(k, X, Y)
        except Exception as e:
            print(f"  radar {t:%d %H:%M}: {e}")

    with cf.ThreadPoolExecutor(6) as p:
        nuove = [x for x in p.map(una, vuole) if x]
    tutte = sorted([*zip(tempi, vecchie), *nuove], key=lambda x: x[0])
    if not tutte:
        return [], vecchie
    tempi, A = [t for t, _ in tutte], np.stack([a for _, a in tutte])
    Image.fromarray(A.reshape(-1, RW), "L").save(f, optimize=True)
    j.write_text(json.dumps(tempi))
    print(f"  {giorno}: {len(nuove)} immagini radar nuove, {len(tempi)} in tutto")
    return tempi, A


def misure(giorno):
    """Bollettini dell'aeroporto di Pola: [ora locale, gradi, direzione, km/h, raffica]."""
    a = dt.datetime.combine(giorno, dt.time(), ROMA)
    out = {}
    ore = min(168, max(3, math.ceil((dt.datetime.now(UTC) - a).total_seconds() / 3600) + 1))
    for riga in prendi(f"https://aviationweather.gov/api/data/metar?ids=LDPL&format=raw&hours={ore}").decode().splitlines():
        m = re.search(r"LDPL (\d\d)(\d\d)(\d\d)Z .*?\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT .*? (M?\d\d)/(?:M?\d\d|//)", riga)
        if not m:
            continue
        for g in (0, 1):
            t = dt.datetime.combine(a.astimezone(UTC).date() + dt.timedelta(g), dt.time(int(m[2]), int(m[3])), UTC)
            h = (t - a).total_seconds() / 3600
            if t.day == int(m[1]) and 0 <= h <= 24:
                kn = lambda x: round(int(x) * 1.852)
                out[round(h, 2)] = [round(h, 2), int(m[7].replace("M", "-")), None if m[4] == "VRB" else int(m[4]), kn(m[5]), kn(m[6]) if m[6] else None]
    return [out[k] for k in sorted(out)]


def previsione(sito, dove):
    """Le prime 25 ore della previsione in linea, che comincia a mezzanotte di oggi."""
    meta = json.loads((sito / "meta.json").read_text())[0]
    n2 = min(ORE, meta["ore_istria"])
    for nome, righe in (("meteo", 19 * ORE), ("nuvole", 19 * ORE), ("quota", 19 * ORE), ("istria-meteo", 36 * n2), ("istria-nuvole", 36 * n2), ("onde", None), ("neve", 0)):
        f = sito / f"{nome}.png"
        if not f.exists():
            continue
        im = Image.open(f)
        if righe is None:
            righe = im.height // meta["ore"] * ORE
        im.crop((0, 0, im.width, righe or im.height)).save(dove / f"{nome}.png", optimize=True)
    meta.update(ore=ORE, ore_istria=n2, raffiche_medulin=meta["raffiche_medulin"][:n2])
    (dove / "meta.json").write_text(json.dumps([meta]))


def allerte(sito, dove, giorno):
    f = dove / "allerte.json"
    L = json.loads(f.read_text()) if f.exists() else []
    try:
        nuove = json.loads((sito / "adesso.json").read_text())[0].get("allerte") or []
    except (OSError, ValueError):
        nuove = []
    a = dt.datetime.combine(giorno, dt.time(), ROMA)
    b = a + dt.timedelta(days=1)
    for x in nuove:
        da, al = dt.datetime.fromisoformat(x["da"].replace("Z", "+00:00")), dt.datetime.fromisoformat(x["a"].replace("Z", "+00:00"))
        if da < b and al > a and x not in L:
            L.append(x)
    f.write_text(json.dumps(L, ensure_ascii=False))
    return L


def riassunto(giorno, mis, tempi, A, alle):
    r = dict(giorno=str(giorno))
    if mis:
        T = [m[1] for m in mis]
        v = max(mis, key=lambda m: m[4] or m[3])
        r.update(tmin=min(T), tmax=max(T), vento=v[4] or v[3], dir=v[2], ora_vento=v[0])
    piog = 0
    if len(tempi):
        y, x = round((N - MED[0]) / (N - S) * (RH - 1)), round((MED[1] - O) / (E - O) * (RW - 1))
        Q = A[:, y - 1:y + 2, x - 1:x + 2].astype(float) * 2
        Q[Q > 240] = 0
        piog = float(np.where(Q >= 7, 10 ** ((Q - 23) / 16), 0).mean((1, 2)).sum() * PASSO / 60)
        r["pioggia"] = round(piog, 1)
        d = A[:, y - 25:y + 26, x - 25:x + 26]
        r["forte"] = int(np.where(d == 255, 0, d).max()) * 2        # eco più intensa entro una quarantina di km
    g = {"gialla": 1, "arancione": 2, "rossa": 3}
    r["allerta"] = max(alle, key=lambda a: g[a["colore"]])["colore"] if alle else None
    v, d = r.get("vento", 0), r.get("dir")
    motivi = []
    if v >= 50:
        motivi.append("Bora" if d is not None and 10 <= d <= 100 else "Scirocco" if d is not None and 110 <= d <= 190 else "Vento forte")
    if r.get("forte", 0) >= 50:
        motivi.append("Temporali")
    if piog >= 25:
        motivi.append("Pioggia forte")
    if r.get("tmax", 0) >= 35:
        motivi.append("Gran caldo")
    if r.get("tmin", 9) <= -5:
        motivi.append("Gelo")
    if g.get(r["allerta"], 0) >= 2 and not motivi:
        motivi.append(f"Allerta {r['allerta']}")
    r["motivi"] = motivi
    return r


def main(sito):
    sito = pathlib.Path(sito)
    arch = sito / "archivio"
    arch.mkdir(exist_ok=True)
    f = arch / "elenco.json"
    elenco = {x["giorno"]: x for x in json.loads(f.read_text())} if f.exists() else {}
    oggi = dt.datetime.now(ROMA).date()
    inizio = dt.datetime.fromisoformat(json.loads((sito / "meta.json").read_text())[0]["inizio"]).astimezone(ROMA).date()
    if inizio == oggi:
        (arch / str(oggi)).mkdir(exist_ok=True)
        previsione(sito, arch / str(oggi))
    for g in (oggi - dt.timedelta(1), oggi):
        dove = arch / str(g)
        if not (dove / "meta.json").exists():
            continue
        tempi, A = radar(dove, g)
        try:
            mis = misure(g)
            (dove / "misure.json").write_text(json.dumps(mis))
        except Exception as e:
            print(f"  misure di Pola: {e}")
            mis = json.loads((dove / "misure.json").read_text()) if (dove / "misure.json").exists() else []
        elenco[str(g)] = {**riassunto(g, mis, tempi, A, allerte(sito, dove, g)), "tieni": elenco.get(str(g), {}).get("tieni", False)}
    for g in list(elenco):
        x = elenco[g]
        if (oggi - dt.date.fromisoformat(g)).days > GIORNI and not x["motivi"] and not x.get("tieni"):
            shutil.rmtree(arch / g, ignore_errors=True)
            del elenco[g]
    f.write_text(json.dumps([elenco[g] for g in sorted(elenco, reverse=True)], ensure_ascii=False), encoding="utf-8")
    print(f"Archivio: {len(elenco)} giornate, {sum(p.stat().st_size for p in arch.rglob('*.*')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sito")
