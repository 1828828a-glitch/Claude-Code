"""描画の指揮。 render.py 出力先 開始-終了[,..] プロセス数   環境変数 RES で縮小"""
import sys,os,json,time
from concurrent.futures import ProcessPoolExecutor,as_completed
def work(a):
    out,fr=a; import master as M,cv2; t=time.time(); bad=[]
    for f in fr:
        fn=f"{out}/{f:04d}."+("png" if M.RES>.9 else "jpg")
        try: im=M.frame(f)
        except Exception as e: bad.append((f,M.KOF[f],repr(e)[:220])); im=M.np.zeros((M.H,M.W,3),M.np.uint8); im[...,1]=200
        cv2.imwrite(fn,im,[16,1] if M.RES>.9 else [1,92])
    return fr[0],len(fr),time.time()-t,bad,{str(k):sorted(v) for k,v in M.edl.USED.items()} if hasattr(M.edl,"USED") else {}
if __name__=="__main__":
    out=sys.argv[1]; os.makedirs(out,exist_ok=True); fr=[]; np_=int(sys.argv[3]) if len(sys.argv)>3 else 4; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from score import N,section
    for p in sys.argv[2].split(","): a,_,b=p.partition("-"); b=int(b or (N if _ else a)); fr+=range(int(a),min(b,N-1)+1)                 # 1900- のように書くと最後まで
    hit=[f for f in fr if section(f)[0] in("PRO","HIT1","HIT2","HIT3")]; rest=[f for f in fr if f not in set(hit)]; T=time.time(); U={}; bad=[]
    def ch(L,n=16): 
        o,c=[],[]
        for f in L:
            if c and (f!=c[-1]+1 or len(c)>=n): o.append(c); c=[]
            c.append(f)
        return o+([c] if c else [])
    for L in (hit,rest):
        if not L: continue
        with ProcessPoolExecutor(np_) as ex:
            for q in as_completed([ex.submit(work,(out,c)) for c in ch(L)]):
                a,n,t,b,u=q.result(); bad+=b
                for k,v in u.items(): U.setdefault(k,set()).update(v)
        print(f"{len(L)} frames {time.time()-T:.0f}s",flush=True)
    if os.environ.get("ADD") and os.path.exists(out+"/used.json"):                                       # 何回かに分けて描くとき、使った素材の記録を足していく
        for k,v in json.load(open(out+"/used.json")).items(): U.setdefault(k,set()).update(v)
    json.dump({k:sorted(v) for k,v in U.items()},open(out+"/used.json","w")); print("assets",len(U),"errors",len(bad)); [print(b) for b in sorted(bad)[:40]]
