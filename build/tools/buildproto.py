import sys, os, json, collections, re, random
D, ORIG = sys.argv[1], sys.argv[2]
rnd = random.Random(20261126)
d = json.load(open(D+'/build/data.json')); tcd = json.load(open(D+'/build/tcd_all.json'))
items, labels, catn, grp = d['items'], d['labels'], d['catn'], d['grp']
# move snow chains to tyres, AdBlue to fluids
for i in items:
    U = i['name'].upper()
    if i['kat'] == '1580' and re.search(r'^LANCI\b|LANAC ZA SNIJEG|SNJE[ŽZ]N|SNIJEG|^LANCI', U): i['kat'] = '1985'
    elif i['kat'] == '1350' and re.search(r'AD\s?-?BLUE', U): i['kat'] = '1365'
catn['1985'] = 'Lanci za snijeg'; catn['1365'] = 'AdBlue'; grp['1365'] = 'Tekucine'
print('lanci', sum(1 for i in items if i['kat']=='1985'), 'adblue', sum(1 for i in items if i['kat']=='1365'))
L = open(ORIG, encoding='utf-8').read().split('\n')
def find(prefix): return next(i for i, s in enumerate(L) if s.startswith(prefix))
def jarr(i): s = L[i]; return json.loads(s[s.index('=')+1:].strip().rstrip(';'))
IMGS, GUME = jarr(find('var IMGS =')), jarr(find('var GUME ='))
# ---------- anonymisation helpers ----------
skumap = {}
def sku(old):
    return old
    if old not in skumap:
        while True:
            n = 'X' + str(rnd.randint(100000, 999999))
            if n not in skumap.values(): break
        skumap[old] = n
    return skumap[old]
qty = lambda: rnd.choice([0,0,1,2,3,4,5,6,8,10,12,15,20,24,30,40])
# ---------- real MPC + stock ----------
import openpyxl as _ox
_w = _ox.load_workbook(D+'/sql/r10.xlsx', read_only=True)
MPC = {}
for r in _w.worksheets[0].iter_rows(values_only=True):
    if r[0] == 'CIJENA':
        try: MPC[str(r[1]).lstrip('#')] = float(r[3])
        except (TypeError, ValueError): pass
_w9 = _ox.load_workbook(D+'/sql/r9.xlsx', read_only=True)
STK = {}
for r in _w9.worksheets[3].iter_rows(values_only=True):
    if r[0] == 'ZALIHA':
        v = str(r[4]); STK[str(r[1]).lstrip('#')] = 11 if v == '>10' else int(float(v))
for _f in ('r17.xlsx',):
    if os.path.exists(D+'/sql/'+_f):
        for r in (rr for ws_ in _ox.load_workbook(D+'/sql/'+_f, read_only=True).worksheets for rr in ws_.iter_rows(values_only=True)):
            if r[0] == 'CZ':
                k_ = str(r[1]).lstrip('#')
                try: MPC[k_] = float(r[2])
                except (TypeError, ValueError): pass
                v = str(r[3]); STK[k_] = 11 if v == '>10' else int(float(v))
R21 = []
if os.path.exists(D+'/sql/r21.xlsx'):
    for r in _ox.load_workbook(D+'/sql/r21.xlsx', read_only=True).worksheets[1].iter_rows(values_only=True):
        if r[0] != 'ARTIKL': continue
        r = tuple('' if v is None else str(v) for v in r)
        k_ = r[1].lstrip('#'); v = r[13]
        STK[k_] = 11 if v == '>10' else int(float(v or 0))
        try:
            if r[14]: MPC[k_] = float(r[14])
        except ValueError: pass
        R21.append(r)
print('r21 rows', len(R21), 'bez zalihe', sum(1 for r in R21 if STK.get(r[1].lstrip('#'), 0) <= 0))
isnz = lambda s_: STK.get(s_, 0) <= 0
netof = lambda s_: round(MPC[s_] / 1.25, 2) if MPC.get(s_) else 0
avbucket = lambda q_: ['Dostupno'] if q_ > 0 else ['Nema na zalihi']   # filter Dostupnost: samo Dostupno / Nema na zalihi
print('mpc', len(MPC), 'stock', len(STK))
_n0 = len(items); items = [i for i in items if i['sku'] in STK]; print('dropped (no stock data yet)', _n0 - len(items))
# ---------- facets ----------
BAD = re.compile(r'^(nije za|za |od |do |samo u|po izboru|Dopunski|Broj artikla|Artikl broj|Proizvodni broj|Opis|Napomena|Atribut \d|Težina|Neto masa|Bruto masa|Garancija|Jedinica količine|Article designation|Brand|Shelf life|Vozilo s upravljačem|OE identifikator)', re.I)
DUP = {'5': '4363', '77': '4364', '1054': '2467', '899': '4365'}
def isnum(v):
    try: float(v); return True
    except: return False
bykat = collections.defaultdict(list)
for i in items: bykat[i['kat']].append(i)
FAC = {}
for kat, its in bykat.items():
    n = len(its); cnt = collections.Counter(k for i in its for k in i['attrs']); cand = []
    for k, c in cnt.items():
        if c < max(3, 0.12*n) or BAD.match(labels[k]): continue
        if k in DUP and cnt.get(DUP[k], 0) >= 0.5*c: continue
        vals = collections.Counter(i['attrs'][k] for i in its if k in i['attrs'])
        if len(vals) < 2: continue
        numeric = all(isnum(v) for v in vals)
        if not numeric and (len(vals) > 120 or max(len(v) for v in vals) > 60): continue
        edges = None
        if numeric and len(vals) > 10:
            xs = sorted(float(i['attrs'][k]) for i in its if k in i['attrs'])
            qs = sorted(set(round(xs[int(len(xs)*q)], 1) for q in (0.2, 0.4, 0.6, 0.8)))
            edges = [('%g' % e) for e in qs]
        cand.append((c, k, edges))
    cand.sort(key=lambda t: -t[0])
    pri = [t for t in cand if t[1] in ('975T',) and t[0] >= 0.05*n]
    cand = pri + [t for t in cand if t not in pri]
    BADL = re.compile(r"^(Ugradna strana$|Količina$|Dužina \[col\]|Duljina \d \[inč\]|Širina \[col\]|Visina \[col\])")
    cand = [t for t in cand if not BADL.match(labels[t[1]])]
    FAC[kat] = [dict(k='a'+k, l=re.sub(r'\s+', ' ', labels[k]), e=e) for c, k, e in cand[:8]]
# ---------- tree ----------
ORDER = [('akumulatori','Akumulatori','Akumulatori'),('ulja','Ulja i maziva','Ulja'),('tekucine','Tekućine','Tekucine'),('brisaci','Brisači','Brisaci'),
 ('alati','Alati','Alati'),('servis','Servisna oprema','Servis'),('kemija','Kemija i njega','Kemija'),('dodatna','Dodatna oprema','Dodatna'),
 ('zarulje','Žarulje','Zarulje'),('potrosni','Potrošni materijal','Potrosni'),('zastita','Zaštitna oprema','Zastitna'),('industrija','Industrija i ležajevi','Industrija')]
def nice(s):
    s = s.strip().lower(); s = s[:1].upper() + s[1:]
    for a, b in (('(4x4)', '(4×4)'), ('suv', 'SUV'), ('snu/snc', 'SNU/SNC'), ('egr', 'EGR'), ('adblue', 'AdBlue'), ('Adblue', 'AdBlue')): s = s.replace(a, b)
    return re.sub(r',(\S)', r', \1', s)
TREE = [dict(id='gume', name='Gume i felge', subs=[['gume-os', 'Osobna vozila'], ['gume-suv', 'Terenska (4×4) i SUV vozila'], ['gume-kombi', 'Kombi i laka dostavna vozila'], ['gume-tk', 'Kamioni'], ['gume-bus', 'Autobusi'], ['gume-moto', 'Motocikli, skuteri i ATV'], ['gume-agro', 'Agro (traktori i priključci)'], ['gume-ind', 'Industrija (viličari, građevinski strojevi)'], ['zracnice', 'Zračnice, štitnici i ostalo'], ['k1985', 'Lanci za snijeg'], ['felge', 'Felge za osobna vozila']])]
for gid, gname, gkey in ORDER:
    subs = [['k'+k, nice(catn.get(k, k))] for k in sorted(bykat, key=int) if grp.get(k) == gkey]
    if subs: TREE.append(dict(id=gid, name=gname, subs=subs))
# ---------- items (compact) ----------
AK, AV = [], []; aki, avi = {}, {}
def ix(lst, idx, v):
    if v not in idx: idx[v] = len(lst); lst.append(v)
    return idx[v]
SRC = {'TecDoc':1, 'Dodatni atributi':2, 'BC':4, 'Prijedlog CM (nepotvrđen)':8, 'CM potvrđeno':16, 'Ispravak zamjenske veze':32}
rows = []
NZ = collections.defaultdict(lambda: dict(av=[], avi={}, rows=[], gume=[]))
SUB2G = {s_[0]: c_['id'] for c_ in TREE for s_ in c_['subs']}
NZC = collections.Counter()
for i in items:
    net = netof(i['sku'])
    pairs = []
    nz = isnz(i['sku'])
    if nz:
        ch = NZ[SUB2G.get('k' + i['kat'], 'ostalo')]; NZC['k' + i['kat']] += 1
        for k, v in i['attrs'].items(): pairs += [ix(AK, aki, k), ix(ch['av'], ch['avi'], v)]
    else:
        for k, v in i['attrs'].items(): pairs += [ix(AK, aki, k), ix(AV, avi, v)]
    (ch['rows'] if nz else rows).append([sku(i['sku']), i.get('opis') or i['name'],   # glavni opis: BC atribut Opis (500011), inače naziv
 '' if i['brand'].isdigit() else i['brand'], i['ean'], i['kat'], net, STK.get(i['sku'], 0), 0, 0,
                 0, 1 if i['web']=='1' else 0, sum(SRC[s] for s in i['src']), pairs])
# images (real sku -> anon)
IM = {}
PIC = json.load(open(D+'/build/pics.json'))
# ---------- tyres (BC stocked + TCD) ----------
import openpyxl
wb = openpyxl.load_workbook(D+'/sql/r7.xlsx', read_only=True, data_only=True)
trows = [tuple("" if v is None else str(v) for v in r) for r in wb.worksheets[1].iter_rows(values_only=True)][1:]
SEZ = {'1':'Ljetna','2':'Zimska','3':'Cjelogodišnja','4':'Terenska'}
TSUB = {'1950':'gume-os','1970':'gume-suv','1980':'gume-kombi'}
h_ = lambda x: x[1:] if x.startswith('#') else x
GUME = []
_seen = set(h_(r[1]) for r in trows if r[0] == 'ARTIKL')
trows = trows + [r for r in R21 if r[3] in TSUB and h_(r[1]) not in _seen]
for r in trows:
    if r[0] != 'ARTIKL': continue
    real = h_(r[1]); t = tcd.get(real, {})
    bc = {}
    for p_ in h_(r[12]).split(' || '):
        if '=' in p_: k_, v_ = p_.split('=', 1); bc.setdefault(k_.strip(), v_.strip())
    z = lambda v: (v.lstrip('0') or '0') if v and v.isdigit() else v
    w = t.get('9075') or z(bc.get('1428', '')); asp = t.get('9076') or z(bc.get('1429', '')); rim = t.get('9077') or z(bc.get('75', ''))
    li = t.get('9079') or bc.get('1431', ''); si = t.get('9078') or bc.get('1432', '')
    sez = SEZ.get(z(bc.get('1427', '')), 'Nije navedeno')
    brand = r[5].strip(); brand = '—' if (not brand or brand.isdigit()) else brand
    pattern = t.get('9217', '')
    fl = []
    d1488 = t.get('1488', '')
    if 'XL' in t.get('9803', '') or 'XL' in d1488: fl.append('XL')
    if t.get('9203') in ('1', 'Da'): fl.append('M+S')
    if t.get('9204') in ('1', 'Da'): fl.append('3PMSF')
    if t.get('9802') or 'Runflat' in d1488: fl.append('Run-flat')
    rr = (t.get('1604') or bc.get('1604', '')).upper() or 'Nije navedeno'
    wg = (t.get('1605') or bc.get('1605', '')).upper() or 'Nije navedeno'
    db = (t.get('1606') or bc.get('1606', ''))
    db = (('%g' % float(db)) + ' dB') if db.replace('.', '', 1).isdigit() else 'Nije navedeno'
    oe = [t['9804']] if t.get('9804') else ['Bez OE oznake']
    q = []
    if not t: q.append('Bez TecDoc veze')
    if rr == 'Nije navedeno': q.append('Bez EU oznake')
    if sez == 'Nije navedeno': q.append('Bez sezone')
    dim = (w + '/' + asp + ' R' + rim) if w and asp and rim else ''
    name = bc.get('500011', '').split('~')[0].strip() or ' '.join(x for x in ('GUMA', brand.upper() if brand != '—' else '', dim, pattern, (li + si) if li else '') if x)
    tok, bar = STK.get(real, 0), 0
    GUME.append(dict(sku=sku(real), name=name, brand=brand, ean=h_(r[6]).strip(), sub=TSUB.get(r[3], 'gume-os'),
        net=netof(real), w=w, a=asp, r=('R' + rim) if rim else 'Nije navedeno', dk=(w + asp + rim),
        sez=sez, li=li or 'Nije navedeno', si=si or 'Nije navedeno', fl=sorted(set(fl)) or ['Bez oznake'], oe=oe,
        rr=rr, wg=wg, db=db, q=q or ['Bez napomene'], tcd='TecDoc' if t else 'Bez TecDoc veze',
        tok=tok, bar=bar, promo=False,
        _av=avbucket(tok),
        show=[x for x in (dim + (' ' + li + si if li else ''), ' · '.join([sez] + sorted(set(fl))), ('EU: otpor ' + rr + ' · mokro ' + wg + ' · ' + db) if rr != 'Nije navedeno' else '') if x]))

# ---------- other tyre categories (r10: 1960,1990,2000,2010,2070,2080) ----------
NSUB = {'1990':'gume-tk','2000':'gume-moto','2080':'gume-agro','2070':'gume-ind','2010':'zracnice','1960':'felge'}
NI = 'Nije navedeno'
TBR = ['MRL','BKT','TRAYAL','MITAS','KENDA','SEHA','PETLAS','ALLIANCE','TRELLEBORG','CONTINENTAL','MICHELIN','PIRELLI','DUNLOP','METZELER','BRIDGESTONE','AUSTONE','ROADX','NORDEXX','APOLLO','FALKEN','FIRESTONE','BARUM','SEMPERIT','GOODYEAR','KABAT','DELI','ALUTEC','MWD','HEIDENAU','VEE RUBBER','DURO','GALAXY','CAMSO','STARCO','ASCENSO','CEAT','HANKOOK','KUMHO','LINGLONG','LEAO','TOPLA','SAVA','DEBICA','MAXXIS','ANLAS','JOURNEY']
def cap(v): v = (v or '').strip(); return v[:1].upper() + v[1:].lower() if v else ''
def num_(v):
    v = (v or '').strip().replace(',', '.')
    try: f = float(v); return ('%g' % f)
    except ValueError: return v
_w10 = _ox.load_workbook(D+'/sql/r10.xlsx', read_only=True)
TC = {}
for r in _ox.load_workbook(D+'/sql/r11.xlsx', read_only=True).worksheets[1].iter_rows(values_only=True):
    if r[0] == 'TCD':
        dd = {}
        for p_ in str(r[4]).lstrip('#').split(' || '):
            if '=' in p_: k_, v_ = p_.split('=', 1); dd.setdefault(k_.strip(), v_.strip())
        TC[str(r[1]).lstrip('#')] = dd
print('tcd tyres', len(TC))
NEWT = 0
_r10 = [tuple('' if v is None else str(v) for v in r) for r in _w10.worksheets[2].iter_rows(values_only=True)]
_seen = set(h_(r[1]) for r in _r10 if r[0] == 'ARTIKL')
for r in _r10 + [r for r in R21 if r[3] in NSUB and h_(r[1]) not in _seen]:
    if r[0] != 'ARTIKL': continue
    real = h_(r[1]); kat = r[3]; sub = NSUB.get(kat)
    if not sub: continue
    bc = {}
    for p_ in h_(r[12]).split(' || '):
        if '=' in p_: k_, v_ = p_.split('=', 1); bc.setdefault(k_.strip(), v_.strip())
    brand = r[5].strip(); brand = '—' if (not brand or brand.isdigit() or brand == 'None') else brand
    opis = bc.get('500011', '')
    nm = h_(r[2]).strip()
    if brand == '—':
        U_ = (nm + ' ' + opis).upper()
        brand = next((b_.title() if len(b_) > 4 else b_ for b_ in TBR if re.search(r'\b' + re.escape(b_) + r'\b', U_)), '—')
    o = dict(sku=real, brand=brand, ean=h_(r[6]).strip().replace('None', ''), sub=sub, net=netof(real),
             tok=STK.get(real, 0), bar=0, promo=False, q=['Bez napomene'], tcd='BC')
    o['_av'] = avbucket(o['tok'])
    if sub == 'felge':
        tip = bc.get('9808') or ('Aluminijska felga' if 'ALU' in nm else 'Čelična felga' if 'ČELI' in nm else NI)
        rim = num_((bc.get('9809') or bc.get('75', '')).upper().lstrip('R')); pcd = (bc.get('9810') or '').upper().replace(' ', '')
        wd = num_(bc.get('9811') or bc.get('74', '')); et = (bc.get('9812') or '').upper().replace('ET', '').strip()
        cb = num_(bc.get('9813') or bc.get('9054', ''))
        if 'REZERVNI' in nm: tip = 'Rezervni kotač'
        o.update(tip=cap(tip), fr=(rim + '"') if rim else NI, pcd=pcd or NI, fw=(wd + 'J') if wd else NI,
                 et=('ET' + et) if et else NI, cb=(cb + ' mm') if cb else NI, dk='')
        o['name'] = (opis or nm)[:120]
        o['show'] = [x for x in (' · '.join(y for y in (wd and rim and (wd + 'x' + rim), pcd, et and 'ET' + et, cb and 'CB ' + cb) if y), cap(tip)) if x]
    elif sub == 'zracnice':
        u = (nm + ' ' + opis).upper()
        tip = ('Štitnik / pojas' if ('ŠTITNIK' in u or 'POJAS' in u) else
               'Traktorska zračnica' if 'ZRAČNICA' in u and 'TRAKTOR' in u else
               'Moto zračnica' if 'ZRAČNICA' in u and 'MOTO' in u else
               'Zračnica za viličar' if 'ZRAČNICA' in u and 'VIL' in u else
               'Teretna zračnica' if 'ZRAČNICA' in u and 'TERET' in u else
               'Osobna zračnica' if 'ZRAČNICA' in u and 'OSOBN' in u else
               'Zračnica' if 'ZRAČNICA' in u else
               'Gume za tačke, kosilice i bicikle' if 'GUMA' in u else 'Ostalo')
        o.update(tip=tip, dk='', name=(opis or nm)[:120], show=[tip])
    else:
        z = lambda v: (v.lstrip('0') or '0') if v and v.isdigit() else v
        t = TC.get(real, {})
        if t:
            for k_ in ('9075', '9076', '9077', '9078', '9079', '9217', '1604', '1605', '1606', '9203', '9204'):
                if t.get(k_): bc[k_] = t[k_]
            o['tcd'] = 'TecDoc'
        w = num_(z(bc.get('9075') or bc.get('1428', ''))); asp = num_(z(bc.get('9076') or bc.get('1429', ''))); rim = num_(bc.get('9077') or bc.get('75', ''))
        li = bc.get('9079') or bc.get('1431', ''); si = bc.get('9078') or bc.get('1432', '')
        dim = (w + ('/' + asp if asp else '') + ('-' if not asp else ' R') + rim) if w and rim else ''
        u = (nm + ' ' + opis).upper()
        o.update(w=w, a=asp, r=('R' + rim) if rim else NI, dk=(w + asp + rim).replace('.', ''), li=li or NI, si=si or NI,
                 tl=('TT' if 'TT' in bc.get('5752', bc.get('1488', '')).upper().split('/')[0] else 'TL') if (bc.get('5752') or bc.get('1488')) else NI)
        if sub == 'gume-moto':
            nam = cap(bc.get('5751', ''))
            if 'ATV' in u or 'QUAD' in u: nam = 'ATV / Quad'
            pos = 'Prednja' if '(F)' in opis else 'Stražnja' if '(R)' in opis else 'Prednja / stražnja' if '(F/R)' in opis else NI
            if '(F/R)' in opis: pos = 'Prednja / stražnja'
            o.update(nam=nam or NI, pos=pos, kon=cap(bc.get('1487', '')) or NI, uz=bc.get('9814', '') or NI)
        elif sub == 'gume-agro':
            pr = ('Pogonska' if 'POGONSK' in u else 'Prikolice i priključci' if ('PRIKOLIC' in u or 'IMPLEMENT' in u) else
                  'Prednja (upravljačka)' if 'PREDNJ' in u else 'Kosilice i vrtni strojevi' if ('KOSILIC' in u or 'TURF' in u) else NI)
            o.update(nam=pr, kon='Radijalna' if (re.search(r'\d R\d|\dR\d', opis) or 'RADIJAL' in u) else 'Dijagonalna' if re.search(r'\d-\d', opis) else NI)
        elif sub == 'gume-ind':
            pr = 'Viličari' if 'VILIČ' in u else 'Građevinski strojevi (damper)' if ('DAMPER' in u or 'DUMPER' in u) else 'Ostalo'
            iz = 'Puna (superelastik)' if ('PUNA' in u or 'SUPERELAST' in u or ' SE ' in u) else 'Pneumatska' if ('PNEUMAT' in u or 'TT' in bc.get('1488', '') or 'TL' in bc.get('1488', '')) else NI
            o.update(nam=pr, kon=iz)
        else:  # gume-tk
            o.update(nam=NI)
            o['q'] = ['Bez dimenzije'] if not dim else ['Bez napomene']
            fl = [x for x, k_ in (('M+S', '9203'), ('3PMSF', '9204')) if bc.get(k_) == '1']
            o.update(fl=fl or ['Bez oznake'], rr=(bc.get('1604') or NI).upper(), wg=(bc.get('1605') or NI).upper(), uz=bc.get('9217') or NI)
            AX = {'1': 'Osovina 1', '2': 'Osovina 2', '3': 'Osovina 3', '4': 'Sve pozicije', '5': 'Pogonska', '6': 'Pogonska / sve pozicije', '7': 'Upravljačka', '8': 'Upravljačka / sve pozicije', '9': 'Prikolica', '10': 'Prikolica / sve pozicije'}
            AP = {'10': 'Gradski promet', '13': 'Daljinski promet', '17': 'Regionalni promet', '14': 'Mješovita primjena', '16': 'Lagani teren (on/off)', '11': 'Gradilište', '3': 'Teški teren'}
            pt = (bc.get('9217') or '') + ' ' + u
            o['pos'] = AX.get(t.get('9201', ''), NI)
            o['nam'] = AP.get(t.get('8973', ''), NI)
            if t.get('8973') == '10' or re.search(r'\bURBAN|\bCITY\b|COACH|AUTOBUS|\bBUS\b', pt): o['sub'] = 'gume-bus'
        base = opis if opis else ' '.join(x for x in (nm, dim, (li + si) if li else '') if x)
        o['name'] = base[:120]
        o['show'] = [x for x in (dim + (' ' + li + ('' if li[-1:].isdigit() and not si[:1].isdigit() else ' ') + si if li else ''), ' · '.join(y for y in (o.get('nam') if o.get('nam') != NI else '', o.get('pos') if o.get('pos') not in (None, NI) else '', o.get('kon') if o.get('kon') not in (None, NI) else '') if y)) if x] or ['bez strukturiranih atributa']
    GUME.append(o); NEWT += 1
print('new tyre items', NEWT)
# ---------- JS block ----------
J = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
blk = []
blk.append('var TREE = ' + J(TREE) + ';')
blk.append('function mkB(e){return function(v){v=parseFloat(v);for(var i=0;i<e.length;i++){if(v<=+e[i])return i===0?"do "+e[0]:e[i-1]+" – "+e[i];}return "više od "+e[e.length-1];};}')
blk.append('var FAC = ' + J(FAC) + ';')
blk.append('var FACETS = {"gume-os":[{k:"sez",l:"Sezona"},{k:"r",l:"Promjer"},{k:"li",l:"Indeks nosivosti"},{k:"si",l:"Indeks brzine"},{k:"rr",l:"Otpor kotrljanja (EU)"},{k:"wg",l:"Prianjanje na mokrom (EU)"},{k:"db",l:"Buka (EU)"},{k:"fl",l:"Oznake",multi:true},{k:"oe",l:"OE oznaka",multi:true},{k:"tcd",l:"Izvor atributa (interno)"},{k:"q",l:"Kvaliteta podataka (interno)",multi:true}]};FACETS["gume-suv"]=FACETS["gume-kombi"]=FACETS["gume-os"];FACETS["gume-tk"]=[{k:"pos",l:"Pozicija osovine"},{k:"nam",l:"Primjena"},{k:"r",l:"Promjer"},{k:"li",l:"Indeks nosivosti"},{k:"si",l:"Indeks brzine"},{k:"fl",l:"Oznake",multi:true},{k:"rr",l:"Otpor kotrljanja (EU)"},{k:"wg",l:"Prianjanje na mokrom (EU)"},{k:"uz",l:"Uzorak"},{k:"tcd",l:"Izvor atributa (interno)"},{k:"q",l:"Kvaliteta podataka (interno)",multi:true}];FACETS["gume-bus"]=FACETS["gume-tk"];FACETS["gume-moto"]=[{k:"nam",l:"Namjena"},{k:"pos",l:"Pozicija"},{k:"r",l:"Promjer"},{k:"kon",l:"Konstrukcija"},{k:"tl",l:"TL / TT"},{k:"si",l:"Indeks brzine"},{k:"uz",l:"Uzorak"}];FACETS["gume-agro"]=[{k:"nam",l:"Primjena"},{k:"r",l:"Promjer"},{k:"kon",l:"Konstrukcija"},{k:"li",l:"Indeks nosivosti"},{k:"si",l:"Indeks brzine"}];FACETS["gume-ind"]=[{k:"nam",l:"Primjena"},{k:"kon",l:"Izvedba"},{k:"r",l:"Promjer"}];FACETS["zracnice"]=[{k:"tip",l:"Vrsta"}];FACETS["felge"]=[{k:"tip",l:"Vrsta"},{k:"fr",l:"Promjer"},{k:"pcd",l:"Raspored rupa (PCD)"},{k:"fw",l:"Širina"},{k:"et",l:"ET"},{k:"cb",l:"Središnja rupa"}];')
blk.append('Object.keys(FAC).forEach(function(k){FACETS["k"+k]=FAC[k].map(function(f){var o={k:f.k,l:f.l};if(f.e)o.b=mkB(f.e);return o;}).concat([{k:"src",l:"Izvor atributa (interno)",multi:true},{k:"webv",l:"Vidljiv na webu (interno)"}]);});')
blk.append('var COMMON = [{k:"brand",l:"Brand"},{k:"_av",l:"Dostupnost",multi:true}];')
blk.append('var IMGS = {};')
need = set(r[0] for r in rows) | set(o['sku'] for o in GUME)
blk.append('var IMGBASE = "https://b2b.tokic.hr/wp-content/uploads/tkat-slike/"; var PIC = ' + J({k: v for k, v in PIC.items() if k in need}) + ';')
import glob, base64, io
from PIL import Image
LOCAL = {}
for fp in glob.glob(D+'/img/fetched/*'):
    try:
        im = Image.open(fp).convert('RGB'); im.thumbnail((360, 360))
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=68, optimize=True)
        LOCAL[os.path.basename(fp).rsplit('.',1)[0]] = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
    except Exception as e: print('skip', fp, e)
blk.append('var LOCAL = ' + J(LOCAL) + ';')
blk.append('var VOLK = [["423",1],["2503",1],["2125",1],["684",0.001]];')
CATPICK = {'gume':'488007','akumulatori':'125163','ulja':'197348','tekucine':'121634','brisaci':'182358','alati':'134411','servis':'119391','kemija':'172459','dodatna':'110019','potrosni':'102291','zarulje':'106954','industrija':'314977'}
CATIMG = {k: v for k, v in CATPICK.items() if v in LOCAL}
for fp in glob.glob(D+'/kategorije/*'):   # slike kategorija koje zamjenjuju sliku artikla (npr. tekucine.jpg, zastita.jpg)
    cid = os.path.basename(fp).rsplit('.', 1)[0]
    im = Image.open(fp).convert('RGB'); im.thumbnail((360, 360)); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=80, optimize=True)
    LOCAL['cat:' + cid] = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode(); CATIMG[cid] = 'cat:' + cid
    blk.append('LOCAL[' + J('cat:' + cid) + '] = ' + J(LOCAL['cat:' + cid]) + ';')
blk.append('var CATIMG = ' + J(CATIMG) + ';')
blk.append('var REMOTE = ' + ('true' if os.environ.get('TKAT_REMOTE') else 'false') + ';')
blk.append('function pics(o){var r=REMOTE?(PIC[o.sku]||[]).map(function(f){return IMGBASE+encodeURIComponent(f);}):[];if(LOCAL[o.sku]){r=[LOCAL[o.sku]].concat(r.slice(1));}o.imgs=r;o.thumb=r[0]||null;}')
print('local images', len(LOCAL), sum(len(v) for v in LOCAL.values()))
NAMES = d.get('names', {})
TSKIP = {'9815', '1427', '90', '1428', '1429', '75', '500011', '500014', '500001', '9048', '9814', '5751', '5752'}
TORD = ['9075','9076','9077','9078','9079','212','1487','1488','1604','1605','1606','8993','8997','8998','9148','9195','9198','9203','9204','9212','9201','8973','9207','9217','9803','9804']
GS = []
for o in GUME:
    t_ = tcd.get(o['sku'], {})
    ks = [k for k in TORD if t_.get(k)] + sorted(k for k in t_ if k not in TORD and k not in TSKIP and t_.get(k))
    dp = []
    if o['tok'] <= 0:
        ch = NZ['g-' + o['sub']]; NZC[o['sub']] += 1
        for k in ks: dp += [ix(AK, aki, k), ix(ch['av'], ch['avi'], t_[k])]
        o['dp'] = dp; ch['gume'].append(o)
    else:
        for k in ks: dp += [ix(AK, aki, k), ix(AV, avi, t_[k])]
        o['dp'] = dp; GS.append(o)
GUME_ALL = GUME; GUME = GS
blk.append('var GUME = ' + J(GUME) + ';')
# quick-link dimensions per tyre section: Tokić web shop's quick links where given, else most common in stock
QFIX = {'gume-os': ['175/65R14','185/65R15','195/65R15','205/55R16','225/45R17','225/40R18'],
        'gume-kombi': ['225/70R15','205/65R16','215/65R16','225/65R16','235/65R16','225/75R16'],
        'gume-tk': ['315/70R22,5','315/80R22,5','385/65R22,5','385/55R22,5','295/80R22,5','315/60R22,5'],
        'gume-moto': ['120/70R12','130/60R13','120/70-17','180/55R17','160/60R17','190/50R17']}
QDIM = {}
for sub_ in sorted(set(o['sub'] for o in GUME_ALL if o['sub'].startswith('gume-'))):
    its_ = [o for o in GUME_ALL if o['sub'] == sub_ and o.get('dk') and o['tok'] > 0] or [o for o in GUME_ALL if o['sub'] == sub_ and o.get('dk')]
    have = set(o['dk'] for o in its_)
    fixed = [x for x in QFIX.get(sub_, []) if re.sub(r'\D', '', x) in have]
    c_ = collections.Counter()
    lab = {}
    for o in its_:
        c_[o['dk']] += 1
        rr_ = o.get('r', '').lstrip('R').replace('.', ',')
        lab[o['dk']] = o['w'] + ('/' + o['a'] if o.get('a') else '') + ('R' if o.get('a') else '-') + rr_
    extra = [lab[k] for k, _ in c_.most_common(20) if lab[k] not in fixed and re.sub(r'\D', '', lab[k]) == k]
    allq = fixed + extra
    allq = [x for x in allq if not any(y != x and re.sub(r'\D', '', y).startswith(re.sub(r'\D', '', x)) for y in allq)]
    QDIM[sub_] = allq[:6]
print('QDIM', QDIM)
blk.append('var QDIM = ' + J(QDIM) + ';')
import secrets, gzip, hashlib, shutil
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
NZKEY = secrets.token_bytes(32); NZF = {}
outd = D + '/build/nz'; shutil.rmtree(outd, ignore_errors=True); os.makedirs(outd)
for key, ch in NZ.items():
    raw = gzip.compress(J(dict(av=ch['av'], rows=ch['rows'], gume=ch['gume'])).encode(), 9)
    iv = secrets.token_bytes(12); enc = iv + AESGCM(NZKEY).encrypt(iv, raw, None)
    fn = key + '-' + hashlib.sha256(enc).hexdigest()[:10] + '.bin'
    open(outd + '/' + fn, 'wb').write(enc)
    NZF[key] = dict(f='nz/' + fn, n=len(ch['rows']) + len(ch['gume']))
    print('nz chunk', key, NZF[key]['n'], len(raw)//1024, 'KB')
blk.append('var NZK = ' + J(base64.b64encode(NZKEY).decode()) + ', NZF = ' + J(NZF) + ', NZC = ' + J(NZC) + ', SUB2G = ' + J({**SUB2G, **{s_: 'g-' + s_ for s_ in set(o['sub'] for o in GUME_ALL)}}) + ';')
blk.append('var AK = ' + J(AK) + ', AV = ' + J(AV) + ';')
blk.append('var AKL = ' + J([labels.get(k) or NAMES.get(k) or ('Atribut ' + k) for k in AK]) + ';')
blk.append('var ROWS = ' + J(rows) + ';')
blk.append(r'''var I = [];
var SRCN=[[16,"CM potvrđeno"],[32,"Ispravak zamjenske veze"],[1,"TecDoc"],[2,"Dodatni atributi"],[4,"BC"],[8,"Prijedlog CM (nepotvrđen)"]];
function mkRow(r){var o={sku:r[0],name:r[1],brand:r[2]||"—",ean:r[3],sub:"k"+r[4],net:r[5],br:r[6],hub:r[7],cen:r[8],promo:!!r[9],webv:r[10]?"Da":"Ne",real:false};
  o.src=SRCN.filter(function(s){return r[11]&s[0];}).map(function(s){return s[1];});if(!o.src.length)o.src=["Bez atributa"];
  for(var i=0;i<r[12].length;i+=2)o["a"+AK[r[12][i]]]=AV[r[12][i+1]];
  pics(o);
  var fs=FAC[r[4]]||[];o.show=fs.filter(function(f){return o[f.k]!=null;}).slice(0,3).map(function(f){return f.l.replace(/\s*\[.*?\]/,"")+": "+o[f.k]+((f.l.match(/\[(.*?)\]/)||[])[1]?" "+f.l.match(/\[(.*?)\]/)[1]:"");});
  if(!o.show.length)o.show=["bez strukturiranih atributa"];
  return o;}
ROWS.forEach(function(r){I.push(mkRow(r));});
GUME.forEach(function(o){o.br=o.tok;o.hub=0;o.cen=0;o.real=true;pics(o);o.avl=[[o.tok,"na zalihi"]];I.push(o);});
I.forEach(function(x){if(x.real)return;x.avl=[[x.br,"na zalihi"]];x._av=[x.br>0?"Dostupno":"Nema na zalihi"];});''')
a, b = find('var TREE = ['), find('I.forEach(function(x){if(x.real)return;')
L[a:b+1] = blk
out = '\n'.join(L)
out = out.replace('<div class="ph" aria-hidden="true">foto</div>', '\'+(CATIMG[c.id]?\'<img class="ph" style="object-fit:contain;background:#fff;border-style:solid;padding:3px" alt="" src="\'+LOCAL[CATIMG[c.id]]+\'">\':\'<div class="ph" aria-hidden="true">foto</div>\')+\'', 1)
out = out.replace('(n>99?"99+":n)', '(n>10?"&gt;10":n)')
out = out.replace('render();\n})();', 'document.addEventListener("error",function(e){var t=e.target;if(t&&t.tagName==="IMG"&&t.closest&&t.closest(".thumb")){var b=t.closest(".thumb");var d=document.createElement("div");d.className="ph";d.setAttribute("aria-hidden","true");d.textContent="bez slike";b.replaceWith(d);}},true);\nrender();\n})();')
# QUICK, defaults, notes
qi = [['gume-os','Zimske gume','Upišite dimenziju, npr. 205/55 R16'],['k1880','Akumulatori – osobna vozila','Ah, EN struja, polovi, letvice'],['k1220','Motorna ulja','SAE, ACEA, zapremina'],['k1050','Metlice brisača','Izvedba i duljina'],['k2100','Kuglični ležajevi','d × D × B'],['k1780','Ručni alati','Materijal, duljina, profil'],['k1390','Tehnički sprejevi i sredstva','Ambalaža i zapremina']]
out = re.sub(r'var QUICK=\[.*?\];', 'var QUICK=' + J(qi) + ';', out, count=1, flags=re.S)
out = out.replace('S.sel=sub==="akum-ov"?{status:["Vidljiv u katalogu"],vrsta:["Startni akumulator"]}:sub==="gume-os"?{sez:["Zimska"]}:{};', 'S.sel=sub==="gume-os"?{sez:["Zimska"]}:{};')
note_old = out[out.index("h+='<p class=\"note\">'+(sub===\"gume-os\""):]
note_old = note_old[:note_old.index("$(\"main\").innerHTML=h;")]
note_new = "h+='<p class=\"note\">'+(sub===\"gume-os\"?'Gume sa zalihom iz BC-a (kategorije 1950–2080). Za osobne, SUV i kombi gume dimenzije, indeksi, EU oznaka i oznake XL/M+S/3PMSF/Run-flat dolaze iz TecDoca (TCD), inače iz BC atributa. Cijena je maloprodajna (cjenik MPC), neto = MPC / 1,25; nije B2B cijena kupca. Zaliha je ukupna zaliha u BC-u (iznad 10 kom prikazano „>10“). Slike iz Tokić Product Images.':'Artikli sa zalihom iz BC-a. Svojstva: potvrde CM-a, TecDoc kriteriji (TCD), Tokić dodatni atributi, BC atributi, a tek na kraju nepotvrđeni prijedlozi iz CM/MDM tablica (akumulatori, metlice, ulja) – vidi filter „Izvor atributa“. Filteri su odabrani automatski prema popunjenosti u kategoriji. Cijena je maloprodajna (cjenik MPC), neto = MPC / 1,25; nije B2B cijena kupca. Zaliha je ukupna zaliha u BC-u (iznad 10 kom prikazano „>10“). Slike iz Tokić Product Images. Filteri označeni „interno“ kupac ne bi vidio.')+'</p></section></div>';\n  "
out = out.replace(note_old, note_new)
out = out.replace('<b>U prototipu nema artikala za ovu podkategoriju.</b>Stvarni BC podaci: akumulatori za osobna vozila, motorna ulja i gume; ilustrativno: žarulje glavnih svjetala, flat metlice, antifriz, tehničke sprejeve, aku alate i kuglične ležajeve.', '<b>U ovoj kategoriji nema artikala sa zalihom.</b>')
out = out.replace('x.sub==="gume-os"', '/^gume-/.test(x.sub)').replace('S.sub==="gume-os"', '/^gume-/.test(S.sub)').replace('sub==="gume-os"', '/^gume-/.test(sub)')
out = out.replace("if(f.k===\"ah\"||f.k===\"r\")", "if(f.k===\"a68\"||f.k===\"r\")")
out = out.replace('S.sel=/^gume-/.test(sub)?{sez:["Zimska"]}:{};', 'S.sel=sub==="gume-os"?{sez:["Zimska"]}:{};').replace('["Zimska","Ljetna","Cjelogodišnja"].map(', '(/^gume-(os|suv|kombi)$/.test(S.sub)?["Zimska","Ljetna","Cjelogodišnja"]:[]).map(')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_patch
out = ui_patch.apply(out, J)
import nz_patch
out = nz_patch.apply(out)
open(D+'/build/prototip2.html', 'w', encoding='utf-8').write(out)
print('bytes', len(out.encode()), 'AK', len(AK), 'AV', len(AV), 'imgs', len(IM), 'tyres', len(GUME))
