# Artikli bez zalihe: šifrirani chunkovi po grupama, učitavanje na filter "Dostupnost: Nema na zalihi"
def apply(out):
    def rep(a, b, n=1):
        nonlocal out
        assert out.count(a) == n, (out.count(a), a[:70])
        out = out.replace(a, b)
    js = r'''
var NZV="Nema na zalihi",NZL={};
function b64u8(s){var b=atob(s),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u;}
function loadNZ(g){
  if(NZL[g])return NZL[g];var f=NZF[g];if(!f)return Promise.resolve();
  if(!window.crypto||!crypto.subtle||typeof DecompressionStream==="undefined")return Promise.reject(new Error("old"));
  NZL[g]=fetch(f.f,{cache:"force-cache"}).then(function(r){if(!r.ok)throw new Error("http "+r.status);return r.arrayBuffer();})
   .then(function(buf){var u=new Uint8Array(buf);return crypto.subtle.importKey("raw",b64u8(NZK),"AES-GCM",false,["decrypt"]).then(function(k){return crypto.subtle.decrypt({name:"AES-GCM",iv:u.slice(0,12)},k,u.slice(12));});})
   .then(function(gz){return new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream("gzip"))).text();})
   .then(function(t){var d=JSON.parse(t),off=AV.length,i;for(i=0;i<d.av.length;i++)AV.push(d.av[i]);
     d.rows.forEach(function(r){for(var j=1;j<r[12].length;j+=2)r[12][j]+=off;var o=mkRow(r);o.nz=true;o.avl=[[0,"na zalihi"]];o._av=[NZV];I.push(o);});
     d.gume.forEach(function(o){for(var j=1;j<(o.dp||[]).length;j+=2)o.dp[j]+=off;o.br=0;o.hub=0;o.cen=0;o.real=true;o.nz=true;pics(o);o.avl=[[0,"na zalihi"]];o._av=[NZV];I.push(o);});
     f.ok=true;})
   ["catch"](function(e){delete NZL[g];throw e;});
  return NZL[g];}
function nzWait(g){var f=NZF[g];
  $("main").innerHTML='<div class="panel empty nzload" role="status"><span class="spin" aria-hidden="true"></span><b>Učitavam artikle bez zalihe…</b><span class="meta">'+(f?f.n:0)+' artikala u grupi, učitava se samo prvi put.</span></div>';
  loadNZ(g).then(function(){render();},function(e){S.sel._av=(S.sel._av||[]).filter(function(v){return v!==NZV;});render();toast(e&&e.message==="old"?"Preglednik ne podržava učitavanje, ažurirajte ga.":"Učitavanje artikala bez zalihe nije uspjelo.");});}
'''
    rep('function countSub(id){return I.filter(function(x){return x.sub===id;}).length;}',
        'function countSub(id){return I.filter(function(x){return x.sub===id&&!x.nz;}).length;}' + js)
    rep('var allSub=I.filter(function(x){return x.sub===sub;}),all=allSub;',
        'var nzOn=(S.sel._av||[]).indexOf(NZV)>-1,nzG=SUB2G[sub],nzN=NZC[sub]||0;if(nzOn&&nzG&&NZF[nzG]&&!NZF[nzG].ok){nzWait(nzG);return;}'
        'var allSub=I.filter(function(x){return x.sub===sub&&(!x.nz||nzOn);}),all=allSub;')
    rep("""    h+='<div class="panel empty"><b>U ovoj kategoriji nema artikala sa zalihom.</b></div>';""",
        """    h+='<div class="panel empty"><b>U ovoj kategoriji nema artikala sa zalihom.</b>'+(nzN?'<button type="button" class="nzbtn" data-nzon>Prikaži artikle bez zalihe ('+nzN+')</button>':'')+'</div>';""")
    rep("""    base.forEach(function(x){vals(x,f).forEach(function(v){cnt[v]++;});});""",
        """    base.forEach(function(x){vals(x,f).forEach(function(v){cnt[v]++;});});
    if(f.k==="_av"&&!nzOn&&nzN){cnt[NZV]=(NZF[nzG]&&NZF[nzG].ok)?I.filter(function(x){return x.sub===sub&&x.nz&&matches(x,fs,f)&&(!dq||x.dk.indexOf(dq)===0);}).length:nzN;}""")
    # click: button in empty panel
    rep('document.addEventListener("click",function(e){var bb=',
        'document.addEventListener("click",function(e){if(e.target.closest("[data-nzon]")){S.sel._av=[NZV];render();return;}var bb=')
    rep('''function av(n,l){return '<div><b class="'+(n?"":"z")+'">'+(n>10?"&gt;10":n)+'</b> <span class="meta">'+l+'</span></div>';}''',
        '''function av(n,l){if(!n&&l==="na zalihi")return '<div><b class="z">Nema na zalihi</b>'+(x.nz?'<div class="meta">dostupnost provjerava BC</div>':'')+'</div>';return '<div><b class="'+(n?"":"z")+'">'+(n>10?"&gt;10":n)+'</b> <span class="meta">'+l+'</span></div>';}''')
    rep('''<span>'+(q>10?'&gt;10':q)+' <span class="meta">na zalihi</span></span>''',
        '''<span>'+(q?(q>10?'&gt;10':q)+' <span class="meta">na zalihi</span>':'<b class="z">Nema na zalihi</b>')+'</span>''')
    # search: offer loading stockless items
    rep('''var h='<div><div class="crumb"><button data-home>Univerzalni artikli</button> › Pretraga</div>''',
        '''var nzAll=Object.keys(NZF).every(function(g){return NZF[g].ok;}),nzTot=Object.keys(NZF).reduce(function(a,g){return a+(NZF[g].ok?0:NZF[g].n);},0);
  var h='<div><div class="crumb"><button data-home>Univerzalni artikli</button> › Pretraga</div>''')
    rep('document.addEventListener("click",function(e){if(e.target.closest("[data-nzon]"))',
        'document.addEventListener("click",function(e){if(e.target.closest("[data-nzall]")){var gs=Object.keys(NZF).filter(function(g){return !NZF[g].ok;});$("main").innerHTML=\'<div class="panel empty nzload" role="status"><span class="spin" aria-hidden="true"></span><b>Učitavam artikle bez zalihe…</b></div>\';Promise.all(gs.map(loadNZ)).then(render,function(){render();toast("Učitavanje artikala bez zalihe nije uspjelo.");});return;}if(e.target.closest("[data-nzon]"))')
    rep('''+res.length+' artikala u univerzalnom asortimanu.</p></div>';''',
        '''+res.length+' artikala u univerzalnom asortimanu.'+(nzAll?'':' Pretražuju se artikli sa zalihom. <button type="button" class="lnk" data-nzall>Uključi i '+nzTot+' artikala bez zalihe</button>')+'</p></div>';''')
    # Dostupnost: uvijek prikaži i kad postoji samo jedna opcija (Dostupno ili Nema na zalihi)
    rep('if(keys.length<2&&!(S.sel[f.k]||[]).length)return;', 'if(keys.length<2&&!(S.sel[f.k]||[]).length&&f.k!=="_av")return;')
    css = ('.nzbtn{display:block;margin:14px auto 0;background:var(--brand);color:#fff;border:0;border-radius:22px;padding:11px 22px;font-weight:700;cursor:pointer}'
           '.nzload{display:flex;flex-direction:column;align-items:center;gap:8px}.spin{width:28px;height:28px;border:3px solid var(--line);border-top-color:var(--brand);border-radius:50%;animation:nzs 0.8s linear infinite}@keyframes nzs{to{transform:rotate(360deg)}}'
           '@media (prefers-reduced-motion:reduce){.spin{animation:none}}')
    k = out.index('</style>'); out = out[:k] + css + out[k:]
    return out
