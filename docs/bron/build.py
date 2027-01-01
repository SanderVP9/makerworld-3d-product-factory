# Maakt de PDF-handleiding uit inhoud.py. Nodig: pip install playwright pypdf, en Google Chrome.
# Uitvoeren vanuit de projectmap: python docs/bron/build.py
import re, html, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
S=Path(__file__).parent; OUT=S.parent  # de PDF komt in docs/
NAME='MakerWorld_3D_Product_Factory_Gebruikershandleiding.pdf'
e=html.escape
toc=[]
def ch(n,t,intro):
    i=f'h{n}'; toc.append((1,i,f'{n}',t))
    return f'<section class="chap"><div class="chno">Hoofdstuk {n}</div><h1 id="{i}">{t}</h1><p class="intro">{intro}</p>'
_c=[0]
def h2(t):
    _c[0]+=1; i=f's{_c[0]}'; toc.append((2,i,'',t)); return f'<h2 id="{i}">{t}</h2>'
def h3(t): return f'<h3>{t}</h3>'
def p(*t): return ''.join(f'<p>{x}</p>' for x in t)
def ul(*t): return '<ul>'+''.join(f'<li>{x}</li>' for x in t)+'</ul>'
def ol(*t): return '<ol>'+''.join(f'<li>{x}</li>' for x in t)+'</ol>'
def tb(head,rows,w=None,cls=''):
    cg='<colgroup>'+''.join(f'<col style="width:{x}%">' for x in w)+'</colgroup>' if w else ''
    return f'<table class="{cls}{" klein" if len(rows)<=5 else ""}">{cg}<thead><tr>'+''.join(f'<th>{x}</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table>'
def cmd(t): return f'<div class="code"><span>PowerShell</span><pre>{e(t)}</pre></div>'
def out(t): return f'<div class="code out"><span>Wat je dan ziet</span><pre>{e(t)}</pre></div>'
def ask(t): return f'<div class="ask"><span>Typ aan Claude</span><p>{t}</p></div>'
def note(t,k='Let op'): return f'<div class="note"><b>{k}.</b> {t}</div>'
def fig(src,cap,w=100): return f'<figure><img src="img/{src}" style="width:{w}%"><figcaption>{cap}</figcaption></figure>'
def dia(svg,cap): return f'<figure class="dia">{svg}<figcaption>{cap}</figcaption></figure>'
c=lambda t:f'<code>{t}</code>'

# ---------- schema's ----------
MK='<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#54606e"/></marker></defs>'
def box(x,y,w,h,title,lines=(),k='n'):
    f={'n':('#eef1f4','#1f2a37','#54606e'),'u':('#fbe6d8','#7a3310','#8a4a28'),'d':('#26323f','#fff','#cdd6df'),'g':('#dfeee6','#1c4a34','#3b6a53')}[k]
    n=len(lines); y0=y+h/2-(n*15)/2+5
    s=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{f[0]}"/><text x="{x+w/2}" y="{y0}" text-anchor="middle" font-size="14" font-weight="600" fill="{f[1]}">{title}</text>'
    for i,l in enumerate(lines): s+=f'<text x="{x+w/2}" y="{y0+17+i*15}" text-anchor="middle" font-size="11.5" fill="{f[2]}">{l}</text>'
    return s
def ar(d,both=False): return f'<path d="{d}" fill="none" stroke="#54606e" stroke-width="1.6" marker-end="url(#a)"'+(' marker-start="url(#a)"' if both else '')+'/>'
def tx(x,y,t,a='middle',s=11.5,col='#3c4855',w=400): return f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{s}" fill="{col}" font-weight="{w}">{t}</text>'
def svg(w,h,b): return f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">{MK}{b}</svg>'

W=[('1. Opdracht',['jij beschrijft wat je wilt'],'u'),('2. Idee en map',['nieuw nummer, map in Pending'],'n'),('3. Originaliteit',['zoeken op MakerWorld','en Printables'],'n'),
('4. Ontwerp',['bouwscript tekent','het model in Fusion'],'n'),('5. Export',['F3D, STEP, STL, 3MF','en renders'],'n'),('6. Controle',['meten en proefslicen','in Bambu Studio'],'n'),
('7. Bevriezen',['bestanden op slot'],'n'),('8. Jouw oordeel',['akkoord of aanpassen'],'u'),('9. Approved',['Claude verplaatst de map'],'n'),
('10. Testprint',['printen, passen, foto\'s'],'u'),('11. Publicatiecontrole',['zes punten met bewijs'],'n'),('12. Publiceren',['jij zet het online'],'u')]
b=''
for i,(t,l,k) in enumerate(W):
    r,q=divmod(i,3); q=q if r%2==0 else 2-q
    x,y=10+q*232,10+r*104
    b+=box(x,y,196,72,t,l,k)
    if i<11:
        if i%3==2: b+=ar(f'M{x+98} {y+73}V{y+102}')
        elif r%2==0: b+=ar(f'M{x+197} {y+36}H{x+230}')
        else: b+=ar(f'M{x-1} {y+36}H{x-34}')
b+=f'<rect x="10" y="424" width="14" height="14" rx="3" fill="#fbe6d8"/>'+tx(32,435,'dit doe jij','start')+f'<rect x="130" y="424" width="14" height="14" rx="3" fill="#dfe4e9"/>'+tx(152,435,'dit doet Claude','start')
FLOW=svg(680,445,b)

b=box(240,8,200,56,'Jij',['opdracht, akkoord, testresultaat'],'u')+ar('M340 65V98',True)
b+=box(190,100,300,66,'Claude Code',['leest CLAUDE.md met de werkafspraken'],'d')
b+=ar('M230 167V206H120V232')+tx(130,222,'bouwscript, via Fusion MCP','start')
b+=ar('M450 167V206H560V232')+tx(570,222,'opdrachten','start')
b+=box(20,234,200,66,'Autodesk Fusion',['tekent en exporteert'],'g')+box(460,234,200,66,'Python',['factory.py en qc.py'],'g')
b+=ar('M560 301V350')+tx(570,330,'qc.py start de slicer','start')
b+=box(460,352,200,66,'Bambu Studio',['proefslice voor de P1S'],'g')
b+=ar('M120 301V462')+tx(130,385,'F3D, STEP, STL, 3MF, renders','start')
b+=ar('M560 419V462')+tx(552,445,'gram, minuten, supports','end')
b+=ar('M459 267H400V462',False)+tx(392,330,'controleert','end')+tx(392,345,'en beheert','end')
b+=box(20,464,640,62,'Productmap op je eigen computer',['products / Pending / MW-0001_cable-comb-3'],'n')
TECH=svg(680,536,b)

b=box(20,120,150,66,'Pending',['in ontwerp of wacht','op jouw oordeel'],'n')+box(265,120,150,66,'Approved',['door jou goedgekeurd','nog niet online'],'g')+box(510,120,150,66,'Published',['staat op MakerWorld'],'d')+box(265,300,150,66,'Archive',['gestopt of vervangen','blijft bewaard'],'n')
b+=ar('M171 143H263')+tx(217,112,'jouw akkoord',col='#7a3310',w=600)+tx(217,128,'na controle')
b+=ar('M264 170H173')+tx(217,188,'terugzetten')
b+=ar('M416 153H508')+tx(462,62,'jouw akkoord',col='#7a3310',w=600)+tx(462,78,'geslaagde testprint')+tx(462,94,'3 foto\'s, controle')+tx(462,110,'en weblink')
b+=ar('M340 187V298')+tx(348,245,'stoppen','start')
b+=ar('M585 187V333H417')+tx(577,260,'offline halen of vervangen','end')
b+=ar('M70 187V345H263')+tx(160,362,'stoppen')
b+=ar('M264 318H120V188')+tx(190,310,'heropenen')
STAT=svg(680,380,b)

b=''
for i,(t,l,who,k) in enumerate([('Technisch gecontroleerd',['de computer heeft gemeten','en proefgesliced'],'door qc.py','n'),('Fysiek getest',['het model is echt geprint','en uitgeprobeerd'],'door jou','u'),('Goedgekeurd voor publicatie',['jij wilt het product','online hebben'],'door jou','u')]):
    b+=box(8+i*226,8,212,92,t,l,k)+tx(114+i*226,120,who,w=600)
LABEL=svg(680,130,b)

b=box(8,20,150,60,'v01 gemaakt',['bestanden aanwezig'])+ar('M159 50H188')+box(190,20,150,60,'v01 bevroren',['alleen-lezen'],'d')+ar('M341 50H420')+tx(380,42,'fout of')+tx(380,67,'verbetering')+box(422,20,110,60,'v02 gemaakt',['nieuwe namen'])+ar('M533 50H560')+box(562,20,110,60,'v02 bevroren',[],'d')
b+=tx(265,100,'v01 blijft altijd bestaan')
VERS=svg(680,112,b)

TREE='''<div class="tree"><pre>MakerWorld-AI
├── CLAUDE.md                     <i>werkafspraken voor Claude</i>
├── PROJECT_HISTORY.md            <i>overzicht van alle producten en het logboek</i>
├── config
│   └── factory.json              <i>printer, profielen en limieten</i>
├── README.md                     <i>startpagina van het project op GitHub</i>
├── docs                          <i>handleidingen (ook deze PDF)</i>
│   └── QUALITY_CONTROL.md        <i>het controleproces</i>
├── tools                         <i>de Python-scripts</i>
│   ├── factory.py
│   ├── qc.py
│   ├── render.py
│   └── fusion
│       └── export_product.py
└── products
    ├── <b>Pending</b>                   <i>nieuwe producten komen hier terecht</i>
    │   └── MW-0001_cable-comb-3
    │       ├── product.json      <i>de administratie van dit product</i>
    │       ├── CAD               <i>bouwscript, .f3d en .step</i>
    │       ├── STL               <i>.stl en .3mf</i>
    │       ├── renders           <i>Fusion-beelden en renders</i>
    │       ├── photos            <i>jouw foto's van de echte print (nu leeg)</i>
    │       └── docs              <i>beschrijving, rapporten en proefslices</i>
    ├── <b>Approved</b>                  <i>nu leeg</i>
    ├── <b>Published</b>                 <i>nu leeg</i>
    └── <b>Archive</b>                   <i>nu leeg</i></pre></div>'''

exec((S/'inhoud.py').read_text(encoding='utf-8'))

CSS='''
@page{size:A4;margin:18mm 20mm 19mm 20mm;@bottom-left{content:"MakerWorld 3D Product Factory";font:8.5pt "Segoe UI";color:#6a7683}@bottom-right{content:counter(page);font:600 9pt "Segoe UI";color:#1f2a37}}
@page cover{margin:0;@bottom-left{content:none}@bottom-right{content:none}}
*{box-sizing:border-box}body{margin:0;font:10.3pt/1.52 "Segoe UI",sans-serif;color:#222c37}
.cover{page:cover;width:210mm;height:296.5mm;background:#2f3541;color:#fff;position:relative;overflow:hidden;break-after:page}
.cover img{position:absolute;left:0;bottom:0;width:210mm}
.cover div{position:absolute;left:20mm;top:30mm;width:165mm}.cover h1{font-size:39pt;line-height:1.08;margin:0 0 7mm;color:#fff;font-weight:650;letter-spacing:-.01em}
.cover p{font-size:14pt;margin:0 0 3mm;color:#dbe1e8}.cover .m{font-size:10.5pt;color:#f0a577}
.chap{break-before:page}.chno{color:#b6501f;font-weight:600;font-size:11pt}
h1{font-size:25pt;line-height:1.15;margin:1mm 0 4mm;color:#1f2a37;font-weight:650;letter-spacing:-.01em}
.intro{font-size:12pt;line-height:1.5;color:#465361;margin:0 0 6mm}
h2{font-size:15pt;margin:7mm 0 2mm;color:#1f2a37;break-after:avoid;line-height:1.25}h3{font-size:11.5pt;margin:5mm 0 1.5mm;color:#b6501f;break-after:avoid}
p{margin:0 0 3mm;orphans:3;widows:3}ul,ol{margin:0 0 4mm;padding-left:6mm}li{margin:0 0 1.3mm;break-inside:avoid}li::marker{color:#b6501f;font-weight:600}
code{font:9pt Consolas,monospace;background:#eef1f4;padding:.3mm 1.1mm;border-radius:1mm;overflow-wrap:anywhere}
table{width:100%;border-collapse:collapse;margin:2mm 0 5mm;font-size:9.1pt;line-height:1.42}thead{display:table-header-group}th{text-align:left;background:#26323f;color:#fff;padding:1.8mm 2.4mm;font-weight:600}td{padding:1.8mm 2.4mm;border-bottom:.25mm solid #d5dbe1;vertical-align:top}tr{break-inside:avoid}table.klein{break-inside:avoid}td code{font-size:8.3pt}
table.kv td:first-child{font-weight:600;color:#1f2a37}
.code{margin:2mm 0 4mm;background:#26323f;border-radius:2mm;padding:2.5mm 4mm 3mm;break-inside:avoid}.code span,.ask span{display:block;font-size:8pt;font-weight:600;color:#f0a577;margin-bottom:1mm}.code pre{margin:0;color:#fff;font:8.8pt/1.5 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.code.out{background:#eef1f4}.code.out span{color:#54606e}.code.out pre{color:#222c37}
.ask{margin:2mm 0 4mm;background:#fbe6d8;border-radius:2mm;padding:2.5mm 4mm 3mm;break-inside:avoid}.ask span{color:#a1431a}.ask p{margin:0;color:#3d2012}
.note{margin:3mm 0 5mm;background:#eef1f4;border-radius:2mm;padding:3mm 4mm;break-inside:avoid}.note b{color:#1f2a37}
figure{margin:4mm 0 6mm;break-inside:avoid;text-align:center}figure img{border-radius:1.5mm}figcaption{font-size:8.8pt;color:#5a6673;margin-top:1.5mm;text-align:left}svg{width:100%;font-family:"Segoe UI"}
.tree{background:#eef1f4;border-radius:2mm;padding:4mm 5mm;margin:2mm 0 5mm;break-inside:avoid}.tree pre{margin:0;font:8.7pt/1.5 Consolas,monospace}.tree i{font:8.6pt "Segoe UI";color:#5a6673}.tree b{color:#b6501f}
.toc h1{margin-bottom:6mm}.toc{break-after:auto;columns:1}.toc a{display:flex;color:inherit;text-decoration:none;gap:3mm}.toc a span:last-child{margin-left:auto;font-variant-numeric:tabular-nums}
.toc .l1{font-weight:600;font-size:10.6pt;margin-top:2.6mm;color:#1f2a37;break-after:avoid}.toc .l1 .n{color:#b6501f;width:6mm}.toc .l2{font-size:9.2pt;line-height:1.5;padding-left:9mm;color:#465361}
.two{display:grid;grid-template-columns:1fr 1fr;gap:6mm}.two figure{margin:2mm 0}a{color:#a1431a}
'''
def page(nums):
    t='<section class="toc chap"><h1>Inhoud</h1>'+''.join(f'<a class="l{l}" href="#{i}">'+(f'<span class="n">{n}</span>' if l==1 else '')+f'<span>{x}</span><span>{nums.get(i,"")}</span></a>' for l,i,n,x in toc)+'</section>'
    cover='<div class="cover"><img src="img/cable-comb-3_v01_iso.png"><div><h1>MakerWorld<br>3D Product Factory</h1><p>Gebruikershandleiding</p><p class="m">Van idee naar geprint product, met Claude, Fusion en de Bambu Lab P1S</p><p class="m">Versie 1.1.0, januari 2027</p></div></div>'
    return f'<!doctype html><html lang="nl"><head><meta charset="utf-8"><title>MakerWorld 3D Product Factory: gebruikershandleiding</title><style>{CSS}</style></head><body>{cover}{t}{BODY}</body></html>'
with sync_playwright() as pw:
    br=pw.chromium.launch(channel='chrome'); pg=br.new_page(); nums={}
    for k in range(3):
        (S/'_tijdelijk.html').write_text(page(nums),encoding='utf-8'); pg.goto((S/'_tijdelijk.html').as_uri()); pg.wait_for_load_state('networkidle')
        bad=pg.evaluate("[...document.images].filter(i=>!i.naturalWidth).map(i=>i.src)"); assert not bad,bad
        pg.pdf(path=OUT/NAME,prefer_css_page_size=True,print_background=True,outline=True,tagged=True)
        r=PdfReader(OUT/NAME); new={n.lstrip('/'):r.get_destination_page_number(d)+1 for n,d in r.named_destinations.items()}
        if new==nums: break
        nums=new
    br.close(); (S/'_tijdelijk.html').unlink()
miss=[i for _,i,_,_ in toc if i not in nums]; print('pagina\'s',len(r.pages),'stabiel' if new==nums else 'NIET stabiel','ontbrekend',miss)
