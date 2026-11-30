# UNI TKAT – izgradnja

Skripte koje iz izvoza podataka grade prototip (`tkat/prototip.html`), stranicu atributa (`tkat/atributi.html`), početnu stranicu i šifrirane pakete artikala bez zalihe (`tkat/nz/`). Sve stranice su šifrirane lozinkom (StatiCrypt).

**U repozitoriju nema podataka ni lozinke.** Izvozi iz BC-a, TCD-a i CM tablica drže se izvan repozitorija (npr. SharePoint), a lozinka u spremištu lozinki.

## Pokretanje

```bash
UNITKAT_PASSWORD='<lozinka>' build/build.sh <radna-mapa>
```

Potrebno: Python 3 s `openpyxl` i `Pillow`, Node.js 18+, `zip`, Playwright s Chromiumom (za provjeru na kraju).

`<radna-mapa>` sadrži:

| Mapa | Sadržaj |
|---|---|
| `sql/` | izvozi kao `.xlsx`: `r3`, `r4`, `r6`, `r7`, `r9`, `r10`, `r11`, `r15`, `r16`, `r17`, `r18`, `r20`, `r21` (svi univerzalni artikli, i bez zalihe), `disc` |
| `cm/` | CM/MDM tablice: `ulja.xlsx`, `akum.xlsx`, `metlice.xlsx` |
| `img/` | neobavezno: `popis.xlsx` (popis slika) i `fetched/` (slike kategorija) |

SQL upiti za izvoze su interni i nisu u ovom repozitoriju.

Rezultat:
- `tkat/` u repozitoriju: šifrirane `index.html`, `prototip.html`, `atributi.html` i `nz/*.bin` (svaki build ima novi ključ i nova imena datoteka);
- `<radna-mapa>/paket/unitkat_iis.zip`: mapa `unitkat` s `web.config` i `PROCITAJ.txt` za IIS uz TMConnect V2.

Na kraju `check.js` provjeri da se sve tri stranice otvaraju lozinkom i da nema JavaScript grešaka.

## Dijelovi

| Datoteka | Uloga |
|---|---|
| `tools/prep.py` | spaja BC, TCD, dodatne atribute i CM tablice u `build/data.json` |
| `tools/buildproto.py` | gradi prototip iz `template/prototip_template.html`: artikli, filteri, gume, cijene (MPC), zalihe, paketi bez zalihe |
| `tools/ui_patch.py`, `tools/redesign_patch.py` | izgled i ponašanje prototipa (pretraga, detalj artikla, mobitel, zaglavlje, početna, akcije) |
| `tools/nz_patch.py` | učitavanje artikala bez zalihe (filter Dostupnost: „Nema na zalihi“) |
| `tools/erp_client.js` | TMConnect `GetErpInformation`: DEMO, izravno na TMConnect V2 ili preko rezervnog posrednika |
| `tools/builddash2.py`, `tools/dash2_template.html` | stranica atributa (sa zalihom / bez zalihe / svi) |
| `tools/pics.py` | popis slika po šifri iz `img/popis.xlsx` |
| `template/index.html` | početna stranica (prije šifriranja) |
| `iis/` | `web.config` i `PROCITAJ.txt` za paket |
| `tools/.staticrypt.json` | sol za StatiCrypt; ista sol zadržava „Zapamti me“ između verzija |
