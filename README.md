# Meteo 3D Medulin

Mappa meteo 3D di circa 500 km intorno a Medulin, con dettaglio sull'Istria.
La previsione si aggiorna da sola due volte al giorno, verso le 6 e le 18 (un'ora più tardi con l'ora legale).

## Mettere online la mappa

1. Crea un account gratuito su https://github.com e accedi.
2. In alto a destra premi **+**, poi **New repository**. Nome: `meteo-medulin`. Scegli **Public** e premi **Create repository**.
3. Nella pagina che si apre premi **uploading an existing file**. Trascina dentro **il contenuto** di questa cartella: `sito`, `strumenti`, `.github` e `README.md`. Premi **Commit changes**.
4. Controlla che nell'elenco compaia la cartella `.github`. Se manca, vedi sotto.
5. Vai in **Settings**, poi **Pages**. Alla voce **Source** scegli **GitHub Actions**.
6. Vai in **Actions**, apri **Aggiorna la mappa**, premi **Run workflow** e conferma.
7. Dopo una decina di minuti compare il segno verde. La mappa è su `https://TUONOME.github.io/meteo-medulin/`.

### Se manca la cartella .github
Alcuni computer la nascondono. Premi **Add file**, poi **Create new file**, scrivi come nome
`.github/workflows/aggiorna.yml` e incolla il contenuto del file con lo stesso nome (si apre con Blocco note).

## Da sapere

- **Ogni 60 giorni senza modifiche** GitHub sospende gli aggiornamenti programmati e ti avvisa. Per riattivarli: **Actions**, **Aggiorna la mappa**, **Enable workflow**.
- **Se un aggiornamento fallisce** la mappa resta online con la previsione precedente. Dopo 30 ore la pagina mostra un avviso.
- **Chiamate a Open-Meteo**: ogni aggiornamento ne usa circa 4.550, il limite gratuito è 10.000 al giorno. Se la previsione ha meno di 8 ore un nuovo avvio non la riscarica, quindi si può avviare anche da fuori senza rischi.
- **Macchina del tempo**: le giornate passate stanno nel ramo `archivio`, scritto dagli aggiornamenti. Non cancellarlo: le immagini radar non si possono recuperare.
- **Grandine**: l'ultima situazione sta nel ramo `grandine`, riscritto di continuo. È una stima, non un'allerta ufficiale.
- **Pioggia sicura?**: ogni ora confronta 6 modelli a Medulin. Tutti d'accordo: pioggia; almeno due su tre: probabile pioggia.
- **Menu Estate**: compare da solo da maggio a settembre, al posto di Bora.
- **Solo uso non commerciale**: niente pubblicità né abbonamenti, altrimenti serve un piano a pagamento di Open-Meteo.
- **Lascia i crediti** in fondo alla pagina: sono richiesti dalle licenze dei dati.

## Contenuto

| Percorso | A cosa serve |
|---|---|
| `sito/` | La pagina, il rilievo e le foto |
| `strumenti/aggiorna.py` | Scarica la previsione e crea i file per la mappa |
| `.github/workflows/aggiorna.yml` | Orari e pubblicazione |
| `strumenti/onde.py` | Onde previste e temperatura del mare |
| `strumenti/archivia.py`, `archivio.sh` | Salvano le giornate passate |
| `strumenti/taratura.js` | Ogni giorno confronta le stime della pioggia in arrivo con il radar vero |
| `strumenti/grandine.py`, `grandine.sh` | Leggono i radar 3D croati e cercano la grandine |
| `.github/workflows/grandine.yml` | Parte dopo ogni aggiornamento orario; con temporali vicini resta accesa un'ora |
| `strumenti/clima.json` | Norma 1991-2020 di Medulin, per il menu Estate |
| `strumenti/adesso.py` | Raccoglie misure, mare e allerte del DHMZ |
| `.github/workflows/adesso.yml` | Le aggiorna ogni ora, senza usare Open-Meteo |

La pagina non si apre con un doppio clic dal computer: il browser blocca i file locali. Va vista online.

## Fonti

Meteo: Open-Meteo, modelli ICON-EU e ICON-D2 del DWD (CC BY 4.0), onde dai modelli marini di Open-Meteo. Immagine: Sentinel-2 cloudless, https://s2maps.eu, di EOX IT Services GmbH, contiene dati Copernicus Sentinel modificati 2016 e 2017 (CC BY 4.0). Luci notturne: NASA Black Marble 2016. Radar: EUMETNET OPERA (CC BY 4.0), letto direttamente dalla mappa; radar 3D del DHMZ da EUMETNET Open Radar Data (CC BY 4.0). Linea di costa e spiagge: OpenStreetMap (ODbL). UV: CAMS. Clima: ERA5 ed ERA5-Land, Copernicus. Stazioni, mare e allerte: DHMZ, https://meteo.hr (Otvorena dozvola). Misure dell'aeroporto di Pola: NOAA Aviation Weather Center. Rilievo: Terrain Tiles. Stelle e costellazioni: d3-celestial di Olaf Frohn (licenza BSD, in `sito/LICENZA-stelle.txt`).
