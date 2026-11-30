# Redesign: white header with brand text + main nav + pill search + icons; hero banner; category cards on home
import re, base64, os
HERE = os.path.dirname(os.path.abspath(__file__))
def apply(out, _unused=None):
    def rep(a, b):
        nonlocal out
        assert out.count(a) == 1, (a[:60], out.count(a))
        return out.replace(a, b)
    hero = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(HERE, '..', 'hero', 'hero.jpg'), 'rb').read()).decode()
    i = out.index('<header class="top">'); j = out.index('</header>', i) + 9
    old = out[i:j]
    logo = re.search(r'<img src="data:image[^"]+" alt="T-KAT">', old).group(0)
    SVG = lambda d, w=22: '<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % (w, w, d)
    i_grid = SVG('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>', 20)
    i_tag = SVG('<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/>', 20)
    i_search = SVG('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>', 20)
    i_user = SVG('<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>', 26)
    i_cart = SVG('<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.6 12.2a1.5 1.5 0 0 0 1.5 1.2h8.8a1.5 1.5 0 0 0 1.5-1.2L21 7H6"/>', 26)
    cust = re.search(r'<form id="custf".*?</form>', old, re.S).group(0)
    new = ('<header class="top"><div class="wrap hdr">'
      '<a class="logo logo-sub" href="#" id="home" aria-label="UNIKAT – Tokić univerzalni artikli, početna">' + logo + '<span>Univerzalni asortiman</span></a>'
      '<nav class="mainnav" aria-label="Glavna navigacija">'
        '<a href="#" id="navuni" data-home aria-current="page">' + i_grid + 'Kategorije</a>'
        '<a href="#" data-view="brands">' + i_tag + 'Brendovi</a>'
        '<a href="#" data-view="akcije">Akcije <span class="pct" aria-hidden="true">%</span></a>'
        '<a href="#" data-view="novosti">Novosti</a>'
        '<a href="#" id="navgume" data-sub="gume-os" hidden>Gume</a>'
      '</nav>'
      '<form class="search" id="sform" role="search">' + i_search + '<label for="q" class="sr">Pretraži artikle</label>'
        '<input id="q" type="search" placeholder="Pretraži artikle, šifre, brendove…" autocomplete="off"></form>'
      '<div class="hicons"><span id="custst" class="custst"></span>'
        '<button class="ibtn" id="userbtn" type="button" aria-label="Prijava kupca" aria-expanded="false" aria-controls="userpop">' + i_user + '</button>'
        '<button class="ibtn cartbtn" id="cartbtn" type="button" aria-label="Košarica">' + i_cart + '<span id="cc" class="badge">0</span></button>'
        '<div id="userpop" class="userpop" hidden><b>Prijava kupca</b><p class="meta">Isti podaci kao za prijavu u TKAT.</p>' + cust + '</div>'
      '</div></div></header>')
    out = out[:i] + new + out[j:]
    # home view
    i = out.index('function renderHome(){'); j = out.index('\n}\n', i) + 3
    home = r'''var HEROIMG="''' + hero + r'''";
function renderHome(){
  var h='<section class="hero" style="background-image:url('+HEROIMG+')"><div class="ht"><div class="kick">UNIKAT</div><h1>Univerzalni katalog za ključne artikle</h1><p>Gume, akumulatori, ulja, brisači, alati, servisna oprema i još mnogo više – sve na jednom mjestu.</p><button class="cta" data-scroll="kat">Pregledaj kategorije <span aria-hidden="true">›</span></button></div></section>';
  h+='<section id="kat" aria-labelledby="kath"><div class="sechead"><h2 id="kath">Kategorije</h2><button class="lnk" data-scroll="sve">Sve kategorije <span aria-hidden="true">→</span></button></div><div class="gcards">';
  TREE.forEach(function(c){var img=CATIMG[c.id]?'<img alt="" src="'+LOCAL[CATIMG[c.id]]+'">':'<span class="gph" aria-hidden="true">•••</span>';
    h+='<button class="gcard" data-cat-open="'+c.id+'">'+img+'<b>'+esc(c.name)+' <span aria-hidden="true">›</span></b></button>';});
  h+='</div></section>';
  h+='<section id="sve" aria-labelledby="sveh"><h2 id="sveh" class="h2b">Sve kategorije</h2><div class="cats">';
  TREE.forEach(function(c){
    var tot=c.subs.reduce(function(a,s){return a+countSub(s[0]);},0);
    h+='<article class="card"><div class="head">'+(CATIMG[c.id]?'<img class="ph" style="object-fit:contain;background:#fff;border-style:solid;padding:3px" alt="" src="'+LOCAL[CATIMG[c.id]]+'">':'<div class="ph" aria-hidden="true">foto</div>')+'<div><h3><button data-cat-open="'+c.id+'">'+esc(c.name)+'</button></h3><div class="meta">'+(function(){var all=tot+c.subs.reduce(function(a,s){return a+(NZC[s[0]]||0);},0);return (tot?tot+" sa zalihom":"bez zalihe")+(all>tot?" · "+all+" ukupno":"");})()+'</div></div></div><ul>';
    var MX=c.subs.length>7?6:c.subs.length,more=c.subs.length-MX;
    c.subs.forEach(function(s,k){var n=countSub(s[0]);h+='<li'+(k>=MX?' class="more"':'')+'><button data-sub="'+s[0]+'"><span>'+esc(s[1])+'</span><span class="meta">'+(n||"")+((NZC[s[0]]||0)?'<small> / '+(n+NZC[s[0]])+'</small>':'')+'</span></button></li>';});
    h+="</ul>"+(more>0?'<button type="button" class="morebtn" data-cmore aria-expanded="false" data-n="'+more+'">Prikaži još '+more+' <span aria-hidden="true">▾</span></button>':'')+"</article>";
  });
  h+="</div></section>";
  $("main").innerHTML=h;
}
function renderBrands(){var cnt={};I.forEach(function(x){if(x.brand&&x.brand!=="—")cnt[x.brand]=(cnt[x.brand]||0)+1;});
  var bs=Object.keys(cnt).sort(function(a,b){return cnt[b]-cnt[a]||a.localeCompare(b,"hr");});
  var h='<div><h1>Brendovi</h1><p class="lead">'+bs.length+' brendova u univerzalnom asortimanu. Kliknite brend za njegove artikle.</p></div><div class="brands">';
  bs.forEach(function(b){h+='<button data-brand="'+esc(b)+'"><b>'+esc(b)+'</b><span>'+cnt[b]+'</span></button>';});
  $("main").innerHTML=h+'</div>';}
var BAN=[["https://tokic-alati.hr/black-friday-2026/","Black Friday 2026"],["https://tokic-alati.hr/glavne-akcije/","Glavne akcije alata i servisne opreme"],["https://tokic-alati.hr/sistemski-tester-kts-truck-2/","Bosch KTS sistemski tester – akcija"],["https://tokic-alati.hr/istaknuti-proizvodi-2/","Hazet Porsche Motorsport – linija alata"],["https://www.tokic.hr/tec/","Tokić edukacijski centar – novi program školovanja"],["https://tokic-alati.hr/servisna-oprema/","Servisna oprema"]],banT=null;
function banGo(k){var tr=$("bantr");if(!tr)return;var n=BAN.length;k=(k+n)%n;tr.dataset.i=k;tr.style.transform="translateX("+(-100*k)+"%)";
  document.querySelectorAll(".bandots button").forEach(function(b,i){b.setAttribute("aria-current",i===k?"true":"false");});}
function renderAkcije(){var n=I.filter(function(x){return x.promo;}).length;
  var h='<div><h1>Akcije</h1><p class="lead">Aktualne akcije s <a href="https://tokic-alati.hr/akcije/" target="_blank" rel="noopener">tokic-alati.hr</a>.</p></div>'
   +'<section class="bancar" aria-roledescription="carousel" aria-label="Akcije"><div class="banvp"><div class="bantr" id="bantr" data-i="0">'
   +BAN.map(function(b,i){return '<a class="banslide" href="'+b[0]+'" target="_blank" rel="noopener" aria-label="'+esc(b[1])+' ('+(i+1)+'/'+BAN.length+')"><picture><source media="(max-width:720px)" srcset="img/akcije/s'+(i+1)+'m.jpg"><img src="img/akcije/s'+(i+1)+'.jpg" alt="'+esc(b[1])+'" loading="'+(i?'lazy':'eager')+'"></picture></a>';}).join("")
   +'</div></div><button class="banarr prev" type="button" data-ban="-1" aria-label="Prethodna akcija">‹</button><button class="banarr next" type="button" data-ban="1" aria-label="Sljedeća akcija">›</button>'
   +'<div class="bandots">'+BAN.map(function(b,i){return '<button type="button" data-banto="'+i+'" aria-label="Akcija '+(i+1)+'"></button>';}).join("")+'</div></section>'
   +'<p class="lead">'+(n?n+' artikala na akciji.':'Akcijski artikli iz kataloga: kad se spoji ERP posrednik, ovdje će biti artikli koje BC označi kao akcijske (itemOnAction), s datumom trajanja.')+'</p>';
  $("main").innerHTML=h;banGo(0);clearInterval(banT);banT=setInterval(function(){var tr=$("bantr");if(!tr){clearInterval(banT);return;}if(!document.querySelector(".bancar:hover"))banGo(+tr.dataset.i+1);},6000);
  var vp=document.querySelector(".banvp"),x0=null;vp.addEventListener("touchstart",function(e){x0=e.touches[0].clientX;},{passive:true});vp.addEventListener("touchend",function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>40){banGo(+$("bantr").dataset.i+(dx<0?1:-1));e.preventDefault();}x0=null;});}
function renderNovosti(){var L=[["30. 11. 2026.","Svi univerzalni artikli: i oni bez zalihe (filter Dostupnost: Nema na zalihi, učitavaju se po potrebi); kartice kategorija sa zalihom / ukupno; akcije s tokic-alati.hr; gumb Natrag na detalju artikla"],["28. 11. 2026.","Naslov UNI TKAT, novi izgled početne stranice, analiza atributa po grupama"],["27. 11. 2026.","Cijene i dostupnost iz BC-a po TMConnect standardu (ERP posrednik), detalji artikla, prilagodba mobitelu"],["27. 11. 2026.","Nove kategorije: žarulje, kabeli, releji, osigurači, dijelovi za prikolice, sirene, sredstva za podmazivanje"],["27. 11. 2026.","Lanci za snijeg i AdBlue; kamionske i autobusne gume po poziciji osovine"],["26. 11. 2026.","Prave maloprodajne cijene i zalihe; sve sekcije guma i felge; brzi odabir dimenzija"]];
  $("main").innerHTML='<div><h1>Novosti</h1><p class="lead">Što je novo u prototipu.</p></div><section class="panel"><ul class="news">'+L.map(function(r){return '<li><span class="meta">'+r[0]+'</span> '+esc(r[1])+'</li>';}).join("")+'</ul></section>';}
'''
    out = out[:i] + home + out[j:]
    out = rep('if(S.view==="sub")renderSub();else if(S.view==="search")renderSearch();else renderHome();',
              'if(S.view==="sub")renderSub();else if(S.view==="search")renderSearch();else if(S.view==="brands")renderBrands();else if(S.view==="akcije")renderAkcije();else if(S.view==="novosti")renderNovosti();else renderHome();'
              'document.body.classList.toggle("home",S.view!=="sub"&&S.view!=="search");'
              'document.querySelectorAll(".mainnav [data-view]").forEach(function(a){a.setAttribute("aria-current",a.dataset.view===S.view?"page":"false");});')
    out = rep('$("navuni").setAttribute("aria-current",gm?"false":"page");', '$("navuni").setAttribute("aria-current",(S.view==="home"||S.view==="sub")?"page":"false");')
    out = rep('if(t.id==="custout"){', 'if(t.dataset.view){S.view=t.dataset.view;window.scrollTo(0,0);render();return;}\n  if(t.dataset.scroll){var se=$(t.dataset.scroll);if(se)se.scrollIntoView({behavior:"smooth",block:"start"});return;}\n  if(t.dataset.brand){S.q=t.dataset.brand;$("q").value=S.q;go("search");return;}\n  if(t.id==="userbtn"){var up=$("userpop");up.hidden=!up.hidden;t.setAttribute("aria-expanded",String(!up.hidden));if(!up.hidden){var ci=$("cust");if(ci&&ci.offsetParent)ci.focus();}return;}\n  if(t.id==="custout"){')
    out = rep('$("lb").addEventListener("click",', 'document.addEventListener("click",function(e){var mb=e.target.closest("[data-cmore]");if(mb){e.stopPropagation();e.preventDefault();var cd=mb.closest(".card"),op=cd.classList.toggle("open");mb.setAttribute("aria-expanded",op?"true":"false");mb.innerHTML=op?"Prikaži manje <span aria-hidden=\\"true\\">▴</span>":"Prikaži još "+mb.dataset.n+" <span aria-hidden=\\"true\\">▾</span>";if(!op)cd.scrollIntoView({block:"nearest"});return;}},true);\ndocument.addEventListener("click",function(e){var bb=e.target.closest("[data-ban],[data-banto]");if(bb){var tr=$("bantr");banGo(bb.dataset.banto!=null?+bb.dataset.banto:+tr.dataset.i+(+bb.dataset.ban));clearInterval(banT);return;}var up=$("userpop");if(up&&!up.hidden&&!e.target.closest(".hicons")){up.hidden=true;$("userbtn").setAttribute("aria-expanded","false");}});\n$("lb").addEventListener("click",')
    css = ('header.top{background:var(--surface);color:var(--text);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}'
      'header.top .hdr{display:flex;flex-wrap:nowrap;align-items:center;gap:20px;min-height:76px;padding-block:10px}'
      'header.top .logo{background:none;padding:0;min-height:0}header.top .logo img{height:38px}'
      '.brandtxt{display:flex;flex-direction:column;border-left:1px solid var(--line);padding-left:16px;line-height:1.15;white-space:nowrap}.brandtxt b{font-size:20px;color:var(--text)}.brandtxt span{font-size:13px;color:var(--muted)}'
      '.mainnav{display:flex;gap:22px;margin-left:20px}.mainnav a{color:var(--text);font-weight:600;font-size:15px;display:flex;align-items:center;gap:7px;text-decoration:none;padding:8px 0;white-space:nowrap;border-bottom:2px solid transparent}'
      '.mainnav a:hover,.mainnav a[aria-current="page"]{color:var(--brand)}.mainnav a[aria-current="page"]{border-bottom-color:var(--brand)}'
      '.mainnav a[hidden]{display:none}'
      '.pct{background:#E2001A;color:#fff;border-radius:50%;width:22px;height:22px;font-size:12px;font-weight:700;display:inline-flex;align-items:center;justify-content:center}'
      'header.top .search{flex:1 1 360px;max-width:460px;margin-left:auto;position:relative;display:flex}header.top .search svg{position:absolute;left:15px;top:13px;color:var(--muted)}'
      'header.top .search input{height:46px;border-radius:23px;background:var(--surface-2);border:1px solid var(--line);padding:0 18px 0 46px;color:var(--text);font-size:15px;width:100%}'
      '.hicons{display:flex;align-items:center;gap:6px;position:relative}'
      '.ibtn{background:none;border:0;cursor:pointer;color:var(--text);position:relative;width:46px;height:46px;display:flex;align-items:center;justify-content:center;border-radius:8px}.ibtn:hover{background:var(--surface-2)}'
      '.hicons .cartbtn{background:none;color:var(--text);padding:0;min-height:0}'
      '.badge{position:absolute;top:3px;right:1px;background:#E2001A;color:#fff;border-radius:10px;font-size:11px;min-width:19px;height:19px;line-height:19px;text-align:center;padding:0 4px;font-weight:700}'
      '.userpop{position:absolute;right:0;top:54px;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:16px;box-shadow:0 10px 30px rgba(10,15,22,.15);z-index:30;width:280px}.userpop p{margin:4px 0 10px}'
      '.userpop .custf{flex-direction:column;gap:8px}.userpop .custf input{width:100%;height:42px;border:1px solid var(--line);background:var(--surface);color:var(--text)}'
      '.userpop .custf button{background:var(--brand);color:#fff;border:0;height:42px}'
      'header.top .custst .mode{font-size:11px;font-weight:700;letter-spacing:.04em;padding:2px 7px;border-radius:9px;background:#FDE8EA;color:#B00015;margin:0 4px}header.top .custst .mode.on{background:#E3F1E6;color:#1B6B2F}header.top .search{min-width:190px}'
      'header.top .custst{color:var(--text);white-space:nowrap}header.top .custst button{border:1px solid var(--line);color:var(--brand);background:none}'
      'body.home .tree{display:none}'
      'header.top .logo.logo-sub{display:flex;flex-direction:column;align-items:center;gap:4px;text-decoration:none}header.top .logo.logo-sub span{font-size:13.5px;text-align:center;font-weight:600;letter-spacing:.02em;color:var(--muted);line-height:1;white-space:nowrap}'
      '@media (max-width:720px){header.top .logo.logo-sub span{font-size:12px}}'
      '#sve .cats{align-items:stretch}#sve .card{display:flex;flex-direction:column}#sve .card li.more{display:none}#sve .card.open li.more{display:list-item}'
      '#sve .card li .meta{white-space:nowrap}#sve .card li .meta small{color:var(--muted);font-size:12px;font-weight:400}#sve .morebtn{margin-top:auto;align-self:flex-start;background:none;border:0;color:var(--brand);font-weight:700;font-size:14.5px;padding:12px 2px 2px;cursor:pointer;min-height:0}#sve .morebtn:hover{text-decoration:underline}'
      '.bancar{position:relative;margin:6px auto 24px;max-width:1100px}.banvp{overflow:hidden;border-radius:16px;box-shadow:0 4px 18px rgba(10,44,94,.1)}.bantr{display:flex;transition:transform .5s ease}.banslide{flex:0 0 100%;display:block}.banslide img{display:block;width:100%;height:auto}'
      '.banarr{position:absolute;top:calc(50% - 34px);width:44px;height:44px;border-radius:50%;border:0;background:rgba(255,255,255,.92);color:#0a2c5e;font-size:30px;line-height:40px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.2)}.banarr.prev{left:12px}.banarr.next{right:12px}'
      '.bandots{display:flex;justify-content:center;gap:10px;margin-top:14px}.bandots button{width:12px;height:12px;border-radius:50%;border:0;padding:0;min-height:0;background:#8a9aa8;cursor:pointer}.bandots button[aria-current=true]{background:#E2001A}'
      '.hero{position:relative;border-radius:18px;overflow:hidden;min-height:330px;display:flex;align-items:center;background-color:#0a2c5e;background-repeat:no-repeat;background-position:right center;background-size:auto 100%;color:#fff;margin:4px 0 34px}'
      '.hero::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#0a2c5e 0%,#0a2c5e 36%,rgba(10,44,94,.82) 50%,rgba(10,44,94,0) 68%)}'
      '.hero .ht{position:relative;padding:44px 52px;max-width:600px}.hero .kick{font-weight:800;font-size:19px;display:inline-block;padding-bottom:8px;border-bottom:4px solid #E2001A;margin-bottom:16px}'
      '.hero h1{font-size:46px;line-height:1.08;margin:0 0 16px;color:#fff;letter-spacing:-.01em}.hero p{font-size:18px;line-height:1.45;color:#d6e2f3;margin:0 0 26px}'
      '.hero .cta{background:#E2001A;color:#fff;border:0;border-radius:26px;padding:13px 26px;font-weight:700;font-size:16px;cursor:pointer}.hero .cta:hover{background:#c40016}'
      '.sechead{display:flex;justify-content:space-between;align-items:baseline;margin:0 0 14px}.sechead h2,.h2b{font-size:26px;margin:0}.h2b{margin:8px 0 14px}'
      '.lnk{background:none;border:0;color:var(--brand);font-weight:700;font-size:15px;cursor:pointer}'
      '.gcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;margin-bottom:30px}'
      '.gcard{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px 10px 14px;cursor:pointer;display:flex;flex-direction:column;align-items:center;gap:12px;box-shadow:0 1px 4px rgba(10,15,22,.06);color:var(--text)}'
      '.gcard:hover{border-color:var(--brand);box-shadow:0 4px 14px rgba(0,73,144,.12)}.gcard img{width:100px;height:100px;object-fit:contain;background:#fff;border-radius:8px}'
      '.gcard b{font-size:14.5px;text-align:center}.gcard b span{color:var(--muted);margin-left:2px}.gph{width:100px;height:100px;display:flex;align-items:center;justify-content:center;color:var(--brand);font-size:26px;letter-spacing:2px}'
      '.brands{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px}.brands button{display:flex;justify-content:space-between;gap:8px;border:1px solid var(--line);background:var(--surface);border-radius:8px;padding:10px 12px;cursor:pointer;color:var(--text);text-align:left}.brands button:hover{border-color:var(--brand)}.brands span{color:var(--muted);font-size:12px}'
      '.news{list-style:none;margin:0;padding:0}.news li{padding:10px 0;border-bottom:1px solid var(--line)}.news li:last-child{border-bottom:0}'
      '@media (min-width:981px) and (max-width:1320px){header.top .hdr{flex-wrap:wrap;row-gap:6px;padding-bottom:12px}header.top .search{order:9;flex:1 1 100%;max-width:none;margin:0}.hicons{margin-left:auto}}'
      '@media (max-width:1180px){.mainnav{gap:14px;margin-left:4px}.brandtxt span{display:none}}'
      '@media (max-width:980px){header.top .hdr{flex-wrap:wrap;gap:10px 14px}header.top .logo{order:0}header.top .brandtxt{order:1}.mainnav{order:4;width:100%;margin:0;overflow-x:auto}header.top .search{order:5;max-width:none;flex:1 1 100%;margin:0}.hicons{margin-left:auto;order:3}}'
      '@media (max-width:720px){header.top{position:static}header.top .hdr{min-height:0;padding-block:8px}header.top .logo img{height:30px}.brandtxt{padding-left:10px}.brandtxt b{font-size:16px}'
      '.hero{min-height:0;background-size:cover;background-position:70% center}.hero::before{background:linear-gradient(90deg,rgba(10,44,94,.95) 0%,rgba(10,44,94,.85) 60%,rgba(10,44,94,.5) 100%)}.hero .ht{padding:26px 22px}.hero h1{font-size:28px}.hero p{font-size:15px}'
      'header.top .hdr{position:relative;gap:8px 10px}.ibtn{width:40px;height:40px}.brandtxt{padding-left:8px}.banslide{background:#111}.banslide img{aspect-ratio:1/1;object-fit:contain}.hicons{display:contents}#userbtn{order:2;margin-left:auto}#cartbtn{order:3}header.top .custst{order:6;flex:1 1 100%;font-size:13px;white-space:normal;display:flex;align-items:center;gap:8px;flex-wrap:wrap}header.top .custst:empty{display:none}header.top .custst button{padding:4px 10px;min-height:0;font-size:13px}.userpop{top:52px;right:12px;width:min(280px,calc(100vw - 24px))}'
      '.mainnav{gap:14px}.banarr{display:none}'
      '.gcards{grid-template-columns:repeat(auto-fill,minmax(105px,1fr));gap:8px}.gcard{padding:10px 6px}.gcard img,.gph{width:64px;height:64px}.gcard b{font-size:12.5px}.sechead h2,.h2b{font-size:21px}.userpop{right:-8px}}')
    k = out.index('</style>')
    out = out[:k] + css + out[k:]
    return out
