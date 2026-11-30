import sys, csv, io, re, json, collections, openpyxl
D = sys.argv[1]
wb = openpyxl.load_workbook(D+'/img/popis.xlsx', read_only=True, data_only=True)
lines = [r[0] for r in wb.worksheets[0].iter_rows(values_only=True) if r and r[0]]
rows = list(csv.reader(io.StringIO('\n'.join(lines))))[1:]
IMGEXT = ('.jpg','.jpeg','.png','.jfif','.webp','.gif')
PIC = collections.defaultdict(list); PATH = {}
def order(fn):
    b = fn.rsplit('.',1)[0]
    if b.upper().endswith('EPREL'): return 9
    m = re.search(r'(?:_|\()0*(\d+)\)?$', b); return int(m.group(1)) if m else 0
for r in rows:
    if len(r) < 3: continue
    fn = r[0].strip()
    if not fn.lower().endswith(IMGEXT): continue
    base = fn.rsplit('.',1)[0]
    b = re.sub(r'\s*\(\d+\)$', '', base)
    b = re.sub(r'(_\d+|EPREL)$', '', b, flags=re.I)
    skus = [s.strip() for s in b.split(',')]
    if not all(re.fullmatch(r'\d{1,7}', s) for s in skus): continue
    PATH.setdefault(fn, r[2])
    for s in skus:
        if fn not in PIC[s]: PIC[s].append(fn)
for s in PIC: PIC[s].sort(key=lambda f: (order(f), f))
json.dump(dict(PIC), open(D+'/build/pics.json','w'))
json.dump(PATH, open(D+'/build/picpath.json','w'))
d = json.load(open(D+'/build/data.json'))
grp = d['grp']; c = collections.Counter(); n = collections.Counter()
for i in d['items']:
    g = grp[i['kat']]; n[g] += 1
    if i['sku'] in PIC: c[g] += 1
import openpyxl as ox
tw = ox.load_workbook(D+'/sql/r7.xlsx', read_only=True, data_only=True)
ty = [str(r[1])[1:] for r in tw.worksheets[1].iter_rows(values_only=True) if r[0]=='ARTIKL']
n['Gume'] = len(ty); c['Gume'] = sum(1 for s in ty if s in PIC)
print('files', len(PATH), 'skus with pics', len(PIC))
for g in n: print(g, n[g], c[g], f"{100*c[g]//n[g]}%")
need = set(i['sku'] for i in d['items']) | set(ty)
files = sorted({f for s in need for f in PIC.get(s, [])})
print('files to copy', len(files))
open(D+'/build/slike_za_kopiranje.txt','w').write('\n'.join(PATH[f] for f in files)+'\n')
