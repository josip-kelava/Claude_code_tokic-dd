'use strict';
/*
 * UNI KAT ERP gateway
 *
 * Sits between the UNI KAT web page (browser) and Tokić's TMConnect V2 service – the same service
 * Topmotive/TKAT calls, which holds the TKAT price/stock logic and talks to BC. This service:
 *   1. logs the customer in with their TKAT username and password; TMConnect itself checks them,
 *   2. keeps the password only in server memory for the session (never in the browser, cookies or logs),
 *   3. TMC_MODE=tmconnect (default when TMC_URL is set): takes only the item numbers from the browser's
 *      request, builds a clean GetErpInformationRequest with the session's credentials, calls TMConnect V2
 *      (SOAP 1.1, basicHttpsBinding) and returns its GetErpInformationReply with credentials removed;
 *      TMC_MODE=bcapi: answers from the BC TKAT OData API instead (internal fallback, dev login only),
 *   4. returns the GetErpInformationReply XML to the browser.
 *
 * Only GetErpInformation is exposed. SendOrder is deliberately not exposed: "U košaricu" hands the
 * item over to TKAT, it does not create an order in BC.
 *
 * No external dependencies (Node.js 18+). All settings come from environment variables; nothing
 * secret is stored in this repository.
 */
const http = require('http');
const https = require('https');
const crypto = require('crypto');
const { URL } = require('url');

const cfg = {
  port: +(process.env.PORT || 8080),
  host: process.env.HOST || '127.0.0.1',                     // behind a reverse proxy keep 127.0.0.1
  allowedOrigin: process.env.ALLOWED_ORIGIN || 'https://josip-kelava.github.io',
  tmcUrl: process.env.TMC_URL || process.env.BC_TMCONNECT_URL || '',  // TMConnect V2 endpoint (…/TMConnectV2.svc) – server config only
  mode: (process.env.TMC_MODE || ((process.env.TMC_URL || process.env.BC_TMCONNECT_URL) ? 'tmconnect' : 'bcapi')).toLowerCase().replace(/^soap$/, 'tmconnect'),
  bcBase: process.env.BC_BASE_URL || '',                     // e.g. https://<bc-server>:<port>/<instance>
  bcCompany: process.env.BC_COMPANY || '',                   // company name in BC (test and production differ)
  bcUser: process.env.BC_USER || '',                         // BC web service user – from a secret store, never in the repo
  bcPassword: process.env.BC_PASSWORD || '',
  devLogin: process.env.ALLOW_DEV_LOGIN === '1',             // internal testing only: login with K-code, no password
  soapNs: process.env.TMC_SOAP_NS || 'http://topmotive.eu/TMConnect',          // WSDL targetNamespace
  soapAction: process.env.TMC_SOAP_ACTION || 'http://topmotive.eu/TMConnect/ITMConnectContract/GetErpInformation',
  tmcAdditionalIds: process.env.TMC_ADDITIONAL_IDS || '2=23',  // AdditionalIds as TKAT sends them (key=value,…)
  tmcContextId: process.env.TMC_CONTEXT_ID || '1',
  probeSku: process.env.TMC_PROBE_SKU || '186907',           // item used to check a login against TMConnect
  tmcAuthHeader: process.env.TMC_AUTH_HEADER || '',          // optional transport-level auth for the TMConnect endpoint
  loginFails: +(process.env.LOGIN_FAILS_PER_15MIN || 10),
  trustProxy: process.env.TRUST_PROXY === '1',               // set only when behind IIS/nginx that sets X-Forwarded-For    // failed logins allowed per IP and per username
  sessionHours: +(process.env.SESSION_HOURS || 8),
  maxBody: 1024 * 1024,
  maxItems: +(process.env.MAX_ITEMS || 100),
  maxSessions: +(process.env.MAX_SESSIONS || 5000),
  rateLimit: +(process.env.RATE_LIMIT_PER_MIN || 120),       // requests per minute per session / IP
};
if (cfg.bcBase && /^http:\/\//i.test(cfg.bcBase) && !/^http:\/\/(127\.0\.0\.1|localhost)[:/]/i.test(cfg.bcBase))
  console.warn('WARNING: BC_BASE_URL uses http:// – the BC service password is sent unencrypted. Use https:// or a closed internal network.');
if (cfg.tmcUrl && !/^https:\/\//i.test(cfg.tmcUrl) && !/^http:\/\/(127\.0\.0\.1|localhost)[:/]/i.test(cfg.tmcUrl))
  console.warn('WARNING: TMC_URL is not https:// – customer passwords would be sent unencrypted.');
if (cfg.devLogin) console.warn('WARNING: ALLOW_DEV_LOGIN=1 – anyone who can reach this service can log in with any customer number. Internal testing only.');

const sessions = new Map(); // sid -> { customerId, username, password, exp, homeLocations } – memory only, never persisted or logged
setInterval(() => { const now = Date.now(); for (const [k, v] of sessions) if (v.exp < now) sessions.delete(k); for (const [k, v] of hits) if (v.t < now - 60e3) hits.delete(k); for (const [k, v] of loginFails) if (v.t < now - 15 * 60e3) loginFails.delete(k); }, 60e3).unref();
const hits = new Map(); // key -> { t, n }  (simple fixed-window rate limit)
function limited(key) {
  const now = Date.now(), h = hits.get(key);
  if (!h || h.t < now - 60e3) { hits.set(key, { t: now, n: 1 }); return false; }
  return ++h.n > cfg.rateLimit;
}
const SKU_RE = /^[A-Za-z0-9._\/-]{1,20}$/;

function xe(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

function cors(req, res) {
  const origin = req.headers.origin;
  if (origin && origin === cfg.allowedOrigin) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Access-Control-Allow-Credentials', 'true');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Vary', 'Origin');
  }
}

function send(res, code, body, type) {
  res.writeHead(code, { 'Content-Type': type || 'text/plain; charset=utf-8', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer' });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on('data', c => { size += c.length; if (size > cfg.maxBody) { reject(new Error('too large')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function getSession(req) {
  const m = /(?:^|;\s*)unikat_sid=([a-f0-9]{64})/.exec(req.headers.cookie || '');
  if (!m) return null;
  const s = sessions.get(m[1]);
  if (!s || s.exp < Date.now()) { sessions.delete(m[1]); return null; }
  return s;
}

function errorReply(msg) {
  return '<?xml version="1.0"?>\n<GetErpInformationReply xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">' +
    '<StatusId>-1</StatusId><ErrorMessage>' + xe(msg) + '</ErrorMessage><TimeStamp>' + new Date().toISOString() + '</TimeStamp></GetErpInformationReply>';
}

/* ---------- TMConnect V2 (SOAP 1.1, document/literal, namespace http://topmotive.eu/TMConnect) ---------- */
const GUID_RE = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;
/* Only item numbers (and the browser's item GUIDs, so the reply can be matched) are taken from the browser. */
function articlesFromBrowser(xml) {
  const seen = new Set(), out = [];
  for (const m of xml.matchAll(/<ArticleTmf>([\s\S]*?)<\/ArticleTmf>/g)) {
    const g = (/<Guid>\s*([^<]*?)\s*<\/Guid>/.exec(m[1]) || [])[1] || '', sku = ((/<ArticleIdErp>([^<]*)<\/ArticleIdErp>/.exec(m[1]) || [])[1] || '').trim();
    const desc = xe(((/<Description>([^<]*)<\/Description>/.exec(m[1]) || [])[1] || '').replace(/&(lt|gt|quot|apos|amp);/g, (_, e) => ({ lt: '<', gt: '>', quot: '"', apos: "'", amp: '&' })[e]).slice(0, 200));
    if (!SKU_RE.test(sku)) continue;
    const guid = GUID_RE.test(g) && !seen.has(g) ? g : crypto.randomUUID(); seen.add(guid);
    out.push({ guid, sku, desc });
  }
  return out;
}
/* Same element order as the XSD (XmlSerializer ignores elements that are out of order). */
function tmcRequest(arts, s) {
  const addIds = cfg.tmcAdditionalIds.split(',').map(x => x.split('=')).filter(x => x.length === 2)
    .map(([k, v]) => '<KeyValueItem><Key>' + xe(k.trim()) + '</Key><Value>' + xe(v.trim()) + '</Value></KeyValueItem>').join('');
  const tmfs = arts.map(a => '<ArticleTmf><Guid>' + a.guid + '</Guid><AdditionalIdentifiers /><Description>' + a.desc + '</Description><ArticleIdErp>' + xe(a.sku) +
    '</ArticleIdErp><Type>0</Type></ArticleTmf>').join('');
  const infos = arts.map((a, i) => '<ErpInformation><Guid>' + crypto.randomUUID() + '</Guid><AdditionalIdentifiers /><Item><Guid>' + a.guid +
    '</Guid><Type>ArticleTmf</Type></Item><RequestedQuantity>1.0</RequestedQuantity><SortId>' + i + '</SortId><StatusInformation /><Prices /><LinkedItemsCollections /><Warehouses /><Memos /><SpecialIcons /><ControlIndicators /></ErpInformation>').join('');
  const req = '<request xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">' +
    '<AdditionalIds>' + addIds + '</AdditionalIds>' +
    '<Credentials><CatalogUserCredentials><Username>' + xe(s.username) + '</Username><Password>' + xe(s.password) + '</Password><CustomerId>' + xe(s.customerId) +
    '</CustomerId></CatalogUserCredentials><IsEncrypted>false</IsEncrypted></Credentials>' +
    '<LanguageCodeIso639_1>hr</LanguageCodeIso639_1><ContextId>' + xe(cfg.tmcContextId) + '</ContextId><TimeStamp>' + new Date().toISOString() + '</TimeStamp><SecurityMode>Default</SecurityMode>' +
    '<MasterData><Articles /><ArticleTmfs>' + tmfs + '</ArticleTmfs><RepairTimes /><ItemsCollections /><Tours /><Vehicles /><Customers /><TextBlocks /><DispatchTypes /><SelectionListItems /><AvailabilityStates /><Icons /><Addresses /><AdvertisementArticle /></MasterData>' +
    '<ErpArticleInformation>' + infos + '</ErpArticleInformation><TypeId>1</TypeId><SelectedOrderOptions /></request>';
  return '<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><GetErpInformation xmlns="' + xe(cfg.soapNs) + '">' +
    req + '</GetErpInformation></s:Body></s:Envelope>';
}
/* SOAP reply → plain GetErpInformationReply for the browser; anything credential-like is removed. */
function tmcReply(xml) {
  const fault = /<(?:\w+:)?Fault\b[\s\S]*?<faultstring[^>]*>([\s\S]*?)<\/faultstring>/.exec(xml);
  if (fault) { const e = new Error('SOAP fault'); e.detail = fault[1].slice(0, 300); throw e; }
  const m = /<((?:\w+:)?GetErpInformationResult)\b([^>]*)>([\s\S]*)<\/\1>/.exec(xml);
  if (!m) throw new Error('unexpected TMConnect reply');
  const ns = new Map();
  for (const tag of (xml.slice(0, m.index).match(/<[A-Za-z][^>]*>/g) || []).concat(['<x' + m[2] + '>']))
    for (const a of tag.matchAll(/\sxmlns(:\w+)?="([^"]*)"/g)) ns.set(a[1] || '', a[2]);
  const decl = [...ns].map(([p, u]) => ' xmlns' + p + '="' + xe(u).replace(/"/g, '&quot;') + '"').join('');
  const inner = m[3].replace(/<((?:\w+:)?)Credentials\b[\s\S]*?<\/\1Credentials>|<(?:\w+:)?Credentials\s*\/>/g, '')
    .replace(/<((?:\w+:)?)(SessionId|ExternalSessionId)\b[^>]*>[\s\S]*?<\/\1\2>/g, '');
  const status = +((/<(?:\w+:)?StatusId>\s*(-?\d+)\s*</.exec(inner) || [])[1] || -1);
  const err = ((/<(?:\w+:)?ErrorMessage>([\s\S]*?)</.exec(inner) || [])[1] || '') + ' ' + ((/<(?:\w+:)?ErrorCode>([\s\S]*?)</.exec(inner) || [])[1] || '');
  return { status, err: err.trim(), xml: '<?xml version="1.0"?>\n<GetErpInformationReply' + decl + '>' + inner + '</GetErpInformationReply>' };
}
function postTmc(payload) {
  return new Promise((resolve, reject) => {
    const u = new URL(cfg.tmcUrl), lib = u.protocol === 'https:' ? https : http;
    const headers = { 'Content-Type': 'text/xml; charset=utf-8', SOAPAction: '"' + cfg.soapAction + '"', 'Content-Length': Buffer.byteLength(payload) };
    if (cfg.tmcAuthHeader) headers.Authorization = cfg.tmcAuthHeader;
    const r = lib.request(u, { method: 'POST', headers, timeout: 20000 }, res => {
      const chunks = []; let size = 0;
      res.on('data', c => { size += c.length; if (size > 20 * 1024 * 1024) r.destroy(new Error('reply too large')); else chunks.push(c); });
      res.on('end', () => resolve({ status: res.statusCode, body: Buffer.concat(chunks).toString('utf8') }));
    });
    r.on('timeout', () => r.destroy(new Error('TMConnect timeout')));
    r.on('error', reject);
    r.end(payload);
  });
}
async function tmcGetErp(arts, s) {
  const r = await postTmc(tmcRequest(arts, s));   // never log the payload: it contains the password
  if (r.status >= 400 && !/GetErpInformationResult/.test(r.body)) throw new Error('TMConnect HTTP ' + r.status);
  return tmcReply(r.body);
}
/* Customer number as TKAT sends it: K-customers use the K-code for both fields; sub-users like 12345K1 belong to customer 12345. */
function customerOf(username) {
  const m = /^(\d+)K\d+$/i.exec(username);
  return m ? m[1] : username;
}
const loginFails = new Map(); // key -> { t, n }
function loginBlocked(key) { const f = loginFails.get(key); return !!f && f.t > Date.now() - 15 * 60e3 && f.n >= cfg.loginFails; }
function loginFailed(key) { const f = loginFails.get(key); if (!f || f.t < Date.now() - 15 * 60e3) loginFails.set(key, { t: Date.now(), n: 1 }); else f.n++; }

/* ---------- BC TKAT API (OData unbound actions) ---------- */
function bcAction(name, customerNo, skus) {
  const u = new URL(cfg.bcBase.replace(/\/$/, '') + '/ODataV4/TKATApiMgmt_' + name + '/?company=' + encodeURIComponent(cfg.bcCompany));
  const body = JSON.stringify({ customerNo, data: JSON.stringify({ items: skus.map(itemNo => ({ itemNo })) }) });
  return new Promise((resolve, reject) => {
    const lib = u.protocol === 'https:' ? https : http;
    const headers = { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body),
      Authorization: 'Basic ' + Buffer.from(cfg.bcUser + ':' + cfg.bcPassword).toString('base64') };
    const r = lib.request(u, { method: 'POST', headers, timeout: 15000 }, res => {
      const chunks = []; res.on('data', c => chunks.push(c));
      res.on('end', () => {
        const txt = Buffer.concat(chunks).toString('utf8');
        if (res.statusCode !== 200) return reject(new Error(name + ' HTTP ' + res.statusCode));
        try { const j = JSON.parse(txt); let v = j.value; if (typeof v === 'string') { try { v = JSON.parse(v); } catch (e) {} } resolve(v); }
        catch (e) { reject(new Error(name + ' invalid JSON')); }
      });
    });
    r.on('timeout', () => r.destroy(new Error(name + ' timeout')));
    r.on('error', reject);
    r.end(body);
  });
}
/* Field mapping per "TKAT API Management Documentation" (codeunit 50048 "TKAT API Mgmt. TQBC") and real BC replies. */
function unwrap(v, method) {
  const r = v && typeof v === 'object' ? (v[method + 'Result'] || Object.values(v).find(x => x && typeof x === 'object' && 'items' in x)) : null;
  if (!r) throw new Error(method + ': unexpected reply');
  if (String(r.status).toUpperCase() !== 'OK') throw new Error(method + ': ' + (r.errorDescription || r.status));
  return r.items || [];
}
function mapPrices(v) {
  const out = {};
  for (const r of unwrap(v, 'itemPriceList')) {
    if (!r.itemNo) continue;
    const price = +r.price || 0, disc = +r.discountPct || 0, vat = r.vat == null ? 25 : +r.vat;
    out[String(r.itemNo)] = price > 0 ? { price, disc, vat, incl: r.priceInclVat !== false, cur: r.priceCurrency || 'EUR', action: !!r.itemOnAction,
      actionTo: r.actionToDate || '', customer: Math.round(price * (100 - disc)) / 100 } : { restrictedPrice: true };
  }
  return out;
}
function mapStock(v) {
  const out = {};
  for (const r of unwrap(v, 'itemStockList')) {
    if (!r.itemNo) continue;
    const loc = String(r.locationCode || ''), store = String(r.storeCode || '');
    const name = loc && store && loc !== store ? store + ' na skl. *' + loc + '* - ' + (r.address || '') : (store || loc) + '  - ' + (r.address || '');
    (out[String(r.itemNo)] = out[String(r.itemNo)] || []).push({ loc, name, qty: Math.max(0, +r.availableInventory || 0), def: false });
  }
  return out;
}
function mapPartnerStock(v) {
  const out = {};
  for (const r of unwrap(v, 'itemPartnerStockList')) {
    if (!r.itemNo) continue;
    const partner = String(r.partnerCode || 'PARTNER'), loc = String(r.locationCode || '');
    (out[String(r.itemNo)] = out[String(r.itemNo)] || []).push({ loc: 'PARTNER:' + partner + ':' + loc, name: partner + ' – skladište ' + loc,
      qty: Math.max(0, +r.inventory || 0), def: false, partner });
  }
  return out;
}
/* CustomerInfo: only fields the gateway needs are kept (no name/address in the session or the browser). */
function customerInfo(customerNo) {
  const u = new URL(cfg.bcBase.replace(/\/$/, '') + '/ODataV4/TKATApiMgmt_CustomerInfo/?company=' + encodeURIComponent(cfg.bcCompany));
  const body = JSON.stringify({ data: JSON.stringify({ customers: [{ customerNo }] }) });
  return new Promise((resolve, reject) => {
    const lib = u.protocol === 'https:' ? https : http;
    const r = lib.request(u, { method: 'POST', timeout: 15000, headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body),
      Authorization: 'Basic ' + Buffer.from(cfg.bcUser + ':' + cfg.bcPassword).toString('base64') } }, res => {
      const chunks = []; res.on('data', c => chunks.push(c));
      res.on('end', () => {
        try {
          if (res.statusCode !== 200) throw new Error('CustomerInfo HTTP ' + res.statusCode);
          let v = JSON.parse(Buffer.concat(chunks).toString('utf8')).value; if (typeof v === 'string') v = JSON.parse(v);
          const rr = v.customerListResult || {};
          if (String(rr.status).toUpperCase() !== 'OK') throw new Error('CustomerInfo: ' + (rr.errorDescription || rr.status));
          const c = (rr.customers || []).find(x => String(x.customerNo).toUpperCase() === customerNo);
          if (!c) return resolve(null);
          resolve({ blocked: String(c.blocked || '').trim() !== '', homeLocations: [c.locationCode, c.parentShopLinkedInvetory].filter(Boolean).map(String) });
        } catch (e) { reject(e); }
      });
    });
    r.on('timeout', () => r.destroy(new Error('CustomerInfo timeout')));
    r.on('error', reject); r.end(body);
  });
}
function mapRestriction(v) {
  const out = {};
  for (const r of unwrap(v, 'itemStockList')) if (r.itemNo) out[String(r.itemNo)] = !!r.isRestricted;
  return out;
}
const S_MAT = 'bc13a0a1-e6f7-9f45-0bc1-5892b1d4663e', S_DOST = '86e0a0a3-61b5-16cd-edd7-322dee5a64a7', S_NE = '4f29804c-ca7a-9ec3-2f03-e0230a4deb79', S_NO = 'dd73b12f-c171-d4ba-785f-e5f77d902eed', S_BARTOG = 'b12e7a03-60d7-61a5-c5d1-eac1633d60bb';
const STATES = '<AvailabilityStates><AvailabilityState><Guid>' + S_MAT + '</Guid><Type>2</Type><ShortDescription>Matična</ShortDescription><Description>Dostupno u matičnoj poslovnici</Description></AvailabilityState>' +
  '<AvailabilityState><Guid>' + S_DOST + '</Guid><Type>2</Type><ShortDescription>Dostupno</ShortDescription><Description>Dostupno</Description></AvailabilityState>' +
  '<AvailabilityState><Guid>' + S_NE + '</Guid><Type>4</Type><ShortDescription>Nedost.</ShortDescription><Description>Nedostupno</Description></AvailabilityState>' +
  '<AvailabilityState><Guid>' + S_BARTOG + '</Guid><Type>2</Type><ShortDescription>BARTOG</ShortDescription><Description>BARTOG</Description></AvailabilityState>' +
  '<AvailabilityState><Guid>' + S_NO + '</Guid><Type>10</Type><ShortDescription>Nije moguće naručiti</ShortDescription><Description>Nije moguće naručiti</Description></AvailabilityState></AvailabilityStates>';
async function answerFromBcApi(reqXml, customerNo, homeLocations) {
  const arts = [...reqXml.matchAll(/<ArticleTmf>[\s\S]*?<Guid>([^<]+)<\/Guid>[\s\S]*?<ArticleIdErp>([^<]*)<\/ArticleIdErp>[\s\S]*?<\/ArticleTmf>/g)].map(m => ({ guid: m[1], sku: m[2].trim() }));
  const skus = [...new Set(arts.map(a => a.sku).filter(x => SKU_RE.test(x)))];
  if (!skus.length) throw new Error('no valid item numbers');
  const [pv, sv, rv, ps] = await Promise.all([bcAction('GetItemsPrice', customerNo, skus), bcAction('GetItemsStock', customerNo, skus),
    bcAction('GetItemsRestricition', customerNo, skus).catch(() => null), bcAction('GetItemsPartnerStock', customerNo, skus).catch(() => null)]);
  const P = mapPrices(pv), W = mapStock(sv), R = rv ? mapRestriction(rv) : {}, PS = ps ? mapPartnerStock(ps) : {};
  const home = new Set(homeLocations || []);
  for (const k in W) for (const x of W[k]) x.def = home.has(x.loc);
  const infos = arts.map((a, i) => {
    const p = P[a.sku], w = (W[a.sku] || []).concat(PS[a.sku] || []), restricted = R[a.sku] === true;
    const price = (type, desc, value, reb) => '<Price><Guid>' + crypto.randomUUID() + '</Guid><Type>' + type + '</Type><Description>' + desc + '</Description><Value>' + value.toFixed(2) +
      '</Value><RebateProcent>' + reb + '</RebateProcent><CurrencyCode_Iso_4217>' + xe(p.cur) + '</CurrencyCode_Iso_4217><VAT>' + p.vat + '</VAT><TaxIncluded>' + p.incl + '</TaxIncluded></Price>';
    const prices = (!p || p.restrictedPrice) ? '<Prices />' : '<Prices>' + price(4, p.incl ? 'MPC s popustom' : 'VPC s popustom', p.customer, p.disc) + price(5, p.incl ? 'MPC' : 'VPC', p.price, 0) + '</Prices>';
    const memo = p && p.action ? '<Memos><Memo><Type>0</Type><Text>Akcija' + (p.actionTo ? ' do ' + xe(p.actionTo) : '') + '</Text></Memo></Memos>' : '';
    const mat = w.some(x => x.def && x.qty > 0), any = w.some(x => x.qty > 0);
    const whs = '<Warehouses>' + w.map(x => '<Warehouse><Guid>' + crypto.randomUUID() + '</Guid><Id>' + xe(x.loc) + '</Id><Name>' + xe(x.name) + '</Name><Quantities><Quantity><Value>' + Math.min(x.qty, 10).toFixed(1) +
      '</Value><AvailabilityState><Guid>' + (x.qty > 0 ? (x.partner === 'BARTOG' ? S_BARTOG : S_DOST) : S_NE) + '</Guid><Type>AvailabilityState</Type></AvailabilityState></Quantity></Quantities><IsDefault>' + x.def + '</IsDefault></Warehouse>').join('') + '</Warehouses>';
    return '<ErpInformation><Guid>00000000-0000-0000-0000-000000000000</Guid><Item><Guid>' + xe(a.guid) + '</Guid><Type>ArticleTmf</Type></Item><RequestedQuantity>1.0</RequestedQuantity><SortId>' + i + '</SortId>' +
      '<AvailabilityState><Guid>' + (restricted ? S_NO : mat ? S_MAT : any ? S_DOST : S_NE) + '</Guid><Type>AvailabilityState</Type></AvailabilityState>' + prices + whs + memo + '</ErpInformation>';
  }).join('');
  const md = (reqXml.match(/<MasterData>[\s\S]*?<\/MasterData>/) || ['<MasterData />'])[0].replace(/<AvailabilityStates\s*\/>|<AvailabilityStates>[\s\S]*?<\/AvailabilityStates>/, STATES);
  return '<?xml version="1.0"?>\n<GetErpInformationReply xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><StatusId>0</StatusId><ErrorMessage>OK</ErrorMessage><TimeStamp>' +
    new Date().toISOString() + '</TimeStamp>' + md + '<ErpArticleInformation>' + infos + '</ErpArticleInformation><TypeId>1</TypeId></GetErpInformationReply>';
}

async function handle(req, res) {
  cors(req, res);
  if (req.method === 'OPTIONS') return send(res, 204, '');
  const path = new URL(req.url, 'http://x').pathname;
  // Server-side origin check (CORS alone does not stop cross-site POSTs from being sent)
  if (req.method === 'POST' && req.headers.origin && req.headers.origin !== cfg.allowedOrigin) return send(res, 403, 'forbidden');
  // X-Forwarded-For only behind our own reverse proxy (TRUST_PROXY=1), otherwise a client could fake its IP
  const ip = String((cfg.trustProxy && req.headers['x-forwarded-for']) || req.socket.remoteAddress || '').split(',').pop().trim();
  if (req.method === 'POST' && limited('ip:' + ip)) return send(res, 429, 'too many requests');

  if (req.method === 'POST' && path === '/login') {
    let b; try { b = JSON.parse(await readBody(req)); } catch (e) { return send(res, 400, 'bad request'); }
    const username = String(b.username || b.customerId || '').trim().toUpperCase();
    if (!/^[A-Z0-9-]{3,20}$/.test(username)) return send(res, 400, 'bad request');
    if (sessions.size >= cfg.maxSessions) return send(res, 503, 'busy');
    if (cfg.mode === 'tmconnect') {
      // TKAT login: TMConnect checks username + password itself (same credentials Topmotive sends).
      const password = String(b.password || '');
      if (!password || password.length > 200) return send(res, 400, 'bad request');
      if (!cfg.tmcUrl) return send(res, 503, 'TMC_URL nije postavljen');
      if (loginBlocked('ip:' + ip) || loginBlocked('u:' + username)) return send(res, 429, 'Previše neuspjelih prijava, pokušajte za 15 minuta');
      const cand = { username, password, customerId: customerOf(username) };
      let ok = false;
      try { const r = await tmcGetErp([{ guid: crypto.randomUUID(), sku: cfg.probeSku, desc: '' }], cand); ok = r.status === 0; }
      catch (e) { if (!e.detail) { console.error('TMConnect login check failed:', e.message); return send(res, 502, 'TMConnect nije dostupan'); } }
      if (!ok) { loginFailed('ip:' + ip); loginFailed('u:' + username); console.warn('login rejected for', username); return send(res, 401, 'Pogrešno korisničko ime ili lozinka'); }
      const sid = crypto.randomBytes(32).toString('hex');
      sessions.set(sid, { ...cand, homeLocations: [], exp: Date.now() + cfg.sessionHours * 3600e3 });
      res.setHeader('Set-Cookie', 'unikat_sid=' + sid + '; HttpOnly; Secure; SameSite=None; Path=/; Max-Age=' + cfg.sessionHours * 3600);
      return send(res, 200, JSON.stringify({ customerId: cand.customerId, username }), 'application/json');
    }
    // bcapi mode: the BC TKAT API is called with a service account + customerNo and does not check the customer's
    // password, so only internal dev logins are possible there.
    const customerId = username;
    if (!cfg.devLogin) return send(res, 501, 'Prijava kupca nije dostupna u bcapi načinu (koristite TMC_MODE=tmconnect)');
    let info = null;
    if (cfg.mode === 'bcapi') {
      try { info = await customerInfo(customerId); } catch (e) { console.error('CustomerInfo failed:', e.message); return send(res, 502, 'BC nije dostupan'); }
      if (!info || info.blocked) return send(res, 403, 'Kupac ne postoji ili je blokiran');
    }
    const sid = crypto.randomBytes(32).toString('hex');
    sessions.set(sid, { customerId, username: customerId, password: '', homeLocations: info ? info.homeLocations : [], exp: Date.now() + cfg.sessionHours * 3600e3 });
    res.setHeader('Set-Cookie', 'unikat_sid=' + sid + '; HttpOnly; Secure; SameSite=None; Path=/; Max-Age=' + cfg.sessionHours * 3600);
    return send(res, 200, JSON.stringify({ customerId }), 'application/json');
  }

  if (req.method === 'POST' && path === '/logout') {
    const m = /(?:^|;\s*)unikat_sid=([a-f0-9]{64})/.exec(req.headers.cookie || '');
    if (m) sessions.delete(m[1]);
    res.setHeader('Set-Cookie', 'unikat_sid=; HttpOnly; Secure; SameSite=None; Path=/; Max-Age=0');
    return send(res, 204, '');
  }

  if (req.method === 'POST' && path === '/tmconnect/GetErpInformation') {
    const s = getSession(req);
    if (!s) return send(res, 401, errorReply('Niste prijavljeni'), 'application/xml; charset=utf-8');
    let xml; try { xml = await readBody(req); } catch (e) { return send(res, 413, errorReply('Upit je prevelik'), 'application/xml; charset=utf-8'); }
    if (!/<GetErpInformationRequest\b/.test(xml)) return send(res, 400, errorReply('Očekivan GetErpInformationRequest'), 'application/xml; charset=utf-8');
    if ((xml.match(/<ErpInformation>/g) || []).length > cfg.maxItems) return send(res, 400, errorReply('Previše artikala u jednom upitu'), 'application/xml; charset=utf-8');
    if (cfg.mode === 'bcapi') {
      if (!cfg.bcBase || !cfg.bcUser || !cfg.bcCompany) return send(res, 503, errorReply('BC_BASE_URL / BC_COMPANY / BC_USER nisu postavljeni'), 'application/xml; charset=utf-8');
      if (limited('s:' + s.customerId)) return send(res, 429, errorReply('Previše upita'), 'application/xml; charset=utf-8');
      try { return send(res, 200, await answerFromBcApi(xml, s.customerId, s.homeLocations), 'application/xml; charset=utf-8'); }
      catch (e) {
        if (e.message === 'no valid item numbers') return send(res, 400, errorReply('Neispravne šifre artikala'), 'application/xml; charset=utf-8');
        console.error('BC API failed:', e.message); return send(res, 502, errorReply('BC nije dostupan'), 'application/xml; charset=utf-8');
      }
    }
    if (cfg.mode !== 'tmconnect') return send(res, 503, errorReply('Nepoznat TMC_MODE'), 'application/xml; charset=utf-8');
    if (!cfg.tmcUrl) return send(res, 503, errorReply('TMC_URL nije postavljen'), 'application/xml; charset=utf-8');
    if (limited('s:' + s.username)) return send(res, 429, errorReply('Previše upita'), 'application/xml; charset=utf-8');
    const arts = articlesFromBrowser(xml);
    if (!arts.length) return send(res, 400, errorReply('Neispravne šifre artikala'), 'application/xml; charset=utf-8');
    try { return send(res, 200, (await tmcGetErp(arts, s)).xml, 'application/xml; charset=utf-8'); }
    catch (e) {
      console.error('TMConnect request failed:', e.message, e.detail || ''); // never log the request: it contains the password
      return send(res, 502, errorReply('TMConnect nije dostupan'), 'application/xml; charset=utf-8');
    }
  }

  if (req.method === 'GET' && path === '/health') return send(res, 200, 'ok');
  return send(res, 404, 'not found');
}

http.createServer((req, res) => { handle(req, res).catch(e => { console.error(e.message); send(res, 500, 'error'); }); })
  .listen(cfg.port, cfg.host, () => console.log('UNI KAT ERP gateway on :' + cfg.port + ' [' + cfg.mode + '] → ' + (cfg.mode === 'bcapi' ? (cfg.bcBase || '(BC_BASE_URL not set)') : (cfg.tmcUrl || '(TMC_URL not set)'))));
