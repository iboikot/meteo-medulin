"""Allerta grandine per Medulin, dai radar 3D croati (Goli e Zara, ogni 5 minuti).

Uso:  python strumenti/grandine.py cartella
Parte dopo ogni aggiornamento orario. Se non ci sono temporali vicini o previsti scrive
che è tutto tranquillo e finisce; altrimenti resta acceso circa un'ora e a ogni nuova
immagine riscrive grandine.json e radar.png, che grandine.sh manda nel ramo "grandine".

Come riconosce la grandine: guarda fin dove arriva in altezza il nucleo più intenso
della nube (45 dBZ). Se supera di molto la quota dello zero termico, lassù c'è
ghiaccio grosso (Waldvogel 1979, probabilità secondo Foote 2005).
Dati: EUMETNET Open Radar Data, radar del DHMZ (CC BY 4.0).
"""
import concurrent.futures as cf
import datetime as dt
import io
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import h5py
import numpy as np
from PIL import Image

import archivia

UTC = dt.timezone.utc
VIVO = "https://s3.r1.cloud.eumetsat.int/openradar-24h/"
SITO = "https://iboikot.github.io/meteo-medulin/"
RADAR = {"hrgol": "Goli", "hrdeb": "Zara"}
MED = (13.93, 44.82)
LO, LA = np.linspace(13, 15, 161), np.linspace(45.7, 44.2, 168)          # griglia di circa 1 km
GLO, GLA = np.meshgrid(LO, LA)
KX, KY = 78.9, 111.2                                                     # km per grado a 44.8 N
PX, PY = KX * (LO[1] - LO[0]), KY * (LA[0] - LA[1])
R43 = 6371 * 4 / 3
SOGLIA, FORTE = 30, 80                  # probabilità (%): grandine possibile, grandine che può fare danni
LARGO = 60                              # punti oltre il 60%: nucleo grande, come a Rovigno il 21 luglio 2026
RAGGIO = 4                              # km intorno al punto
IMMAGINI = 13                           # un'ora


def scarica(url, prove=3):
    for k in range(prove):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "meteo-medulin"}), timeout=40) as f:
                return f.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            errore = e
        except OSError as e:
            errore = e
        time.sleep(2 * (k + 1))
    raise errore


def volume(b):
    """Dal volume di un radar: riflettività massima (dBZ) e quota massima dei 45 dBZ (km) su ogni punto."""
    h = h5py.File(io.BytesIO(b))
    w = h["where"].attrs
    lo0, la0, h0 = float(w["lon"]), float(w["lat"]), float(w["height"]) / 1000
    x = (GLO - lo0) * 111.32 * np.cos(np.radians((GLA + la0) / 2))
    y = (GLA - la0) * 111.2
    d, az = np.hypot(x, y), np.degrees(np.arctan2(x, y)) % 360
    Z = []
    for n in h:
        if not n.startswith("dataset"):
            continue
        D = h[n]
        g, e = D["where"].attrs, np.radians(float(D["where"].attrs["elangle"]))
        for m in D:
            if not m.startswith("data"):
                continue
            q = {**dict(h["what"].attrs), **(dict(D["what"].attrs) if "what" in D else {}), **dict(D[m]["what"].attrs)}
            if q.get("quantity") not in (b"DBZH", "DBZH"):
                continue
            v = D[m]["data"][()].astype(float)
            r = v * float(q["gain"]) + float(q["offset"])
            r[(v == float(q["nodata"])) | (v == float(q["undetect"]))] = -40
            s = d / np.cos(e)
            i = ((s - float(g.get("rstart", 0))) / (float(g["rscale"]) / 1000)).astype(int)
            j = (az / 360 * r.shape[0]).astype(int) % r.shape[0]
            f = np.where((i >= 0) & (i < r.shape[1]), r[j, np.clip(i, 0, r.shape[1] - 1)], -40)
            Z.append((e, f, np.sqrt(s ** 2 + R43 ** 2 + 2 * s * R43 * np.sin(e)) - R43 + h0))
    if len(Z) < 5:
        raise ValueError("volume incompleto")
    Z.sort(key=lambda t: t[0])
    top = np.zeros_like(d)
    for k, (_, f, a) in enumerate(Z):
        t = a
        if k + 1 < len(Z):                  # fra un'elevazione e la successiva, al massimo a metà strada
            f2, a2 = Z[k + 1][1:]
            t = np.where(f2 < 45, a + (a2 - a) * np.clip((f - 45) / np.maximum(f - f2, 1), 0, .5), a)
        top = np.where(f >= 45, np.maximum(top, t), top)
    return pulisci(np.max([f for _, f, _ in Z], 0), top)


def vicini(c, r):
    p = np.pad(c.astype(int), r)
    return sum(p[r + j:p.shape[0] - r + j, r + i:p.shape[1] - r + i] for j in range(-r, r + 1) for i in range(-r, r + 1))


def pulisci(mx, top):
    """Toglie i segnali isolati: un temporale con grandine è largo qualche chilometro e intenso."""
    p = np.pad(mx, 2, constant_values=-40)
    forte = np.max([p[2 + j:p.shape[0] - 2 + j, 2 + i:p.shape[1] - 2 + i] for j in range(-2, 3) for i in range(-2, 3)], 0) >= 52
    return mx, np.where((vicini(top > 0, 2) >= 7) & forte, top, 0)


def poh(top, zero):
    d = top - zero
    return np.clip(-1.20231 + 1.00184 * d - .17018 * d ** 2 + .01086 * d ** 3, 0, 1) * (d >= 1.65) * 100


def moto(A, B, minuti):
    """Spostamento comune degli echi forti, in km/h verso est e verso nord."""
    a, b = (np.clip(x - 30, 0, 25) for x in (A, B))
    if (a > 5).sum() < 20 or (b > 5).sum() < 20:
        return None
    m, best, n = int(np.ceil(100 * minuti / 60 / PX)), (-1, 0, 0), np.sqrt((a * a).sum() * (b * b).sum())
    for j in range(-m, m + 1):
        for i in range(-m, m + 1):
            a2 = a[max(0, -j):a.shape[0] - max(0, j), max(0, -i):a.shape[1] - max(0, i)]
            b2 = b[max(0, j):b.shape[0] - max(0, -j), max(0, i):b.shape[1] - max(0, -i)]
            c = (a2 * b2).sum() / n - 2e-5 * (i * i + j * j) * (15 / minuti) ** 2
            if c > best[0]:
                best = (c, i, j)
    c, i, j = best
    return None if c < .25 else (i * PX * 60 / minuti, -j * PY * 60 / minuti)


def stato(F, k, zero, punto=MED):
    """Che cosa si può dire all'immagine k, usando solo quelle precedenti.

    livello: 0 niente, 1 nucleo vicino, 2 in arrivo, 3 qui.  danni: può fare danni.
    """
    lon, lat = punto
    Dx, Dy = (GLO - lon) * KX, (GLA - lat) * KY
    dist = np.hypot(Dx, Dy)
    T = [f["t"] for f in F]
    P = poh(F[k]["top"], zero)
    c = P >= SOGLIA
    qui = float(P[dist <= RAGGIO].max())
    v = None
    for q in (3, 4, 2):
        if k >= q and T[k] - T[k - q] <= q * 300 + 60:
            v = moto(F[k - q]["mx"], F[k]["mx"], (T[k] - T[k - q]) / 60)
            if v:
                break
    prima = [float(poh(F[i]["top"], zero)[dist <= RAGGIO].max()) for i in range(max(0, k - 6), k) if T[k] - T[i] <= 1800]
    o = dict(t=int(T[k]), qui=round(qui), vicino=round(float(dist[c].min()), 1) if c.any() else None,
             moto=[round(float(x), 1) for x in v] if v else None, fra=None, livello=0, danni=False)
    if qui >= SOGLIA:
        o["livello"], o["fra"] = 3, 0
        o["danni"] = bool((qui >= FORTE and any(x >= SOGLIA for x in prima[-2:])) or sum(x >= SOGLIA for x in prima) >= 3
                          or ((dist <= 15) & (P >= 60)).sum() >= LARGO)
    elif c.any():
        if v:
            for m in range(5, 46, 5):       # la zona a rischio si allarga con l'incertezza
                q = c & (np.hypot(Dx + v[0] * m / 60, Dy + v[1] * m / 60) <= RAGGIO + .12 * m)
                if q.any():
                    nucleo = np.hypot(Dx - Dx[q].mean(), Dy - Dy[q].mean()) <= 15
                    o["livello"], o["fra"], o["danni"] = 2, m, bool((nucleo & (P >= 60)).sum() >= LARGO)
                    break
        if not o["livello"] and o["vicino"] <= 25:
            o["livello"] = 1
    if o["livello"] < 2 and any(x >= SOGLIA for x in prima[-4:]):
        o["livello"], o["resta"] = 1, True   # appena passata: può tornare
    return o


def immagine(t, base=VIVO, radar=RADAR):
    """L'istante t (UTC) visto dai radar disponibili."""
    def uno(r):
        try:
            pre = f"{t:%Y/%m/%d}/HR/{r}/PVOL/{r}@{t:%Y%m%dT%H%M}@"
            k = re.findall(r"<Key>([^<]*DBZH[^<]*)</Key>", scarica(base + "?list-type=2&max-keys=9&prefix=" + urllib.parse.quote(pre)).decode())
            b = k and scarica(base + urllib.parse.quote(k[0]))
            return volume(b) if b else None
        except Exception as e:
            print(f"  {r} {t:%H:%M}: {e}")
    with cf.ThreadPoolExecutor(len(radar)) as p:
        L = [(r, x) for r, x in zip(radar, p.map(uno, radar)) if x]
    if not L:
        return None
    return dict(t=int(t.timestamp()), mx=np.max([x[0] for _, x in L], 0), top=np.max([x[1] for _, x in L], 0), radar=[radar[r] for r, _ in L])


def scrivi(dove, F, zero, previsto):
    """grandine.json e, se c'è qualcosa da vedere, radar.png con l'ultima ora."""
    ora = dt.datetime.now(UTC).isoformat(timespec="seconds")
    S = [stato(F, k, zero) for k in range(len(F))]
    vede = any((f["mx"] >= 35).sum() > 8 for f in F)
    j = dict(aggiornato=ora, attivo=True, previsto=previsto, zero=round(zero, 2), radar=F[-1]["radar"], stati=S, immagini=len(F) if vede else 0)
    if vede:
        P = np.stack([np.stack([np.clip(f["mx"] * 3, 0, 255), poh(f["top"], zero) * 2, np.clip(f["top"] * 12, 0, 255)], -1) for f in F]).round().astype(np.uint8)
        Image.fromarray(P.reshape(-1, len(LO), 3)).save(dove / "radar.png", optimize=True)
    (dove / "grandine.json").write_text(json.dumps([j], ensure_ascii=False))
    return S[-1]


def manda(dove):
    subprocess.run(["bash", str(pathlib.Path(__file__).with_name("grandine.sh")), str(dove)], check=True)


def rischio():
    """Dalla previsione in linea: temporali in zona nelle prossime ore, e quota dello zero termico."""
    m = json.loads(scarica(SITO + f"meta.json?t={time.time():.0f}"))[0]
    h = int((dt.datetime.now(UTC) - dt.datetime.fromisoformat(m["inizio"])).total_seconds() // 3600)
    g = m.get("grandine") or {}
    q = lambda n: g.get(n, [])[max(0, h - 1):h + 3]
    z = [x for x in q("zero") if x]
    return max(q("codice"), default=0) >= 95, sum(z) / len(z) / 1000 if z else 2.5


def echi():
    """L'eco più intensa entro circa 150 km nell'ultimo mosaico europeo."""
    X, Y = archivia.griglia()
    ora = dt.datetime.now(UTC)
    for m in range(5, 30, 5):
        t = ora - dt.timedelta(minutes=ora.minute % 5 + m)
        try:
            a = archivia.immagine(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff"), X, Y).astype(int) * 2
        except Exception:
            continue
        glo, gla = np.meshgrid(np.linspace(7.5, 20.5, a.shape[1]), np.linspace(49.5, 40.5, a.shape[0]))
        q = a[(np.hypot((glo - MED[0]) * KX, (gla - MED[1]) * KY) < 150) & (a < 250)]
        return int(np.sort(q)[-6]) if q.size > 6 else 0          # non un singolo punto
    return 0


def main(dove):
    dove = pathlib.Path(dove)
    dove.mkdir(parents=True, exist_ok=True)
    try:
        previsto, zero = rischio()
    except Exception as e:
        print("Previsione non letta:", e)
        previsto, zero = False, 2.5
    eco = echi()
    print(f"Temporali previsti: {'sì' if previsto else 'no'}, eco più forte entro 150 km: {eco} dBZ, zero termico a {zero:.1f} km")
    if not previsto and eco < 42:
        (dove / "grandine.json").write_text(json.dumps([dict(aggiornato=dt.datetime.now(UTC).isoformat(timespec="seconds"), attivo=False, previsto=False, eco=eco)]))
        manda(dove)
        return
    adesso = dt.datetime.now(UTC)
    ultimo = adesso.replace(second=0, microsecond=0) - dt.timedelta(minutes=adesso.minute % 5 + 5)
    with cf.ThreadPoolExecutor(4) as p:
        F = [f for f in p.map(immagine, [ultimo - dt.timedelta(minutes=5 * k) for k in range(IMMAGINI - 1, -1, -1)]) if f]
    fine, mandato, vecchio = time.time() + 62 * 60, 0, None
    while time.time() < fine:
        if F:
            s = scrivi(dove, F, zero, previsto)
            chiave = (s["livello"], s["danni"])
            if chiave != vecchio or s["vicino"] is not None or time.time() - mandato > 14 * 60:
                manda(dove)
                mandato, vecchio = time.time(), chiave
                print(f"{dt.datetime.fromtimestamp(s['t'], UTC):%H:%M} UTC, livello {s['livello']}, fra {s['fra']}, qui {s['qui']}%, danni {s['danni']}", flush=True)
        if F and not previsto and max(float(f["mx"].max()) for f in F) < 38:
            print("Temporali esauriti.")
            break
        t, attesa = (dt.datetime.fromtimestamp(F[-1]["t"], UTC) if F else ultimo) + dt.timedelta(minutes=5), time.time()
        while time.time() < fine:
            if (dt.datetime.now(UTC) - t).total_seconds() > 210:
                f = immagine(t)
                if f and (len(f["radar"]) == len(RADAR) or time.time() - attesa > 90):
                    F = [x for x in F if f["t"] - x["t"] <= 3660] + [f]
                    break
                if (dt.datetime.now(UTC) - t).total_seconds() > 660:      # immagine mai arrivata: passa alla prossima
                    t += dt.timedelta(minutes=5)
            time.sleep(20)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "grandine")
