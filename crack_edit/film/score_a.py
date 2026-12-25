"""曲Aの譜面。crack_MV.mp3（135BPM）。列王記上19章：風、地震、火、そして静寂"""
from song import *
PAT={2:"x...............",3:"x.......x.......",4:"x.......x.......",5:"x.......x.......",6:"x.......x...x...",7:"x...x...x...x...",8:"x...x...x.x.x.x.",9:"x.x.x.x.x.x.xxxx",10:"x.x.xxx.x.xxx.xx",11:"x.xxx.xxxxxx::::",
12:"x...x.x.xxx.xxxx",13:"x.xxx.xxx.xx::::",14:"xxx.xxx.xxx.!!!!",15:"x.x.x.xx::::xxxx",16:"x...xx::x...xx!!",17:"xxxxxxxx::::::::",18:"::::::::!!!!!!x.",
19:"x.......x...x...",
20:"x.......x.......",21:"x.......x.......",22:"x......x..x.....",23:"x......x..x.....",24:"x.x....x..x.....",25:"x.x....x..x..x..",26:"x.x..x.x..x.x.x.",27:"x.xx.x.x..xxx...",
28:"x.__x_!xx.____x_",29:"__!xx:!xx._xx_x_",30:"!x__x_!!xx____xx",31:"x:!xxx!!x:xx!!xx",32:"!x_!xx!x:x!xx_!x",33:"__!xx_!x:x!!x_xx",34:"!!_!:_!!xx!x:_!:",35:"x:!!xx!!!!!xx...",
36:"x.x.xxx.x.xxxxxx",37:"xxxxxx::xxxxxx::",38:"x.xxx.xx!!!!xxxx",39:"::::::::xxxx::::",40:"x...x...x.x.!!!!",41:"xxxx::::xxxx!!!!",42:"!!!!!!!!::::::::",43:"!!!!!!!!x......."}
_f,_N=tempo("a")
V0=_f(44); VC=[V0+d for d in (0,96,144,212,292,348)]+[_N-2,_N-1]                                         # 最後の空虚のカット
SONG=Song("a",PAT,[("DARK","f",0),("CARD",0,0),("PRO",2,0),("HIT1",12,0),("VOID1",19,0),("SEE",20,0),("HIT2",28,0),("VOID2",35,12),("HIT3",36,0),("VOID3",44,0)],extra=[0,_f(0)]+VC)
N,SEC=SONG.N,SONG.SEC; section,bar,phase=SONG.section,SONG.bar,SONG.phase; barf=SONG.fr; fr=SONG.fr; KE,SE,LV,MV,HV,AV=SONG.KE,SONG.SE,SONG.LV,SONG.MV,SONG.HV,SONG.AV; CELLS=SONG.cells; GAP=SONG.gap
def shots(): return SONG.SH
SLAMS=[(0,0),(2,0),(4,0),(6,0),(8,0),(10,0),(11,0),(12,0),(14,0),(16,0),(16,8),(18,0),(28,0),(30,0),(32,0),(34,0),(36,0),(38,0),(40,0),(40,4),(42,0),(44,0)]
SL=SONG.slam(SLAMS); _fl=SONG.flick([("PRO",.07),("VOID1",.05),("SEE",.05),("VOID3",.045)])
def flick(f): return float(_fl[int(f)])
LIGHTS=[V0+213,V0+318,V0+396]
if __name__=="__main__": SONG.report()
