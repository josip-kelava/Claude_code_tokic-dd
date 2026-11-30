# UNI KAT ERP gateway

Posrednik između UNI TKAT-a (preglednik) i Tokićevog **TMConnect V2** servisa. To je isti servis koji zove Topmotive za TKAT i u kojem je sva TKAT logika cijena i zaliha prema BC-u. UNI TKAT tako dobiva iste cijene, popuste i zalihe po poslovnicama kao TKAT.

```
UNI TKAT (preglednik)              posrednik (Tokić server)                     TMConnect V2          BC
  prijava: korisnik + lozinka  ──►  provjera preko TMConnecta             ──►  GetErpInformation ──►
  GetErpInformationRequest     ──►  čist upit sa šiframa artikala +       ──►
  (bez lozinke)                     podaci za prijavu iz sesije
  GetErpInformationReply       ◄──  odgovor bez podataka za prijavu       ◄──
```

- Kupac se prijavljuje **istim korisničkim imenom i lozinkom kao u TKAT**. Posrednik ih provjerava jednim `GetErpInformation` upitom prema TMConnectu (`StatusId` 0 = ispravno).
- Lozinka je samo u memoriji posrednika, dok sesija traje. Nije u pregledniku, kolačiću, logu ni na disku.
- Od upita iz preglednika posrednik uzima samo šifre artikala. Cijeli SOAP upit (`AdditionalIds`, `Credentials`, `ContextId`, `TypeId`…) slaže sam, istim redoslijedom kao TKAT. Preglednik ne može podmetnuti tuđe podatke za prijavu.
- Iz odgovora se prije slanja pregledniku uklanjaju `Credentials`, `SessionId` i `ExternalSessionId`.
- Izložena je samo metoda `GetErpInformation` (čitanje). `SendOrder` namjerno nije, jer „U košaricu“ predaje artikl TKAT-u.

## Pokretanje

Potreban je Node.js 18 ili noviji, bez dodatnih paketa.

```bash
TMC_URL=https://<tmconnect-host>/TMConnectV2/TMConnectV2.svc \
ALLOWED_ORIGIN=https://<stranica-uni-tkat> \
node server.js
```

Adresa TMConnect servisa ide samo u postavke servera, ne u repozitorij i ne u preglednik.

| Varijabla | Značenje |
|---|---|
| `TMC_URL` | TMConnect V2 endpoint (`…/TMConnectV2.svc`, basicHttpsBinding, SOAP 1.1) |
| `ALLOWED_ORIGIN` | jedina stranica koja smije zvati posrednik |
| `TMC_PROBE_SKU` | šifra artikla za provjeru prijave (zadano `186907`) |
| `TMC_ADDITIONAL_IDS`, `TMC_CONTEXT_ID` | kao TKAT: zadano `2=23` i `1` |
| `TMC_AUTH_HEADER` | samo ako TMConnect traži i zaštitu na razini veze (npr. Basic) |
| `TMC_SOAP_NS`, `TMC_SOAP_ACTION` | iz WSDL-a; zadano `http://topmotive.eu/TMConnect` i `…/ITMConnectContract/GetErpInformation` |
| `PORT`, `HOST` | zadano `8080` i `127.0.0.1` (iza reverse proxyja ostaviti `127.0.0.1`) |
| `TRUST_PROXY=1` | samo iza vlastitog reverse proxyja (IIS/nginx), da se za ograničenja koristi stvarna IP adresa iz `X-Forwarded-For` |
| `SESSION_HOURS`, `RATE_LIMIT_PER_MIN`, `LOGIN_FAILS_PER_15MIN` | trajanje sesije (8 h), upiti u minuti (120), neuspjele prijave po IP-u i korisniku (10 u 15 min) |
| `TMC_MODE=bcapi` | rezervni način: izravno BC TKAT OData API (`BC_BASE_URL`, `BC_COMPANY`, `BC_USER`, `BC_PASSWORD`), samo interno uz `ALLOW_DEV_LOGIN=1` |

## Rute

- `POST /login`: tijelo `{"username":"K…","password":"…"}`. Postavlja HttpOnly, Secure kolačić sesije. Podkorisnik `12345K1` šalje se kao korisnik `12345K1` s kupcem `12345`, isto kao u TKAT-u.
- `POST /logout`: briše sesiju.
- `POST /tmconnect/GetErpInformation`: tijelo je `GetErpInformationRequest` (XML), odgovor je `GetErpInformationReply` (XML).
- `GET /health`

## Spajanje prototipa

Bez adrese posrednika prototip radi u **DEMO** načinu, s MPC-om i ukupnom zalihom iz snimke podataka. S adresom posrednika radi isto što i TKAT:

```
…/tkat/prototip.html?erp=https://<posrednik>.tokic.hr
```

Prototip prihvaća samo adrese na domeni `tokic.hr` (i `localhost` za razvoj).

## Sigurnost

- Lozinke kupaca idu samo HTTPS-om, od preglednika do posrednika i od posrednika do TMConnecta. Posrednik upozorava ako `TMC_URL` nije `https://`.
- Kupac je vezan uz sesiju na serveru. Ne može tražiti cijene za drugi račun.
- `ALLOWED_ORIGIN`: CORS i provjera zaglavlja `Origin` na serveru. POST s druge stranice dobiva 403.
- Zaštita od pogađanja lozinke: nakon 10 neuspjelih prijava po IP-u ili korisniku slijedi 15 minuta blokade. Uz to vrijedi ograničenje broja upita po IP-u i sesiji.
- Najviše 100 artikala po upitu. Šifre artikala provjeravaju se uzorkom (`[A-Za-z0-9._/-]{1,20}`).
- Logovi ne sadrže lozinke ni tijela upita. Poruke prema pregledniku su općenite.
- **TMConnect servis treba ostati zatvoren za javnost.** Ako je dostupan s interneta, IT treba ograničiti pristup na Topmotive i ovaj posrednik (popis IP adresa ili mreža).

Testirano na lažnom TMConnect servisu s oblikom stvarnog odgovora. Provjereno je:
- prijava (ispravna i kriva lozinka, podkorisnik);
- redoslijed elemenata prema XSD-u i SOAPAction;
- da odgovor ne sadrži podatke za prijavu;
- 403 za tuđu stranicu i 401 bez sesije;
- blokada nakon 10 krivih lozinki;
- cijeli tok u pregledniku.

## Otvoreno

- Probna prijava na stvarnom TMConnectu, da se potvrdi da kriva lozinka vraća `StatusId` različit od 0.
- **Predaja artikla TKAT košarici**: kasnije.
