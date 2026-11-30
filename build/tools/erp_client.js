/* ---------- UNI KAT ↔ BC: TMConnect ERP V2.14 GetErpInformation ---------- */
var ERP={url:"",customer:"",cache:{},busy:false,last:{req:"",rep:""}};
/* Only Tokić hosts (or localhost for development) may be used as ERP gateway, so a crafted ?erp= link cannot send logins elsewhere. */
function erpUrlOk(u){return /^https:\/\/([a-z0-9-]+\.)*tokic\.hr(:\d+)?(\/|$)/i.test(u)||/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/|$)/.test(u);}
try{var _e=JSON.parse(localStorage.getItem("unikat-erp")||"{}");ERP.customer=_e.customer||"";ERP.url=erpUrlOk(_e.url||"")?_e.url:"";}catch(e){}
try{var _qs=new URLSearchParams(location.search);if(_qs.get("erp")&&erpUrlOk(_qs.get("erp"))){ERP.url=_qs.get("erp");ERP.customer="";}}catch(e){}
/* Direct mode: ?erp=…/TMConnectV2.svc → the page calls Tokić's TMConnect V2 SOAP service itself (as Topmotive does).
   The password is kept only in this variable while the page is open – never in localStorage, cookies or the URL. */
var TMC={pw:"",user:""};
/* Hosted on a Tokić server next to TMConnect V2 (same origin, no CORS needed): use that service by default. */
try{if(!new URLSearchParams(location.search).get("erp")&&/(^|\.)tokic\.hr$/i.test(location.hostname))ERP.url=location.origin+"/TMConnectV2/TMConnectV2.svc";}catch(e){}
function erpDirect(){return /\.svc$/i.test(ERP.url);}
if(erpDirect()&&!TMC.pw)ERP.customer="";
function tmcCustomer(u){var m=/^(\d+)K\d+$/i.exec(u);return m?m[1]:u;}
function tmcSoap(reqXml){
  var inner=reqXml.replace(/^<\?xml[^>]*>\s*/,"").replace(/^<GetErpInformationRequest\b/,"<request").replace(/<\/GetErpInformationRequest>\s*$/,"</request>");
  return '<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><GetErpInformation xmlns="http://topmotive.eu/TMConnect">'+inner+'</GetErpInformation></s:Body></s:Envelope>';}
function tmcPost(reqXml){
  return fetch(ERP.url,{method:"POST",credentials:"omit",cache:"no-store",referrerPolicy:"no-referrer",headers:{"Content-Type":"text/xml; charset=utf-8","SOAPAction":'"http://topmotive.eu/TMConnect/ITMConnectContract/GetErpInformation"'},body:tmcSoap(reqXml)})
    .then(function(r){return r.text();});}
function erpMask(x){return String(x).replace(/<Password>[\s\S]*?<\/Password>/g,"<Password>***</Password>");}
function erpSave(){try{localStorage.setItem("unikat-erp",JSON.stringify({customer:ERP.customer,url:ERP.url}));}catch(e){}}
function xe(s){return String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
function uuid(){if(window.crypto&&crypto.randomUUID)return crypto.randomUUID();return "xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx".replace(/x/g,function(){return (Math.random()*16|0).toString(16);});}
var XNS=' xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"';
var EMPTY_MD='<RepairTimes /><ItemsCollections /><Tours /><Vehicles /><Customers /><TextBlocks /><DispatchTypes /><SelectionListItems /><AvailabilityStates /><Icons /><Addresses /><AdvertisementArticle />';
/* Request exactly as TKAT sends it; the password is never in the browser – the ERP gateway adds the credentials server-side. */
function erpRequestXml(items,cust){
  var arts=items.map(function(x){x._g=x._g||uuid();return '<ArticleTmf><Guid>'+x._g+'</Guid><AdditionalIdentifiers /><Description>'+xe(x.name)+'</Description><ArticleIdErp>'+xe(x.sku)+'</ArticleIdErp><Type>0</Type><ArticleIdSupplier /><ProductGroups /><Supplier><Name>'+xe(x.brand==="—"?"":x.brand)+'</Name><SupplierId>0</SupplierId><PoolId>0</PoolId></Supplier></ArticleTmf>';}).join("");
  var infos=items.map(function(x,i){return '<ErpInformation><Guid>'+uuid()+'</Guid><AdditionalIdentifiers /><Item><Guid>'+x._g+'</Guid><Type>ArticleTmf</Type></Item><RequestedQuantity>1.0</RequestedQuantity><SortId>'+i+'</SortId><StatusInformation /><Prices /><LinkedItemsCollections /><Warehouses /><Memos /><SpecialIcons /><ControlIndicators /></ErpInformation>';}).join("");
  return '<?xml version="1.0"?>\n<GetErpInformationRequest'+XNS+'><AdditionalIds><KeyValueItem><Key>2</Key><Value>23</Value></KeyValueItem></AdditionalIds>'+
    '<Credentials><CatalogUserCredentials><Username>'+xe(cust)+'</Username>'+(erpDirect()&&TMC.pw?'<Password>'+xe(TMC.pw)+'</Password>':'<Password />')+'<CustomerId>'+xe(erpDirect()?tmcCustomer(cust):cust)+'</CustomerId></CatalogUserCredentials><IsEncrypted>false</IsEncrypted></Credentials>'+
    '<LanguageCodeIso639_1>hr</LanguageCodeIso639_1><ContextId>1</ContextId><TimeStamp>'+new Date().toISOString()+'</TimeStamp><SecurityMode>Default</SecurityMode>'+
    '<MasterData><Articles /><ArticleTmfs>'+arts+'</ArticleTmfs>'+EMPTY_MD+'</MasterData><ErpArticleInformation>'+infos+'</ErpArticleInformation><TypeId>1</TypeId><SelectedOrderOptions /></GetErpInformationRequest>';}
function erpParse(xml){
  var d=new DOMParser().parseFromString(xml,"application/xml"),root=d.documentElement;
  var kid=function(e,n){if(!e)return null;for(var c=e.firstElementChild;c;c=c.nextElementSibling)if(c.localName===n)return c;return null;};
  var kids=function(e,n){var o=[];if(!e)return o;for(var c=e.firstElementChild;c;c=c.nextElementSibling)if(c.localName===n)o.push(c);return o;};
  var tx=function(e,n){var c=kid(e,n);return c?c.textContent.trim():"";};
  if(root&&root.localName==="Envelope"){var fl=d.getElementsByTagNameNS("*","faultstring")[0];if(fl)return {status:-1,err:"TMConnect: "+fl.textContent.slice(0,200),items:{}};root=d.getElementsByTagNameNS("*","GetErpInformationResult")[0]||root;}
  if(root&&root.localName==="GetErpInformationResult"){var sid=+((root.getElementsByTagNameNS("*","StatusId")[0]||{}).textContent||-1);if(sid!==0)return {status:sid,err:(root.getElementsByTagNameNS("*","ErrorMessage")[0]||{}).textContent||"greška",items:{}};}
  if(!root||(root.localName!=="GetErpInformationReply"&&root.localName!=="GetErpInformationResult"))return {status:-1,err:"Neispravan odgovor (očekivan GetErpInformationReply)",items:{}};
  var md=kid(root,"MasterData"),st={},g2s={};
  kids(kid(md,"AvailabilityStates"),"AvailabilityState").forEach(function(a){st[tx(a,"Guid")]={type:+tx(a,"Type"),s:tx(a,"ShortDescription"),d:tx(a,"Description")};});
  kids(kid(md,"ArticleTmfs"),"ArticleTmf").forEach(function(a){g2s[tx(a,"Guid")]=tx(a,"ArticleIdErp");});
  var out={};
  kids(kid(root,"ErpArticleInformation"),"ErpInformation").forEach(function(e){
    var sku=g2s[tx(kid(e,"Item"),"Guid")];if(!sku)return;
    var r={prices:[],wh:[],state:st[tx(kid(e,"AvailabilityState"),"Guid")]||null};
    kids(kid(e,"Prices"),"Price").forEach(function(p){r.prices.push({type:+tx(p,"Type"),desc:tx(p,"Description"),value:parseFloat(tx(p,"Value")),vat:parseFloat(tx(p,"VAT"))||25,tax:tx(p,"TaxIncluded")==="true",reb:parseFloat(tx(p,"RebateProcent"))||0});});
    kids(kid(e,"Warehouses"),"Warehouse").forEach(function(w){var q=kid(kid(w,"Quantities"),"Quantity");r.wh.push({id:tx(w,"Id"),name:tx(w,"Name"),qty:q?(parseFloat(tx(q,"Value"))||0):0,def:tx(w,"IsDefault")==="true",state:q?(st[tx(kid(q,"AvailabilityState"),"Guid")]||null):null});});
    out[sku]=r;});
  return {status:+tx(root,"StatusId"),err:tx(root,"ErrorMessage"),items:out};}
/* DEMO: reply in the same TMConnect format, built from the prototype data (MPC, total stock); used only when no ERP gateway URL is set. */
function erpMockReply(reqXml,items,cust){
  var S_MAT="bc13a0a1-e6f7-9f45-0bc1-5892b1d4663e",S_DOST="86e0a0a3-61b5-16cd-edd7-322dee5a64a7",S_NE="4f29804c-ca7a-9ec3-2f03-e0230a4deb79";
  var states='<AvailabilityStates><AvailabilityState><Guid>'+S_MAT+'</Guid><Type>2</Type><ShortDescription>Matična</ShortDescription><Description>Dostupno u matičnoj poslovnici</Description></AvailabilityState><AvailabilityState><Guid>'+S_DOST+'</Guid><Type>2</Type><ShortDescription>Dostupno</ShortDescription><Description>Dostupno</Description></AvailabilityState><AvailabilityState><Guid>'+S_NE+'</Guid><Type>4</Type><ShortDescription>Nedost.</ShortDescription><Description>Nedostupno</Description></AvailabilityState></AvailabilityStates>';
  /* No invented numbers: only the MPC and the total stock from the prototype's BC snapshot; no customer discount, no per-store split. */
  var infos=items.map(function(x){var q=Math.min(10,x._q0||0),mpc=(x._net0||0)*1.25;
    return '<ErpInformation><Guid>00000000-0000-0000-0000-000000000000</Guid><Item><Guid>'+x._g+'</Guid><Type>ArticleTmf</Type></Item><RequestedQuantity>1.0</RequestedQuantity><SortId>0</SortId>'+
      '<AvailabilityState><Guid>'+(q?S_DOST:S_NE)+'</Guid><Type>AvailabilityState</Type></AvailabilityState>'+
      (mpc?'<Prices><Price><Guid>'+uuid()+'</Guid><Type>5</Type><Description>MPC</Description><Value>'+mpc.toFixed(2)+'</Value><RebateProcent>0</RebateProcent><CurrencyCode_Iso_4217>EUR</CurrencyCode_Iso_4217><VAT>25.0</VAT><TaxIncluded>true</TaxIncluded></Price></Prices>':'<Prices />')+
      '<Warehouses><Warehouse><Guid>'+uuid()+'</Guid><Id>SNAPSHOT</Id><Name>Ukupna zaliha (snimka iz BC-a, studeni 2026)</Name><Quantities><Quantity><Value>'+q.toFixed(1)+'</Value><AvailabilityState><Guid>'+(q?S_DOST:S_NE)+'</Guid><Type>AvailabilityState</Type></AvailabilityState></Quantity></Quantities><IsDefault>false</IsDefault></Warehouse></Warehouses></ErpInformation>';}).join("");
  var md=reqXml.slice(reqXml.indexOf("<MasterData>"),reqXml.indexOf("</MasterData>")+13).replace("<AvailabilityStates />",states);
  return '<?xml version="1.0"?>\n<GetErpInformationReply'+XNS+'><StatusId>0</StatusId><ErrorMessage>OK</ErrorMessage><TimeStamp>'+new Date().toISOString()+'</TimeStamp>'+md+'<ErpArticleInformation>'+infos+'</ErpArticleInformation><TypeId>1</TypeId></GetErpInformationReply>';}
function erpApply(res,items){
  items.forEach(function(x){var r=res.items[x.sku];ERP.cache[x.sku]=r||{prices:[],wh:[],state:null,none:true};if(!r)return;
    var p4=r.prices.filter(function(p){return p.type===4;})[0];if(!p4)x.net=x._net0;var p5=r.prices.filter(function(p){return p.type===5;})[0];
    if(p4)x.net=p4.tax?p4.value/(1+p4.vat/100):p4.value;
    x._mpc=p5?(p5.tax?p5.value:p5.value*(1+p5.vat/100)):null;x._reb=p4?p4.reb:0;x._cust=!!p4;
    var mat=0,oth=0,par=0;r.wh.forEach(function(w){if(/^PARTNER:/.test(w.id))par+=w.qty;else if(w.def)mat+=w.qty;else oth+=w.qty;});
    x.br=mat+oth;var hasDef=r.wh.some(function(w){return w.def;});x.avl=hasDef?[[mat,"matična poslovnica"],[oth,"ostale poslovnice"]]:[[oth,"u poslovnicama"]];if(par)x.avl.push([par,"Bartog / partneri"]);r.wh.sort(function(a,b){return (b.def-a.def)||(b.qty-a.qty);});x._erp=r;});}
function erpReset(){I.forEach(function(x){if(x._net0!=null){x.net=x._net0;x.br=x._q0;x.avl=[[x._q0,"na zalihi"]];}delete x._erp;delete x._mpc;});ERP.cache={};}
function erpRefresh(){
  if(!ERP.customer||ERP.busy)return;
  var items=[];document.querySelectorAll("[data-det]").forEach(function(b){var x=bySku(b.dataset.det);if(x&&!ERP.cache[x.sku]&&items.indexOf(x)<0)items.push(x);});
  items=items.slice(0,50);if(!items.length)return;
  items.forEach(function(x){if(x._net0==null){x._net0=x.net;x._q0=x.br;}});
  var req=erpRequestXml(items,ERP.customer);ERP.busy=true;ERP.last.req=erpMask(req);
  var done=function(rep){ERP.busy=false;ERP.last.rep=erpMask(rep);var res=erpParse(rep);if(res.status!==0){toast("BC: "+(res.err||"greška"));items.forEach(function(x){ERP.cache[x.sku]={prices:[],wh:[],none:true};});return;}erpApply(res,items);render();};
  if(erpDirect()){tmcPost(req).then(done).catch(function(){ERP.busy=false;toast("TMConnect nije dostupan iz preglednika");});}
  else if(ERP.url){fetch(ERP.url.replace(/\/$/,"")+"/tmconnect/GetErpInformation",{method:"POST",headers:{"Content-Type":"application/xml; charset=utf-8"},body:req,credentials:"include"})
      .then(function(r){return r.text();}).then(done).catch(function(e){ERP.busy=false;toast("Veza s BC-om nije uspjela");});}
  else setTimeout(function(){done(erpMockReply(req,items,ERP.customer));},250);}
function erpLogin(cust,pw){
  if(erpDirect()){cust=String(cust||"").trim().toUpperCase();if(!cust||!pw){toast("Upišite korisničko ime i lozinku");return;}
    TMC.pw=pw;var probe=[{sku:"186907",name:"",brand:""}],prevC=ERP.customer;ERP.customer=cust;
    tmcPost(erpRequestXml(probe,cust)).then(function(rep){var r=erpParse(rep);if(r.status!==0)throw new Error("auth");var pf=$("custpw");if(pf)pf.value="";erpReset();erpSave();render();})
      .catch(function(e){TMC.pw="";ERP.customer=prevC;toast(e&&e.message==="auth"?"Pogrešno korisničko ime ili lozinka":"TMConnect nije dostupan iz preglednika");});return;}
  if(!ERP.url){erpReset();ERP.customer=cust;erpSave();render();return;}
  fetch(ERP.url.replace(/\/$/,"")+"/login",{method:"POST",headers:{"Content-Type":"application/json"},credentials:"include",body:JSON.stringify({username:cust,password:pw})})
    .then(function(r){if(!r.ok)return r.text().then(function(t){throw new Error(r.status===401||r.status===429?t:"");});return r.json();})
    .then(function(j){var pf=$("custpw");if(pf)pf.value="";erpReset();ERP.customer=(j&&j.username)||cust;erpSave();render();})
    .catch(function(e){toast(e&&e.message?e.message:"Prijava nije uspjela");});}
function erpLogout(){TMC.pw="";if(ERP.url&&!erpDirect())fetch(ERP.url.replace(/\/$/,"")+"/logout",{method:"POST",credentials:"include"}).catch(function(){});ERP.customer="";erpSave();erpReset();render();}
function erpBadge(){var pw=$("custpw");if(pw)pw.style.display=ERP.url?"":"none";var cu=$("cust");if(cu)cu.placeholder=ERP.url?"Korisničko ime (kao za TKAT)":"K-šifra kupca";var b=$("custst");if(!b)return;b.innerHTML=ERP.customer?'<b>'+esc(ERP.customer)+'</b> '+(ERP.url?'<span class="mode on" title="Vaše cijene i zalihe preko TMConnecta, kao u TKAT-u">TKAT</span>':'<span class="mode" title="DEMO, nije spojeno na BC">DEMO</span>')+' <button type="button" id="custout">Odjava</button>':'';$("custf").style.display=ERP.customer?"none":"";var up=$("userpop");if(up&&ERP.customer&&!up.hidden){up.hidden=true;var ub=$("userbtn");if(ub)ub.setAttribute("aria-expanded","false");}}
function erpDetail(x){
  if(!x._erp)return ERP.customer?'':'<p class="meta">'+(ERP.url?'Prijavite se korisničkim imenom i lozinkom za TKAT':'Prijavite se K-šifrom kupca')+' za vašu cijenu i dostupnost po poslovnicama.</p>';
  var r=x._erp,h='<h3>'+(ERP.url?'Vaša cijena i dostupnost':'Cijena i dostupnost')+' <span class="meta">('+(ERP.url?'TKAT':'DEMO')+' · TMConnect GetErpInformation)</span></h3>'+(ERP.url?'':'<p class="meta">DEMO: prototip nije spojen na BC. Prikazani su MPC i ukupna zaliha iz snimke podataka; vaša cijena s popustom i zaliha po poslovnicama dolaze iz BC-a kad se postavi ERP posrednik.</p>')+'<table class="dett"><tbody>';
  r.prices.forEach(function(p){h+='<tr><th scope="row">'+esc(p.desc||("Cijena "+p.type))+'</th><td>'+eur(p.value)+(p.tax?' s PDV-om':' bez PDV-a')+(p.reb?' · popust '+p.reb+' %':'')+'</td></tr>';});
  r.wh.forEach(function(w){h+='<tr><th scope="row">'+esc(w.name||w.id)+(w.def?' ★':'')+'</th><td>'+(w.qty>=10?'10+':w.qty)+' kom'+(w.state?' · '+esc(w.state.d||w.state.s):'')+'</td></tr>';});
  h+='</tbody></table><details class="tmx"><summary>TMConnect poruke (zadnji upit)</summary><p class="meta">Request</p><pre>'+esc(ERP.last.req.slice(0,6000))+'</pre><p class="meta">Reply</p><pre>'+esc(ERP.last.rep.slice(0,6000))+'</pre></details>';
  return h;}
