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
    """Aggiunge le immagini che mancano (una ogni mezz'ora): il mosaico resta in rete solo 24 ore."""
    d, j = dove / "radar", dove / "radar.json"
    d.mkdir(exist_ok=True)
    tempi = {int(f.stem) for f in d.glob("*.png")}
    t = dt.datetime.combine(giorno, dt.time(), ROMA).astimezone(UTC)
    fine = dt.datetime.combine(giorno + dt.timedelta(1), dt.time(), ROMA).astimezone(UTC)
    ora = dt.datetime.now(UTC)
    vuole = []
    while t <= fine:
        if int(t.timestamp()) not in tempi and ora - dt.timedelta(hours=23, minutes=50) < t < ora - dt.timedelta(minutes=12):
            vuole.append(t)
        t += dt.timedelta(minutes=PASSO)
    if vuole:
        X, Y = griglia()

        def una(t):
            k = t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff")
            try:
                Image.fromarray(immagine(k, X, Y), "L").save(d / f"{int(t.timestamp())}.png", optimize=True)
            except Exception as e:
                print(f"  radar {t:%d %H:%M}: {e}")

        with cf.ThreadPoolExecutor(6) as p:
            list(p.map(una, vuole))
    tempi = sorted(int(f.stem) for f in d.glob("*.png"))
    j.write_text(json.dumps(tempi))
    print(f"  {giorno}: {len(tempi)} immagini radar")
    return tempi, np.stack([np.asarray(Image.open(d / f"{t}.png")) for t in tempi]) if tempi else np.zeros((0, RH, RW), np.uint8)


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
    """Le prime 25 ore della previsione in linea, che comincia alla mezzanotte del giorno in cui è stata scaricata."""
    meta = json.loads((sito / "meta.json").read_text())[0]
    n2 = min(ORE, meta["ore_istria"])
    for nome, righe in (("meteo", 19 * ORE), ("nuvole", 19 * ORE), ("quota", 19 * ORE), ("istria-meteo", 36 * n2), ("istria-nuvole", 36 * n2), ("onde", 19 * ORE), ("istria-onde", 11 * ORE), ("neve", 0)):
        f = sito / f"{nome}.png"
        if not f.exists():
            continue
        im = Image.open(f)
        im.crop((0, 0, im.width, righe or im.height)).save(dove / f"{nome}.png", optimize=True)
    meta.update(ore=ORE, ore_istria=n2, raffiche_medulin=meta["raffiche_medulin"][:n2])
    (dove / "meta.json").write_text(json.dumps([meta]))


def prevista(sito, arch):
    """La pioggia prevista per le 12 ore dopo ogni scaricamento, com'era in quel momento.

    Serve a misurare quanto aiuterebbe unire la previsione al radar: la previsione
    salvata con la giornata è l'ultima della sera e sarebbe un confronto truccato.
    """
    meta = json.loads((sito / "meta.json").read_text())[0]
    s, i = (dt.datetime.fromisoformat(meta[k]).astimezone(UTC) for k in ("scaricato", "inizio"))
    h, d = int((s - i).total_seconds() // 3600), arch / "previste"
    d.mkdir(exist_ok=True)
    f = d / f"{s:%Y%m%dT%H%M}.png"
    if not f.exists() and 0 <= h and h + 13 <= meta["ore_istria"]:
        a, b = np.asarray(Image.open(sito / "meteo.png")), np.asarray(Image.open(sito / "istria-meteo.png"))
        a = a[19 * h:19 * (h + 13), 27:54].reshape(13, -1)       # seconda colonna: pioggia
        b = b[36 * h:36 * (h + 13), 36:72].reshape(13, -1)
        Image.fromarray(np.concatenate([a, b], 1)).save(f, optimize=True)
    for v in sorted(d.glob("*.png"))[:-180]:
        v.unlink()


def medulin(sito):
    """Temperatura, pioggia e vento previsti a Medulin ora per ora, dal modello generale (cinque giorni)."""
    a = np.asarray(Image.open(sito / "meteo.png")).astype(float)
    a = a.reshape(-1, 19, a.shape[1])
    x, y = (13.93 - 7.5) * 2, (49.5 - 44.82) * 2
    i, j = int(x), int(y)
    f, g = x - i, y - j

    def q(k):
        c = a[:, :, k * 27:(k + 1) * 27]
        c = {0: lambda v: v / 4 - 25, 1: lambda v: (v / 50) ** 2}.get(k, lambda v: (v - 128) / 5)(c)
        return (c[:, j, i] * (1 - f) + c[:, j, i + 1] * f) * (1 - g) + (c[:, j + 1, i] * (1 - f) + c[:, j + 1, i + 1] * f) * g
    return {"T": q(0).round(1).tolist(), "P": q(1).round(2).tolist(), "V": (np.hypot(q(2), q(3)) * 3.6).round().tolist()}


def confronta(vecchia, nuova):
    """Che cosa è cambiato, giorno per giorno, fra due previsioni: solo le differenze che contano, le più grosse prima."""
    def giorni(s):
        i, o = dt.datetime.fromisoformat(s["inizio"]).replace(tzinfo=None), {}
        for k in range(len(s["P"])):
            t = i + dt.timedelta(hours=k)
            o.setdefault(t.date(), []).append((t.hour, s["T"][k], s["P"][k], s["V"][k]))
        return {g: np.array(v) for g, v in o.items() if len(v) == 24}
    a, b, oggi, L = giorni(vecchia), giorni(nuova), dt.date.fromisoformat(nuova["scaricato"][:10]), []
    for g in sorted(set(a) & set(b)):
        if g <= oggi:
            continue
        x, y = a[g], b[g]
        p, q = x[:, 2].sum(), y[:, 2].sum()
        ora = lambda z: float((z[:, 0] * z[:, 2]).sum() / z[:, 2].sum())
        if p < .3 and q >= 1.5:
            L.append((5, g, "piove"))
        elif q < .3 and p >= 1.5:
            L.append((5, g, "asciutto"))
        elif min(p, q) >= 1.5 and abs(ora(y) - ora(x)) >= 4:
            L.append((4, g, "dopo" if ora(y) > ora(x) else "prima"))
        elif min(p, q) >= .3 and max(p, q) >= 5 and max(p, q) / min(p, q) >= 2.5:
            L.append((3, g, "piu" if q > p else "meno"))
        v, w = np.sort(x[:, 3])[-3:].mean(), np.sort(y[:, 3])[-3:].mean()
        if abs(w - v) >= 14 and max(v, w) >= 35:
            L.append((3 + abs(w - v) / 20, g, "vento" if w > v else "calma"))
        c = y[:, 1].max() - x[:, 1].max()
        if abs(c) >= 3.5:
            L.append((2 + abs(c) / 4, g, "caldo" if c > 0 else "freddo"))
    return [[str(g), k] for _, g, k in sorted(L, key=lambda z: (-z[0], z[1]))]


def cambi(sito, arch):
    """Tiene le ultime previsioni per Medulin e scrive in meta.json che cosa è cambiato rispetto a un giorno prima."""
    f, m = arch / "medulin.json", json.loads((sito / "meta.json").read_text())
    S, t = json.loads(f.read_text()) if f.exists() else {}, m[0]["scaricato"]
    S[t] = {"inizio": m[0]["inizio"], "scaricato": t, **medulin(sito)}
    S = {k: S[k] for k in sorted(S, key=dt.datetime.fromisoformat)[-12:]}
    f.write_text(json.dumps(S))
    eta = lambda k: (dt.datetime.fromisoformat(t) - dt.datetime.fromisoformat(k)).total_seconds() / 3600
    P = [k for k in S if 18 <= eta(k) <= 32]
    m[0].pop("cambi", None)
    if P:
        k = min(P, key=lambda k: abs(eta(k) - 24))
        m[0]["cambi"] = {"da": k, "voci": confronta(S[k], S[t])}
        print("  cambiato da ieri:", m[0]["cambi"])
    (sito / "meta.json").write_text(json.dumps(m))


def costa(sito, arch):
    """Vento e temperatura di ogni ora sulla costa, per il confronto fra previsto e reale (DHMZ, 40 giorni)."""
    f = arch / "costa.json"
    D = json.loads(f.read_text()) if f.exists() else {}
    a = json.loads((sito / "adesso.json").read_text())[0]
    t = int(dt.datetime.fromisoformat(a["misure"]).timestamp())
    for s in a["stazioni"]:
        if s[0] in ("Monte Kope", "Faro di Porer", "Pola aeroporto"):
            D.setdefault(s[0], {})[str(t)] = [s[3], s[4]]
    D = {n: {k: v for k, v in sorted(o.items()) if int(k) > t - 40 * 86400} for n, o in D.items()}
    f.write_text(json.dumps(D, ensure_ascii=False))
    print("  ore di misure sulla costa: " + ", ".join(f"{n} {len(o)}" for n, o in D.items()))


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
        motivi.append(f"Allerta {r['allerta']}: {max(alle, key=lambda a: g[a['colore']])['zona']}")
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
    if 0 <= (oggi - inizio).days <= 1:
        (arch / str(inizio)).mkdir(exist_ok=True)
        previsione(sito, arch / str(inizio))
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
    for nome, f_ in (("pioggia prevista", prevista), ("misure sulla costa", costa), ("cambi di previsione", cambi)):
        try:
            f_(sito, arch)
        except Exception as e:
            print(f"  {nome}: {e}")
    f.write_text(json.dumps([elenco[g] for g in sorted(elenco, reverse=True)], ensure_ascii=False), encoding="utf-8")
    print(f"Archivio: {len(elenco)} giornate, {sum(p.stat().st_size for p in arch.rglob('*.*') if p.is_file()) / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sito")
