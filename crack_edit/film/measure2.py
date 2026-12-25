"""2曲版の実測。 measure2.py a|b used.json。カット数、素材数、30秒ごとの密度、格子と打音に対するずれ"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import json,sys,os,numpy as np
k=sys.argv[1]; os.environ["SCORE"]="score_"+k; sys.path.insert(0,ROOT+"film")
import importlib; B=importlib.import_module("score_"+k); G_=B.SONG; SH=G_.SH; N=G_.N; U=json.load(open(sys.argv[2])); sec=N/30
kind=lambda q:"写真・絵画・版画" if q.isdigit() else {"v":"記録映像","cg":"3DCG","h":"全天球写真","t":"質感写真","x":"質感写真"}.get(q.split(":")[0],q)
cn={}
for q in U: cn[kind(q)]=cn.get(kind(q),0)+1
L=[l for _,l in SH]; print("カット",len(SH),"長さ",round(sec,2),"秒 平均",round(sec/len(SH),4),"秒  1コマ",sum(l==1 for l in L)," 固有素材",len(U),cn)
hits={"a":("HIT1","HIT2","HIT3"),"b":("NUM","TEK","PER")}[k]
for n,a,b in G_.SEC:
    q=[i for i,(f,l) in enumerate(SH) if a<=f<b]; S=set(q); A=sum(1 for v in U.values() if S&set(v)); g=[int(x) for x in G_.gap[a:b]]; print(f"  {n:6s}{(b-a)/30:6.2f}秒 {len(q):4d}カット {len(q)/((b-a)/30):5.1f}/秒 素材{A:4d}  抜け {len({x for x in g if x>=0})}か所 {sum(x>=0 for x in g)}コマ")
best=[]
for t0 in range(0,max(1,N-900+1),15):
    S={i for i,(f,l) in enumerate(SH) if f<t0+900 and f+l>t0}; best.append((sum(1 for v in U.values() if S&set(v)),len(S),round(t0/30,1)))
print("30秒窓 素材 最大",max(best),"最小",min(best)," カット最大",max(b[1] for b in best))
pr=[sum(1 for f,_ in SH if x<=f<x+30) for x in range(0,N-29)]; print("1秒あたり最大",max(pr),"カット")
# 書いた譜面どおりの時刻（コマに丸める前）との差と、測った打音からの差
cut=np.array([f for f,_ in SH])/30.; g16=60/G_.bpm/8; q=(cut-G_.T0)/g16; H=[(a,b) for n,a,b in G_.SEC if n in hits]; inh=np.array([any(a<=f<b for a,b in H) for f,_ in SH]); xs=np.array(sorted({f for b_,c,fs in G_.cells if c in "xLRB" for f in fs})); d=(xs/30.-G_.T0)/(g16*2); d=np.abs(d-np.round(d))*g16*2*1000
print("16分に置いたカット",len(xs),"格子とのずれ 中央値",round(float(np.median(d)),1),"ms 最大",round(float(d.max()),1),"ms")
ev=np.array(sorted([t for t,a,_ in G_.ev["K"]+G_.ev["S"] if a>.55])); ev=np.array([t for t in ev if any(a<=t*30<b for a,b in H)]); allc=np.array(sorted(set([f for f,_ in SH])|{int(x) for x in G_.gap if x>=0}))/30.; m=np.array([np.min(np.abs(allc-t)) for t in ev])*1000; print("高揚の中の強い打音",len(ev),"最寄りの切り替わりまで 中央値",round(float(np.median(m)),1),"ms 1コマ以内",round(float((m<=33.4).mean())*100),"%")
