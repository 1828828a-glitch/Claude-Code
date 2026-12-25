"""曲に合わせる版の譜面の土台。1小節を16文字で書く。
  x = その16分音符で切る   : = 32分音符で切る   ! = 1コマごとに切る   L R B = 画面の左だけ、右だけ、両方を切る   _ = 直前の絵が凍って色を失う   . = 続く"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import json,math,numpy as np
C=ROOT; FPS=30; SR=48000
def tempo(key):
    """曲の記号から、小節と16分音符の番号をコマ番号に直す関数と、全体のコマ数を返す"""
    e=json.load(open(C+f"mv/ev_{key}.json")); return (lambda b,q=0:int(round((e["T0"]+(b*16+q)*60/e["bpm"]/4)*FPS))),e["N"]
class Song:
    def __init__(s,key,pat,secs,extra=(),nbar=None):
        """pat={小節:16文字}  secs=[(名,小節,16分)|(名,'f',コマ)]  extra=小節に乗らないカットのコマ"""
        e=json.load(open(C+f"mv/ev_{key}.json")); s.ev=e; s.T0,s.bpm,s.N=e["T0"],e["bpm"],e["N"]; s.s16=60/s.bpm/4; s.pat=pat; s.cells=[]; N=s.N
        s.SEC=[]; q=[(n,b if a=="f" else s.fr(a,b)) for n,a,b in secs]+[("END",N)]
        for (n,a),(_,b) in zip(q,q[1:]): s.SEC.append((n,a,b))
        s.gap=np.full(N+80,-1,int)                                                                  # 凍っているコマは、凍り始めのコマ番号を持つ
        for b in sorted(pat):
            p=pat[b]; assert len(p)==16,(b,len(p)); i=0
            while i<16:
                c=p[i]; j=i+1
                if c in ":!":
                    while j<16 and p[j]==c: j+=1
                    fs=[s.fr(b,i+h/2) for h in range(2*(j-i))] if c==":" else list(range(s.fr(b,i),s.fr(b,j))); s.cells.append((b,c,sorted(set(fs))))
                elif c in "xLRB": s.cells.append((b,c,[s.fr(b,i)]))
                elif c=="_":
                    while j<16 and p[j] in "._": j+=1
                    g=s.fr(b,i); s.gap[g:s.fr(b,j)]=g
                i=j
        for f in range(1,N):                                                                         # 小節をまたいで続く抜けは1つの抜け
            if s.gap[f]>=0 and s.gap[f-1]>=0: s.gap[f]=s.gap[f-1]
        cut=sorted(set(list(extra)+[f for _,_,fs in s.cells for f in fs])); assert len(cut)==len(extra)+sum(len(fs) for _,_,fs in s.cells),"カットの重複"
        s.cut=cut; s.SH=[(a,b-a) for a,b in zip(cut,cut[1:]+[N])]; s.idx={f:k for k,f in enumerate(cut)}
        def env(L,tau,th=0.,ln=30):
            v=np.zeros(N+80)
            for t,a,_ in L:
                f=int(round(t*FPS))
                if a>=th:
                    for j in range(ln):
                        if f+j<N+80: v[f+j]=max(v[f+j],min(a,1.1)*math.exp(-j/tau))
            return v
        s.KE=env(e["K"],2.4,.45).tolist(); s.SE=env(e["S"],2.,.5).tolist(); pd=lambda k:list(e[k])+[0.]*80; s.LV,s.MV,s.HV,s.AV=pd("L"),pd("M"),pd("H"),pd("A")
        s.snf={int(round(t*FPS)) for t,a,_ in e["S"] if a>.72}; s.kkf={int(round(t*FPS)) for t,a,_ in e["K"] if a>.6}
    def t(s,b,q=0): return s.T0+(b*16+q)*s.s16
    def fr(s,b,q=0): return int(round(s.t(b,q)*FPS))
    def bar(s,f): return int(math.floor(((f+.5)/FPS-s.T0)/(16*s.s16)))
    def phase(s,f): return ((f/FPS-s.T0)/(4*s.s16)+1e-6)%1.
    def section(s,f):
        for n,a,b in s.SEC:
            if a<=f<b: return n,(f-a)/(b-a),a,b
        return s.SEC[-1][0],1.,s.SEC[-1][1],s.N
    def slam(s,L,tau=4.5,ln=26):
        v=np.zeros(s.N+80)
        for b,q in L:
            for j in range(ln): v[s.fr(b,q)+j]=max(v[s.fr(b,q)+j],math.exp(-j/tau))
        return v.tolist()
    def flick(s,secs,seed=60):
        r=np.random.default_rng(seed); o=np.ones(s.N+80); D={n:(a,b) for n,a,b in s.SEC}
        for n,p in secs:
            f,z=D[n]
            while f<z:
                if r.random()<p:
                    for k in range(r.integers(2,8)): o[f+k]=r.choice([.12,.35,.8,1.15])
                    f+=8
                f+=1
        return o
    def report(s):
        """カット数の一覧。引数に小節を渡すと、その小節にあるカットの頭のコマ番号を並べる"""
        import sys
        if sys.argv[1:]: return [print("小節",b,[f for f in s.cut if s.fr(b)<=f<s.fr(b+1)]) for b in map(int,sys.argv[1:])]
        L=[l for _,l in s.SH]; print("shots",len(s.SH),"N",s.N,"sec",round(s.N/FPS,3),"avg",round(s.N/FPS/len(s.SH),4),"1f",sum(l==1 for l in L)); 
        for n,a,b in s.SEC: q=[l for f,l in s.SH if a<=f<b]; print(f"  {n:6s} f{a}-{b} {len(q):3d} shots {len(q)/((b-a)/FPS):5.2f}/s")
        for b in sorted(s.pat): print("  bar",b,s.fr(b),s.pat[b],"cells",sum(1 for c in s.cells if c[0]==b),"shots",sum(len(c[2]) for c in s.cells if c[0]==b),[len(c[2]) for c in s.cells if c[0]==b and c[1]!="x"])
