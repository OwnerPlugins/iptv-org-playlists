<h1 align="center">📺 iptv-org playlists per Enigma2</h1>

<p align="center">
  <a href="https://github.com/Belfagor2005/iptv-org-playlists/releases">
    <img src="https://img.shields.io/badge/Version-1.2.0-blue.svg" alt="Version">
  </a>
  <a href="https://www.enigma2.net">
    <img src="https://img.shields.io/badge/Enigma2-Plugin-ff6600.svg" alt="Enigma2">
  </a>
  <a href="https://www.python.org">
    <img src="https://img.shields.io/badge/Python-3.x-yellow.svg" alt="Python 3">
  </a>
  <a href="https://www.gnu.org/licenses/gpl-3.0.html">
    <img src="https://img.shields.io/badge/License-GPLv3-blue.svg" alt="GPLv3">
  </a>
</p>

<p align="center">
  <a href="https://github.com/Belfagor2005">
    <img src="https://komarev.com/ghpvc/?username=Belfagor2005&label=Repository%20Views&color=blueviolet" alt="Visitors">
  </a>
</p>

<p align="center">
  <a href="https://ko-fi.com/lululla">
    <img src="https://img.shields.io/badge/_-Donate-red.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Donate via Ko-fi">
  </a>
  <a href="https://paypal.me/belfagor2005">
    <img src="https://img.shields.io/badge/_-Donate-green.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Donate via PayPal">
  </a>
</p>

Plugin per decoder **Enigma2** che crea bouquet IPTV a partire dalle playlist pubbliche di [iptv-org](https://github.com/iptv-org/iptv).
Puoi scegliere i gruppi **per genere, lingua o paese**. Il plugin genera i bouquet direttamente nella lista canali del decoder.

![Schermata principale - tema chiaro](screen/main-light.png)

---

## Indice

- [Caratteristiche](#caratteristiche)
- [Screenshot](#screenshot)
- [Requisiti](#requisiti)
- [Installazione](#installazione)
- [Uso](#uso)
- [Tasti del telecomando](#tasti-del-telecomando)
- [Traduzioni](#traduzioni)
- [Come vengono creati i bouquet](#come-vengono-creati-i-bouquet)
- [Risoluzione dei problemi](#risoluzione-dei-problemi)
- [Novità](#novità)
- [Struttura del progetto](#struttura-del-progetto)
- [Crediti e avvertenze](#crediti-e-avvertenze)

---

## Caratteristiche

- 🗂️ **Tre categorie**: genere, lingua o paese, a partire dalle playlist `index.category`, `index.language` e `index.country` di iptv-org.
- 🃏 **Interfaccia a card**, ispirata al sito iptv-org. Ogni gruppo ha un badge colorato, il numero di canali e un interruttore ON/OFF.
- 🔍 **Ricerca** dei gruppi con la tastiera virtuale (tasto **TEXT**).
- 👁️ **Anteprima dei canali** del gruppo evidenziato nella card laterale.
- 🌗 **Tema chiaro e tema scuro**, da cambiare con il tasto **MENU**.
- 📺 **Si adatta alla risoluzione**: HD, Full HD e 4K.
- ⚡ **Il decoder non si blocca**: il download avviene in background.
- 💾 **Cache di 24 ore**: riaprire il plugin è immediato.
- 🧹 **Rimozione con un tasto** di tutti i bouquet iptv-org, compresi quelli creati da versioni precedenti.
- 🧩 Supporto agli stream che richiedono uno **User-Agent** (`#EXTVLCOPT:http-user-agent`).
- 🌍 **Traduzioni** con gettext: italiano completo, altre 19 lingue pronte da tradurre.
- 🎨 La skin si può sostituire: basta che la skin del decoder contenga uno screen chiamato `IPTVOrgPlaylists`.

---

## Screenshot

| Tema chiaro | Tema scuro |
|---|---|
| ![Tema chiaro](screen/main-light.png) | ![Tema scuro](screen/main-dark.png) |

<!--
  Altre schermate da aggiungere in screen/ quando disponibili:
  | Ricerca | Menu opzioni |
  |---|---|
  | ![Ricerca di un gruppo](screen/search.png) | ![Menu](screen/menu.png) |
  ![Bouquet nella lista canali](screen/bouquets.png)
-->

---

## Requisiti

| | |
|---|---|
| Sistema | Enigma2 con **Python 3** (es. OpenATV 7.x, OpenPLi 9.x e derivate) |
| Pacchetti | `python3-requests` (Twisted è già incluso in Enigma2) |
| Rete | Connessione internet verso `iptv-org.github.io` |
| Player | Servizio 4097 (GStreamer). Funziona anche con ServiceApp / exteplayer3. |

---

## Installazione

### Metodo 1 – Installazione online (consigliato)

Da telnet o SSH sul decoder:

```sh
wget -q --no-check-certificate https://raw.githubusercontent.com/Belfagor2005/iptv-org-playlists/main/installer.sh -O - | /bin/sh
```

Lo script installa `python3-requests`, scarica l'ultima versione da GitHub e riavvia Enigma2.

### Metodo 2 – Pacchetto `.ipk`

Scarica il pacchetto dalla pagina [Releases](https://github.com/Belfagor2005/iptv-org-playlists/releases).

1. Copia il file `enigma2-plugin-extensions-iptv-org-playlists_<versione>_all.ipk` nella cartella `/tmp` del decoder, via FTP o con una chiavetta.
2. Da telnet o SSH esegui:

   ```sh
   opkg update
   opkg install /tmp/enigma2-plugin-extensions-iptv-org-playlists_*_all.ipk
   ```

   Se è già installata una versione precedente:

   ```sh
   opkg install --force-reinstall /tmp/enigma2-plugin-extensions-iptv-org-playlists_*_all.ipk
   ```

3. Riavvia la GUI:

   ```sh
   init 4 && sleep 2 && init 3
   ```

### Metodo 3 – Archivio `.tar.gz`

```sh
cd /
tar -xzf /tmp/iptv-org-playlists_<versione>.tar.gz
opkg install python3-requests
init 4 && sleep 2 && init 3
```

### Metodo 4 – Manuale

Copia la cartella `usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists/` del repository in:

```
/usr/lib/enigma2/python/Plugins/Extensions/
```

e riavvia la GUI.

---

## Uso

1. Apri **Menu → Plugin → iptv-org playlists**.
2. Il plugin scarica la playlist della categoria attiva. La prima volta può volerci qualche secondo.
3. Premi il tasto **blu** per scegliere tra *genere*, *lingua* e *paese*.
4. Scorri le card e premi **OK** sui gruppi che vuoi: l'interruttore passa a **ON**.
5. Premi il tasto **verde**: i bouquet vengono creati e compaiono nella lista canali.

Le scelte vengono salvate, così la volta successiva ritrovi i gruppi già selezionati.

---

## Tasti del telecomando

| Tasto | Funzione |
|---|---|
| **OK** | Seleziona o deseleziona il gruppo evidenziato |
| 🟢 **Verde** | Crea i bouquet dei gruppi selezionati |
| 🟡 **Giallo** | Seleziona o deseleziona tutti i gruppi **visibili** (funziona anche sui risultati della ricerca) |
| 🔵 **Blu** | Cambia categoria (genere / lingua / paese) |
| 🔴 **Rosso** / **EXIT** | Esci. Se è attiva una ricerca, il primo EXIT la cancella. |
| **TEXT** | Cerca un gruppo con la tastiera virtuale |
| **MENU** | Ricarica la playlist da internet · Cambia tema · Rimuovi tutti i bouquet iptv-org |

---

## Traduzioni

I testi sono tradotti con gettext. Le traduzioni si trovano in `locale/<lingua>/LC_MESSAGES/iptv-org-playlists.po`.

- **Italiano**: completo, sia l'interfaccia sia i nomi di paesi, lingue e generi.
- **Altre lingue** (en, fr, de, es, pt, ru, zh, ja, ar, hi, bn, id, tr, ko, vi, pl, uk, fa, th): file pronti, testi ancora da tradurre. Finché non sono tradotti il plugin usa l'inglese; i nomi dei paesi vengono presi, se ci sono, dalle traduzioni di sistema di Enigma2.

Per aggiornare il catalogo dopo una modifica al codice, esegui il workflow **Update Translations** su GitHub oppure, in locale:

```sh
cd usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists
python3 update_translations.py                      # solo catalogo
TRANSLATE_ONLINE=1 python3 update_translations.py   # traduce anche i testi vuoti con Google
```

Per correggere o aggiungere una traduzione basta modificare il file `.po` della lingua e aprire una pull request.

---

## Come vengono creati i bouquet

- Ogni gruppo selezionato diventa un bouquet con questo nome file:

  ```
  /etc/enigma2/userbouquet.iptv-org.<categoria>.<gruppo>.tv
  ```

  Esempio: `userbouquet.iptv-org.country.italy.tv`

- Il nome visualizzato è `iptv-org - <Gruppo>`. Quando lo stesso gruppo esiste in più categorie (per esempio *Undefined*), il nome include anche la categoria.
- I canali sono in ordine alfabetico. In testa a ogni bouquet c'è un separatore con il nome del gruppo.
- Un canale che appartiene a più gruppi (per esempio *News* e *General*) compare in **tutti** i bouquet corrispondenti.
- Se l'immagine non ha la funzione `eDVBDB.addOrUpdateBouquet`, il plugin scrive direttamente i file e aggiorna `bouquets.tv`.

---

## Risoluzione dei problemi

| Problema | Soluzione |
|---|---|
| *"Download failed"* | Controlla la connessione del decoder, poi usa **MENU → Ricarica playlist**. |
| La lista non si aggiorna | La cache dura 24 ore. Usa **MENU → Ricarica playlist** oppure cancella `/tmp/iptv-org.v2.cache`. |
| Bouquet doppi dopo l'aggiornamento | I bouquet creati dalla versione 1.0 hanno un nome file diverso. Usa **MENU → Rimuovi tutti i bouquet iptv-org** e ricreali. |
| Un canale non si vede | Molti stream sono geo-bloccati o non più attivi: dipende dalla sorgente, non dal plugin. |
| Logo in alto mancante | Alcune immagini non supportano `scale="1"` su `ePixmap`. Apri una issue indicando l'immagine e la versione. |

Il log del plugin si legge con:

```sh
grep "iptv-org" /tmp/enigma2.log      # oppure: init 4; enigma2 | grep iptv-org
```

---

## Novità

### 1.2.0
- Nuova interfaccia a card con tema chiaro e scuro.
- Cartella `locale` con traduzione italiana completa e altre 19 lingue predisposte.
- Ricerca dei gruppi (tasto TEXT) e anteprima dei canali.
- Logo e icona nuovi.

### 1.1.0
- **Fix:** crash (schermata verde) quando il download falliva. Il tempo limite era di 2,5 secondi, ora è di 10 secondi per la connessione e 90 per il download.
- **Fix:** i canali presenti in più gruppi finivano solo nel primo.
- **Fix:** bouquet sovrascritti quando lo stesso gruppo esisteva in due categorie (es. *Undefined*).
- **Fix:** le selezioni andavano perse cambiando categoria.
- **Fix:** il ripiego sulle traduzioni di sistema di Enigma2 non funzionava.
- Download in background, supporto User-Agent, flussi rtmp/rtsp, rimozione dei bouquet.

---

## Struttura del progetto

```
.
├── .github/
│   ├── ISSUE_TEMPLATE/             # modelli per bug, idee e domande
│   └── workflows/                  # PEP8, flake8, tag/release, traduzioni, pubblicazione ipk
├── CONTROL/                        # control, preinst, postinst, postrm del pacchetto .ipk
├── screen/                         # screenshot usati nel README
├── usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists/
│   ├── __init__.py                 # versione, traduzioni e nomi dei gruppi
│   ├── plugin.py                   # download, parsing, bouquet e interfaccia
│   ├── icon.png                    # icona nel menu plugin (100×40)
│   ├── logo.png                    # logo nella schermata (112×112)
│   ├── update_translations.py      # aggiorna .pot / .po / .mo
│   └── locale/                     # traduzioni (20 lingue)
├── enigma2-plugin-extensions-iptv-org-playlists.bb   # ricetta per i feed OE
├── installer.sh                    # installazione online
├── LICENSE                         # GPLv3
└── README.md
```

---

## Crediti e avvertenze

- Le playlist provengono dal progetto **[iptv-org/iptv](https://github.com/iptv-org/iptv)**, rilasciate in pubblico dominio (CC0).
- Questo plugin **non ospita né distribuisce alcuno stream**: si limita a leggere link pubblici già raccolti da iptv-org. Disponibilità e legalità di ogni canale dipendono dalla sorgente e dal paese in cui ti trovi.
- Progetto non affiliato a iptv-org.
- Plugin sviluppato e mantenuto da **Lululla** – [corvoboys.org](https://www.corvoboys.org).

**Licenza:** [GNU GPL v3](LICENSE).
