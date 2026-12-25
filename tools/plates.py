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
def cap_(p,a,b,r):  # a rounded rod from a to b
    d=[u-v for u,v in zip(b,a)];q=[u-v for u,v in zip(p,a)];h=np.clip(sum(u*v for u,v in zip(q,d))/sum(v*v for v in d),0,1);return L(*[u-v*h for u,v in zip(q,d)])-r
def book(p):
    p=rot(p,'x',-.78);p=rot(p,'y',-.30);x,y,z=mv(p,0,-.05);a=np.abs(x);u=np.clip(a/1.15,0,1)
    f=.40*np.sqrt(np.sin(np.pi*np.clip(u,.0,1)**.62)+1e-4)-.02;f=np.where(a<.02,-.02,f)
    pg=np.maximum(np.maximum((y-f)*.55,-.16-y),np.maximum(a-1.15,np.abs(z)-.78));edge=(np.abs(y)<9)&((np.abs(z)>.765)|(a>1.13));pg=pg+np.where(edge,.007*np.cos(y*95),0)
    zi=np.round(z/.12);ln=np.maximum(np.abs(z-zi*.12)-.016,np.where((np.abs(zi)<=4)&(a>.24)&(a<np.where(np.mod(zi,5)==2,.62,.98)),-.02,9));pg=np.maximum(pg,-np.maximum(ln,(f-.03)-y))
    cv=box((x,y+.20,z),(1.24,.03,.87),.02);rb=np.maximum(np.maximum(np.abs(x-.30)-.05,np.abs(z-1.0)-.26),np.abs(y+.17+.9*(z-.78)*.0)-.012);return U(pg*.9,cv,rb)
def scales(p):
    p=rot(p,'x',-.14);p=rot(p,'y',.36);x,y,z=p;t=.13;c,s=np.cos(t),np.sin(t);bx,by=c*x-s*(y-.72),s*x+c*(y-.72)
    d=[cyl(mv(p,0,-.98),.46,.045,.03),cyl(mv(p,0,-.88),.32,.05,.03),np.maximum(L(x,z)-(.055+.05*np.clip(-(y+.2),0,1)),np.abs(y+.06)-.8)*.9,L(x,y-.86,z)-.085,L(np.maximum(np.abs(bx)-.92,0),by,z)-(.045-.012*np.abs(bx))]
    for sx in(-1,1):
        ax,ay=sx*.9*c,.72-sx*.9*s;q=(x-ax,y-(ay-.78),z);r=L(*q);bowl=np.maximum(np.abs(L(q[0],(q[1]-.22),q[2])-.36)-.012,q[1]-.0);d.append(bowl);d.append(torus((q[0],q[2],q[1]),.285,.022))
        for k in range(3):
            an=k*2.094+.4;d.append(cap_(p,(ax,ay,0),(ax+.285*np.cos(an),ay-.78,.285*np.sin(an)),.009))
        d.append(L(x-ax,y-ay,z)-.045)
    return U(*d)
def papers(p):
    p=rot(p,'x',-.60);p=rot(p,'y',.42);d=[]
    for i,(an,dx,dz) in enumerate(((.10,.03,.02),(-.12,-.04,.03),(.05,.02,-.03),(-.06,-.01,.01),(.03,0,0))):
        q=rot(mv(p,dx,-.62+i*.23,dz),'y',an);b=box(q,(1.02,.095,.72),.085);x,y,z=q;b=np.maximum(b,-np.maximum(np.abs(y)-.007,.9-np.maximum(np.abs(x),np.abs(z)*1.3)))
        if i==4:
            head=np.maximum(np.abs(z+.47)-.07,np.abs(x)-.78);rule=np.maximum(np.abs(z+.33)-.012,np.abs(x)-.86);col=np.maximum(np.abs(((z/.085)%1)-.5)*.085-.012,np.maximum(np.abs(z-.16)-.42,np.minimum(np.minimum(np.abs(x+.62)-.22,np.abs(x-.62)-.22),np.where(z>.20,np.abs(x)-.26,9))));pic=np.maximum(np.abs(z+.06)-.20,np.abs(x)-.26);b=np.maximum(b,-np.maximum(U(head,rule,col,pic),.068-y))
        d.append(b)
    return U(*d)*.85
def lighthouse(p):
    p=tuple(v/.9 for v in mv(rot(p,'x',-.10),0,.03));x,y,z=p;r=L(x,z);tw=np.maximum(r-(.30-.13*(y+.75)/1.35),np.abs(y+.10)-.68)*.95;band=np.abs(((y+.78)/.34)%1-.5)*.34-.085
    tw=np.where(band<0,tw+.016,tw)
    d=[tw,cyl(mv(p,0,.60),.25,.03,.01),cyl(mv(p,0,.76),.115,.13),np.maximum(L(x,(y-.88)*1.1,z)-.17,.885-y),L(x,y-1.09,z)-.03,cyl(mv(p,0,1.10),.008,.06)]
    a=np.arctan2(z,x);k=np.round(a/(np.pi/6))*(np.pi/6);d.append(cyl((x-.232*np.cos(k),y-.68,z-.232*np.sin(k)),.008,.06));d.append(torus((x,z,y-.74),.232,.010))
    rock=L(x*.62,(y+1.12)*1.25,z*.75)-(.52+.05*np.sin(x*7+z*3)*np.sin(z*8-x*4)+.03*np.sin(x*17)*np.sin(z*15));d.append(np.maximum(rock*.6,-1.15-y))
    s=np.maximum(np.abs(y+1.16+.018*np.sin(r*26))-.02,r-1.32);d.append(s*.7);return U(*d)*.9
def key(p):
    p=rot(p,'z',.62);p=rot(p,'y',.42);p=rot(p,'x',-.3);x,y,z=mv(p,0,0);d=[]
    for a in(0,2.094,4.189):d.append(torus((x+.78+.20*np.cos(a+np.pi),y+.20*np.sin(a),z),.17,.062))
    d+=[L(x+.78,y,z)-.10,cap_(p,(-.42,0,0),(1.12,0,0),.075),cyl(rot((x+.36,y,z),'z',np.pi/2),.125,.035,.02),cyl(rot((x+.24,y,z),'z',np.pi/2),.105,.025,.015),L(x-1.15,y,z)-.10]
    for a,h in((.78,.30),(.98,.24)):d.append(box((x-a,y+h/2+.02,z),(.065,h/2+.05,.045),.01))
    d.append(box((x-.88,y+.30,z),(.10,.045,.045),.01));return U(*d)
def lens(p):
    p=rot(p,'z',-.70);p=rot(p,'y',.40);x,y,z=mv(p,0,.42);d=[torus((x,y,z),.62,.075),np.maximum(L(x,y,z-1.4)-1.53,np.maximum(L(x,y,z+1.4)-1.53,L(x,y)-.60)),cyl(mv((x,y,z),0,-.80),.055,.14)]
    q=(x,y+1.22,z);d.append(np.maximum(L(q[0],q[2])-(.105+.02*np.cos(q[1]*7)),np.abs(q[1])-.34)*.9);d.append(L(x,(y+1.57),z)-.10);d.append(cyl((x,y+.90,z),.095,.03,.015));return U(*d)
def bars(p):
    p=rot(p,'x',-.34);p=rot(p,'y',.52);x,y,z=p;d=[box(mv(p,0,-.88),(1.22,.045,.42),.02)]
    for i,h in enumerate((.34,.58,.46,.86,1.22)):
        c=mv(p,-.88+i*.44,-.83+h*.5*1.2,0);q=np.arctan2(c[2],c[0]);d.append(cyl(c,.165+.007*np.cos(q*16),h*.6-.02,.02));d.append(cyl(mv(c,0,h*.6),.19,.03,.015))
    return U(*d)*.92
def knot(p):
    p=rot(p,'x',-.95);p=rot(p,'z',.0);x,y,z=p;a=np.arctan2(y,x);r=L(x,y)-.74;c,s=np.cos(a*1.5),np.sin(a*1.5);u,v=c*r-s*z,s*r+c*z;return (L(np.abs(u)-.27,v)-(.145+.008*np.cos(np.arctan2(v,np.abs(u)-.27)*7+a*9)))*.62
def cap(p):
    p=mv(rot(rot(p,'x',-.42),'y',.30),0,.06);x,y,z=p;q=rot((x,y-.30,z),'y',.78);d=[box(q,(.86,.028,.86),.012),np.maximum(np.maximum(L(x,(y-.02)*.9,z)-.60,y-.30),-(y+.30)),cyl((x,y-.345,z),.055,.018,.01)]
    e=(.98,.32,.62);d+=[cap_(p,(0,.345,0),e,.014),cap_(p,e,(1.0,-.18,.63),.014),L(x-1.0,y+.18,z-.63)-.045]
    t=(x-1.0,y+.40,z-.63);an=np.arctan2(t[2],t[0]);d.append(np.maximum(L(t[0],t[2])-(.045+.10*np.clip(-(t[1]-.2),0,.5)+.008*np.cos(an*9)),np.abs(t[1])-.2)*.85);return U(*d)
def keep(p):
    p=rot(p,'x',-.62);p=rot(p,'y',-.50);x,y,z=mv(p,0,-.05);d=[]
    c=np.minimum(box((x,y-.235,z),(.78,.035,1.02),.025),box((x,y+.235,z),(.78,.035,1.02),.025));sp=np.maximum(np.maximum(L((x+.76)*.8,y)-.27,-(x*-1-.70)),np.abs(z)-1.02);bands=np.where(np.abs(np.abs(z)-.62)<.035,-.02,0)+np.where(np.abs(z)<.035,-.02,0);d.append(c);d.append(sp+bands)
    pg=box((x+.02,y,z),(.72,.205,.96));d.append(pg+.006*np.cos(y*120));fr=np.abs(np.maximum(np.abs(x)/.58,np.abs(z)/.82)-1)*.58-.012;d[0]=np.maximum(d[0],-np.maximum(fr,.258-y))
    d.append(box((x-.30,y+.02,z-1.12),(.075,.012,.24)));d.append(box((x-.30,y+.16,z-1.34),(.075,.17,.012)));return U(*d)*.8
S={k.__name__:k for k in(cyber,policy,models,compute,research,tools,adoption,money,book,scales,papers,lighthouse,key,lens,bars,knot,cap,keep)}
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
