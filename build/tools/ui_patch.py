# UI patches applied to final HTML string `out` (imported by buildproto)
import re
def apply(out, J):
    def rep(a, b):
        assert out.count(a) == 1, (a[:60], out.count(a))
        return out.replace(a, b)
    # 1) keep scroll position on re-render; focus without scrolling
    out = rep("function render(){\n  renderTree();", "function render(){\n  var _y=window.scrollY,_m=$(\"main\"),_k=S.view+\"|\"+S.sub;_m.style.minHeight=(render._k===_k&&_y>0)?_m.offsetHeight+\"px\":\"\";render._k=_k;renderTree();")
    out = rep("  renderCart();\n}\n", "  renderCart();\n  window.scrollTo(0,_y);\n}\n")
    out = rep("if(el)el.focus();return;}", "if(el)el.focus({preventScroll:true});return;}")
    out = out.replace('render();$("sort").focus();return;', 'render();$("sort").focus({preventScroll:true});return;')
    # 2) sidebar: icons, separators, clearer active state
    out = rep('<button class="cat" data-cat="\'+c.id+\'" aria-expanded="\'+ex+\'"><span>',
              '<button class="cat" data-cat="\'+c.id+\'" aria-expanded="\'+ex+\'">\'+(CATIMG[c.id]?\'<img class="ci" alt="" src="\'+LOCAL[CATIMG[c.id]]+\'">\':\'<span class="ci" aria-hidden="true"></span>\')+\'<span class="cn">')
    css = ('#tree>li{border-bottom:1px solid var(--line)}#tree>li:last-child{border-bottom:0}'
           '.tree .cat{font-size:14.5px;min-height:50px;gap:10px;padding:8px 10px}'
           '.tree .cat .cn{flex:1}'
           '.tree .ci{width:32px;height:32px;flex:0 0 32px;border-radius:6px;object-fit:contain;background:#fff;border:1px solid var(--line);padding:2px}'
           'span.ci{background:var(--surface-2)}'
           '.tree .cat[aria-expanded="true"]{background:var(--brand-soft);color:var(--brand-deep)}'
           '.tree .subs{margin:4px 0 10px 26px;padding:2px 0 2px 8px;border-left:2px solid var(--brand)}'
           '.tree .sub[aria-current="true"]{box-shadow:inset 3px 0 0 var(--brand)}')
    out = rep('.tree .n{color:var(--muted);font-size:12px;font-weight:400}', '.tree .n{color:var(--muted);font-size:12px;font-weight:400}\n' + css)
    # 3) search: normalise 5W-30 / 5w 30, volume tokens (5l, 5 l), all attribute values
    i = out.index('var q=S.q.toLowerCase().trim(),terms=q.split(/\\s+/);')
    j = out.index('return terms.every(function(t){return hay.indexOf(t)>-1;});});', i) + len('return terms.every(function(t){return hay.indexOf(t)>-1;});});')
    out = out[:i] + ('var q=nrm(S.q).replace(/(\\d+(?:[.,]\\d+)?)\\s+(l|lit|litra|litre|lit\\.)(?=\\s|$)/g,"$1l").trim(),terms=q.split(/\\s+/).filter(Boolean);\n'
        '  var res=I.filter(function(x){var hay=hayOf(x);return terms.every(function(t){var m=t.match(/^(\\d+(?:[.,]\\d+)?)(l|lit|litra|litre|lit\\.)$/);'
        'if(m)return !!vols(x)[parseFloat(m[1].replace(",","."))];if(hay.indexOf(t)>-1)return true;var u=t.match(/^(\\d+(?:[.,]\\d+)?)(v|w|a|ah|mm|kg)$/);return !!u&&(hay.indexOf(" "+u[1]+" "+u[2]+" ")>-1||hay.indexOf(" "+u[1]+" "+u[2]+"\\u00a0")>-1);});});') + out[j:]
    helpers = ('function nrm(s){return String(s).toLowerCase().replace(/(\\d+)\\s*w\\s*-?\\s*(\\d+)/g,"$1w$2").replace(/[–]/g,"-");}\n'
        'function hayOf(x){if(x._hay)return x._hay;var p=[x.name,x.sku,x.brand,x.ean||"",(x.show||[]).join(" "),SUBNAME[x.sub]||""];'
        'for(var k in x)if(/^a\\d/.test(k))p.push(x[k]);x._hay=" "+nrm(p.join(" "))+" ";return x._hay;}\n'
        'function vols(x){if(x._vol)return x._vol;var v={},m,re=/(\\d+(?:[.,]\\d+)?)\\s*(?:\\/\\s*1(?!\\d)|l(?![a-z])|lit)/gi;'
        'while((m=re.exec(x.name)))v[parseFloat(m[1].replace(",","."))]=1;'
        'VOLK.forEach(function(k){var a=x["a"+k[0]];if(a!=null){var f=parseFloat(String(a).replace(",","."));if(!isNaN(f))v[f*k[1]]=1;}});x._vol=v;return v;}\n')
    out = rep('function renderSearch(){', helpers + 'function renderSearch(){')
    # 4) quick-link tyre dimensions (right side of the dimension bar)
    out = rep("Upišite dimenziju za brzi odabir</span>')+'</section>';",
              "Upišite dimenziju za brzi odabir</span>')+((QDIM[sub]||[]).length?'<div class=\"qdim\" role=\"group\" aria-label=\"Najčešće dimenzije\">'+QDIM[sub].map(function(d){var v=d.replace(/\\D/g,\"\");return '<button class=\"qd\" data-qdim=\"'+esc(d)+'\" aria-pressed=\"'+(dq===v)+'\">'+esc(d)+'</button>';}).join(\"\")+'</div>':'')+'</section>';")
    out = rep('if(t.dataset.sez){', 'if(t.dataset.qdim){var nv=t.dataset.qdim;S.dim=(S.dim||"").replace(/\\D/g,"")===nv.replace(/\\D/g,"")?"":nv;S.lim=50;render();return;}\n  if(t.dataset.sez){')
    out = rep('.dimbar{display:flex;flex-wrap:wrap;gap:12px;align-items:center}',
              '.dimbar{display:flex;flex-wrap:wrap;gap:12px;align-items:center}'
              '.qdim{margin-left:auto;display:grid;grid-template-columns:repeat(2,auto);gap:6px;padding-left:16px;border-left:1px solid var(--line)}'
              '.qd{border:1px solid var(--text-2);background:var(--surface);color:var(--text);border-radius:4px;padding:5px 9px;font-size:14px;cursor:pointer;font-variant-numeric:tabular-nums;white-space:nowrap}'
              '.qd:hover{border-color:var(--brand);color:var(--brand)}.qd[aria-pressed="true"]{background:var(--brand);border-color:var(--brand);color:#fff}'
              '@media (max-width:720px){.qdim{margin-left:0;padding-left:0;border-left:0;grid-template-columns:repeat(3,auto)}}')
    out = rep('var fd=dq.length===7?dq.slice(0,3)+"/"+dq.slice(3,5)+" R"+dq.slice(5):dq;', 'var fd=dq.length===7?dq.slice(0,3)+"/"+dq.slice(3,5)+" R"+dq.slice(5):dq;if(S.dim&&/[\\/r-]/i.test(S.dim))fd=S.dim;')
    # 5) reset dimension when changing section; image facet
    out = rep('function go(view,sub){S.view=view;if(sub){S.sub=sub;S.lim=50;', 'function go(view,sub){S.view=view;if(sub){if(sub!==S.sub)S.dim="";S.sub=sub;S.lim=50;')
    out = rep('out=[av],placed=false;', 'out=[av,{k:"_img",l:"Slika"}],placed=false;')
    out = rep('o.imgs=r;o.thumb=r[0]||null;}', 'o.imgs=r;o.thumb=r[0]||null;o._img=[(PIC[o.sku]||LOCAL[o.sku])?"Sa slikom":"Bez slike"];}')
    # 7) item detail (like TM "Detalji"): click on item name
    out = rep("<td class=\"art\">'+pic+'<div><div class=\"nm\">'+esc(x.name)+'</div>",
              "<td class=\"art\">'+pic+'<div><button class=\"nm nmb\" data-det=\"'+esc(x.sku)+'\">'+esc(x.name)+'</button>")
    out = rep('if(t.id==="lbx"){closeGal();return;}',
              'if(t.id==="lbx"){closeGal();return;}\n  if(t.dataset.det){openDet(t.dataset.det,t);return;}\n  if(t.id==="detx"||t.closest("#detback")){closeDet();return;}')
    js = r"""
var lastDet=null;
function detProps(x){var out=[],seen={};
  if(x.dp){for(var i=0;i<x.dp.length;i+=2){out.push([AKL[x.dp[i]],AV[x.dp[i+1]]]);}}
  else{AK.forEach(function(k,i){var v=x["a"+k];if(v!=null&&!seen[k]){seen[k]=1;out.push([AKL[i],v]);}});}
  return out.filter(function(r){return r[0]&&!/^Atribut \d/.test(r[0]);}).map(function(r){var v=String(r[1]);if(/^-?\d+\.\d+$/.test(v))v=v.replace('.',',');return [r[0],v];});}
function openDet(sku,btn){var x=bySku(sku);if(!x)return;lastDet=btn;
  var bg=$("det");if(!bg){bg=document.createElement("div");bg.id="det";bg.className="detbg";bg.innerHTML='<div class="detbox" role="dialog" aria-modal="true" aria-labelledby="deth"><button id="detx" class="detx" aria-label="Zatvori">×</button><div id="detc"></div><div class="detfoot"><button type="button" id="detback" class="detback"><span aria-hidden="true">‹</span> Natrag na popis</button></div></div>';document.body.appendChild(bg);bg.addEventListener("click",function(e){if(e.target===bg)closeDet();});}
  var p=detProps(x),q=x.br||0,pr=x.net>0?eur(x.net)+' <span class="meta">bez PDV-a · '+eur(x.net*(1+VAT))+' s PDV-om</span>':'Na upit';
  var h='<div class="dethead">'+(x.thumb?'<img src="'+x.thumb+'" alt="">':'<div class="ph" aria-hidden="true">bez slike</div>')+'<div><h2 id="deth">'+esc(x.name)+'</h2><div class="meta">'+esc(x.brand)+' · šifra '+esc(x.sku)+(x.ean?' · EAN '+esc(x.ean):'')+' · '+esc(SUBNAME[x.sub]||"")+'</div>'+
    '<div class="detpq"><b>'+pr+'</b><span>'+(q>10?'&gt;10':q)+' <span class="meta">na zalihi</span></span></div></div></div>';
  h+='<h3>Svojstva</h3>'+(p.length?'<table class="dett"><tbody>'+p.map(function(r){return '<tr><th scope="row">'+esc(r[0])+'</th><td>'+esc(String(r[1]))+'</td></tr>';}).join("")+'</tbody></table>':'<p class="meta">Za ovaj artikl nema strukturiranih svojstava ni u BC-u ni u TecDocu.</p>');
  $("detc").innerHTML=h;var was=bg.classList.contains("on");bg.classList.add("on");bg.scrollTop=0;if(!was)try{history.pushState({det:1},"");}catch(e){}$("detx").focus();}
function closeDet(fromPop){var bg=$("det");if(!bg||!bg.classList.contains("on"))return;if(!fromPop&&history.state&&history.state.det){history.back();return;}bg.classList.remove("on");if(lastDet)lastDet.focus({preventScroll:true});}
window.addEventListener("popstate",function(){closeDet(true);});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&$("det")&&$("det").classList.contains("on"))closeDet();});
"""
    out = rep('function renderSearch(){', js + 'function renderSearch(){')
    css = ('.nmb{background:none;border:0;padding:0;text-align:left;cursor:pointer;font:inherit;color:inherit;font-weight:600}.nmb:hover{color:var(--brand);text-decoration:underline}'
           '.detbg{position:fixed;inset:0;background:rgba(10,15,22,.55);display:none;align-items:flex-start;justify-content:center;z-index:60;padding:40px 16px;overflow:auto}.detbg.on{display:flex}'
           '.detbox{background:var(--surface);color:var(--text);border-radius:10px;max-width:760px;width:100%;padding:22px 24px;position:relative;box-shadow:0 10px 40px rgba(0,0,0,.3)}'
           '.detfoot{margin-top:22px;padding-top:14px;border-top:1px solid var(--line);display:flex;justify-content:flex-end}.detback{background:var(--brand);color:#fff;border:0;border-radius:24px;height:46px;padding:0 24px;font-weight:700;font-size:15px;cursor:pointer}.detback:hover{filter:brightness(1.1)}'
           '.detx{position:absolute;top:10px;right:12px;border:0;background:none;font-size:26px;line-height:1;cursor:pointer;color:var(--muted);width:40px;height:40px}'
           '.dethead{display:flex;gap:16px;align-items:flex-start;padding-right:30px}.dethead img,.dethead .ph{width:110px;height:110px;flex:0 0 110px;object-fit:contain;border:1px solid var(--line);border-radius:8px;background:#fff}'
           '.dethead h2{font-size:20px;margin:0 0 4px}.detpq{display:flex;gap:18px;align-items:baseline;margin-top:10px;flex-wrap:wrap}.detpq b{font-size:18px}'
           '.detbox h3{font-size:15px;margin:20px 0 6px}.dett{width:100%;min-width:0;border-collapse:collapse;font-size:14px}.dett th{text-align:left;font-weight:600;width:45%;padding:8px 10px;border-bottom:1px solid var(--line);color:var(--text-2)}'
           '.dett td{padding:8px 10px;border-bottom:1px solid var(--line)}.dett tr:nth-child(odd){background:var(--surface-2)}'
           '@media (max-width:560px){.dethead{flex-direction:column}.dett th{width:50%}}')
    out = rep('.dimbar{display:flex;', css + '\n.dimbar{display:flex;')
    # 8) mobile: compact header, collapsible categories and filters, card rows, full-screen detail
    out = rep('<h2>Kategorije</h2>', '<h2><button type="button" id="treetog" class="treetog" aria-expanded="false" aria-controls="tree"><span>Kategorije</span><span class="tg" aria-hidden="true">▾</span></button></h2>')
    out = rep('<aside class="facets" aria-label="Filteri"><div class="fh"><h2>Filteri</h2>',
              '<aside class="facets\'+(S.facOpen?\' open\':\'\')+\'" aria-label="Filteri"><div class="fh"><h2><button type="button" class="factog" data-factog aria-expanded="\'+(S.facOpen?\'true\':\'false\')+\'">Filteri\'+(function(){var n=0;for(var k in S.sel)n+=(S.sel[k]||[]).length;return n?\' (\'+n+\')\':\'\';})()+\'<span class="tg" aria-hidden="true">▾</span></button></h2>')
    out = rep('if(t.dataset.det){', 'if(t.id==="treetog"){var tr=document.querySelector(".tree");var o=!tr.classList.contains("open");tr.classList.toggle("open",o);t.setAttribute("aria-expanded",String(o));return;}\n  if(t.hasAttribute("data-factog")){S.facOpen=!S.facOpen;render();return;}\n  if(t.dataset.det){')
    out = rep('function go(view,sub){', 'function go(view,sub){var _tr=document.querySelector(".tree");if(_tr){_tr.classList.remove("open");var _tb=$("treetog");if(_tb)_tb.setAttribute("aria-expanded","false");}S.facOpen=false;')
    css = ('.treetog,.factog{all:unset;display:flex;align-items:center;gap:6px;cursor:default;font:inherit;color:inherit}.treetog .tg,.factog .tg{display:none}.facets .fh .factog{font:inherit;color:inherit;background:none;border:0;padding:0;min-height:0}'
           '@media (max-width:720px){'
           'header.top{position:static}.top .wrap{gap:8px 10px;min-height:0;padding-block:8px}'
           '.top .logo{order:1;min-height:38px;padding:4px 6px}.top .toprow{order:2;margin-left:auto}.top .search{order:3;flex:1 1 100%}'
           '.cartbtn{min-height:38px;padding:8px 12px;font-size:14px}.search input{height:42px;font-size:16px}'
           '.subnav .wrap{flex-wrap:nowrap;overflow-x:auto}.subnav a{padding:9px 12px;white-space:nowrap}'
           '.layout{padding-block:12px 40px;gap:12px}'
           '.tree{padding:4px 8px}.tree h2{margin:0}.treetog,.factog{cursor:pointer;width:100%;justify-content:space-between;min-height:44px;font-size:15px;font-weight:600;color:var(--text)}'
           '.treetog .tg,.factog .tg{display:inline;color:var(--muted);transition:transform .15s}.tree.open .treetog .tg,.facets.open .factog .tg{transform:rotate(180deg)}'
           '.tree:not(.open) #tree{display:none}'
           '.facets .fh .factog{font-size:15px;font-weight:600;color:var(--text);padding:0;background:none;border:0;justify-content:flex-start;gap:8px;min-height:48px}'
           '.facets{padding:4px 14px}.facets .fh{margin:0;align-items:center;gap:12px}.facets .fh h2{flex:1;margin:0;font-size:15px}'
           '.tbl td.art{display:flex;gap:10px;align-items:flex-start}.tbl td.art .ph,.tbl td.art .thumb{flex:0 0 56px;width:56px;height:56px}'
           '.facets:not(.open)>*:not(.fh){display:none}.facets.open{padding-bottom:12px}'
           '.listing{gap:12px}'
           'h1{font-size:22px}.subchips{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px}.subchips .chip{white-space:nowrap}'
           '.tbl table{min-width:0}.tbl thead{display:none}.tbl tbody,.tbl tr{display:block}'
           '.tbl tr{display:grid;grid-template-columns:1fr auto;gap:6px 12px;padding:12px;border-bottom:1px solid var(--line)}'
           '.tbl td{display:block;border:0;padding:0}.tbl td.art,.tbl td.attrs,.tbl td.order{grid-column:1/-1}'
           '.tbl td.attrs{font-size:13px;color:var(--text-2)}.tbl td.price{text-align:right}'
           '.tbl td.order{display:flex;gap:8px}.tbl td.order input{width:72px;flex:0 0 72px}.tbl td.order .btn{flex:1}'
           '.dimbar{gap:10px}.dimbar #dimq{width:100%}'
           '.detfoot{position:sticky;bottom:0;margin:22px -16px -16px;padding:12px 16px calc(12px + env(safe-area-inset-bottom));background:var(--surface);box-shadow:0 -4px 12px rgba(10,15,22,.08)}.detback{width:100%;height:50px;font-size:16px}.detbox{display:flex;flex-direction:column}#detc{flex:1}'
           '.detbg{padding:0}.detbox{border-radius:0;min-height:100%;padding:16px}.dethead{flex-direction:row;padding-right:36px}'
           '.dethead img,.dethead .ph{width:72px;height:72px;flex:0 0 72px}.dethead h2{font-size:17px}.dett th{width:48%}'
           '}')
    out = rep('.dimbar{display:flex;', css + '\n.dimbar{display:flex;')
    # 9) laptop widths: keep the table inside its box, compact quick-dimension row
    css = ('@media (max-width:1700px) and (min-width:721px){'
           '.dimbar .qdim{margin-left:0;padding-left:0;border-left:0;flex-basis:100%;display:flex;flex-wrap:wrap;gap:6px;align-items:center}'
           '.dimbar .qdim::before{content:"Najčešće:";font-size:13px;color:var(--muted);margin-right:4px}'
           '.dimbar .qd{padding:4px 9px;font-size:13.5px}'
           '.tree{flex-basis:220px;max-width:240px}.facets{flex-basis:210px;max-width:230px}'
           '}'
           '@media (min-width:721px){table{min-width:0}.tbl th,.tbl td{padding-left:8px;padding-right:8px}'
           'td.order{white-space:normal;width:104px}td.order input{display:block;width:100%;margin:0 0 6px}td.order .btn{width:100%;padding:0 8px}'
           'td.attrs{min-width:150px}}')
    out = rep('.dimbar{display:flex;', css + '\n.dimbar{display:flex;')
    # 10) BC prices & availability via TMConnect ERP V2.14 (GetErpInformation)
    import os as _o
    erpjs = open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), 'erp_client.js'), encoding='utf-8').read()
    out = rep('function renderSearch(){', erpjs + '\nfunction renderSearch(){')
    out = rep('<div class="toprow">', '<div class="toprow"><form id="custf" class="custf" autocomplete="off"><label for="cust" class="sr">K-šifra kupca</label><input id="cust" placeholder="K-šifra kupca" spellcheck="false"><label for="custpw" class="sr">Lozinka</label><input id="custpw" type="password" placeholder="Lozinka" style="display:none"><button type="submit">Prijava</button></form><span id="custst" class="custst"></span>')
    out = rep("var priceCell=x.net>0?'<b>'+eur(p)+'</b><div class=\"meta\">'+alt+'</div>'",
              "var priceCell=x.net>0?(x._cust?'<div class=\"meta\">vaša cijena'+(x._reb?' (−'+x._reb+' %)':'')+'</div>':'')+'<b>'+eur(p)+'</b><div class=\"meta\">'+alt+'</div>'+(x._cust&&x._mpc?'<div class=\"meta\">MPC '+eur(x._mpc)+'</div>':'')+(x._erp&&!x._cust&&!ERP.url?'<div class=\"meta\">bez vašeg popusta (DEMO)</div>':'')")
    out = rep("  renderCart();\n  window.scrollTo(0,_y);\n}\n", "  renderCart();\n  window.scrollTo(0,_y);\n  erpBadge();setTimeout(erpRefresh,0);\n}\n")
    out = rep("h+='<h3>Svojstva</h3>'", "h+=erpDetail(x);h+='<h3>Svojstva</h3>'")
    out = rep('if(t.id==="treetog"){', 'if(t.id==="custout"){erpLogout();return;}\n  if(t.id==="treetog"){')
    out = rep('$("lb").addEventListener("click",', '$("custf").addEventListener("submit",function(e){e.preventDefault();var v=$("cust").value.trim().toUpperCase();if(!/^[A-Z0-9-]{3,20}$/.test(v)){toast("Upišite K-šifru kupca");return;}var pw=$("custpw").value;erpLogin(v,pw);$("custpw").value="";});\n$("lb").addEventListener("click",')
    css = ('.custf{display:flex;gap:6px}.custf input{height:38px;width:150px;border:0;border-radius:6px;padding:0 10px;font-size:14px;background:#fff;color:#0A0F16;text-transform:uppercase}'
           '.custf button,.custst button{height:38px;border:1px solid rgba(255,255,255,.6);background:transparent;color:#fff;border-radius:6px;padding:0 12px;cursor:pointer;font-weight:600}'
           '.custst{color:#fff;font-size:14px;display:flex;align-items:center;gap:8px}.custst:empty{display:none}'
           '.tmx{margin-top:10px;font-size:13px}.tmx pre{white-space:pre-wrap;word-break:break-all;max-height:220px;overflow:auto;background:var(--surface-2);padding:8px;border-radius:6px;font-size:11px}'
           '@media (max-width:720px){.custf input{width:120px}}')
    out = rep('.dimbar{display:flex;', css + '\n.dimbar{display:flex;')
    out = rep('<title>T-kat · Univerzalni artikli (prototip)</title>', '<title>UNIKAT - Tokić univerzalni artikli</title><link rel="icon" href="favicon.ico" sizes="48x48"><link rel="icon" type="image/png" href="favicon-32.png" sizes="32x32"><link rel="icon" type="image/png" href="favicon-192.png" sizes="192x192"><link rel="apple-touch-icon" href="apple-touch-icon.png"><meta name="theme-color" content="#004990">')
    import redesign_patch
    out = redesign_patch.apply(out, rep)
    return out
