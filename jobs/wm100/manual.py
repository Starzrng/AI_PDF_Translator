"""Build the complete WM-100 manual with source-page correspondence and linked contents."""
from dataclasses import dataclass
from html import escape
from io import BytesIO
from pathlib import Path
import re

import pymupdf as pdf
from PIL import Image, ImageDraw

from build import LEFT, RIGHT, WIDTH, HEIGHT, box, page_frame, home_page, warnings_page, machine_page, specs_page
from figures import Artwork, display, font, portion
from pdft.overlay import CSS, Overlay, hex2rgb, squash

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "out" / "WM-100_manual_RU.pdf"
SOURCE = ROOT / "source.pdf"
CHAPTERS = {12: ("Описание станка","#728e30"),48: ("Режимы работы","#378969"),
            50: ("Интерфейс станка","#427ca6")}
PILOT = {5:"Важные предупреждения",13:"1.1　Индикация и управление станком",
         14:"Технические характеристики",51:"Главный экран"}
STYLE = CSS + """
p {margin:0 0 8pt; line-height:1.28}
h2 {font-size:14pt; color:#38627c; margin:9pt 0 5pt}
table {border-collapse:collapse; width:100%; margin:4pt 0 11pt; font-size:10.4pt}
td {padding:4pt 5pt; border-bottom:.6pt solid #d5dadf; vertical-align:middle; line-height:1.16}
.fig {text-align:center; margin:5pt 0 6pt}
.cap {font-size:9.5pt; color:#515e68; margin:1pt 0 10pt}
.notice {background-color:#fff1df; color:#593c23; padding:7pt; margin:6pt 0 10pt}
"""


@dataclass
class Entry:
    title: str
    lines: list


def read_pages():
    pages={}
    for path in sorted((ROOT/"pages").glob("*.txt")):
        for line in path.read_text().splitlines():
            if line.startswith("@ "):
                _,n,title=line.split(" ",2)
                if int(n) in pages:raise ValueError(f"Duplicate page {n}")
                current=pages[int(n)]=Entry(title,[])
            elif line.strip():
                current.lines.append(line)
    return pages


def put_photo_label(im, bounds, text, *, bg="#283439", fg="white"):
    x,y,r,b=bounds
    rect=(int(x*im.width/100),int(y*im.height/100),int(r*im.width/100),int(b*im.height/100))
    draw=ImageDraw.Draw(im)
    draw.rectangle(rect,fill=bg)
    for s in range(min(38,rect[3]-rect[1]-1),5,-1):
        face=font(s,True)
        if face.getlength(text)<=rect[2]-rect[0]-4:break
    draw.text(((rect[0]+rect[2])/2,(rect[1]+rect[3])/2),text,anchor="mm",font=face,fill=fg)


# Rectangles are local to each figure. Leave the arrows, numbered callouts and handles intact.
LABELS = {
    "transport":[((25,3,95.7,12.7),"Перед включением"),((48,13.8,95.7,23.5),"Снять винты 1 и 2")],
    "pockets":[((3,49,15,64),"Гнёзда")],
    "insert":[((66,42,99,56),"Кромкой в гнездо"),((82,87,98,99),"Втулка")],
    "remove":[((45,12,65,25),"Извлечь")],
    "fixture":[((69,91,100,100),"Приспособление")],
    "clamp":[((27,27,64,41),"макс. 100 × 100 × 100 мм"),((49,74,60,80),"Ослабить"),
             ((34,87,44,92),"Зажать"),((0,93,100,100),"Установка заготовки и работа ключом")],
    "stowed":[((69,84,100,99),"Магазин убран")],
}


class PageBody:
    def __init__(self,art,n):
        self.art=art
        self.n=n
        self.arch=pdf.Archive()
        from pdft.fonts import font_path
        self.arch.add(font_path("regular"),"arial.ttf")
        self.arch.add(font_path("bold"),"arialb.ttf")
        self.images=0
        self.expected=[]

    def img(self,im,maxh,maxw=500):
        self.images+=1
        factor=min(maxh/im.height,maxw/im.width)
        w,h=im.width*factor,im.height*factor
        im.thumbnail((max(2,round(w*3)),max(2,round(h*3))),Image.Resampling.LANCZOS)
        data=BytesIO()
        im.convert("RGB").save(data,format="JPEG",quality=94,subsampling=0)
        name=f"fig{self.images}.jpg"
        self.arch.add(data.getvalue(),name)
        return f'<img src="{name}" style="width:{w:.2f}pt;height:{h:.2f}pt"/>'

    def literal(self,s):
        self.expected.append(s)
        return escape(s)

    def cell(self,s):
        if not s.startswith("{tip:"):return self.literal(s)
        y=float(s[5:-1])
        x,r=(72,89) if self.n==28 else (63,80)
        return self.img(portion(self.art.scan(self.n),(x,y-2.6,r,y+2.6)),24,74)

    def table(self,rows):
        parts=["<table>"]
        for i,row in enumerate(rows):
            cells=row.strip("|").split("|")
            bg="#dbe0e6" if not i else "#f2f5f6" if i%2 else "#ffffff"
            parts.append("<tr>")
            for s in cells:
                v=self.cell(s)
                parts.append(f'<td style="background-color:{bg}">'+(f"<b>{v}</b>" if not i else v)+"</td>")
            parts.append("</tr>")
        return "".join(parts)+"</table>"

    def compile(self,entry):
        parts=[]; rows=[]
        for line in [*entry.lines,""]:
            if line.startswith("|"):
                rows.append(line);continue
            if rows:
                parts.append(self.table(rows));rows=[]
            if not line:continue
            if line.startswith("!photo"):
                _,x,y,r,b,height,*labels=line.split()
                im=portion(self.art.scan(self.n),tuple(map(float,(x,y,r,b))))
                if labels:
                    for region,txt in LABELS.get(labels[0],[]):
                        if labels[0]=="transport":
                            put_photo_label(im,region,txt,bg="#eed064",fg="#282521")
                        else:
                            put_photo_label(im,region,txt)
                parts.append('<p class="fig">'+self.img(im,float(height)*1.16)+"</p>")
            elif line.startswith("!screen"):
                _,kind,h=line.split()
                parts.append('<p class="fig">'+self.img(display(self.art,kind,self.n),int(h)*1.32)+"</p>")
            elif line.startswith("# "):parts.append("<h2>"+self.literal(line[2:])+"</h2>")
            elif line.startswith("> "):parts.append('<p class="notice">'+self.literal(line[2:])+"</p>")
            elif line.startswith("= "):parts.append('<p class="cap">'+self.literal(line[2:])+"</p>")
            else:parts.append("<p>"+self.literal(line)+"</p>")
        return '<div style="font-size:11.6pt;color:#20252a">'+"".join(parts)+"</div>"


def page_section(n):
    if n<=7:return "Техника безопасности","#d78246"
    if n<=11:return "Оглавление","#879f44"
    section=max(k for k in CHAPTERS if k<=n)
    return CHAPTERS[section][0], {12:"#879f44", 48:"#378969", 50:"#5185af"}[section]


def regular(overlay,art,n,entry):
    if n==2:
        page=overlay.doc.new_page(width=WIDTH,height=HEIGHT)
        top=172
    else:
        section,col=page_section(n)
        page=page_frame(overlay.doc,overlay.arch,n,section,col)
        top=57
    title_height=box(page,overlay.arch,(LEFT,top,RIGHT,top+75),"<b>"+escape(entry.title)+"</b>",20)
    body=PageBody(art,n)
    markup=body.compile(entry)
    rect=pdf.Rect(LEFT,top+title_height+14,RIGHT,737)
    spare,scale=page.insert_htmlbox(rect,markup,css=STYLE,archive=body.arch,scale_low=.80)
    if spare<0:raise ValueError(f"p{n}: overflow")
    printed=squash(page.get_text())
    for line in [entry.title,*body.expected]:
        if squash(line) not in printed:
            raise ValueError(f"p{n}: missing text: {line}")
    if scale < .995:
        print(f"p{n}: body fitted at {scale:.3f}")
    return scale


def cover(overlay,art,n):
    p=overlay.doc.new_page(width=WIDTH,height=HEIGHT)
    im=portion(art.scan(n),(0,0,99.5,95.3))
    if n==1:
        put_photo_label(im,(5,26,95,34),"Настольный фрезерно-гравировальный станок",bg="#343b39")
        put_photo_label(im,(49,85,100,90),"Руководство пользователя · v2.0 WM",bg="#748e37")
    else:
        put_photo_label(im,(27,26.5,69,31.8),"Каналы Xhorse 3D",bg="#373d3a")
        for (x,r),title in zip([(25,39),(42,57),(60,75)],["WeChat Channels","bilibili","Douyin"]):
            put_photo_label(im,(x,49,r,52),title,bg="#373d3a")
    data=BytesIO();im.save(data,format="JPEG",quality=94)
    p.insert_image(p.rect,stream=data.getvalue(),keep_proportion=False)
    if n==1:
        box(p,overlay.arch,(50,246,562,306),"<b>WM-100</b>",26,color="#ffffff",align="center")


def divider(overlay,art,n,items):
    p=overlay.doc.new_page(width=WIDTH,height=HEIGHT)
    title,color=CHAPTERS[n];p.draw_rect(p.rect,color=None,fill=hex2rgb(color))
    box(p,overlay.arch,(LEFT,170,RIGHT,222),f"<b>#{list(CHAPTERS).index(n)+1:02}</b>",29,color="#e1ead9",align="right")
    box(p,overlay.arch,(LEFT,233,RIGHT,343),f"<b>{title}</b>",33,color="#ffffff",align="right")
    y=382
    for _,label,_ in items:
        y+=box(p,overlay.arch,(LEFT,y,RIGHT,y+54),escape(label),13,color="#ffffff",align="right")+11


def outline(pages):
    sections=[(1,"Техника безопасности",3),(2,"Предисловие",3),
              (2,PILOT[5],5),(2,pages[6].title,6)]
    for n in range(12,89):
        if n in CHAPTERS:
            sections.append((1,CHAPTERS[n][0],n));continue
        if n==51:
            sections.append((2,PILOT[n],n));continue
        if n==13:
            sections.extend([(2,PILOT[n],n),(3,"1.1.1　Устройство и технические характеристики станка",n)])
            continue
        if n not in pages:continue
        entry=pages[n]
        texts=[entry.title]+[v[2:] for v in entry.lines if v.startswith("# ")]
        for t in texts:
            match=re.match(r"^(\d+\.\d+(?:\.\d+)?)\s",t)
            if match:sections.append((match[1].count(".")+1,t,n))
    return sections


def contents_step(items):
    return min(25, 615 / len(items))


def contents(overlay,n,items):
    p=page_frame(overlay.doc,overlay.arch,n,"Оглавление","#879f44")
    box(p,overlay.arch,(LEFT,55,RIGHT,103),"<b>Оглавление</b>",23)
    step=contents_step(items)
    y=115
    for level,title,target in items:
        x=LEFT+(level-1)*11
        clean=escape(title)
        col="#4e6827" if level==1 else "#23292e"
        box(p,overlay.arch,(x,y,RIGHT-30,y+step),"<b>"+clean+"</b>" if level<=2 else clean,
            11.6 if level==1 else 10.1,color=col)
        box(p,overlay.arch,(RIGHT-29,y,RIGHT,y+step),str(target-2),10.4,align="right")
        p.draw_line((x,y+step-4),(RIGHT,y+step-4),color=hex2rgb("#dce1e4"),width=.5)
        y+=step


def build():
    pages=read_pages()
    sections=outline(pages)
    contents_groups={8:[e for e in sections if e[2]<48],
                     9:[e for e in sections if 48<=e[2]<72],
                     10:[e for e in sections if e[2]>=72]}
    scales={}
    ov=Overlay(None)
    with pdf.open(SOURCE) as src:
        art=Artwork(src)
        for n in range(1,len(src)+1):
            if n in (1,89):cover(ov,art,n)
            elif n in contents_groups:contents(ov,n,contents_groups[n])
            elif n==11:ov.doc.new_page(width=WIDTH,height=HEIGHT)
            elif n in CHAPTERS:
                end=next((k for k in CHAPTERS if k>n),89)
                divider(ov,art,n,[e for e in sections if e[0]==2 and n<e[2]<end and e[2]!=51])
            elif n in PILOT:
                p=page_frame(ov.doc,ov.arch,n,*page_section(n))
                if n==5:warnings_page(p,ov.arch)
                elif n==13:machine_page(p,ov.arch,art.scan(n))
                elif n==14:specs_page(p,ov.arch)
                else:home_page(p,ov.arch,art.scan(n))
            else:
                scales[n]=regular(ov,art,n,pages[n])
    assert len(ov.doc)==89
    for n,items in contents_groups.items():
        p=ov.doc[n-1]
        for j,(_,_,target) in enumerate(items):
            step=contents_step(items)
            y=115+j*step
            p.insert_link({"kind":pdf.LINK_GOTO,"from":pdf.Rect(LEFT,y,RIGHT,y+step-2),"page":target-1})
    ov.doc.set_toc([[1,"Оглавление",8],*map(list,sections)])
    ov.doc.set_metadata({"title":"XMachine WM-100 — руководство пользователя v2.0 WM","subject":"Русский перевод"})
    DEST.parent.mkdir(exist_ok=True)
    temp=DEST.with_suffix(".building.pdf")
    ov.save(temp);ov.doc.close()
    temp.replace(DEST)
    print(f"{len(scales)+len(PILOT)} text pages plus covers, contents, dividers and blank; "
          f"minimum text scale {min(scales.values()):.3f}; {len(sections)} contents entries")
    print(DEST)


if __name__=="__main__":
    build()
