import sys, json, collections, re
D = sys.argv[1]
d = json.load(open(D+'/build/data.json'))
items, labels, catn, grp, tstat = d['items'], d['labels'], d['catn'], d['grp'], d['tstat']
GN = {'Akumulatori':'Akumulatori','Ulja':'Ulja i maziva','Tekucine':'Tekućine','Brisaci':'Brisači','Alati':'Alati','Servis':'Servisna oprema','Kemija':'Kemija i njega','Dodatna':'Dodatna oprema','Potrosni':'Potrošni materijal','Zarulje':'Žarulje','Zastitna':'Zaštitna oprema','Industrija':'Industrija i ležajevi'}
def nice(s):
    s = s.strip().lower(); return s[:1].upper()+s[1:]
fac = {}
import importlib.util
src = open(D+'/tools/buildproto.py').read()
FAC = None
# reuse facet choice by re-running the facet section
ns = {'json':json,'collections':collections,'re':re,'items':items,'labels':labels}
sec = src.split('# ---------- facets ----------')[1].split('# ---------- tree ----------')[0]
exec(sec, ns); FAC, bykat = ns['FAC'], ns['bykat']
import openpyxl as _ox, os as _os
STK = {}
for r in _ox.load_workbook(D+'/sql/r21.xlsx', read_only=True).worksheets[1].iter_rows(values_only=True):
    if r[0] == 'ARTIKL':
        v = str(r[13]); STK[str(r[1]).lstrip('#')] = 11 if v == '>10' else int(float(v or 0))
R21T = [tuple('' if v is None else str(v) for v in r) for r in _ox.load_workbook(D+'/sql/r21.xlsx', read_only=True).worksheets[1].iter_rows(values_only=True) if r[0] == 'ARTIKL' and str(r[3]).isdigit() and 1950 <= int(str(r[3])) <= 2080]
# ---------- tyres & rims (BC r7/r10, TCD r6 sheet 3 / r11) ----------
import openpyxl
def rows(f, i):
    for r in openpyxl.load_workbook(f, read_only=True).worksheets[i].iter_rows(values_only=True):
        yield tuple('' if v is None else str(v) for v in r)
h = lambda x: x[1:] if x.startswith('#') else x
def keys(sv, bc=False):
    out = set()
    for p_ in h(sv).split(' || '):
        if '=' not in p_: continue
        k_, v_ = p_.split('=', 1); v_ = v_.split('~', 1)[0].strip() if bc else v_.strip()
        if v_ and v_ not in ('0', 'None'): out.add(k_.strip())
    return out
SKIPK = {'500011', '500014', '500001', '9815'}
TBC, TL, TK = {}, {}, {}
for r in [r for f, i in ((D+'/sql/r7.xlsx', 1), (D+'/sql/r10.xlsx', 2)) for r in rows(f, i)] + R21T:
        if r[0] != 'ARTIKL': continue
        s_ = h(r[1]); TK[s_] = r[3]; TBC[s_] = keys(r[12], True) - SKIPK
        TL[s_] = 1 if (r[9] not in ('', '0') and h(r[10]).strip()) else 0
TTC, TAD = {}, {}
for r in rows(D+'/sql/r6.xlsx', 3):
    if r[0] == 'ARTIKL_TCD': TTC[h(r[1])] = keys(r[4]) - SKIPK; TAD[h(r[1])] = keys(r[5]) - SKIPK
for r in rows(D+'/sql/r11.xlsx', 1):
    if r[0] == 'TCD': TTC.setdefault(h(r[1]), keys(r[4]) - SKIPK)
TCATN = {'1950': 'Gume za osobna vozila', '1970': 'Gume za terenska (4x4) i SUV vozila', '1980': 'Gume za kombi vozila', '1960': 'Felge za osobna vozila',
         '1990': 'Gospodarska vozila – gume i felge', '2000': 'Gume za motocikle i skutere', '2010': 'Ostale gume, zračnice i štitnici', '2070': 'Gume za industriju', '2080': 'Gume za agro'}
TYF = [('Širina', {'1428', '9075'}), ('Omjer širina/visina', {'1429', '9076'}), ('Promjer', {'75', '9077'}), ('Indeks nosivosti', {'1431', '9079'}),
       ('Indeks brzine', {'1432', '9078'}), ('Sezona / vrsta gume', {'1427'}), ('EU: potrošnja goriva', {'1604'}), ('EU: prianjanje na mokrom', {'1605'}),
       ('EU: buka', {'1606'}), ('M+S', {'9203'}), ('3PMSF', {'9204'}), ('Pozicija osovine', {'9201'}), ('Primjena', {'8973'})]
RIMF = [('Vrsta felge', {'9808'}), ('Promjer', {'9809', '75'}), ('Raspored rupa (PCD)', {'9810', '560'}), ('Širina felge', {'9811', '74'}), ('ET', {'9812', '73'}), ('Središnja rupa', {'9813', '9054'})]
ALLITEMS = items
def build(keep):
  items = [i for i in ALLITEMS if keep(i['sku'])]
  bykat = collections.defaultdict(list)
  for i in items: bykat[i['kat']].append(i)
  cats = []
  for kat in sorted(bykat, key=int):
      its = bykat[kat]; n = len(its)
      pct = lambda c: round(100*c/n, 1)
      row = dict(kat=kat, name=nice(catn.get(kat, kat)), grp=GN[grp[kat]], n=n,
          linked=pct(sum(i['tdlink'] for i in its)),
          bc=pct(sum(1 for i in its if i['bcset'])), tcd=pct(sum(1 for i in its if i['tcdset'])),
          add=pct(sum(1 for i in its if i['addset'])), any=pct(sum(1 for i in its if i['attrs'])),
          facets=[])
      for f in FAC.get(kat, []):
          k = f['k'][1:]
          row['facets'].append(dict(l=f['l'], k=k,
              bc=pct(sum(1 for i in its if k in i['bcset'])), tcd=pct(sum(1 for i in its if k in i['tcdset'])),
              add=pct(sum(1 for i in its if k in i['addset'])), cm=pct(sum(1 for i in its if k in i['cmset'])), all=pct(sum(1 for i in its if k in i['attrs']))))
      cats.append(row)
  tyre_items = []; _ti = 0
  for kat in ['1950', '1970', '1980', '1990', '2000', '2080', '2070', '2010', '1960']:
      sk = [s_ for s_, k_ in TK.items() if k_ == kat and keep(s_)]
      if not sk: continue
      n = len(sk); pct = lambda c: round(100*c/n, 1)
      B = lambda s_: TBC.get(s_, set()); T = lambda s_: TTC.get(s_, set()); A = lambda s_: TAD.get(s_, set())
      row = dict(kat=kat, name=TCATN[kat], grp='Gume i felge', n=n, linked=pct(sum(TL[s_] for s_ in sk)),
                 bc=pct(sum(1 for s_ in sk if B(s_))), tcd=pct(sum(1 for s_ in sk if T(s_))), add=pct(sum(1 for s_ in sk if A(s_))),
                 any=pct(sum(1 for s_ in sk if B(s_) or T(s_) or A(s_))), facets=[])
      for lab, ks in (RIMF if kat == '1960' else TYF):
          al = pct(sum(1 for s_ in sk if (B(s_) | T(s_) | A(s_)) & ks))
          if al < 1: continue
          row['facets'].append(dict(l=lab, k='/'.join(sorted(ks)), bc=pct(sum(1 for s_ in sk if B(s_) & ks)), tcd=pct(sum(1 for s_ in sk if T(s_) & ks)),
                                    add=pct(sum(1 for s_ in sk if A(s_) & ks)), cm=0, all=al))
      cats.insert(_ti, row); _ti += 1; tyre_items += sk
  print('tyres', len(tyre_items))
  groups = collections.OrderedDict()
  for c in cats:
      g = groups.setdefault(c['grp'], dict(grp=c['grp'], n=0, bc=0, tcd=0, add=0, any=0, linked=0))
      g['n'] += c['n']
      for k in ('bc','tcd','add','any','linked'): g[k] += c[k]*c['n']/100
  for g in groups.values():
      for k in ('bc','tcd','add','any','linked'): g[k] = round(100*g[k]/g['n'], 1)
  NT = len(items) + len(tyre_items)
  tot = dict(n=NT, any=round(100*(sum(1 for i in items if i['attrs']) + sum(1 for s_ in tyre_items if TBC.get(s_) or TTC.get(s_) or TAD.get(s_)))/NT,1),
             bc=round(100*(sum(1 for i in items if i['bcset']) + sum(1 for s_ in tyre_items if TBC.get(s_)))/NT,1),
             tcd=round(100*(sum(1 for i in items if i['tcdset']) + sum(1 for s_ in tyre_items if TTC.get(s_)))/NT,1),
             facetless=sum(1 for c in cats if not c['facets']))
  GORD = ['Gume i felge','Akumulatori','Ulja i maziva','Tekućine','Brisači','Alati','Servisna oprema','Kemija i njega','Dodatna oprema','Žarulje','Potrošni materijal','Zaštitna oprema','Industrija i ležajevi']
  return dict(cats=cats, groups=sorted(groups.values(), key=lambda g: GORD.index(g['grp']) if g['grp'] in GORD else 99), tot=tot)
GORD = ['Gume i felge','Akumulatori','Ulja i maziva','Tekućine','Brisači','Alati','Servisna oprema','Kemija i njega','Dodatna oprema','Žarulje','Potrošni materijal','Zaštitna oprema','Industrija i ležajevi']
DATA = dict(sa=build(lambda s_: STK.get(s_, 1) > 0), bez=build(lambda s_: STK.get(s_, 1) <= 0), sve=build(lambda s_: True))
html = open(D+'/tools/dash2_template.html', encoding='utf-8').read().replace('/*DATA*/null', json.dumps(DATA, ensure_ascii=False))
open(D+'/build/atributi2.html', 'w', encoding='utf-8').write(html)
print({m: (DATA[m]['tot']['n'], DATA[m]['tot']['any']) for m in DATA})
