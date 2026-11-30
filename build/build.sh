#!/usr/bin/env bash
# UNI TKAT – izgradnja prototipa i stranice atributa iz izvoza podataka.
#
# Upotreba:  UNITKAT_PASSWORD='<lozinka>' build/build.sh <radna-mapa>
#
# <radna-mapa> sadrži podatke (NE idu u repozitorij):
#   sql/  izvozi iz BC-a i TCD-a (r3, r4, r6, r7, r9, r10, r11, r15, r16, r17, r18, r20, r21, disc .xlsx)
#   cm/   CM/MDM tablice (ulja.xlsx, akum.xlsx, metlice.xlsx)
#   img/  popis.xlsx (popis slika) i fetched/ (lokalne slike), neobavezno
# Rezultat ide u tkat/ ovog repozitorija (šifrirano) i u <radna-mapa>/paket/unitkat_iis.zip za IIS.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
W=$(cd "${1:?radna mapa}" && pwd)
: "${UNITKAT_PASSWORD:?postavite UNITKAT_PASSWORD}"
mkdir -p "$W/build" "$W/tools" "$W/hero" "$W/enc"
cp "$REPO"/build/tools/* "$REPO"/build/tools/.staticrypt.json "$W/tools/"
cp "$REPO/build/hero/hero.jpg" "$W/hero/"
rm -rf "$W/kategorije" && cp -r "$REPO/build/kategorije" "$W/kategorije"
[ -f "$W/build/pics.json" ] || { [ -f "$W/img/popis.xlsx" ] && python3 -I "$W/tools/pics.py" "$W" || echo '{}' > "$W/build/pics.json"; }
python3 -I "$W/tools/prep.py" "$W"
python3 -I "$W/tools/buildproto.py" "$W" "$REPO/build/template/prototip_template.html"
python3 -I "$W/tools/builddash2.py" "$W"
cp "$W/build/prototip2.html" "$W/enc/prototip.html"
cp "$W/build/atributi2.html" "$W/enc/atributi.html"
cp "$REPO/build/template/index.html" "$W/enc/index.html"
cd "$W/tools"
[ -d node_modules/staticrypt ] || npm install --silent
for f in index prototip atributi; do
  npx staticrypt "../enc/$f.html" -p "$UNITKAT_PASSWORD" -d ../enc/out --short --remember 30 \
    --template-title "UNIKAT – zaštićeni sadržaj" --template-instructions "Unesite lozinku koju ste dobili od Tokić tima." \
    --template-button "Otvori" --template-placeholder "Lozinka" --template-remember "Zapamti me 30 dana" \
    --template-error "Pogrešna lozinka" --template-color-primary "#004990" >/dev/null
  sed -i '0,/<head>/s//<head>\n<meta name="robots" content="noindex, nofollow"><link rel="icon" href="favicon.ico" sizes="48x48"><link rel="icon" type="image\/png" href="favicon-32.png" sizes="32x32"><link rel="apple-touch-icon" href="apple-touch-icon.png">/' "../enc/out/$f.html"
done
node check.js ../enc/out
cp ../enc/out/index.html ../enc/out/prototip.html ../enc/out/atributi.html "$REPO/tkat/"
cp "$REPO"/build/static/* "$REPO/tkat/"
rm -rf "$REPO/tkat/nz" && mkdir -p "$REPO/tkat/nz" && cp "$W"/build/nz/*.bin "$REPO/tkat/nz/"
# paket za IIS (mapa unitkat uz TMConnect V2)
rm -rf "$W/paket" && mkdir -p "$W/paket/unitkat"
cp -r "$REPO"/tkat/* "$W/paket/unitkat/" && cp "$REPO/build/iis/web.config" "$W/paket/unitkat/" && cp "$REPO/build/iis/PROCITAJ.txt" "$W/paket/"
(cd "$W/paket" && rm -f unitkat_iis.zip && zip -qr unitkat_iis.zip unitkat PROCITAJ.txt)
echo "Gotovo: $REPO/tkat/ i $W/paket/unitkat_iis.zip"
