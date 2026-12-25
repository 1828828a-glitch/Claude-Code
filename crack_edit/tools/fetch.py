"""素材を配布元から取り直す。対象は data の一覧に載っている分と、このファイルの頭に並べた書体やモデルなど。もうあるファイルは飛ばす。
  python3 tools/fetch.py all             全部
  python3 tools/fetch.py stills 18 544   番号や名前で選んで取る。使わなかった候補も、data/stills_more.json の番号を渡せば取れる
  種類は、stills 写真と絵、clips 記録映画、nasa NASAの映像、hdri 全天球写真、tex 質感写真、fonts 書体、models 推定モデル、voice 歌声の録音"""
import os,sys,io,json,time,subprocess,requests
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"; Image.MAX_IMAGE_PIXELS=None
S=requests.Session(); S.headers["User-Agent"]="asset-fetcher/1.0 (non-commercial art project; python-requests)"
HF="https://huggingface.co/"; GF="https://raw.githubusercontent.com/google/fonts/main/ofl/"
FILES={"fonts":[("fonts/"+q.split("/")[1].replace("%5Bwght%5D",""),GF+q) for q in ("imfellgreatprimer/IMFeGPrm28P.ttf","imfellenglish/IMFeENrm28P.ttf","imfellenglish/IMFeENit28P.ttf","cinzel/Cinzel%5Bwght%5D.ttf","vt323/VT323-Regular.ttf","dotgothic16/DotGothic16-Regular.ttf")],
"models":[("models/depth.onnx",HF+"onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"),("models/isnet.onnx","https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"),("models/yunet.onnx",HF+"opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx")],
"voice":[("audio/src/AlessandroMoreschi_1.flac","https://archive.org/download/AlessandroMoreschi-IncipitLamentatio/IncipitLamentatio.flac")]}
TEX=(("cracked_concrete","Diffuse"),("cracked_concrete_02","Diffuse"),("cracked_concrete_02","Displacement"))
def have(p): os.makedirs(os.path.dirname(p),exist_ok=True); return os.path.exists(p) and os.path.getsize(p)>0
def get(u,**k):
    """混んでいると言われたら、言われたぶん待ってからやり直す"""
    e=""
    for i in range(4):
        try: r=S.get(u,timeout=90,**k)
        except requests.RequestException as x: e=repr(x)[:120]; time.sleep(2+3*i); continue
        if r.status_code==200: return r
        e=f"{r.status_code} {u}"
        if r.status_code not in (429,500,502,503,504): break
        w=r.headers.get("retry-after",""); time.sleep(min(int(w),90) if w.isdigit() else 5*(i+1))
    raise RuntimeError(e)
def down(p,u):
    """大きいファイルを少しずつ書き、終わってから名前を付け替える"""
    if have(p): return "ある"
    with get(u,stream=True) as r, open(p+".part","wb") as f:
        for b in r.iter_content(1<<20): f.write(b)
    n,w=os.path.getsize(p+".part"),int(r.headers.get("content-length") or 0)
    if w and n<w and not r.headers.get("content-encoding"): raise RuntimeError(f"途中で切れた {n}/{w}")
    os.replace(p+".part",p); return f"{n/1e6:.1f}MB"
def still(m):
    """長い辺を3000画素までに縮めて、JPEGの93で置く"""
    p=ROOT+"raw/"+m["file"]
    if have(p): return "ある"
    i=Image.open(io.BytesIO(get(m["image_url"]).content)).convert("RGB"); k=3000/max(i.size)
    if k<1: i=i.resize((round(i.width*k),round(i.height*k)),Image.LANCZOS)
    i.save(p+".part","JPEG",quality=93); os.replace(p+".part",p); return f"{i.width}x{i.height}"
def clip(q):
    """遠くの動画から、使う区間だけを抜く"""
    n,path,a,d=q; o=ROOT+f"vid/ia/{n}.mp4"; t=o[:-4]+".part.mp4"
    if have(o): return "ある"
    for k in range(3):
        try: subprocess.run(["ffmpeg","-y","-v","error","-threads","1","-rw_timeout","30000000","-ss",a,"-i","https://archive.org/download/"+path,"-t",d,"-an","-c:v","libx264","-preset","veryfast","-crf","12","-pix_fmt","yuv420p",t],capture_output=True,timeout=240)
        except subprocess.TimeoutExpired: continue
        if os.path.exists(t) and os.path.getsize(t)>20000: os.replace(t,o); return f"{os.path.getsize(o)/1e6:.1f}MB"
        time.sleep(4)
    raise RuntimeError("区間を抜き出せなかった "+path)
def haven(name,pick,p):
    if have(p): return "ある"
    return down(p,pick(get("https://api.polyhaven.com/files/"+name).json())["url"])
J=lambda f:json.load(open(ROOT+"data/"+f,encoding="utf-8")); T=lambda f:[l.split() for l in open(ROOT+"data/"+f,encoding="utf-8") if l.strip() and l[0]!="#"]
def jobs(k,want=()):
    if k=="stills": return 3,[(str(m["n"]),lambda m=m:still(m)) for m in J("stills.json")+[m for m in J("stills_more.json") if str(m["n"]) in want]]
    if k=="clips": return 2,[(q[0],lambda q=q:clip(q)) for q in T("clips.txt")]
    if k=="nasa": return 2,[(m["name"],lambda m=m:down(ROOT+f"vid/nasa/{m['name']}.mp4",m["url"].replace(" ","%20"))) for m in J("nasa.json")]
    if k=="hdri": return 2,[(n,lambda n=n,z=z:haven(n,lambda j:j["hdri"][z]["hdr"],ROOT+f"hdri/{n}.hdr")) for n,z in T("hdri.txt")]
    if k=="tex": return 2,[(f"{n}_{z}",lambda n=n,z=z:haven(n,lambda j:j[z]["4k"]["jpg"],ROOT+f"tex/{n}_{z}.jpg")) for n,z in TEX]
    return 2,[(p.split("/")[-1],lambda p=p,u=u:down(ROOT+p,u)) for p,u in FILES[k]]
if __name__=="__main__":
    KIND=["stills","clips","nasa","hdri","tex","fonts","models","voice"]; k=sys.argv[1] if len(sys.argv)>1 else ""; want=set(sys.argv[2:]); bad=[]
    if k not in KIND+["all"]: sys.exit(__doc__)
    for z in KIND if k=="all" else [k]:
        w,L=jobs(z,want); L=[q for q in L if not want or q[0] in want]; unk=want-{n for n,_ in L}
        if unk: sys.exit(f"{'、'.join(sorted(unk))} は {z} の一覧に無い")
        def run(q):
            try: return q[0],q[1](),True
            except Exception as e: return q[0],str(e)[:200],False
        with ThreadPoolExecutor(w) as ex:
            for n,r,ok in ex.map(run,L):
                if not ok: bad.append((z,n,r))
                if r!="ある" or want: print(z,n,r if ok else "失敗 "+r,flush=True)
        print(f"{z} {len(L)}件のうち失敗{sum(b[0]==z for b in bad)}件",flush=True)
    if bad: print("同じコマンドをもう一度走らせると、失敗したものだけ取り直す")
    sys.exit(1 if bad else 0)
