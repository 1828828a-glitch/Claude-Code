"""映像ごとの出典一覧。 python3 tools/credits.py a|b|s 出力.txt used.json…   描画が書き出した used.json をもとに、実際に映った素材だけを載せる"""
import sys,json,re,os
C=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"; key,out=sys.argv[1:3]; U=set()
for p in sys.argv[3:]: U|=set(json.load(open(p)))
M={m["n"]:m for f in ("stills","stills_more") for m in json.load(open(C+f"data/{f}.json",encoding="utf-8"))}
blk=set(json.load(open(C+"film/block.json"))); num=sorted(int(k) for k in U if k.isdigit()); assert not blk&set(num),blk&set(num); assert set(num)<=set(M),("data/ の一覧に無い番号",sorted(set(num)-set(M)))
SRC={"nasa":"NASA","loc":"アメリカ議会図書館","met":"メトロポリタン美術館","cma":"クリーブランド美術館","nga":"ワシントンのナショナル・ギャラリー・オブ・アート","wellcome":"ウェルカム・コレクション","flickr":"Flickr"}
def lic(s):
    if s.startswith("LoC"): return "公開に関する既知の制限なし"
    return {"PD (NASA)":"パブリックドメイン","CC0":"CC0","Public Domain Mark":"パブリックドメイン","CC0 1.0 Universal":"CC0"}[s]
def ln(k):
    m=M[k]; t=re.sub(r"\s+"," ",m["title"]).strip(); t="T"+t if t.startswith("he second") else t; t=t if len(t)<150 else t[:147]+"…"; c=re.sub(r"\s+"," ",str(m.get("credit") or "")).strip()[:110]
    return "\n".join([t]+([f"  {c}"] if c else [])+[f"  {lic(m['licence'])}",f"  {m['page']}"])
def block(ks):
    o=[]
    for s in SRC:
        q=[k for k in ks if M[k]["file"].split("/")[1].startswith(s+"_")]
        if q: o+=[f"{SRC[s]}　{len(q)}点",""]+[ln(k) for k in q]+[""]
    lost=[k for k in ks if M[k]["file"].split("/")[1].split("_")[0] not in SRC]; assert not lost,("所蔵元が分からない写真。ファイル名の頭を SRC のどれかにそろえる",lost)
    return o
cg={k[3:] for k in U if k.startswith("cg:")}; tx=sorted({n for n,m in M.items() if cg&set(m.get("cg",[]))}-set(num)); assert not blk&set(tx),blk&set(tx)
ENV={"arm":"skylit_garage","big":"sepulchral_chapel_rotunda","cmelt":"sepulchral_chapel_rotunda","eye":"skylit_garage","hand":"small_cathedral","crack":"burnt_warehouse","melt":"burnt_warehouse","oph":"small_cathedral","skin":"skylit_garage","trace":"bank_vault","near":"bank_vault","sd":"bank_vault","sp":"bank_vault","sw":"bank_vault","sw0":"bank_vault","sx":"bank_vault","sk":"burnt_warehouse","slab":"burnt_warehouse","city":None,"nave":None}
hd={k[2:] for k in U if k.startswith("h:")}; q=open(C+"data/cg_jobs.txt").read(); stat=False
for n in cg:
    m=re.match(r"st(\d+)$",n)
    if m:
        k=int(m.group(1)); stat=True
        if k>=30: hd.add("bank_vault")
        else: hd.add(re.search(r"/st/%02d_\S+ \d+ (\w+) "%k,q).group(1))
    elif ENV[n]: hd.add(ENV[n])
IA={"teapot":("Nuclear Test Film - Operation Teapot","gov.doe.0800017"),"ivy":("Nuclear Test Film - Operation Ivy","gov.doe.0800012"),"green":("Nuclear Test Film - Operation Greenhouse","gov.doe.0800009"),"snapper":("Nuclear Test Film - Operation Tumbler-Snapper","gov.doe.0800011"),"moon":("Moonwalk One, ca. 1970","gov.archives.arc.1257628"),"house":("The House in the Middle, 1954","the-house-in-the-middle-1954"),"quake":("San Francisco Earthquake footage","tmp_50168"),"hands":("Master Hands, 1936","MasterHa1936"),"hands2":("Master Hands (Part II), 1936","MasterHa1936_2"),"hands3":("Master Hands (Part III), 1936","MasterHa1936_3"),"amer":("American Engineer (Part I), 1956","American1956"),"detroit":("Detroit: City on the Move, 1965","DetroitC1965"),"cue":("Atomic Bomb Test - Operation Cue, 1955","CEP_00_071")}
NN={m["name"]:m["id"] for m in json.load(open(C+"data/nasa.json"))}; clips={l.split()[0] for l in open(C+"data/clips.txt") if l.strip() and l[0]!="#"}; ia,ns=set(),set()
for k in U:
    if not k.startswith("v:"): continue
    n=k[2:]; b=re.sub(r"_\d+$","",n)
    if n in clips: ia.add(b); continue
    f=[x for x in NN if x.startswith(n)]; assert f,("data/ の一覧に無い映像",k); ns.add(NN[f[0]])
HD={"abandoned_tiled_room":("Abandoned Tiled Room","Sergej Majboroda"),"bank_vault":("Bank Vault","Dimitrios Savva, Jarod Guest"),"birbeck_street_underpass":("Birbeck Street Underpass","Andreas Mischok"),"burnt_warehouse":("Burnt Warehouse","Sergej Majboroda"),"castle_zavelstein_cellar":("Castle Zavelstein Cellar","Andreas Mischok"),"cinema_hall":("Cinema Hall","Sergej Majboroda"),"cobblestone_street_night":("Cobblestone Street Night","Greg Zaal, Jenelle van Heerden"),"concrete_tunnel":("Concrete Tunnel","Greg Zaal"),"concrete_tunnel_02":("Concrete Tunnel 02","Andreas Mischok"),"creepy_bathroom":("Creepy Bathroom","Greg Zaal"),"debris_basement_corridor":("Debris Basement Corridor","Elvis Posa"),"hospital_room":("Hospital Room","Oliksiy Yakovlyev"),"metro_vijzelgracht":("Metro: Vijzelgracht","Greg Zaal"),"mosaic_tunnel":("Mosaic Tunnel","Greg Zaal, Rico Cilliers"),"parking_garage":("Parking Garage","Greg Zaal, Rico Cilliers"),"roofless_ruins":("Roofless Ruins","Greg Zaal, Rico Cilliers"),"rooftop_night":("Rooftop Night","Greg Zaal"),"sepulchral_chapel_basement":("Sepulchral Chapel Basement","Andreas Mischok"),"sepulchral_chapel_rotunda":("Sepulchral Chapel Rotunda","Andreas Mischok"),"skylit_garage":("Skylit Garage","Greg Zaal, Rico Cilliers"),"small_cathedral":("Small Cathedral","Sergej Majboroda"),"subway_entrance":("Subway Entrance","Greg Zaal"),"urban_alley_01":("Urban Alley 01","Andreas Mischok")}
TT={"a":"crack_MV","b":"A MAD JUSTICE","s":"THE CRACK EDIT"}[key]
L=[f"{TT}　素材と出典","","完成した映像に実際に映った素材だけを並べた。画像、映像、3Dスキャンは、どれもパブリックドメインかCC0、または制限なしとして公開されている。アメリカ議会図書館の分には、公開に関する既知の制限がないと示されている。",""]
L+=[f"写真、絵画、版画　{len(num)}点",""]+block(num)
if tx: L+=[f"3DCGの表面と、瞳の映り込みに使った図版　{len(tx)}点",""]+block(tx)
L+=[f"記録映像　{len(ia)+len(ns)}本",""]+[f"{IA[b][0]}\n  Internet Archive、パブリックドメイン\n  https://archive.org/details/{IA[b][1]}" for b in sorted(ia)]+[f"{n}\n  NASA Image and Video Library、パブリックドメイン\n  https://images.nasa.gov/details/{n.replace(' ','%20')}" for n in sorted(ns)]+[""]
sc=[]
if stat or cg&{"near","trace","hand"}: sc.append("Le Transi de René de Chalon\n  Ligier Richier作、16世紀。スキャンは Oliver Laric の Three D Scans、著作権の制限なしで公開\n  https://threedscans.com/")
if cg&{"crack","melt","slab"}: sc.append("Haupt Johannes des Täufers in einer Schüssel\n  ボーデ博物館蔵。スキャンは Oliver Laric の Three D Scans、著作権の制限なしで公開\n  https://threedscans.com/bode-museum/haupt-johannes-des-taufers-in-einer-schussel/")
if sc: L+=[f"彫刻の3Dスキャン　{len(sc)}点",""]+sc+[""]
L+=[f"全天球写真　{len(hd)}点","","Poly Haven、すべてCC0",""]+[f"{HD[k][0]}　{HD[k][1]}\n  https://polyhaven.com/a/{k}" for k in sorted(hd)]+[""]
te=[]
if "trace" in cg: te.append(("cracked_concrete_02","Cracked Concrete 02　Charlotte Baglioni"))
if any(k.startswith(("t:cracked_concrete_D","x:cracked_concrete_D")) for k in U): te.append(("cracked_concrete","Cracked Concrete　Dimitrios Savva"))
if te: L+=[f"床や壁の質感写真　{len(te)}点","","Poly Haven、すべてCC0",""]+[f"{t}\n  https://polyhaven.com/a/{k}" for k,t in te]+[""]
L+=["音",""]+{"a":["曲には、受け取った crack_MV.mp3 を使った。書き出しで音が割れないよう、音量を2.5dB下げた。ほかの加工はしていない。","曲の権利はこの一覧に含まない。公開する前に権利者を確かめてほしい。"],"b":["曲には、受け取った crack_MV_A_MAD_Justice.mp3 を使った。音量も中身も変えていない。","曲の権利はこの一覧に含まない。公開する前に権利者を確かめてほしい。"],"s":["声はアレッサンドロ・モレスキの Incipit Lamentatio。1902年から1904年にかけての録音で、パブリックドメイン。\n  https://archive.org/details/AlessandroMoreschi-IncipitLamentatio","ほかの音はすべてPythonで波形から合成した。"]}[key]+[""]
fo={"a":"書体は IM Fell English、IM Fell Great Primer、VT323、DotGothic16。","b":"書体は IM Fell English、IM Fell Great Primer、Cinzel、VT323、DotGothic16。","s":"書体は IM Fell English、IM Fell Great Primer、VT323、DotGothic16。"}[key]+"すべて SIL Open Font License で配られている。Fellの2書体は Igino Marini が復刻した。"
bi={"a":["欽定訳聖書の列王記上19章9節と11〜12節、イザヤ書6章3節と7節、出エジプト記33章20節","  https://www.bible.com/bible/1/1ki.19"],"b":["欽定訳聖書のダニエル書5章5節と25〜28節","  https://www.blueletterbible.org/kjv/dan/5/1/ss1","クラック5グラムにも粉のコカイン500グラムにも同じ5年の最低刑を定めた1986年の法律は、アメリカ議会調査局の報告書 RL33318 で確かめた。","  https://www.everycrsreport.com/reports/RL33318.html","画面に出る 1,826 days は、365日の5年分に閏日を1日足して出した。"],"s":["欽定訳聖書の列王記上19章11〜12節、イザヤ書6章3節と7節、出エジプト記33章20節"]}[key]
L+=["文字",""]+bi+[fo,""]
L+=["道具","","3DCGは Blender 5.1 の Cycles で描いた。合成と編集は自作のPythonコード、書き出しは ffmpeg。" if key!="s" else "3DCGは Blender 5.1 の Cycles で描いた。合成、編集、音の生成は自作のPythonコード。書き出しは ffmpeg。","切り抜きに ISNet general-use、奥行きの推定に Depth Anything V2 Small を使った。どちらも Apache License 2.0。","動画を生成するAIモデルは使っていない。",""]
open(out,"w").write("\n".join(L)); print(key,len(num),"stills",len(tx),"tex",len(ia),"ia",len(ns),"nasa",len(hd),"hdri",len("\n".join(L)),"chars")
