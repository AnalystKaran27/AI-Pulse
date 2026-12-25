# Draws the eight topic illustrations in site/plates: solid forms lit from the upper left, made only of lines that bend
# over the surface. Needs numpy and pillow. Usage: python3 tools/plates.py OUT_FOLDER [topic ...]
import numpy as np, sys
from PIL import Image
from multiprocessing import Pool
f=np.float32
def rot(p,ax,a):
    c,s=np.cos(a),np.sin(a);x,y,z=p
    return {'x':(x,c*y-s*z,s*y+c*z),'y':(c*x+s*z,y,-s*x+c*z),'z':(c*x-s*y,s*x+c*y,z)}[ax]
L=lambda *a:np.sqrt(sum(v*v for v in a))
def box(p,b,r=0):
    q=[np.abs(v)-(h-r) for v,h in zip(p,b)];return L(*[np.maximum(v,0) for v in q])+np.minimum(np.maximum(q[0],np.maximum(q[1],q[2])),0)-r
def cyl(p,r,h,e=0):  # upright
    x,y,z=p;a=L(x,z)-(r-e);b=np.abs(y)-(h-e);return L(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-e
def torus(p,R,r):  # lies in xy
    x,y,z=p;return L(L(x,y)-R,z)-r
def mv(p,x=0,y=0,z=0):return p[0]-x,p[1]-y,p[2]-z
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
U=lambda *a:np.minimum.reduce(a)
def cyber(p):
    p=rot(p,'y',.5);p=rot(p,'x',-.12);x,y,z=p
    body=box(mv(p,0,-.42),(.82,.62,.30),.13);q=mv(p,0,.42);arc=torus(q,.5,.115);leg=cyl((np.abs(x)-.5,y-.25,z),.115,.24);sh=U(np.maximum(arc,-(q[1])),leg)
    rim=np.abs(box(mv(p,0,-.42),(.68,.48,.4),.1))-.012;body=np.maximum(body,-np.maximum(rim,.27-z))
    k=U(L(x,y+.32)-.115,np.maximum(np.abs(x)-(.05+np.clip(-(y+.34),0,1)*.13),np.maximum(y+.32,-(y+.70))));body=np.maximum(body,-np.maximum(k,.12-z))
    return U(body,sh)
def policy(p):
    p=rot(p,'y',.42);p=rot(p,'x',-.10);x,y,z=p;d=[]
    for i in range(3):d.append(box(mv(p,0,-.86+i*.085),(1.34-i*.08,.042,.78-i*.08),.008))
    xs=np.clip(np.round(x/.44),-2,2)*.44;a=x-xs;zz=np.abs(z)-.46;an=np.arctan2(zz,a);r=.108-.014*(y+.6)+.008*np.cos(an*14)
    d.append(np.maximum(L(a,zz)-r,np.abs(y+.13)-.51)*.8);d+= [box((a,y-.40,zz),(.15,.035,.15),.01),box((a,y+.63,zz),(.145,.03,.145),.02)]
    d.append(box(mv(p,0,-.13,0),(.72,.5,.26)));d.append(box(mv(p,0,.51),(1.12,.075,.62),.008));d.append(box(mv(p,0,.60),(1.2,.022,.70),.006))
    g=np.maximum((y-.62)*.92+np.abs(x)*.39-.42,.62-y);d.append(np.maximum(g,np.abs(z)-.58));o=np.maximum((y-.62)*.92+np.abs(x)*.39-.47,.62-y);d.append(np.maximum(np.maximum(o,-g+.0),np.abs(z)-.70))
    return U(*d)
def models(p):
    d=[L(*p)-.36]
    for R,(a,b) in zip((.62,.82,1.02),((.5,.3),(1.25,-.5),(-.45,.85))):
        x,y,z=rot(rot(p,'y',b),'x',a);d.append(L(np.maximum(np.abs(L(x,y)-R)-.035,0),np.maximum(np.abs(z)-.06,0))-.012);t=a*2.1;d.append(L(x-R*np.cos(t),y-R*np.sin(t),z)-.105)
    return U(*d)
def compute(p):
    p=rot(p,'x',.92);p=rot(p,'z',.62);x,y,z=p
    d=[box(p,(.86,.86,.075),.03),box(mv(p,0,0,.10),(.62,.62,.04),.015),box(mv(p,0,0,.15),(.36,.36,.05),.02)]
    for a,b in((x,y),(y,x)):
        t=np.clip(np.round(a/.19),-4,4)*.19;d.append(box((a-t,np.abs(b)-.98,z+.02),(.042,.17,.022),.008))
    g=np.minimum(np.abs(((x/.12)%1)-.5),np.abs(((y/.12)%1)-.5))*.12-.006
    return np.maximum(U(*d),-np.maximum(np.maximum(g,.19-z),np.maximum(np.abs(x),np.abs(y))-.3))
def research(p):
    p=rot(p,'x',-.24);x,y,z=p;r=L(x,z);c=np.maximum((r-.80)*.86+(y+.75)*.51,-(y+.80));c=np.maximum(c,y-.62)-.05
    n=np.maximum(r-.2,np.abs(y-.55)-.42);b=smin(c,n,.1);lip=L(r-.22,y-.98)-.055
    inner=np.maximum((r-.70)*.86+(y+.75)*.51,-(y+.72));cut=np.maximum(np.maximum(b+.055,-(y+.18)),-(z-0));o=np.maximum(b,-np.maximum(cut,-(r-9)))
    bub=U(L(x-.18,y-.02,z-.05)-.1,L(x+.12,y-.2,z-.02)-.065,L(x-.02,y-.42,z)-.045)
    an=np.arctan2(x,z)-.35;mk=np.maximum(np.abs(((y+.05)/.13)%1-.5)*.13-.009,np.maximum(np.abs(an)-np.where(np.round((y+.05)/.13-.5)%2==0,.26,.15),np.abs(y+.22)-.33));band=np.abs(y+.62)-.006;return U(np.maximum(b,-np.maximum(mk,-(b+.02))),lip)
def gear(p,R,n,ph,h):
    x,y,z=p;a=np.arctan2(y,x)+ph;r=L(x,y);t=np.tanh(4*np.cos(a*n))*.055*1;g=np.maximum(r-(R+t),np.abs(z)-h)*.7
    k=2*np.pi/6;b=(a%k)-k/2;hole=L(r*np.cos(b)-R*.58,r*np.sin(b))-R*.17
    return np.maximum(np.maximum(np.maximum(g,-hole*.9),-(r-R*.16)),-np.maximum(np.abs(r-R*.58)-R*.24,h*.6-np.abs(z)))
def tools(p):
    p=rot(p,'y',.5);p=rot(p,'x',.22);return U(gear(mv(p,-.36,-.22),.66,18,0,.13),gear(mv(p,.58,.40,.0),.41,11,.25,.13),cyl(rot(mv(p,-.36,-.22),'x',np.pi/2),.075,.24,.02),cyl(rot(mv(p,.58,.40),'x',np.pi/2),.055,.24,.02))
def pawn(p,s=1):
    x,y,z=[v/s for v in p];r=L(x,z);head=L(x,y-.62,z)-.29;col=L(np.maximum(r-.27,0),(y-.31))-.045;body=np.maximum(r-(.13+.24*np.clip((.3-y)/1.0,0,1)**2.1),np.abs(y+.22)-.52)*.8
    b1=L(np.maximum(r-.40,0),y+.70)-.075;b2=L(np.maximum(r-.48,0),y+.88)-.085;return smin(U(smin(head,col,.05),b1,b2),body,.05)*s
def adoption(p):
    p=rot(p,'x',-.20);return U(pawn(mv(p,0,.02,.3)),pawn(mv(p,-.86,-.17,-.45),.8),pawn(mv(p,.86,-.17,-.45),.8))
def money(p):
    p=mv(rot(p,'x',-.40),0,.12);x,y,z=p;d=[]
    for cx,cz,n,sd in((-.5,.15,7,1),(.42,.35,4,2),(.28,-.62,10,3)):
        rng=np.random.default_rng(sd);J=rng.uniform(-.03,.03,(n,2)).astype(f);k=np.clip(np.round((y+.85)/.135),0,n-1).astype(int)
        q=(x-cx-J[k,0],y+.85-k*.135,z-cz-J[k,1]);a=np.arctan2(q[2],q[0]);r=L(q[0],q[2]);R=.47+.006*np.cos(a*60);c=cyl(q,R,.062,.014)
        c=np.where(k==n-1,U(np.maximum(c,-np.maximum(r-.38,.045-q[1])),cyl(q,.2,.056,.01)),c);d.append(c*.7)
    return U(*d)
S={k.__name__:k for k in(cyber,policy,models,compute,research,tools,adoption,money)}
def make(n,W=1200//int(__import__('os').environ.get('Q','1')),H=900//int(__import__('os').environ.get('Q','1'))):
    sdf=S[n];X,Y=np.meshgrid((np.arange(W)-W/2+.5)/H*2.75,-(np.arange(H)-H/2+.5)/H*2.75);X=X.astype(f);Y=Y.astype(f)
    k=.16;dx,dy,dz=X*k/1.4,Y*k/1.4,-np.ones_like(X);l=L(dx,dy,dz);dx/=l;dy/=l;dz/=l;t=np.full_like(X,1.2);O=lambda t:(X+dx*t-dx*3,Y+dy*t-dy*3,3+dz*t);hit=np.zeros_like(X,bool)
    for i in range(95):
        d=sdf(O(t)).astype(f);hit|=d<.0018;t=np.where(hit|(t>5.4),t,t+d*.88)
    P=O(t);e=.002;N=[sdf(tuple(v+(e if j==i else 0) for j,v in enumerate(P)))-sdf(tuple(v-(e if j==i else 0) for j,v in enumerate(P))) for i in range(3)];q=L(*N)+1e-9;N=[v/q for v in N]
    lt=np.array([-.52,.62,.59]);dif=np.clip(sum(a*b for a,b in zip(N,lt)),0,1)
    sh=np.ones_like(X);s=np.full_like(X,.05)
    for i in range(26):
        d=sdf(tuple(v+n_*.012+l_*s for v,n_,l_ in zip(P,N,lt)));sh=np.minimum(sh,np.clip(9*d/s,0,1));s=s+np.clip(d,.02,.16)
    ao=np.clip(sum(sdf(tuple(v+n_*h for v,n_ in zip(P,N)))/h for h in(.06,.14,.26))/3,0,1)
    rim=(1-np.clip(N[2],0,1))**3;spec=np.clip(sum(a*b for a,b in zip(N,np.array([-.30,.36,.88]))),0,1)**28
    T=(.03+.92*dif**1.15*(.10+.90*sh)+.16*rim)*(.35+.65*ao)+.25*spec;T=np.where(hit,np.clip(T,.03,1),0)
    depth=np.where(hit,P[2],0);pitch=H/118;ph=(np.arange(H)[:,None]+depth*H*.085)/pitch
    tri=np.abs((ph%1)-.5)*2;w=.09+.83*T**.9;aa=2/pitch*.75;ink=np.clip((w-tri)/aa+.5,0,1)*hit
    ed=np.zeros_like(X)
    for ax in(0,1):
        for s_ in(1,-1):ed=np.maximum(ed,((np.roll(hit,s_*2,ax)!=hit)&hit)|((np.abs(np.roll(depth,s_*2,ax)-depth)>.06)&hit&np.roll(hit,s_*2,ax)&(depth>np.roll(depth,s_*2,ax))))
    ink=np.maximum(ink*(.5+.5*T),ed*(.45+.45*T));a=(np.clip(ink,0,1)*255).astype(np.uint8)
    im=Image.merge('LA',(Image.new('L',(W,H),255),Image.fromarray(a))).convert('RGBA');im=im.resize((W*2//3,H*2//3),Image.LANCZOS);bb=im.getchannel('A').point(lambda v:255 if v>12 else 0).getbbox();im=im.crop(bb);im.save(f'{sys.argv[1]}/{n}.webp',quality=72,alpha_quality=70,method=6)
if __name__=='__main__':
    with Pool(4) as p:p.map(make,sys.argv[2:] or list(S))
