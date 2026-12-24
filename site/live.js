// Things that update by the second, read straight from their public sources by this browser.
// Bluesky posts are counted and forgotten: nothing anyone wrote is kept or shown.
window.LIVE=(()=>{
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const LANES=[
 ['Any AI talk','#6fdcff',/\b(?:A\.?I\.?|artificial intelligence|LLMs?|chatbots?|AGI|ChatGPT|OpenAI|Anthropic|DeepSeek|Mistral AI|Qwen|Hugging Face)\b/,'AI'],
 ['OpenAI','#3fd98b',/\b(?:OpenAI|ChatGPT|GPT-?\d|Codex|Sam Altman)\b/i,'OpenAI'],
 ['Anthropic','#ff9a5c',/\b(?:Anthropic|Claude (?:Code|Opus|Sonnet|Haiku|Fable|AI|\d))\b|\bClaude\b(?=[^]*\bAI\b)/,'Anthropic'],
 ['Google','#5b9dff',/\b(?:Gemini (?:\d|AI|Pro|Flash|app|CLI|Ultra|Neon)|Google(?:'s|’s)? AI|DeepMind|NotebookLM)\b/i,'Gemini AI'],
 ['Open models','#b18cff',/\b(?:open[- ]weights?|open[- ]source (?:AI|models?|LLMs?)|local (?:LLMs?|models?)|Hugging ?Face|Ollama|llama\.cpp|LM Studio|Qwen|DeepSeek|Mistral (?:AI|\d|Large|Nano|Small)|Kimi K|Nemotron|GLM-\d)\b/i,'open weights'],
 ['Microsoft and Copilot','#4fdbe0',/\bCopilot\b/,'Copilot AI'],
 ['xAI and Grok','#ff8cc6',/\b(?:Grok|xAI)\b/,'Grok'],
 ['Nvidia','#ffd04d',/\bNvidia\b/i,'Nvidia']];
const SERVERS=['jetstream2.us-east','jetstream1.us-east','jetstream2.us-west','jetstream1.us-west'],SPAN=9e4;
let ws,on=false,tries=0,seen=0,newest=0,hits=LANES.map(()=>[]),timer,frame,box,started=0;
function count(text,t){seen++;LANES.forEach((l,i)=>{if(l[2].test(text))hits[i].push(t)})}
function connect(){if(ws||!on||document.hidden)return;const s=ws=new WebSocket(`wss://${SERVERS[tries%SERVERS.length]}.bsky.network/subscribe?wantedCollections=app.bsky.feed.post&cursor=${Math.max(newest,Date.now()-SPAN)*1000}`);
 s.onopen=()=>{started=started||Date.now();state()};
 s.onmessage=e=>{tries=0;try{const d=JSON.parse(e.data),m=d.commit,t=Math.min(Date.now(),d.time_us/1e3);newest=Math.max(newest,t);if(m?.operation==='create'&&m.record?.text)count(m.record.text,t)}catch(x){}};
 s.onclose=()=>{if(ws!==s)return;ws=null;state();if(on&&!document.hidden){tries++;clearTimeout(timer);timer=setTimeout(connect,Math.min(30e3,1e3*2**tries))}}}
function drop(){clearTimeout(timer);const s=ws;ws=null;s?.close()}
const recent=i=>{const t=Date.now()-SPAN;while(hits[i][0]<t)hits[i].shift();return hits[i]};
function state(){if(!box)return;const n=box.querySelector('[data-state]');if(n)n.textContent=!on?'Paused':ws?.readyState===1?'Live':'Connecting';box.classList.toggle('is-live',on&&ws?.readyState===1)}
// Each lane is a line of water. Every post that mentions it raises a wave, which drifts left as it ages.
function draw(){const c=box?.querySelector('canvas');if(!c)return;const w=c.clientWidth,h=c.clientHeight,d=Math.min(devicePixelRatio,2);if(c.width!==Math.round(w*d)||c.height!==Math.round(h*d)){c.width=w*d;c.height=h*d}
 const x=c.getContext('2d'),now=Date.now(),n=LANES.length,top=h*.36,gap=(h-top)/n;x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,w,h);
 LANES.forEach((l,i)=>{const near=i/(n-1),y0=top+gap*(i+.25),P=recent(i),high=i?gap*(1.7+near*.7):h*.27,wd=i?2300:1500,sea=calm?0:1.6+near*2.6,Y=[];
  for(let p=0;p<=w+3;p+=3){const t=now-(1-p/w)*SPAN;let v=0;for(const k of P){const z=(t-k)/wd;if(z>-3&&z<3)v+=Math.exp(-z*z)}const q=p/w*9;
   Y.push(y0-high*(1-Math.exp(-v*(i?.75:.42)))-sea*(Math.sin(q*1.3+now/1900+i*1.9)+.55*Math.sin(q*3.1-now/1300+i*2.7)))}
  x.beginPath();x.moveTo(0,h);Y.forEach((y,j)=>x.lineTo(j*3,y));x.lineTo(w,h);x.closePath();const g=x.createLinearGradient(0,y0-high,0,y0+gap*1.6);g.addColorStop(0,l[1]+'b8');g.addColorStop(.62,l[1]+'30');g.addColorStop(1,'#050914');x.fillStyle='#050914';x.fill();x.fillStyle=g;x.fill();
  x.beginPath();Y.forEach((y,j)=>j?x.lineTo(j*3,y):x.moveTo(0,y));x.strokeStyle=l[1];x.lineWidth=1.5+near*.7;x.shadowColor=l[1];x.shadowBlur=9;x.stroke();x.shadowBlur=0;
  for(const k of P){const a=1-(now-k)/9e3;if(a<=0)continue;const p=(1-(now-k)/SPAN)*w,y=Y[Math.min(Y.length-1,Math.max(0,Math.round(p/3)))];x.globalAlpha=a;x.fillStyle='#fff';x.beginPath();x.arc(p,y,2.6,0,7);x.fill();x.globalAlpha=1}})}
let last=0;function loop(t){frame=requestAnimationFrame(loop);if(t-last<(calm?1000:40))return;last=t;draw();if(box){box.querySelectorAll('[data-lane]').forEach(e=>{const v=recent(+e.dataset.lane).filter(k=>k>Date.now()-6e4).length;if(e.textContent!==String(v))e.textContent=v});const s=box.querySelector('[data-seen]');if(s)s.textContent=started&&seen?`${seen.toLocaleString('en-CA')} posts checked since you opened this`:'Waiting for the first post'}}
function run(v){on=v;cancelAnimationFrame(frame);if(v){connect();frame=requestAnimationFrame(loop)}else drop();state();const b=box?.querySelector('[data-swell]');if(b){b.textContent=v?'Pause':'Start listening';b.setAttribute('aria-pressed',v)}}
// Starts by itself on larger screens while in view. On phones it waits for a tap, because it uses about 2 MB a minute.
let eye,want=null;const auto=()=>innerWidth>760&&!navigator.connection?.saveData;
function mount(el){eye?.disconnect();if(on)run(false);box=el;if(!el)return;state();draw();
 eye=new IntersectionObserver(e=>{const v=e[0].isIntersecting;if(!v&&on)run(false);else if(v&&!on&&(want??auto()))run(true)},{threshold:.15});eye.observe(el)}
document.addEventListener('click',e=>{if(e.target.closest('[data-swell]')){want=!on;run(want)}});
document.addEventListener('visibilitychange',()=>{if(document.hidden)drop();else if(on)connect()});
const swell=()=>`<div class="swell"><div class="sea"><canvas aria-hidden="true"></canvas></div><div class="lanesk"><p class="now"><i></i><span data-state>Paused</span><button class="link" data-swell="1">Start listening</button></p><ul>${LANES.map((l,i)=>`<li style="--c:${l[1]}"><a href="https://bsky.app/search?q=${encodeURIComponent(l[3])}" target="_blank" rel="noopener noreferrer"><span>${l[0]}</span><b data-lane="${i}">0</b></a></li>`).join('')}</ul><p class="soft">Mentions in the last minute. <span data-seen></span></p></div></div>`;
// ---- Read directly from Hugging Face and Hacker News ----
const get=async u=>{const r=await fetch(u,{credentials:'omit',referrerPolicy:'no-referrer'});if(!r.ok)throw Error(r.status);return r.json()};
const HN='https://hn.algolia.com/api/v1/',ABOUT=/\b(?:A\.?I\.?|LLMs?|GPT|ChatGPT|OpenAI|Anthropic|Claude|Gemini|DeepSeek|Mistral|Qwen|Llama|Nvidia|Hugging Face|agents?|agentic)\b/;
const post=h=>({h:String(h.title||'').slice(0,200),u:'https://news.ycombinator.com/item?id='+parseInt(h.objectID),t:h.created_at_i*1000,r:h.num_comments||0,p:h.points||0});
async function hacker(){const since=Math.floor(Date.now()/1000)-2*86400,[a,b]=await Promise.all([get(`${HN}search?query=AI&typoTolerance=false&tags=story&hitsPerPage=30&numericFilters=${encodeURIComponent('created_at_i>'+since+',points>20')}`),get(`${HN}search_by_date?query=AI&typoTolerance=false&tags=story&hitsPerPage=30`)]),ok=x=>x.hits.map(post).filter(h=>ABOUT.test(h.h));return{busy:ok(a).sort((x,y)=>y.r-x.r).slice(0,8),fresh:ok(b).slice(0,8)}}
const F=['safetensors','likes','downloads','createdAt','pipeline_tag','cardData','trendingScore'].map(f=>'expand[]='+f).join('&');
const trending=labs=>get('https://huggingface.co/api/models?sort=trendingScore&limit=40&'+F).then(a=>a.map(m=>{const[o,n]=m.id.split('/'),l=m.cardData?.license;return{id:m.id,by:labs[o]||o,lab:+(o in labs),n,k:m.pipeline_tag||'',p:m.safetensors?.total||0,lic:typeof l==='string'?l:'',likes:m.likes||0,dl:m.downloads||0,t:m.createdAt}}));
return{swell,mount,hacker,trending,_count:count}})();
