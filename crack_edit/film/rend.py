"""2曲版の描画の指揮。 FILM=film_a SCORE=score_a rend.py 出力先 範囲[,範囲] プロセス数。HITの生コマを先に作り、それを覗き見る区間は後で描く"""
import sys,os,json,time,importlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor,as_completed
def work(a):
    out,fr=a; M=importlib.import_module(os.environ["FILM"]); import cv2; t=time.time(); bad=[]
    for f in fr:
        fn=f"{out}/{f:04d}."+("png" if M.RES>.9 else "jpg")
        try: im=M.frame(f)
        except Exception as e:
            import traceback; bad.append((f,M.KOF[f],repr(e)[:200]+" @ "+" < ".join(x.strip()[:90] for x in traceback.format_exc().splitlines()[-6:-1:2])[-260:])); im=M.np.zeros((M.H,M.W,3),M.np.uint8); im[...,1]=200
        cv2.imwrite(fn,im,[16,1] if M.RES>.9 else [1,92])
    return fr[0],len(fr),time.time()-t,bad,{str(k):sorted(v) for k,v in M.USED.items()}
if __name__=="__main__":
    out=sys.argv[1]; os.makedirs(out,exist_ok=True); fr=[]; Sc=importlib.import_module(os.environ["SCORE"]); FS=os.environ.get("FIRST","HIT1,HIT2,HIT3").split(",")
    for p in sys.argv[2].split(","): a,_,b=p.partition("-"); b=int(b or (Sc.N if _ else a)); fr+=range(int(a),min(b,Sc.N-1)+1)            # 0- のように書くと最後まで
    np_=int(sys.argv[3]) if len(sys.argv)>3 else 4; st=int(os.environ.get("STEP","1")); hit=[f for f in fr if Sc.section(f)[0] in FS]; h_=set(hit); rest=[f for f in fr if f not in h_]; T=time.time(); U={}; bad=[]
    if st>1: rest=rest[::st]
    def ch(L,n=16):
        o,c=[],[]
        for f in L:
            if c and (f-c[-1]>st or len(c)>=n): o.append(c); c=[]
            c.append(f)
        return o+([c] if c else [])
    for L in (hit,rest):
        if not L: continue
        with ProcessPoolExecutor(np_) as ex:
            for q in as_completed([ex.submit(work,(out,c)) for c in ch(L)]):
                a,n,t,b,u=q.result(); bad+=b
                for k,v in u.items(): U.setdefault(k,set()).update(v)
        print(f"{len(L)} frames {time.time()-T:.0f}s",flush=True)
    json.dump({k:sorted(v) for k,v in U.items()},open(out+"/used.json","w")); print("assets",len(U),"errors",len(bad)); 
    seen={}
    for b in sorted(bad): seen.setdefault(b[2],[]).append(b[0])
    for m,L in list(seen.items())[:12]: print(len(L),"コマ",L[:4],m[:330])
