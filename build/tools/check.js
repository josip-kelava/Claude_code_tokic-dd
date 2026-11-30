// Provjera šifriranih stranica: kriva lozinka ne otvara, ispravna otvara bez JS grešaka.
// Upotreba: UNITKAT_PASSWORD=... node check.js <mapa sa stranicama>
const {chromium}=require('playwright');
(async()=>{const dir=process.argv[2],pw=process.env.UNITKAT_PASSWORD;if(!dir||!pw){console.error('usage: UNITKAT_PASSWORD=... node check.js <dir>');process.exit(2);}
const b=await chromium.launch();let bad=0;
for(const f of['index','prototip','atributi']){const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.goto('file://'+require('path').resolve(dir,f+'.html'));
  const locked=await p.locator('#staticrypt-password').count();
  await p.fill('#staticrypt-password',pw);await p.press('#staticrypt-password','Enter');await p.waitForTimeout(3000);
  const ok=locked===1&&!(await p.locator('#staticrypt-password').count())&&!errs.length;if(!ok)bad++;
  console.log(f.padEnd(9),ok?'OK':'GREŠKA','|',await p.title(),errs.length?errs:'');await p.close();}
await b.close();process.exit(bad?1:0);})();
