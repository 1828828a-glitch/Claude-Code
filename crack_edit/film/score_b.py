"""曲Bの譜面。crack_MV_A_MAD_Justice.mp3（160BPM）。ダニエル書5章：数えられ、量られ、分けられる"""
from song import *
PAT={2:"x...............",3:"x.......x.......",4:"x.......x...x...",5:"x...x...x.x.x.x.",6:"x.....x.....x...",7:"x.x.x.x._xx.x.x.",
# 数えられる。小節の頭で鳴って、5つぶん静まり、7つめで戻ってくる曲の形をそのまま書く
8:"x...___xx:_xx_::",9:"x:_____xx:_xx_::",10:"x:::___xx:::x__!",11:"x:_____xx:_xx_!!",12:"x::____x::_xx_::",13:"!:_____x!:_xx_!!",14:"!!::___x!::!x__!",15:"!:!:!:!:__!!!!!!",
# 量られる。拍の直前で左、拍の頭で右が入れ替わる
16:"B..LR:.LR__LR:.L",17:"R:_LR:.LR__LR!_L",18:"R:.LR!.LR__LR:!L",19:"R:_L___L___LR!!!",20:"B:.LR!!LR__LR!:L",21:"R:_LR!!LR__LR!_L",22:"R!:LR!!LR__LR!!L",23:"B!__R!__B!__R!!!",
24:"x...............",25:"x...............",26:"x...............",27:"x.......x.....x.",
# 分けられる。1拍の前半だけが鳴り、後半は抜ける。抜けるあいだに画面が離れていく
28:"x.__x:__::__!!__",29:"!!__!!__!!__!!__",30:"!!!_!!!_!!!_!!!!",31:"!!!!!!!!!!!!!!!."}
_f,_N=tempo("b")
V0=_f(32); VC=[V0,V0+90,V0+120,V0+150,V0+204,_N-1]
SONG=Song("b",PAT,[("CARD","f",0),("WALL",2,0),("NUM",8,0),("TEK",16,0),("WAIT",24,0),("PER",28,0),("VERD",32,0)],extra=[0]+VC)
N,SEC=SONG.N,SONG.SEC; section,bar,phase=SONG.section,SONG.bar,SONG.phase; barf=SONG.fr; fr=SONG.fr; KE,SE,LV,MV,HV,AV=SONG.KE,SONG.SE,SONG.LV,SONG.MV,SONG.HV,SONG.AV; CELLS=SONG.cells; GAP=SONG.gap
def shots(): return SONG.SH
SLAMS=[(6,0),(6,6),(6,12),(7,0)]+[(b,q) for b in range(8,15) for q in (0,8)]+[(15,0),(15,10)]+[(b,q) for b in range(16,23) for q in (0,8)]+[(19,12),(23,0),(23,4),(23,8),(23,12),(24,0),(26,0),(27,0)]+[(b,q) for b in (28,29,30,31) for q in (0,4,8,12)]+[(32,0)]
SL=SONG.slam(SLAMS); _fl=SONG.flick([("WALL",.06),("WAIT",.03),("VERD",.03)],61)
def flick(f): return float(_fl[int(f)])
# 天秤の角度（度）。強い打音ごとに左右交互に突かれ、減衰しながら揺れる
TH=np.zeros(N+80); _w,_z=2*math.pi*1.55,.16; _x=_v=0.; _s=1.; _K=sorted([(t,a) for t,a,_ in SONG.ev["K"] if a>.55]+[(SONG.t(b,q),2.2) for b,q in SLAMS if b>=6]); _i=0; _last=-1.
for _f0 in range(N):
    for _h in range(20):
        _t=(_f0+_h/20)/30
        while _i<len(_K) and _K[_i][0]<=_t:
            if _K[_i][0]-_last>.16: _v+=_s*(38 if _K[_i][1]<2 else 78)*min(_K[_i][1],1.3); _s=-_s; _last=_K[_i][0]
            _i+=1
        _a=-_w*_w*_x-2*_z*_w*_v; _v+=_a/600; _x+=_v/600
    _n=section(_f0)[0]
    if _n=="WAIT" and _f0>=fr(24)+3: _x*=.72; _v*=.55                                                  # 36秒で水平に止まる
    TH[_f0]=max(-15,min(15,_x))
TH=[float(v) for v in TH]
if __name__=="__main__":
    SONG.report(); print("theta max",{n:round(float(np.abs(np.array(TH[a:b])).max()),1) for n,a,b in SEC})
