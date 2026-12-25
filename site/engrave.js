// The globe and the flat map, drawn the way a banknote is engraved: land is nothing but fine parallel lines,
// and tone comes from how heavy each line is cut. No picture, no 3D library, no download.
window.Engrave=(()=>{const D=Math.PI/180,STEP=.4,lands=[];
// Cut every country along lines of latitude. Each cut is a run of longitudes that lies on land.
for(const f of WORLD){const g=f.geometry,polys=(g.type==='Polygon'?[g.coordinates]:g.coordinates).map(p=>p.map(r=>r.some(q=>q[0]>150)&&r.some(q=>q[0]<-150)?r.map(q=>[q[0]<0?q[0]+360:q[0],q[1]]):r)),cuts=[],rings=[];
 for(const p of polys){let lo=90,hi=-90;for(const[,y]of p[0]){if(y<lo)lo=y;if(y>hi)hi=y}
  for(let k=Math.ceil((lo-.13)/STEP);k*STEP+.13<=hi;k++){const y=k*STEP+.13,xs=[];for(const r of p)for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[j],b=r[i];if(a[1]>y!==b[1]>y)xs.push(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))}
   xs.sort((a,b)=>a-b);for(let i=0;i+1<xs.length;i+=2){const u=xs[i],v=xs[i+1];if(v-u<.06)continue;if(u<180&&v>180)cuts.push([k,y,u,180],[k,y,-180,v-360]);else u>=180?cuts.push([k,y,u-360,v-360]):cuts.push([k,y,u,v])}}
  for(const r of p)rings.push(r)}
 lands.push({id:f.id,cuts,rings})}
const unit=(x,y)=>[Math.cos(y*D)*Math.sin(x*D),Math.sin(y*D),Math.cos(y*D)*Math.cos(x*D)];
const strip=pts=>{const a=new Float32Array(pts.length*3);pts.forEach((p,i)=>a.set(unit(p[0],p[1]),i*3));return a};
// ---- The turning globe ----
function globe(host,{paper='#10221d',ink='#efe9db',calm=false}={}){
 for(const l of lands){if(l.runs)continue;l.runs=l.cuts.map(([k,y,a,b])=>{const n=Math.max(1,Math.ceil((b-a)/3)),p=[];for(let i=0;i<=n;i++)p.push([a+(b-a)*i/n,y]);return{odd:k&1,v:strip(p)}});l.edge=l.rings.map(strip)}
 const c=document.createElement('canvas'),x=c.getContext('2d');host.append(c);let W=0,H=0,R=0,lat=20,lng=0,zoom=1,want=true,fly=null,spin=0,held=null,tones=()=>0,on='',tint=ink,over='',drew=()=>{},picked=()=>{},arcs=[],hovered=()=>{},moved=()=>{};
 const grid=[];for(let m=-180;m<180;m+=15){const p=[];for(let y=-75;y<=75;y+=3)p.push([m,y]);grid.push(strip(p))}for(let y=-75;y<=75;y+=15){const p=[];for(let m=-180;m<=180;m+=4)p.push([m,y]);grid.push(strip(p))}
 const size=()=>{const d=Math.min(devicePixelRatio||1,2);W=host.clientWidth;H=host.clientHeight;c.width=W*d;c.height=H*d;x.setTransform(d,0,0,d,0,0);R=Math.min(W,H)*.485;want=true};
 new ResizeObserver(size).observe(host);
 let sa,ca,so,co;const turn=()=>{sa=Math.sin(lat*D);ca=Math.cos(lat*D);so=Math.sin(lng*D);co=Math.cos(lng*D)};
 const see=(X,Y,Z)=>{const u=X*co-Z*so,w=X*so+Z*co;return[u,Y*ca-w*sa,Y*sa+w*ca]};
 const at=(la,ln)=>{turn();const p=see(...unit(ln,la)),r=R*zoom;return{x:W/2+p[0]*r,y:H/2-p[1]*r,z:p[2],on:p[2]>.08&&Math.hypot(p[0]*r,p[1]*r)<R+4}};
 const back=(px,py)=>{turn();const r=R*zoom,u=(px-W/2)/r,v=-(py-H/2)/r,q=u*u+v*v;if(q>1)return null;const w=Math.sqrt(1-q),Y=v*ca+w*sa,k=w*ca-v*sa,X=u*co+k*so,Z=k*co-u*so;return[Math.atan2(X,Z)/D,Math.asin(Y)/D]};
 const L=[-.5,.52,.69];
 function draw(){if(R<8)return;turn();const r=R*zoom,cx=W/2,cy=H/2;x.clearRect(0,0,W,H);x.save();x.beginPath();x.arc(cx,cy,R+(zoom>1?0:R*.4),0,7);x.clip();
  x.beginPath();x.arc(cx,cy,r,0,7);x.fillStyle=paper;x.fill();
  // A run of points becomes strokes; the pen presses harder where the light falls.
  const N=6,pens=[0,1,2].map(()=>Array.from({length:N},()=>new Path2D())),fine=zoom>1.7;
  const stroke=(v,set)=>{let pen=-1,px=0,py=0,was=false;for(let i=0;i<v.length;i+=3){const X=v[i],Y=v[i+1],Z=v[i+2],u=X*co-Z*so,w=X*so+Z*co,q=Y*ca-w*sa,z=Y*sa+w*ca,sx=cx+u*r,sy=cy-q*r;if(z>.02){const t=Math.max(0,Math.min(N-1,((u*L[0]+q*L[1]+z*L[2])*.62+.42)*N|0));if(was){if(t!==pen){set[t].moveTo(px,py);pen=t}set[t].lineTo(sx,sy)}else pen=-1;was=true}else was=false,pen=-1;px=sx;py=sy}};
  const line=(v,P)=>{let was=false;for(let i=0;i<v.length;i+=3){const X=v[i],Y=v[i+1],Z=v[i+2],w=X*so+Z*co,z=Y*sa+w*ca;if(z>0){const sx=cx+(X*co-Z*so)*r,sy=cy-(Y*ca-w*sa)*r;was?P.lineTo(sx,sy):P.moveTo(sx,sy);was=true}else was=false}};
  const G=new Path2D(),E=new Path2D(),F=new Path2D();for(const v of grid)line(v,G);
  for(const l of lands){const k=l.id===on?2:tones(l.id)?1:0;for(const s of l.runs)if(fine||!s.odd)stroke(s.v,pens[k]);for(const v of l.edge)line(v,k===2?F:E)}
  x.lineCap='butt';x.strokeStyle=ink;x.globalAlpha=.09;x.lineWidth=.7;x.stroke(G);x.globalAlpha=.42;x.lineWidth=.6;x.stroke(E);
  const u=Math.min(1.5,R*zoom/300)*(fine?.72:1);
  [[.30,.75],[.62,1.35],[1,2]].forEach(([a,w],k)=>{x.strokeStyle=k===2?tint:ink;for(let t=0;t<N;t++){x.globalAlpha=a*(.42+.58*t/(N-1));x.lineWidth=Math.max(.35,w*u*(.45+.95*t/(N-1)));x.stroke(pens[k][t])}});
  x.globalAlpha=1;x.strokeStyle=tint;x.lineWidth=1.2;x.stroke(F);x.strokeStyle=ink;x.globalAlpha=.5;x.lineWidth=1;x.beginPath();x.arc(cx,cy,Math.min(r,R-.5),0,7);x.stroke();x.globalAlpha=1;
  // Routes rise off the surface and land again
  for(const q of arcs){const a=unit(q.a.lng,q.a.lat),b=unit(q.b.lng,q.b.lat),d=Math.acos(Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2]))),sd=Math.sin(d);if(d<.01)continue;x.beginPath();let was=false;for(let i=0;i<=48;i++){const t=i/48,m=Math.sin((1-t)*d)/sd,n=Math.sin(t*d)/sd,h=1+Math.sin(t*Math.PI)*Math.min(.32,d*.2),p=see((a[0]*m+b[0]*n)*h,(a[1]*m+b[1]*n)*h,(a[2]*m+b[2]*n)*h);if(p[2]>0||Math.hypot(p[0],p[1])>1){const X=cx+p[0]*r,Y=cy-p[1]*r;was?x.lineTo(X,Y):x.moveTo(X,Y);was=true}else was=false}x.strokeStyle=paper;x.lineWidth=4.5;x.stroke();x.strokeStyle=q.c||ink;x.lineWidth=1.4;x.stroke()}
  x.restore();drew()}
 let last=0;(function loop(t){requestAnimationFrame(loop);if(document.hidden||!host.offsetParent||t-last<15)return;const dt=Math.min(60,t-last);last=t;
  if(fly){const k=Math.min(1,(t-(fly.t0??=t))/fly.ms),e=k<.5?4*k**3:1-(2-2*k)**3/2;lat=fly.a[0]+(fly.b[0]-fly.a[0])*e;lng=fly.a[1]+(fly.b[1]-fly.a[1])*e;zoom=fly.a[2]+(fly.b[2]-fly.a[2])*e;want=true;if(k===1){const f=fly.done;fly=null;f?.()}}
  else if(spin&&!held){lng+=spin*dt/1e3;want=true}
  if(want){want=false;draw()}})(0);
 const land=(px,py)=>{const p=back(px,py);if(!p)return'';for(const f of lands){if(!f.id)continue;let n=0;for(const r of f.rings){const X=p[0]<0&&r[0][0]>100&&r.some(q=>q[0]>180)?p[0]+360:p[0];for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[j],b=r[i];if(a[1]>p[1]!==b[1]>p[1]&&X<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]))n++}}if(n&1)return f.id}return''};
 const fing=new Map();let gap=0,far=0;const xy=e=>{const b=c.getBoundingClientRect();return[e.clientX-b.left,e.clientY-b.top]};
 c.addEventListener('pointerdown',e=>{fing.set(e.pointerId,xy(e));held=xy(e);far=0;fly=null;c.setPointerCapture(e.pointerId);moved('start')});
 c.addEventListener('pointermove',e=>{const p=xy(e);if(!held){if(e.pointerType==='mouse'){const h=land(...p);if(h!==over){over=h;c.style.cursor=h?'pointer':'grab'}hovered(h,p)}return}
  const o=fing.get(e.pointerId);if(!o)return;fing.set(e.pointerId,p);if(fing.size>1){const[a,b]=[...fing.values()],g=Math.hypot(a[0]-b[0],a[1]-b[1]);if(gap)zoom=Math.max(.8,Math.min(5,zoom*g/gap));gap=g;far=99;want=true;return}
  const k=1/(R*zoom*D),dx=p[0]-o[0],dy=p[1]-o[1];far+=Math.abs(dx)+Math.abs(dy);lng-=dx*k/Math.max(.35,Math.cos(lat*D));lat=Math.max(-80,Math.min(80,lat+dy*k));want=true;moved('drag')});
 const up=e=>{fing.delete(e.pointerId);gap=0;if(fing.size)return;if(held&&far<6&&e.type==='pointerup'){const h=land(...xy(e));picked(h)}held=null;moved('end')};c.addEventListener('pointerup',up);c.addEventListener('pointercancel',up);c.addEventListener('pointerleave',()=>{over='';hovered('')});
 return{at,canvas:c,back,view:()=>({lat,lng,zoom}),
  to(la,ln,z=zoom,ms=1200,done){let d=((ln-lng)%360+540)%360-180;if(calm||!ms){lat=la;lng+=d;zoom=z;fly=null;want=true;done?.();return}fly={a:[lat,lng,zoom],b:[la,lng+d,z],ms,done}},
  tones(f){tones=f;want=true},on(id,col=ink){on=id;tint=col;want=true},routes(a){arcs=a;want=true},stop(){fly=null},spin(v){spin=v},redraw(){want=true},size,
  onDraw(f){drew=f},onPick(f){picked=f},onHover(f){hovered=f},onMove(f){moved=f}}}
// ---- The flat map: one path of cuts for each country ----
const hatch=(id,px,py,step=1)=>lands.filter(l=>l.id===id).map(l=>l.cuts.filter(c=>c[0]%step===0).map(([,y,a,b])=>`M${px(a)} ${py(y)}H${px(b)}`).join('')).join('');
return{globe,hatch,lands}})();
