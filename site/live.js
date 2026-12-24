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
function run(v){on=v;cancelAnimationFrame(frame);clearTimeout(nap);if(v&&innerWidth<=760&&!want)nap=setTimeout(()=>{want=false;run(false)},6e4);if(v){connect();frame=requestAnimationFrame(loop)}else drop();state();const b=box?.querySelector('[data-swell]');if(b){b.textContent=v?'Pause':'Start';b.setAttribute('aria-pressed',v)}}
// Starts by itself while in view. On phones it rests after a minute, because it uses about 2 MB a minute; a tap keeps it going.
let eye,want=null;const auto=()=>!navigator.connection?.saveData;let nap;
function mount(el){eye?.disconnect();if(on)run(false);box=el;if(!el)return;state();draw();
 eye=new IntersectionObserver(e=>{const v=e[0].isIntersecting;if(!v&&on)run(false);else if(v&&!on&&(want??auto()))run(true)},{threshold:.15});eye.observe(el)}
document.addEventListener('click',e=>{if(e.target.closest('[data-swell]')){want=!on;run(want)}});
document.addEventListener('visibilitychange',()=>{if(document.hidden)drop();else if(on)connect()});
const swell=()=>`<div class="swell"><div class="sea"><canvas aria-hidden="true"></canvas></div><div class="lanesk"><p class="now"><i></i><span data-state>Paused</span><button class="link" data-swell="1">Start</button></p><ul>${LANES.map((l,i)=>`<li style="--c:${l[1]}"><a href="https://bsky.app/search?q=${encodeURIComponent(l[3])}" target="_blank" rel="noopener noreferrer"><span>${l[0]}</span><b data-lane="${i}">0</b></a></li>`).join('')}</ul><p class="soft">Mentions in the last minute. <span data-seen></span></p></div></div>`;
// ---- Read directly from Hugging Face and Hacker News ----
const get=async u=>{const r=await fetch(u,{credentials:'omit',referrerPolicy:'no-referrer'});if(!r.ok)throw Error(r.status);return r.json()};
const HN='https://hn.algolia.com/api/v1/',ABOUT=/\b(?:A\.?I\.?|LLMs?|GPT|ChatGPT|OpenAI|Anthropic|Claude|Gemini|DeepSeek|Mistral|Qwen|Llama|Nvidia|Hugging Face|agents?|agentic)\b/;
const post=h=>({h:String(h.title||'').slice(0,200),u:'https://news.ycombinator.com/item?id='+parseInt(h.objectID),t:h.created_at_i*1000,r:h.num_comments||0,p:h.points||0});
async function hacker(){const since=Math.floor(Date.now()/1000)-2*86400,[a,b]=await Promise.all([get(`${HN}search?query=AI&typoTolerance=false&tags=story&hitsPerPage=30&numericFilters=${encodeURIComponent('created_at_i>'+since+',points>20')}`),get(`${HN}search_by_date?query=AI&typoTolerance=false&tags=story&hitsPerPage=30`)]),ok=x=>x.hits.map(post).filter(h=>ABOUT.test(h.h));return{busy:ok(a).sort((x,y)=>y.r-x.r).slice(0,8),fresh:ok(b).slice(0,8)}}
const F=['safetensors','likes','downloads','createdAt','pipeline_tag','cardData','trendingScore'].map(f=>'expand[]='+f).join('&');
const trending=labs=>get('https://huggingface.co/api/models?sort=trendingScore&limit=40&'+F).then(a=>a.map(m=>{const[o,n]=m.id.split('/'),l=m.cardData?.license;return{id:m.id,by:labs[o]||o,lab:+(o in labs),n,k:m.pipeline_tag||'',p:m.safetensors?.total||0,lic:typeof l==='string'?l:'',likes:m.likes||0,dl:m.downloads||0,t:m.createdAt}}));
// ---- Who is discussing this story? Hacker News threads about the same link, or whose title shares its rare words ----
const COMMON=new Set('about after again against amid among because before being between could first from have into more most much over says some such than that their them then there these they this those through under until were what when where which while will with would your million billion using model models company'.split(' '));
const rare=t=>[...new Set(t.toLowerCase().match(/[a-z0-9][a-z0-9.-]{2,}/g)||[])].filter(w=>w.length>3&&!COMMON.has(w)||/\d/.test(w));
const asked={};
async function talk(title,links){const key=links[0]+title;if(asked[key])return asked[key];const since=Math.floor(Date.now()/1000)-8*86400,f='&hitsPerPage=12&numericFilters='+encodeURIComponent('created_at_i>'+since+',num_comments>2'),own=rare(title),bare=u=>String(u||'').replace(/^https?:\/\/(www\.)?/,'').replace(/[?#].*|\/$/g,''),mine=new Set(links.map(bare)),q=own.slice(0,7).join(' ');if(own.length<3)return[];
 const a=await get(`${HN}search?tags=story&query=${encodeURIComponent(q)}&optionalWords=${encodeURIComponent(q)}${f}`);
 return asked[key]=a.hits.filter(h=>{if(mine.has(bare(h.url)))return true;const t=new Set(rare(String(h.title||''))),n=own.filter(w=>t.has(w)).length;return n>=3&&n>=t.size*.45}).map(h=>({...post(h),w:'Hacker News'})).sort((x,y)=>y.r-x.r).slice(0,3)}
// ---- What experts posted: read live, shown with a link to the post, never kept ----
const EXPERTS=[['simonwillison.net','Simon Willison','Independent developer, tests every model'],['emollick.bsky.social','Ethan Mollick','Wharton professor, AI at work and school'],['natolambert.bsky.social','Nathan Lambert','Researcher, open models'],['melaniemitchell.bsky.social','Melanie Mitchell','Santa Fe Institute, how AI reasons'],['emilymbender.bsky.social','Emily M. Bender','Linguist, critic of AI claims'],['meredithmeredith.bsky.social','Meredith Whittaker','President of Signal, privacy'],['caseynewton.bsky.social','Casey Newton','Platformer, technology reporter'],['timkellogg.me','Tim Kellogg','AI architect, new research'],['ai2.bsky.social','Ai2','Non-profit AI lab'],['timnitgebru.blacksky.app','Timnit Gebru','DAIR Institute, AI and labour'],['randomwalker.bsky.social','Arvind Narayanan','Princeton, AI and society'],['yoshuabengio.bsky.social','Yoshua Bengio','Université de Montréal, AI safety']];
const RUDE=/\b(?:fuck\w*|shit\w*|cunt|bitch\w*|porn\w*|nsfw)\b/i,TOPIC=/\b(?:A\.?I\.?|LLMs?|GPT|ChatGPT|OpenAI|Anthropic|Claude|Gemini|DeepSeek|Qwen|chatbots?|agents?|models?|Nvidia|machine learning)\b/;
async function voices(){const R=await Promise.allSettled(EXPERTS.map(([h])=>get('https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor='+h+'&limit=30&filter=posts_no_replies'))),since=Date.now()-5*864e5,all=[];
 R.forEach((r,i)=>{if(!r.value)return;const[h,n,who]=EXPERTS[i],mine=r.value.feed.filter(x=>!x.reason&&!x.reply).map(x=>x.post).filter(p=>p.author.handle===h&&![...(p.labels||[]),...(p.author.labels||[])].length).map(p=>{const x=String(p.record?.text||'').replace(/\s+/g,' ').trim(),c=p.embed?.external||p.embed?.media?.external;return{n,who,x:x.length>320?x.slice(0,318).replace(/\s\S*$/,'')+'…':x,card:String(c?.title||'').slice(0,140),u:'https://bsky.app/profile/'+h+'/post/'+encodeURIComponent(p.uri.split('/').pop()),t:Date.parse(p.record?.createdAt),likes:p.likeCount||0,r:p.replyCount||0}}).filter(p=>p.t>since&&p.t<=Date.now()&&p.x.length>50&&(TOPIC.test(p.x)||TOPIC.test(p.card))&&!RUDE.test(p.x+p.card));
  all.push(...mine.sort((a,b)=>(b.likes-a.likes)).slice(0,2))});
 if(!R.some(r=>r.value))throw Error('no answer');return all.sort((a,b)=>b.t-a.t)}
return{swell,mount,hacker,trending,talk,voices,_count:count}})();
