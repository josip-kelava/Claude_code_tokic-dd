import sys, json, collections, re, openpyxl
D = sys.argv[1]
def sheet(f, i):
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    for r in wb.worksheets[i].iter_rows(values_only=True):
        yield tuple("" if v is None else str(v) for v in r)
h = lambda s: s[1:] if s.startswith('#') else s
# names / values (BC)
NAME, VAL = {}, collections.defaultdict(dict)
for r in sheet(D+'/sql/r4.xlsx', 0):
    if r[0]=='ATRIBUT': NAME[r[1]] = r[2].strip()
    elif r[0]=='VRIJEDNOST': VAL[r[1]][h(r[2])] = r[3].strip()
# key decodes from BC Attribute Value-TQBC (global per attribute), fixes for keys that BC maps to another table
import os as _os
if _os.path.exists(D+'/sql/r20.xlsx'):
    for r in sheet(D+'/sql/r20.xlsx', 1):
        if r[0]=='OPCIJA' and r[4] and r[2] in ('9201','8973','8971','437','4120','1275','1487','1488'): VAL[r[2]][h(r[3])] = r[4].strip()
VAL['8993'] = {'3': 'Ojačani (XL/RF)'}
VAL['9212'] = {'1': 'TL', '2': 'TT', '3': 'TL/TT'}
VAL['9207'] = {}
VAL['8973'].update({'1':'Oldtimer','2':'Kamper','3':'Teški teren','4':'Svi tereni (AT)','5':'Blato (MT)','9':'Kiša','10':'Gradski promet','11':'Gradilište','13':'Autocesta (daljinski promet)','14':'Mješovita primjena','16':'Lagani teren (on/off)','17':'Regionalni promet'})
BOOLK = {'8997','9195','9203','9204','9206','9802'}
# category names
CATN = {}
for r in sheet(D+'/sql/disc.xlsx', 0):
    if r[0]=='KATEGORIJA': CATN.setdefault(r[2], r[3].strip())
# BC stats -> group per kat
GRP, BCSTAT = {}, {}
import os
EXS = [D+'/sql/'+f for f in ('r15.xlsx','r16.xlsx','r18.xlsx') if os.path.exists(D+'/sql/'+f)]
EX = None
def exs(i):
    out = []
    for f in EXS: out += list(sheet(f, i))
    return out
for r in list(sheet(D+'/sql/r3.xlsx', 0)) + exs(0):
    if r[0]=='STAT_ATR' and r[3] and r[2] not in NAME: NAME[r[2]] = r[3].strip()
    if r[0]=='STAT_KAT':
        GRP[r[1]] = r[2]
        try: BCSTAT[r[1]] = dict(n=int(r[3]), cls=int(r[4]), empty=int(r[5]), noise=int(r[6]))
        except ValueError: BCSTAT[r[1]] = dict(n=int(r[3]), cls=0, empty=int(r[5]), noise=int(r[6]))
# TCD crit meta
TMETA = {}
for i in (0, 2, 9):
    for r in (sheet(D+'/sql/r6.xlsx', i) if i < 9 else exs(2)):
        if r[0]=='STAT_KRIT': TMETA[r[2]] = dict(en=r[3], t=r[4])
TSTAT = {}
for i in (0, 2, 9):
    for r in (sheet(D+'/sql/r6.xlsx', i) if i < 9 else exs(2)):
        if r[0]=='STAT_KAT':
            def _i(v):
                try: return int(v)
                except ValueError: return 0
            TSTAT[r[1]] = dict(n=_i(r[2]), linked=_i(r[3]), krit=_i(r[4]), dod=_i(r[5]))
def parse(s, bc=False):
    s = h(s); out = {}
    if not s: return out
    for p in s.split(' || '):
        if '=' not in p: continue
        k, v = p.split('=', 1); k = k.strip(); v = v.strip()
        d = ''
        if bc and '~' in v: v, d = v.split('~', 1)
        if v in ('', '0') and not d: 
            if k not in ('4364',): continue
        if k in out and v and v not in out[k][0].split('\x1f'): out[k] = (out[k][0] + '\x1f' + v, out[k][1])
        else: out.setdefault(k, (v, d))
    return out
TCD, ADD = {}, {}
for i in (1, 3, 9):
    for r in (sheet(D+'/sql/r6.xlsx', i) if i < 9 else exs(3)):
        if r[0]!='ARTIKL_TCD': continue
        s = h(r[1]); TCD[s] = parse(r[4]); ADD[s] = parse(r[5])
if _os.path.exists(D+'/sql/r11.xlsx'):
    for r in sheet(D+'/sql/r11.xlsx', 1):
        if r[0]=='TCD': TCD.setdefault(h(r[1]), parse(r[4]))
SKIP = {'500011','500014','500001'}
POL = {'0':'0 – plus desno (D+)','1':'1 – plus lijevo (L+)'}
def num(v):
    try:
        f = float(v.replace(',', '.'))
        return ('%g' % f)
    except: return v
def decode(k, v, d=''):
    if '\x1f' in v: return ' / '.join(x for x in (decode(k, y) for y in v.split('\x1f')) if x)
    if k in BOOLK and v == '1': return 'Da'
    if k=='4364' and v in POL: return POL[v]
    m = VAL.get(k)
    if m and v in m and m[v] and m[v]!=v: return m[v]
    if d and d!=v: return d
    if TMETA.get(k,{}).get('t')=='N' or k in ('423','203','68','64','209','6'): return num(v) if '/' not in v else v
    return v
def label(k):
    n = NAME.get(k) or TMETA.get(k,{}).get('en') or ('Atribut '+k)
    return n

# ---------- CM / MDM worklists (proposals + confirmations) ----------
def xrows(f, sh):
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    return [tuple("" if v is None else str(v).strip() for v in r) for r in wb[sh].iter_rows(values_only=True)][1:]
CMP = collections.defaultdict(dict)   # sku -> k -> (value, confirmed)
OVR = collections.defaultdict(dict)   # sku -> k -> value (substitute-link corrections)
OILMAP = {'Količina [L]':'423','Viskoznost SAE':'2467','Zadovoljava normu':'1073','Odobrenje proizvođača vozila':'1161',
          'Viskoznost ISO VG':'2476','Pakiranje':'677','API':'2455','ACEA':'2454','Vrsta ulja':'1136'}
def put(sku, k, v, ok):
    v = v.strip()
    if not v or v in ('—','-'): return
    cur = CMP[sku].get(k)
    if cur is None or (ok and not cur[1]): CMP[sku][k] = (v, ok)
for sh in ('1. Brza potvrda', '2. Provjeri'):
    for r in xrows(D+'/cm/ulja.xlsx', sh):
        k = OILMAP.get(r[2]); 
        if not k: continue
        ok = r[6].upper() == 'DA' or (r[6].upper() == 'NE' and r[7] != '')
        val = r[7] if r[6].upper() == 'NE' and r[7] else r[4]
        if k == '423': val = val.replace(',', '.')
        put(r[0], k, val, ok)
for r in xrows(D+'/cm/akum.xlsx', 'CM – potvrda'):
    m = re.search(r'\((\d+)\)\s*$', r[4]); 
    if not m: continue
    k = m.group(1); k = '975T' if k == '975' else k
    conf = r[7].upper()
    ok = conf.startswith('POTVR') or (conf.startswith('ISPRAV') and r[8] != '')
    val = r[8] if conf.startswith('ISPRAV') and r[8] else r[5]
    if k == '975T' and val.lower().startswith('standard'): val = 'Standardni'
    put(r[0], k, val, ok)
for r in xrows(D+'/cm/akum.xlsx', 'CM – zamjenska veza'):
    for k, iname, ibc, itoc in (('68',4,5,10), ('64',6,7,11), ('209',8,9,None)):
        v = (r[itoc] if itoc is not None and r[itoc] else '') or r[iname]
        if v and v != r[ibc]: OVR[r[0]][k] = v
METL = {r[1]: r[3] for r in xrows(D+'/cm/metlice.xlsx', 'Sifrarnik 2338')}
for r in xrows(D+'/cm/metlice.xlsx', 'CM-MDM worklista'):
    ok = r[22].upper().startswith(('DA', 'POTVR'))
    if r[17] not in ('VISOKA', 'SREDNJA') and not ok: continue
    if r[10]: put(r[0], '203', r[10], ok)
    if r[13]: put(r[0], '2338', VAL.get('2338', {}).get(r[13]) or METL.get(r[13]) or r[14], ok)
NAME['975T'] = 'Tehnologija akumulatora'
items = []
# r21 = uni_sve_bc.sql (svi univerzalni artikli, i bez zalihe); gume (1950-2080) idu kroz buildproto
R21 = [r for r in (sheet(D+'/sql/r21.xlsx', 1) if os.path.exists(D+'/sql/r21.xlsx') else []) if r[0]=='ARTIKL' and not (r[3].isdigit() and 1950 <= int(r[3]) <= 2080)]
seen = set()
for r in list(sheet(D+'/sql/r3.xlsx', 1)) + exs(1) + R21:
    if r[0]!='ARTIKL': continue
    s = h(r[1]); kat = r[3]
    if s in seen: continue
    seen.add(s)
    bc = parse(r[12], True)
    attrs, src = {}, set()
    cmc = {k: (v, '') for k, (v, ok) in CMP.get(s, {}).items() if ok}
    cmp_ = {k: (v, '') for k, (v, ok) in CMP.get(s, {}).items() if not ok}
    ovr = {k: (v, '') for k, v in OVR.get(s, {}).items()}
    cmset = []
    for srcname, dct in (('CM potvrđeno', cmc), ('Ispravak zamjenske veze', ovr), ('TecDoc', TCD.get(s, {})), ('Dodatni atributi', ADD.get(s, {})), ('BC', bc), ('Prijedlog CM (nepotvrđen)', cmp_)):
        for k, (v, d) in dct.items():
            if k in SKIP or k in attrs: continue
            val = decode(k, v, d)
            if not val: continue
            attrs[k] = val; src.add(srcname)
            if srcname == 'Prijedlog CM (nepotvrđen)': cmset.append(k)
    items.append(dict(sku=s, name=h(r[2]).strip(), opis=bc.get('500011', ('', ''))[0].strip(), kat=kat, div=r[4], brand=r[5].strip(), ean=h(r[6]).strip(),
        web=r[8], tdlink=1 if (r[9] not in ('','0') and h(r[10])) else 0, attrs=attrs,
        src=sorted(src), bcset=sorted(k for k in bc if k not in SKIP),
        tcdset=sorted(k for k in TCD.get(s,{}) if k not in SKIP), addset=sorted(k for k in ADD.get(s,{}) if k not in SKIP), cmset=sorted(cmset)))
labels = {k: label(k) for it in items for k in it['attrs']}
# tyres: TCD attrs for tyres (real sku) for enrichment
tyre = {s: {k: decode(k, v) for k,(v,_) in {**ADD.get(s,{}), **TCD.get(s,{})}.items()} for s in TCD if True}
names = {k: label(k) for k in set(NAME) | set(TMETA)}
json.dump(dict(names=names, items=items, labels=labels, catn=CATN, grp=GRP, bcstat=BCSTAT, tstat=TSTAT, tmeta=TMETA), open(D+'/build/data.json','w'), ensure_ascii=False)
tk = {s: v for s, v in tyre.items()}
json.dump(tk, open(D+'/build/tcd_all.json','w'), ensure_ascii=False)
print(len(items), 'items;', len(labels), 'attr labels;', sum(1 for i in items if i['attrs']), 'with attrs')
c = collections.Counter(x for i in items for x in i['src']); print(c)
