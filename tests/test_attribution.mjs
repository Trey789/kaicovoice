import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
const path = new URL('../assets/attribution.js', import.meta.url);
const script = existsSync(path) ? readFileSync(path, 'utf8') : '';
function visit({url='https://www.kaicovoice.com/industries/hvac', referrer='', storage=new Map(), blocked=false, now=1000000}={}) {
  let clock=now; const location = new URL(url), listeners = {};
  const link = {href:'https://cal.com/kaicovoice/demo'};
  const context = vm.createContext({ URL, URLSearchParams, Date: {now:()=>clock}, window:{location},
    sessionStorage: {getItem:k=>{if(blocked)throw Error();return storage.get(k)||null;},setItem:(k,v)=>{if(blocked)throw Error();storage.set(k,v);}},
    document:{referrer,querySelector:()=>({href:'https://www.kaicovoice.com'+location.pathname}),querySelectorAll:()=>[link],addEventListener:(n,f)=>listeners[n]=f},
  });
  vm.runInContext(script,context);
  listeners.DOMContentLoaded?.();
  return {read:()=>JSON.parse(JSON.stringify(context.window.kaicoAttribution?.() ?? null)),advance:n=>clock+=n,click:()=>listeners.click?.({target:{closest:()=>link}}),value:JSON.parse(JSON.stringify(context.window.kaicoAttribution?.() ?? null)),storage,link};
}
test('first touch survives internal and Spanish navigation without private query fields',()=>{
  const first=visit({url:'https://www.kaicovoice.com/industries/hvac?utm_source=newsletter&utm_medium=email&utm_campaign=heat&utm_term=repair&utm_content=button&email=private@example.test&invite=secret'});
  const next=visit({url:'https://www.kaicovoice.com/es/start?need=phone',referrer:'https://www.kaicovoice.com/industries/hvac',storage:first.storage});
  assert.deepEqual(next.value,{source:'newsletter',medium:'email',campaign:'heat',keyword:'repair',content:'button',click_id:'',landing_page:'/industries/hvac'});
  assert.doesNotMatch([...first.storage.values()].join(''),/private|secret|invite|email=/);
});
test('Google referral remains a referral, not an AI or organic claim',()=>{
  const result=visit({referrer:'https://www.google.com/search?q=private-query'});
  assert.equal(result.value?.source,'www.google.com');
  assert.equal(result.value?.medium,'referral');
  assert.doesNotMatch(JSON.stringify(result.value),/private-query|organic|ai_overview/);
});
test('blocked storage and no referrer retain a useful unknown source',()=>{
  const result=visit({blocked:true});
  assert.equal(result.value?.source,'unknown');
  assert.equal(result.value?.landing_page,'/industries/hvac');
});
test('expired or corrupt storage does not attribute a new visit to an old campaign',()=>{
  const first=visit({url:'https://www.kaicovoice.com/industries/hvac?utm_source=old'});
  assert.equal(visit({storage:first.storage,now:3000000}).value?.source,'unknown');
  const broken=first.storage;for(const key of broken.keys())broken.set(key,'{broken');
  assert.equal(visit({storage:broken}).value?.source,'unknown');
});
test('Cal.com retains supported campaign fields and uses entry page when content is absent',()=>{
  const result=visit({url:'https://www.kaicovoice.com/industries/hvac?utm_source=google&utm_medium=cpc&utm_campaign=hvac&utm_term=answering'});
  const query=new URL(result.link.href).searchParams;
  assert.equal(query.get('utm_source'),'google');assert.equal(query.get('utm_campaign'),'hvac');
  assert.equal(query.get('utm_term'),'answering');assert.equal(query.get('utm_content'),'/industries/hvac');
});
test('untrusted campaign fields are bounded',()=>{
  const result=visit({url:'https://www.kaicovoice.com/?utm_campaign='+ 'x'.repeat(1000)});
  assert.equal(result.value?.campaign.length,200);
});

for (const lang of ['', 'es/']) for (const [tradeKey, tradeLabel] of [['hvac','HVAC'],['plumbing','Plumbing'],['electrical','Electrical']]) {
  test(`${lang || 'en/'} ${tradeLabel} enquiry preselects phone and trade without touching consent`,()=>{
    const html=readFileSync(new URL('../src/pages/'+lang+'start.html',import.meta.url),'utf8');
    const code=html.match(/<script>([\s\S]*?)<\/script>/)[1];
    const phone={checked:false},trade={value:''},sms={checked:false};
    const context=vm.createContext({URLSearchParams,window:{location:{search:'?need=phone&trade='+tradeKey}},
      document:{getElementById:id=>id==='lf-trade'?trade:null,querySelector:s=>s.includes('Phone answering')?phone:s.includes('sms')?sms:null,querySelectorAll:()=>[]}});
    vm.runInContext(code,context);
    assert.equal(phone.checked,true);assert.equal(trade.value,tradeLabel);assert.equal(sms.checked,false);
  });
}

for (const lang of ['', '.es']) for (const demo of [false,true]) {
  test(`${lang || 'English'} ${demo?'callback':'enquiry'} sends acquisition fields with existing consent contract`,async()=>{
    const html=readFileSync(new URL('../src/partials/footer'+lang+'.html',import.meta.url),'utf8');
    const code=demo?html.match(/  var cm = document.getElementById\('callMe'\);[\s\S]*?^  }/m)[0]:html.match(/\(function \(\) {\n  var form = document.getElementById\('leadForm'\);[\s\S]*?\n}\)\(\);/)[0];
    let submit,posted;
    const blank=()=>({value:'',checked:false,hidden:true,classList:{toggle(){}},focus(){},getAttribute(){return null;}});
    const fields=new Map(),element=s=>{if(!fields.has(s))fields.set(s,blank());return fields.get(s);};
    const form={querySelector:element,querySelectorAll:()=>[],addEventListener:(event,fn)=>submit=fn};
    for(const [s,v] of Object.entries(demo?{'#cm-name':'Fixture','#cm-phone':'9185550123','#cm-trade':'HVAC'}:{'[name="name"]':'Fixture','[name="business"]':'Fictional HVAC','[name="trade"]':'HVAC','[name="phone"]':'9185550123','[name="item"]':'front-door'}))element(s).value=v;
    element('#cm-consent').checked=true;
    const attribution={source:'newsletter',medium:'email',landing_page:'/industries/hvac'};
    const context=vm.createContext({Date,Math,JSON,sessionStorage:{getItem(){},setItem(){},removeItem(){}},
      document:{getElementById:id=>(id===(demo?'callMe':'leadForm'))?form:blank()},window:{location:{pathname:'/start'},kaicoAttribution:()=>attribution,addEventListener(){}},
      fetch:(url,options)=>{posted={url,...JSON.parse(options.body)};return Promise.resolve({ok:true,json:()=>Promise.resolve({ok:true})});}});
    vm.runInContext(code,context);submit({preventDefault(){}});await new Promise(r=>setImmediate(r));
    assert.deepEqual(posted.attribution,attribution);
    assert.equal(posted.source,demo?'web_demo':'web_form');
    if(demo){assert.equal(posted.consent,true);assert.equal(posted.consent_version,'2026-09-10');}
    else {assert.equal(posted.sms_consent,false);assert.equal(posted.sms_consent_lang,lang?'es':'en');}
  });
}


test('an open document expires before form reads and Cal navigation',()=>{
  const page=visit({url:'https://www.kaicovoice.com/industries/hvac?utm_source=old'});
  page.advance(1800001);assert.equal(page.read().source,'unknown');
  page.click();assert.equal(new URL(page.link.href).searchParams.get('utm_source'),'unknown');
});
test('a tagged calendar booking keeps both creative and original entry page',()=>{
  const page=visit({url:'https://www.kaicovoice.com/industries/hvac?utm_content=creative-42'});
  const content=new URL(page.link.href).searchParams.get('utm_content');
  assert.match(content,/creative-42/);assert.match(content,/industries\/hvac/);
});
test('owned app referrals are internal and external hostname fallback is bounded',()=>{
  assert.equal(visit({referrer:'https://app.kaicovoice.com/dashboard'}).value.source,'unknown');
  const host=['a'.repeat(60),'b'.repeat(60),'c'.repeat(60),'d'.repeat(30),'test'].join('.');
  assert.ok(visit({referrer:'https://'+host+'/'}).value.source.length<=200);
});
test('stored landing-page queries are stripped before forwarding',()=>{
  const page=visit();for(const [key,value] of page.storage){const data=JSON.parse(value);data.touch.landing_page='/start?invite=private#secret';page.storage.set(key,JSON.stringify(data));}
  const next=visit({storage:page.storage});assert.equal(next.value.landing_page,'/start');
  assert.doesNotMatch(next.link.href,/private|secret/);
});

for (const unsafe of ['__proto__','constructor','unlisted']) test(`unknown trade ${unsafe} cannot prefill a request`,()=>{
  const html=readFileSync(new URL('../src/pages/start.html',import.meta.url),'utf8');
  const code=html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const phone={checked:false},trade={value:''},language={search:''};
  vm.runInNewContext(code,{URLSearchParams,window:{location:{search:'?need=phone&trade='+unsafe}},document:{getElementById:()=>trade,querySelector:()=>phone,querySelectorAll:()=>[language]}});
  assert.equal(trade.value,'');assert.equal(language.search,'?need=phone');
});

function itemOptions(lang) {
  const form=readFileSync(new URL('../src/partials/lead-form'+(lang?'.es':'')+'.html',import.meta.url),'utf8');
  const select=form.match(/<select class="gs-select" id="lf-item" name="item" required>([\s\S]*?)<\/select>/);
  assert.ok(select,'the form has one required item select');
  assert.match(form,/<label for="lf-item">/);
  return [...select[1].matchAll(/<option value="([^"]*)">([^<]*)<\/option>/g)].map(m=>[m[1],m[2]]);
}
function startWith(lang, search) {
  const code=readFileSync(new URL('../src/pages/'+lang+'start.html',import.meta.url),'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
  const pill={lastChild:{textContent:''}},intro={textContent:''},item={value:''},switcher={search:''};
  vm.runInNewContext(code,{URLSearchParams,window:{location:{search}},document:{getElementById:id=>({'start-context':pill,'start-intro':intro,'lf-item':item})[id]||null,
    querySelector:()=>null,querySelectorAll:()=>[switcher]}});
  return {pill:pill.lastChild.textContent,intro:intro.textContent,item:item.value,search:switcher.search};
}
for (const lang of ['', 'es/']) {
  test(`${lang || 'en/'} the form asks which plan, starts blank and offers every id the backend knows`,()=>{
    const options=itemOptions(lang);
    assert.deepEqual(options.map(o=>o[0]),['','google-listing','front-door','growth','website','look','other']);
    assert.ok(options.every(o=>o[1].trim()));
  });
  test(`${lang || 'en/'} every plan button on the pricing page reaches the form with that plan picked`,()=>{
    const html=readFileSync(new URL('../src/pages/'+lang+'pricing.html',import.meta.url),'utf8');
    const plans=[...new Set([...html.matchAll(/start\?plan=([a-z-]+)"/g)].map(m=>m[1]))];
    assert.deepEqual(plans.sort(),['front-door','google-listing','growth','website']);
    const labels=Object.fromEntries(itemOptions(lang));
    for (const plan of plans) {
      const page=startWith(lang,'?plan='+plan);
      assert.equal(page.item,plan);assert.equal(page.pill.trim(),labels[plan]);
      assert.ok(page.intro);assert.equal(page.search,'?plan='+plan);
    }
  });
  test(`${lang || 'en/'} an unknown plan changes nothing on the form`,()=>{
    for (const bad of ['','?plan=','?plan=__proto__','?plan=constructor','?plan=%3Cimg%20src%3Dx%3E'])
      assert.deepEqual(startWith(lang,bad),{pill:'',intro:'',item:'',search:''});
  });
  test(`${lang || 'en/'} a consulting enquiry arrives as something else`,()=>{
    assert.equal(startWith(lang,'?need=business-consulting').item,'other');
  });
  test(`${lang || 'en/'} an empty choice is refused before anything is sent, then the same form goes through`,async()=>{
    const {posts,button,error,change,press}=leadForm(lang);
    await press();
    assert.equal(posts.length,0);assert.equal(error.hidden,false);assert.ok(error.textContent&&error.focused);assert.equal(button.disabled,false);
    change({item:'growth'});await press();
    assert.equal(posts.length,1);assert.equal(posts[0].item,'growth');assert.equal(posts[0].page,'/'+lang+'start');
    assert.match(posts[0].problem,/^From: .*Wants: growth\. .*Old site$/);assert.equal(error.hidden,true);
  });
  test(`${lang || 'en/'} pressing again sends the same request, and a changed form is a new one`,async()=>{
    const {posts,change,press}=leadForm(lang,n=>n>1);       // the first answer never arrives
    change({item:'front-door'});await press();await press();
    assert.equal(posts[1].submission_id,posts[0].submission_id);
    change({item:'growth'});await press();                  // went through, then Back and another plan
    change({problem:'And a booking page'});await press();
    assert.deepEqual(posts.map(p=>p.item),['front-door','front-door','growth','growth']);
    assert.equal(new Set(posts.map(p=>p.submission_id)).size,3);
  });
  test(`${lang || 'en/'} the pilot page's buttons arrive as something else, and a consultation stays one`,()=>{
    assert.equal(startWith(lang,'?plan=other').item,'other');
    assert.equal(startWith(lang,'?plan=front-door&need=business-consulting').item,'other');
  });
  test(`${lang || 'en/'} the form names the same prices as the pricing page`,()=>{
    const html=readFileSync(new URL('../src/pages/'+lang+'pricing.html',import.meta.url),'utf8');
    const prices=itemOptions(lang).flatMap(o=>o[1].match(/\$[\d,]+/g)||[]);
    assert.equal(prices.length,4);for (const price of prices) assert.ok(html.includes(price),price);
  });
  test(`${lang || 'en/'} without scripts the form says so and keeps what was typed out of the address`,()=>{
    const form=readFileSync(new URL('../src/partials/lead-form'+(lang?'.es':'')+'.html',import.meta.url),'utf8');
    assert.match(form,/<form [^>]*method="post"/);assert.match(form,/<noscript>[^]*359-2644[^]*trey\.kaico@gmail\.com[^]*<\/noscript>/);
  });
}
function leadForm(lang, arrives=()=>true) {
  const code=readFileSync(new URL('../src/partials/footer'+(lang?'.es':'')+'.html',import.meta.url),'utf8').match(/\(function \(\) {\n  var form = document.getElementById\('leadForm'\);[\s\S]*?\n}\)\(\);/)[0];
  const fields={name:'Fixture',business:'Fictional HVAC',trade:'HVAC',email:'fixture@example.com',phone:'',item:'',company_url:'',problem:'Old site'},posts=[],on={},stored=new Map();
  const button={textContent:'Send',disabled:false,getAttribute(){return null;}},error={textContent:'',hidden:true,focused:false,focus(){this.focused=true;}};
  const form={addEventListener:(name,fn)=>on[name]=fn,querySelectorAll:()=>[],querySelector:s=>{
    if(s.startsWith('button'))return button;
    const name=s.match(/\[name="(\w+)"\]/)?.[1];return name in fields?{value:fields[name],checkValidity:()=>true}:null;}};
  vm.runInNewContext(code,{Date,Math,JSON,sessionStorage:{getItem:k=>stored.get(k)??null,setItem:(k,v)=>stored.set(k,v),removeItem:k=>stored.delete(k)},document:{getElementById:id=>id==='leadForm'?form:error},
    window:{location:{pathname:'/'+lang+'start'},addEventListener(){}},fetch:(_,options)=>{posts.push(JSON.parse(options.body));return Promise.resolve({ok:arrives(posts.length)});}});
  return {posts,button,error,change:values=>{Object.assign(fields,values);on.input();},
    press:async()=>{on.submit({preventDefault(){}});await new Promise(r=>setImmediate(r));}};
}
test('visitor counting drops everything after the page path, so no invitation or contact field is sent',()=>{
  const head=readFileSync(new URL('../src/partials/head.html',import.meta.url),'utf8');
  const setup=head.match(/<script>(window\.va=[\s\S]*?)<\/script>\s*<script defer src="\/_vercel\/insights\/script\.js"><\/script>/)?.[1] ?? '';
  const window={}; vm.runInNewContext(setup,{window});
  const [name,clean]=window.vaq?.[0] ?? [];
  assert.equal(name,'beforeSend');
  assert.equal(clean({type:'pageview',url:'https://www.kaicovoice.com/start?plan=growth&invite=secret&email=private@example.test#leadForm'}).url,'https://www.kaicovoice.com/start');
  assert.equal(clean({type:'pageview',url:'https://www.kaicovoice.com/pricing#growth'}).url,'https://www.kaicovoice.com/pricing');
  for (const page of ['privacy.html','es/privacy.html']) assert.match(readFileSync(new URL('../src/pages/'+page,import.meta.url),'utf8'),/Vercel[^<]*cookies/,page);
});
