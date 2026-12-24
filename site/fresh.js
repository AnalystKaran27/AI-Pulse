// Catching up: reads every source straight away when the app is opened, instead of waiting for the next scheduled edition.
// The word rules are the collector's own (rules.js), and so are the checks on what the AI reader says.
window.FRESH=(()=>{
const R=RULES,re=(p,f)=>new RegExp(p[0],(f||'')+p[1]),ABOUT=re(R.about),NOT=re(R.not),STRONG=re(R.strong),HOLLOW=re(R.hollow),STOP=new Set(R.stop),KEYS=Object.keys(R.topics);
const RULE=KEYS.map(k=>[k,R.topics[k].map(([w,p])=>[w,new RegExp(p,'gi')])]);
const about=h=>ABOUT.test(h)&&!NOT.test(h),maybe=(h,a)=>STRONG.test(a.slice(0,400))&&!NOT.test(h);
const topic=h=>{let best='adoption',top=0;for(const[k,L]of RULE){const n=L.reduce((s,[w,p])=>s+w*new Set((h.match(p)||[]).map(x=>x.toLowerCase())).size,0);if(n>top){top=n;best=k}}return best};
const words=h=>{const out=new Set();for(const x of h.toLowerCase().replace(/[’']s/g,'').replace(/a\.i\./g,'ai').match(/[a-z0-9À-ÿ]+(?:[.-][a-z0-9À-ÿ]+)*/g)||[])if(!STOP.has(x)&&x.length>1)out.add(x.length>5?x.replace(/(?:ing|ed|es|s)$/,''):x);return out};
// Joins a new report to a story already shown when they share enough rare words
function match(fresh,wire){const all=[...wire,...fresh],B=all.map(w=>words(w.e||w.h)),df={};for(const s of B)for(const x of s)df[x]=(df[x]||0)+1;const idf=x=>Math.log(1+all.length/df[x])**2,len=B.map(s=>Math.sqrt([...s].reduce((n,x)=>n+idf(x),0))||1);
 fresh.forEach((w,i)=>{const a=wire.length+i,G={};if(w.g)return;for(let b=0;b<all.length;b++){if(b===a||b>a||Math.abs(Date.parse(all[b].t)-Date.parse(w.t))>72*36e5)continue;const both=[...B[a]].filter(x=>B[b].has(x));const k=all[b].g||'n'+b;(G[k]??=[]).push(both.length>=3?both.reduce((n,x)=>n+idf(x),0)/(len[a]*len[b]):0)}
  let best=null,top=.34;for(const k in G){const s=G[k].reduce((x,y)=>x+y,0)/G[k].length;if(s>=top){top=s;best=k}}if(!best)return;if(best[0]==='n'&&!all.some(x=>x.g===best)){const o=all[+best.slice(1)];if(o.o===w.o)return;w.g=o.g='c'+a+'x'+best.slice(1);return}w.g=best});return fresh}
const tidy=(s,n)=>{s=String(s||'').replace(/https?:\/\/\S+|[<>*_`#]/g,'').split(/\s+/).filter(Boolean).join(' ');if(/^["“][^"“”]*["”]$/.test(s))s=s.slice(1,-1);return s.length<=n?s:''};
const NUM='zero one two three four five six seven eight nine ten eleven twelve'.split(' '),nums=s=>(s.match(/\d[\d.,]*\d|\d/g)||[]).map(x=>x.replace(/[.,]/g,''));
const sound=(n,src)=>{const have=new Set([...nums(src),...(src.toLowerCase().match(/[a-z]+/g)||[]).map(w=>NUM.indexOf(w)).filter(i=>i>=0).map(String)]);return nums(n).every(x=>have.has(x))};
const copied=(n,src)=>{const w=s=>s.toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[],a=w(n),b=' '+w(src).join(' ')+' ';for(let i=0;i+11<=a.length;i++)if(b.includes(' '+a.slice(i,i+11).join(' ')+' '))return true;return false};
// A figure the publisher never gave, a copied sentence or an untranslated "translation" is not used
function settle(w,a,r){if(!r||r.v!=='keep'&&!R.why.includes(r.v)||!KEYS.includes(r.k))return null;const src=w.h+' '+a,o={v:r.v,k:r.k},e=tidy(r.e,260),b=tidy(r.b,420),m=tidy(r.m,260),p=String(r.p||'').toUpperCase();
 if(w.l){const x=new Set(e.toLowerCase().match(/\p{L}{3,}/gu)),y=new Set(w.h.toLowerCase().match(/\p{L}{3,}/gu));if(!e||!sound(e,src)||x.size>2&&[...x].filter(k=>y.has(k)).length>=x.size*.7)return null;o.e=e}
 if(b&&a&&sound(b,src)&&!copied(b,a))o.b=b;if(m&&r.v==='keep'&&sound(m,src)&&!HOLLOW.test(m))o.m=m;if(/^[A-Z]{2}$/.test(p))o.p=p==='UK'?'GB':p;if([1,2,3,4,5].includes(r.i))o.i=r.i;return o}
const get=async(u,o)=>{const r=await fetch(u,{cache:'no-store',...o});if(!r.ok)throw Error(r.status);return r.json()};
// Asks for every source, eight at a time. tell(source, done, total) runs as each one answers.
async function sweep(known,tell){const L=await get('feed'),found=[],titles=new Set(),cut=Date.now()-4*864e5;let next=0,done=0,ok=0;
 const one=async()=>{while(next<L.length){const i=next++,s=L[i];try{for(const x of await get('feed?n='+i)){if(x.t<cut||known.has(x.u)||known.has(s.n+x.h)||titles.has(s.n+x.h))continue;const sure=about(x.h);if(!sure&&!s.ai&&!maybe(x.h,x.a))continue;titles.add(s.n+x.h);const w={c:s.c,o:s.n,h:x.h,u:x.u,t:new Date(x.t).toISOString(),k:topic(x.h),a:x.a};if(!sure)w.s=1;if(s.d)w.d=1;if(s.own)w.own=1;if(s.co)w.co=1;if(s.l)w.l=s.l;found.push(w)}ok++}catch(e){}tell(s,++done,L.length)}};
 await Promise.all(Array.from({length:8},one));if(ok<L.length/3)throw Error('too few');return{found:found.sort((x,y)=>y.t.localeCompare(x.t)),ok,total:L.length}}
// Has the new ones read, seven at a time, newest first. Stops at once if the free allowance is used up.
async function read(list,tell){for(let i=0;i<Math.min(list.length,42);i+=7){const part=list.slice(i,i+7);let r;try{r=await get('brief',{method:'POST',body:JSON.stringify(part.map(w=>({h:w.h,o:w.o,u:w.u,a:w.a||''})))})}catch(e){return false}
  for(const w of part){const a=settle(w,w.a||'',r[w.u]);if(a){Object.assign(w,a,{r:2});if(w.own&&!w.co&&['promo','minor','opinion'].includes(w.v))w.v='keep';if(w.co&&w.i===1)w.v='promo'}}tell()}return true}
// Found only through its description: shown once the reader has called it solid news
const show=w=>(!w.v||w.v==='keep')&&(!w.s||w.r&&((w.i||2)>=3||w.own));
return{sweep,read,match,show,settle,about,topic}})();
