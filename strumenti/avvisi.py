"""Un file piccolo per Home Assistant: avvisi.json, riscritto a ogni pubblicazione. Una voce vuota (null) vuol dire nessun avviso."""
import datetime as dt
import json
import pathlib
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


def limpido(aria, ora):
    """Oggi o domani con l'aria limpida per almeno due ore: fino al Velebit, oppure con le isole nitidissime."""
    for x in aria:
        n = (dt.date.fromisoformat(x["g"]) - ora.date()).days
        if n not in (0, 1):
            continue
        for livello, ore in (("velebit", x["velebit"]), ("isole", x["isole"] if x["km"] >= 100 else [])):
            ore = [h for h in ore if n or h > ora.hour]
            if len(ore) >= 2:
                q = "oggi" if n == 0 else "domani"
                vista = ("fino al Velebit" + (" innevato" if x["neve"] else "")) if livello == "velebit" else "con le isole ben nitide"
                return {"giorno": x["g"], "livello": livello, "dalle": ore[0], "alle": ore[-1] + 1,
                        "testo": f"{q.capitalize()} aria limpida {vista}, dalle {ore[0]} alle {ore[-1] + 1}. Buon momento per la foto verso est dalla riva."}


def gelo(giardino, ora):
    for g, (_, meta, _) in sorted(giardino.get("notti", {}).items()):
        n = (dt.date.fromisoformat(g) - ora.date()).days
        if n in (0, 1) and meta <= 0:
            return {"giorno": g, "testo": ("Stanotte" if n == 0 else "Domani notte") + " possibile gelo: copri limette, cedri e bouganville."}


def neve(giardino, ora):
    L = [(dt.datetime.fromisoformat(t).replace(tzinfo=ROMA), s) for t, s in giardino.get("neve", [])]
    L = [(t, s) for t, s in L if ora <= t + dt.timedelta(hours=1) and t < ora + dt.timedelta(hours=48)]
    if sum(s for _, s in L) >= 1:
        t = L[0][0]
        n = (t.date() - ora.date()).days
        return {"giorno": str(t.date()), "testo": f"Neve prevista a Medulin {'oggi' if n == 0 else 'domani' if n == 1 else GIORNI[t.weekday()]} dalle {t.hour}."}


def scrivi(dest, meta, adesso=None):
    ora, o = adesso or dt.datetime.now(ROMA), {}
    for nome, f, dati in (("limpido", limpido, meta.get("aria") or []), ("gelo", gelo, meta.get("giardino") or {}), ("neve", neve, meta.get("giardino") or {})):
        try:
            o[nome] = f(dati, ora)
        except Exception as e:
            print(f"  avviso {nome}: {e}")
            o[nome] = None
    o["aggiornato"] = ora.isoformat(timespec="minutes")
    (pathlib.Path(dest) / "avvisi.json").write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
    print("Avvisi:", {k: v and v["testo"] for k, v in o.items() if k != "aggiornato"})
