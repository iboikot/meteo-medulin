"""Scarica la previsione da Open-Meteo e crea i file che la mappa legge.

Uso:  python strumenti/aggiorna.py sito
Servono solo numpy e pillow. Se qualcosa non torna lo script si ferma con un
errore: il sito online resta quello dell'aggiornamento precedente.
"""
import datetime as dt
import http.client
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image

import aria
import avvisi
import giardino
import onde

ROMA = ZoneInfo("Europe/Rome")
SERVER, PERCORSO = "api.open-meteo.com", "/v1/forecast"
MEDULIN = (44.82, 13.93)
ORE = 120              # durata della previsione generale
ORE_D2 = 72            # ore chieste a ICON-D2: valgono quelle con dati
STRATI, SPESSORE = 32, 400   # volume delle nuvole: 32 strati da 400 m
LIV = [1000, 950, 900, 850, 700, 600, 500, 400, 300, 200]
LIV_VENTO = [925, 850, 700, 500, 300, 200]
SITO = "https://iboikot.github.io/meteo-medulin/"

# Le griglie devono restare uguali a quelle scritte in sito/index.html
GEN = dict(nome="icon_eu", lat=np.linspace(40.5, 49.5, 19), lon=np.linspace(7.5, 20.5, 27))
IST = dict(nome="icon_d2", lat=np.linspace(44.2, 45.7, 36), lon=np.linspace(13, 15, 36))

BASE = ["temperature_2m", "precipitation", "wind_speed_10m", "wind_direction_10m",
        "cloud_cover_low", "cloud_cover_mid", "cloud_cover_high"]
UMID = [f"relative_humidity_{p}hPa" for p in LIV]
QUOTE = [f"geopotential_height_{p}hPa" for p in LIV]


connessione = None


def leggi(percorso):
    """GET sulla stessa connessione: aprirne una nuova ogni volta spesso va a vuoto."""
    global connessione
    if connessione is None:
        c = http.client.HTTPSConnection(SERVER, timeout=10)
        c.connect()
        c.sock.settimeout(90)
        connessione = c
    connessione.request("GET", percorso, headers={"User-Agent": "meteo-medulin", "Connection": "keep-alive"})
    r = connessione.getresponse()
    return r.status, r.read()


def chiedi(params):
    """Una richiesta: riprova presto se cade la rete, con calma se il servizio è occupato."""
    global connessione
    percorso = PERCORSO + "?" + urllib.parse.urlencode(params, safe=",:")
    rete = occupato = 0
    while rete < 25 and occupato < 8:
        try:
            stato, corpo = leggi(percorso)
            if stato == 200:
                j = json.loads(corpo)
                return j if isinstance(j, list) else [j]
            testo = corpo.decode(errors="replace")[:200]
            if stato != 429 and stato < 500:
                raise SystemExit(f"Richiesta rifiutata ({stato}): {testo}")
            if "Daily API request limit" in testo:
                # Il limite vale per indirizzo e le macchine di GitHub sono condivise:
                # aspettare non serve, il lavoro "riserva" riprova da un'altra macchina.
                if os.environ.get("GITHUB_OUTPUT"):
                    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                        f.write("limite=si\n")
                raise SystemExit("Limite giornaliero già esaurito su questa macchina.")
            motivo, attesa = f"{stato} {testo}", min(600, 30 * 2 ** occupato)
            occupato += 1
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as e:
            if connessione is not None:
                connessione.close()
            connessione = None
            motivo, attesa = str(e) or type(e).__name__, min(30, 3 + 2 * rete)
            rete += 1
        print(f"  attendo {attesa} s: {motivo}", flush=True)
        time.sleep(attesa)
    raise SystemExit("Open-Meteo non risponde: riproverò al prossimo aggiornamento.")


def scarica(lat, lon, modello, variabili, inizio, ore, pausa):
    """Restituisce {variabile: matrice [ora, punto]} e la quota dei punti."""
    fine = inizio + dt.timedelta(hours=ore - 1)
    f = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    dati = {v: np.full((ore, len(lat)), np.nan) for v in variabili}
    quota = np.zeros(len(lat))
    for s in range(0, len(lat), 45):
        if s:
            time.sleep(pausa)      # resta sotto le 600 chiamate al minuto
        e = min(len(lat), s + 45)
        risposta = chiedi(dict(
            latitude=",".join(f"{x:.4f}" for x in lat[s:e]),
            longitude=",".join(f"{x:.4f}" for x in lon[s:e]),
            models=modello, hourly=",".join(variabili), wind_speed_unit="ms",
            timezone="GMT", start_hour=f(inizio), end_hour=f(fine)))
        if len(risposta) != e - s:
            raise SystemExit("Risposta incompleta da Open-Meteo.")
        for k, punto in enumerate(risposta):
            quota[s + k] = punto["elevation"]
            for v in variabili:
                serie = np.array(punto["hourly"][v], dtype=float)
                dati[v][:len(serie), s + k] = serie[:ore]
        print(f"  {modello}: {e}/{len(lat)}", flush=True)
    return dati, quota


def punti(g):
    la, lo = np.meshgrid(g["lat"], g["lon"], indexing="ij")
    return la.ravel(), lo.ravel()


def riempi(a):
    """Ripete l'ultimo valore valido nelle ore senza dati."""
    a = a.copy()
    for t in range(1, len(a)):
        a[t] = np.where(np.isnan(a[t]), a[t - 1], a[t])
    for t in range(len(a) - 2, -1, -1):
        a[t] = np.where(np.isnan(a[t]), a[t + 1], a[t])
    if np.isnan(a).any():
        raise SystemExit("Mancano dati nella previsione.")
    return a


byte = lambda a: np.clip(np.rint(a), 0, 255).astype(np.uint8)
liscio = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def salva(a, dove):
    Image.fromarray(a, "L" if a.ndim == 2 else None).save(dove, optimize=True)


def affianca(campi):
    """Campi [ora, sud-nord, ovest-est] affiancati; ore in colonna; nord in alto."""
    return np.concatenate([f[:, ::-1] for f in campi], axis=2).reshape(-1, sum(f.shape[2] for f in campi))


def uv(vel, direzione):
    a = np.radians(direzione)
    return -vel * np.sin(a), -vel * np.cos(a)


def nuvole(dati, quote, terreno, forma):
    """Copertura bassa, media e alta collocata dove l'aria è più umida."""
    T = len(quote)
    z = SPESSORE / 2 + SPESSORE * np.arange(STRATI)
    U = np.stack([dati[v].reshape(T, *forma) for v in UMID])            # livello, ora, y, x
    R = np.empty((STRATI, T, *forma))
    for t in range(T):
        for l, zz in enumerate(z):
            i = int(np.clip((quote[t] < zz).sum() - 1, 0, len(LIV) - 2))
            f = np.clip((zz - quote[t, i]) / (quote[t, i + 1] - quote[t, i]), 0, 1)
            R[l, t] = U[i, t] * (1 - f) + U[i + 1, t] * f
    C = np.zeros_like(R)
    for nome, da, a in (("low", 0, 3000), ("mid", 3000, 8000), ("high", 8000, 12400)):
        s = np.where((z >= da) & (z < a))[0]
        q = np.where((z[s][:, None, None] < terreno[None] - 200)[:, None], -99, R[s])
        m = q.max(0)
        C[s] = dati[f"cloud_cover_{nome}"].reshape(T, *forma) / 100 * liscio((q - (m - 14)) / 12) * (m > -50)
    return byte(C * 255).transpose(1, 2, 0, 3)[:, ::-1].reshape(T * forma[0], -1)


def limite_neve(neve, quota):
    """Quota stimata sopra cui c'è neve al suolo, punto per punto."""
    ny, nx = neve.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    H = np.arange(100, 3600, 50)
    err = ((neve > .02)[None] != (quota[None] >= H[:, None, None])) & (quota[None] > 0)
    out = np.zeros((ny, nx))
    for y in range(ny):
        for x in range(nx):
            w = np.exp(-((yy - y) ** 2 + ((xx - x) * .8) ** 2) / (2 * 1.6 ** 2))
            out[y, x] = H[np.argmin((err * w).sum((1, 2)) + abs(H - 1400) * 2e-5)]
    k = np.array([.24, .52, .24])
    for asse in (0, 1):
        p = np.pad(out, [(1, 1) if a == asse else (0, 0) for a in (0, 1)], mode="edge")
        out = sum(k[i] * np.take(p, range(i, i + out.shape[asse]), axis=asse) for i in range(3))
    return out


def controlla(nome, a, lo, hi):
    if not (lo <= np.nanmin(a) and np.nanmax(a) <= hi):
        raise SystemExit(f"Valori impossibili per {nome}: {np.nanmin(a):.1f}..{np.nanmax(a):.1f}")


def pagina(url):
    for prova in range(4):
        try:
            q = urllib.request.Request(url, headers={"User-Agent": "meteo-medulin"})
            with urllib.request.urlopen(q, timeout=30) as f:
                return f.read().decode()
        except OSError as e:
            errore = e
            time.sleep(5 * (prova + 1))
    raise errore


def misure(testo, adesso):
    """Bollettini METAR dell'aeroporto di Pola: {ora intera UTC: (gradi, km/h)}."""
    out = {}
    for riga in testo.splitlines():
        m = re.search(r"LDPL (\d\d)(\d\d)00Z .*?\b(?:\d{3}|VRB)(\d{2,3})(?:G\d{2,3})?KT .*? (M?\d\d)/(?:M?\d\d|//)", riga)
        if not m:
            continue
        for g in range(9):                      # il bollettino dà solo il giorno del mese
            d = (adesso - dt.timedelta(days=g)).replace(hour=int(m[2]), minute=0, second=0, microsecond=0)
            if d.day == int(m[1]):
                out.setdefault(d, (int(m[4].replace("M", "-")), round(int(m[3]) * 1.852, 1)))
                break
    return out


# Dove confrontare previsto e reale: la costa somiglia a Medulin più dell'aeroporto, che è nell'entroterra
COSTA = {"Monte Kope": ("Monte Kope", 44.812, 13.873, 5), "Faro di Porer": ("faro di Porer", 44.758, 13.89, 8)}


def dalla_costa(ore):
    """Le misure orarie raccolte da archivia.py, dalla prima stazione che ne ha abbastanza."""
    try:
        D = json.loads(pagina(SITO + "archivio/costa.json"))
    except Exception as e:
        print(f"Misure sulla costa non lette: {e}")
        return None
    for n, luogo in COSTA.items():
        o = {dt.datetime.fromtimestamp(int(k), dt.timezone.utc): v for k, v in D.get(n, {}).items()}
        buone = sum(h in o and o[h][1] is not None for h in ore)
        print(f"  {n}: {buone} ore su 168")
        if buone >= 110:
            return luogo, o, 100
    return None


def verifica():
    """Ultimi 7 giorni: previsione di 24 ore prima e misure vicino a Medulin."""
    fine = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0) - dt.timedelta(hours=1)
    ore = [fine - dt.timedelta(hours=167 - k) for k in range(168)]
    c = dalla_costa(ore)
    if c:
        (luogo, la, lo, km), real, minimo = c
    else:
        luogo, la, lo, km, minimo = "aeroporto di Pola", 44.89, 13.92, 8, 120
        real = misure(pagina("https://aviationweather.gov/api/data/metar?ids=LDPL&format=raw&hours=172"), fine + dt.timedelta(hours=1))
    f = lambda t: t.strftime("%Y-%m-%dT%H:%M")
    j = json.loads(pagina("https://previous-runs-api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(dict(
        latitude=la, longitude=lo, models="icon_d2", timezone="GMT",
        hourly="temperature_2m_previous_day1,wind_speed_10m_previous_day1",
        start_hour=f(ore[0]), end_hour=f(ore[-1])), safe=",:")))["hourly"]
    if j["time"] != [f(t) for t in ore]:
        raise ValueError("ore inattese nella previsione passata")
    t, v = j["temperature_2m_previous_day1"], j["wind_speed_10m_previous_day1"]
    buone = sum(o in real and a is not None and b is not None for o, a, b in zip(ore, t, v))
    if buone < minimo:
        raise ValueError(f"solo {buone} ore confrontabili")
    print(f"Confronto con {luogo}: {buone} ore su 168")
    return dict(luogo=luogo, km=km, costa=bool(c), da=int(ore[0].timestamp()), t_prev=t, v_prev=v,
                t_real=[real[o][0] if o in real else None for o in ore],
                v_real=[real[o][1] if o in real else None for o in ore])


def salva_verifica(dest):
    """Il confronto è un di più: se manca, resta l'ultimo pubblicato o il pulsante sparisce."""
    try:
        v = verifica()
    except Exception as e:
        print(f"Confronto non aggiornato: {e}")
        try:
            v = json.loads(pagina(SITO + "verifica.json"))[0]
            if time.time() - v["da"] > 10 * 86400:
                return
        except Exception:
            return
    (dest / "verifica.json").write_text(json.dumps([v]), encoding="utf-8")


def codici(dd, la, lo):
    """Ora per ora, il codice del tempo più severo intorno all'Istria (95 temporale, 96 e 99 con grandine)."""
    q = (la > 44.4) & (la < 45.6) & (lo > 13) & (lo < 14.6)
    return [int(x) for x in np.nanmax(dd["weather_code"][:, q], 1)]


# Quante volte è piovuto davvero (%), entro un'ora, quando k modelli su n vedevano pioggia.
# Misurato all'aeroporto di Pola da gennaio 2025 a dicembre 2026: 15.360 ore con previsione
# del giorno prima (6 modelli), 14.395 con quella di due giorni prima (5 modelli, senza ICON-D2).
MODELLI = ["icon_d2", "icon_eu", "ecmwf_ifs025", "meteofrance_arpege_europe", "gfs_global", "ukmo_global_deterministic_10km"]
PIOVE = {6: [2, 15, 29, 41, 47, 62, 91], 5: [3, 17, 30, 43, 55, 77]}


def accordo(inizio, ore=72):
    """Ora per ora a Medulin, quanti modelli vedono pioggia e con che probabilità piove."""
    f = lambda t: t.strftime("%Y-%m-%dT%H:%M")
    q = dict(latitude=MEDULIN[0], longitude=MEDULIN[1], models=",".join(MODELLI), hourly="precipitation", timezone="GMT",
             start_hour=f(inizio), end_hour=f(inizio + dt.timedelta(hours=ore - 1)))
    h = json.loads(pagina("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q, safe=",:")))["hourly"]
    M = np.array([[np.nan if v is None else v for v in h.get(f"precipitation_{m}", [None] * ore)] for m in MODELLI], float)
    su, si = np.isfinite(M).sum(0), (np.nan_to_num(M) >= .099).sum(0)
    if (su < 4).any():
        raise ValueError("troppo pochi modelli per l'accordo sulla pioggia")
    prob = [int(round(float(np.interp(k / n, np.linspace(0, 1, len(PIOVE[6 if n == 6 else 5])), PIOVE[6 if n == 6 else 5])))) for k, n in zip(si, su)]
    return dict(prob=prob, si=si.tolist(), su=su.tolist())


def estate(inizio):
    """Da maggio a settembre: UV, umidità, norma del periodo, pioggia da giugno e giorni caldi di fila a Medulin."""
    oggi = inizio.astimezone(ROMA).date()
    clima = json.loads(pathlib.Path(__file__).with_name("clima.json").read_text())
    C = {g[0]: g[1:] for g in clima["giorni"]}
    giorni = [oggi + dt.timedelta(k) for k in range(5)]
    N = [C.get(f"{g:%m-%d}") or C["09-30"] for g in giorni]
    dove = dict(latitude=MEDULIN[0], longitude=MEDULIN[1], timezone="Europe/Rome")
    api = lambda u, **p: json.loads(pagina(u + "?" + urllib.parse.urlencode({**dove, **p}, safe=",")))
    cinque = dict(start_date=str(giorni[0]), end_date=str(giorni[-1]))
    uv = api("https://air-quality-api.open-meteo.com/v1/air-quality", hourly="uv_index", **cinque)["hourly"]["uv_index"][:ORE]
    for i in range(len(uv)):
        if uv[i] is None:
            uv[i] = uv[i - 24] if i >= 24 else 0
    f = api("https://api.open-meteo.com/v1/forecast", models="icon_seamless", hourly="relative_humidity_2m",
            daily="temperature_2m_max,precipitation_sum", past_days=92, forecast_days=5)
    ur = f["hourly"]["relative_humidity_2m"][92 * 24:][:ORE]
    ur = [round(x if x is not None else 60) for x in ur]
    P = dict(zip(f["daily"]["time"], zip(f["daily"]["temperature_2m_max"], f["daily"]["precipitation_sum"])))
    prima = 0
    while (P.get(str(oggi - dt.timedelta(prima + 1))) or (None,))[0] is not None and P[str(oggi - dt.timedelta(prima + 1))][0] >= clima["soglia"]:
        prima += 1
    es = dict(g0=0, norma=[n[0] for n in N], p90=[n[1] for n in N], uv=uv, ur=ur,
              serie=dict(prima=prima, soglia=clima["soglia"], record=clima["record"], anno=clima["anno"]), pioggia=None)
    giugno = dt.date(oggi.year, 6, 1)
    if (oggi - giugno).days >= 10:
        a = api("https://archive-api.open-meteo.com/v1/archive", daily="precipitation_sum", start_date=str(giugno), end_date=str(oggi - dt.timedelta(1)))["daily"]
        mm = {t: v if v is not None else (P.get(t) or (0, 0))[1] or 0 for t, v in zip(a["time"], a["precipitation_sum"])}
        asciutti = next((k for k in range(1, len(mm) + 1) if mm.get(str(oggi - dt.timedelta(k)), 0) >= 1), len(mm))
        es["pioggia"] = dict(giorni=asciutti, mm=round(sum(mm.values())), norma=N[0][2])
    return es


def main(dest):
    dest = pathlib.Path(dest)
    adesso = dt.datetime.now(ROMA)
    inizio = adesso.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(dt.timezone.utc)

    print("Istria, ICON-D2")
    la, lo = punti(IST)
    caldo = ["apparent_temperature"] if 5 <= adesso.month <= 9 else []
    v2 = BASE + ["wind_gusts_10m"] + UMID + ["weather_code"] + caldo
    d2, q2 = scarica(la, lo, IST["nome"], v2, inizio, ORE_D2, 9)
    ok = ~np.isnan(np.stack([d2[v] for v in v2])).any((0, 2))
    n2 = int(np.argmin(ok)) if not ok.all() else len(ok)
    if n2 < 12:
        raise SystemExit("ICON-D2 ha troppe poche ore valide.")
    d2 = {v: a[:n2] for v, a in d2.items()}
    cod2 = codici(d2, la, lo)
    g2, _ = scarica([44.95], [14.0], IST["nome"], QUOTE + ["freezing_level_height"], inizio, ORE_D2, 0)
    alt2 = riempi(np.stack([g2[v][:n2, 0] for v in QUOTE], 1))

    print("Area generale, ICON-EU")
    la, lo = punti(GEN)
    in_quota = [f"{c}_{p}hPa" for p in LIV_VENTO for c in ("wind_speed", "wind_direction", "temperature")]
    d, q = scarica(la, lo, GEN["nome"], BASE + UMID + in_quota + ["snow_depth", "weather_code", "pressure_msl"] + caldo, inizio, ORE, 18)
    d = {v: riempi(a) for v, a in d.items()}
    cod = codici(d, la, lo)
    gla, glo = np.meshgrid([41.5, 45, 48.5], [9, 14, 19], indexing="ij")
    g, _ = scarica(gla.ravel(), glo.ravel(), GEN["nome"], QUOTE + ["freezing_level_height"], inizio, ORE, 0)
    alt = np.stack([riempi(g[v]).mean(1) for v in QUOTE], 1)

    for dd in (d, d2):
        controlla("temperatura", dd["temperature_2m"], -50, 50)
        controlla("vento", dd["wind_speed_10m"], 0, 90)
        controlla("pioggia", dd["precipitation"], 0, 300)
    for a in (alt, alt2):
        if not (np.diff(a, axis=1) > 0).all():
            raise SystemExit("Quote dei livelli non valide.")

    def superficie(dd, quota, forma):
        c = {v: dd[v].reshape(-1, *forma) for v in BASE}
        u, v = uv(c["wind_speed_10m"], c["wind_direction_10m"])
        t0 = c["temperature_2m"] + 6.5e-3 * quota.reshape(forma)        # riportata al livello del mare
        return [byte((t0 + 25) * 4), byte(np.sqrt(c["precipitation"]) * 50), byte(u * 5 + 128), byte(v * 5 + 128)]

    F, F2 = (19, 27), (36, 36)
    perc = lambda dd, forma: [byte((dd["apparent_temperature"].reshape(-1, *forma) + 25) * 4)] if caldo else []   # ultima colonna, solo d'estate
    controlla("pressione", d["pressure_msl"], 900, 1080)
    p = np.rint((d["pressure_msl"].reshape(ORE, *F) - 900) * 100).astype(int)     # centesimi di hPa in due colonne
    salva(affianca(superficie(d, q, F) + [(p >> 8).astype(np.uint8), (p & 255).astype(np.uint8)] + perc(d, F)), dest / "meteo.png")
    raffiche = byte(d2["wind_gusts_10m"].reshape(-1, *F2) * 4)
    salva(affianca(superficie(d2, q2, F2) + [raffiche] + perc(d2, F2)), dest / "istria-meteo.png")
    salva(nuvole(d, alt, q.reshape(F), F), dest / "nuvole.png")
    salva(nuvole(d2, alt2, q2.reshape(F2), F2), dest / "istria-nuvole.png")

    campi = []
    for p in LIV_VENTO:
        u, v = uv(d[f"wind_speed_{p}hPa"], d[f"wind_direction_{p}hPa"])
        campi += [byte(u * 1.8 + 128), byte(v * 1.8 + 128), byte((d[f"temperature_{p}hPa"] + 80) * 2)]
    campi.append(byte(d["weather_code"]))
    salva(affianca([c.reshape(ORE, *F) for c in campi]), dest / "quota.png")
    salva(byte(limite_neve(d["snow_depth"][12].reshape(F), q.reshape(F)) / 20)[::-1].copy(), dest / "neve.png")

    print("Mare")
    try:
        onde.crea(dest, inizio, ORE)
    except Exception as e:          # un di più: senza onde la mappa esce lo stesso
        print(f"  senza onde: {e}")

    salva_verifica(dest)
    k = int(np.argmin((punti(IST)[0] - MEDULIN[0]) ** 2 + (punti(IST)[1] - MEDULIN[1]) ** 2))
    meta = dict(inizio=inizio.astimezone(ROMA).isoformat(), scaricato=dt.datetime.now(ROMA).isoformat(timespec="minutes"),
                ore=ORE, ore_istria=n2, raffiche_medulin=[round(float(x), 1) for x in d2["wind_gusts_10m"][:, k]])
    z2, z = g2["freezing_level_height"][:n2, 0], riempi(g["freezing_level_height"])[:, 4]        # il punto centrale è vicino all'Istria
    zero = np.where(np.isnan(z2), z[:n2], z2)
    meta["grandine"] = dict(codice=cod2 + cod[n2:], zero=[round(float(x)) for x in np.concatenate([zero, z[n2:]])])
    try:
        meta["pioggia"] = accordo(inizio)
    except Exception as e:
        print(f"  senza accordo sulla pioggia: {e}")
    try:
        meta["marea"] = onde.marea(inizio, ORE)
    except Exception as e:              # un di più: senza, la voce Marea non compare
        print(f"  senza marea: {e}")
    try:
        meta["giardino"] = giardino.scarica()
    except Exception as e:              # un di più: senza, la scheda Giardino non compare
        print(f"  senza giardino: {e}")
    try:
        meta["aria"] = aria.scarica()
    except Exception as e:              # un di più: senza, la scheda Aria e cielo non compare
        print(f"  senza aria: {e}")
    if caldo:
        try:
            meta["estate"] = estate(inizio)
        except Exception as e:              # un di più: senza, il menu Estate non compare
            print(f"  senza dati estivi: {e}")
    (dest / "meta.json").write_text(json.dumps([meta]), encoding="utf-8")
    avvisi.scrivi(dest, meta)
    print(f"Fatto: previsione da {meta['inizio']}, Istria dettagliata per {n2} ore.")


def solo_accordo(dest):
    """Ogni ora: rilegge solo l'accordo fra i modelli sulla pioggia (una chiamata) e lo mette in meta.json."""
    f = pathlib.Path(dest) / "meta.json"
    m = json.loads(f.read_text())
    m[0]["pioggia"] = accordo(dt.datetime.fromisoformat(m[0]["inizio"]).astimezone(dt.timezone.utc))
    if "marea" not in m[0]:             # se all'aggiornamento non era arrivata, la riprende
        try:
            m[0]["marea"] = onde.marea(dt.datetime.fromisoformat(m[0]["inizio"]), m[0]["ore"])
        except Exception as e:
            print(f"  senza marea: {e}")
    if "neve" not in m[0].get("giardino", {}):
        try:
            m[0]["giardino"] = giardino.scarica()
        except Exception as e:
            print(f"  senza giardino: {e}")
    if "aria" not in m[0]:
        try:
            m[0]["aria"] = aria.scarica()
        except Exception as e:
            print(f"  senza aria: {e}")
    f.write_text(json.dumps(m))
    avvisi.scrivi(dest, m[0])
    print("Accordo sulla pioggia aggiornato:", m[0]["pioggia"]["si"])


if __name__ == "__main__" and "--accordo" in sys.argv:
    solo_accordo(sys.argv[-1])
elif __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sito")
