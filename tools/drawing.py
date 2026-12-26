"""Crimson blueprint: original botanical geometry and verified public project records."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from html import escape
import math

PAPER="#4d0b13"
INK="#ffe8dc"
RED="#ffb5a7"
PALE="#f0c3b9"
MONO="DejaVu Sans Mono,monospace"
SANS="DejaVu Sans,Arial,sans-serif"
TRACE="#dba099"
FAINT="#9a4f50"


def text(x,y,value,size=14,color=INK,family=MONO,weight="normal",anchor="start",spacing=0):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{spacing}" fill="{color}">{escape(str(value))}</text>')


def path(d,stroke=TRACE,width=1,fill="none",extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'


def rect(x,y,w,h,fill,stroke="none",r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'


def circle(x,y,r,stroke=TRACE,fill="none",extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{stroke}" fill="{fill}" {extra}/>'


def svg(w,h,title,desc,body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>
<defs><linearGradient id="paper" x2=".95" y2="1"><stop stop-color="#64111a"/><stop offset="1" stop-color="#39070e"/></linearGradient>
<pattern id="grid" width="13" height="13" patternUnits="userSpaceOnUse"><path d="M13 0H0V13" fill="none" stroke="#b65c5d" stroke-opacity=".22" stroke-width=".6"/></pattern>
<pattern id="maj" width="65" height="65" patternUnits="userSpaceOnUse"><rect width="65" height="65" fill="url(#grid)"/><path d="M65 0H0V65" fill="none" stroke="#c07170" stroke-opacity=".32" stroke-width="1"/></pattern>
<radialGradient id="halo"><stop stop-color="#b3413e" stop-opacity=".22"/><stop offset="1" stop-color="#8f242e" stop-opacity="0"/></radialGradient></defs>
<style>@media (prefers-reduced-motion: reduce) {{.motion {{display:none}}}}</style>
{rect(0,0,w,h,'url(#paper)')}{rect(0,0,w,h,'url(#maj)')}
{body}</svg>\n'''


def register(x,y,size=7):
    return path(f"M{x-size} {y}h{size*2}M{x} {y-size}v{size*2}",RED,.85)


def dimension(x1,y1,x2,y2,ext=7):
    if y1==y2:
        d=f"M{x1} {y1-ext}v{ext*2}M{x2} {y2-ext}v{ext*2}M{x1} {y1}H{x2}m-5 -3 5 3-5 3M{x1+5} {y1-3}l-5 3 5 3"
    else:
        d=f"M{x1-ext} {y1}h{ext*2}M{x2-ext} {y2}h{ext*2}M{x1} {y1}V{y2}m-3 -5 3 5 3-5M{x1-3} {y1+5}l3-5 3 5"
    return path(d,TRACE,.85)


def rings(cx,cy,r):
    a=[circle(cx,cy,r,"#dc9991"),circle(cx,cy,r*.83,FAINT,extra='stroke-dasharray="3 4"'),circle(cx,cy,r*.57,FAINT,extra='stroke-dasharray="1 5"'),
       path(f"M{cx-r-12} {cy}H{cx+r+12}M{cx} {cy-r-12}V{cy+r+12}",TRACE,.65,extra='stroke-dasharray="4 5"')]
    for j in range(24):
        t=math.radians(j*15);rr=r+(6 if j%3==0 else 3)
        a.append(path(f"M{cx+r*math.cos(t):.2f} {cy+r*math.sin(t):.2f}L{cx+rr*math.cos(t):.2f} {cy+rr*math.sin(t):.2f}",TRACE,.7))
    return "".join(a)


def glyph_flower(x,y,r):
    # Four small construction rosettes: not additional leaves on the plant.
    f=[]
    for deg in (0,90,180,270):
        f.append(f'<g transform="translate({x} {y}) rotate({deg})">'+path(f"M0 0C{-r*.65} {-r*.5} {-r*.5} {-r} 0 {-r}C{r*.5} {-r} {r*.65} {-r*.5} 0 0Z",TRACE,1,"none")+"</g>")
    return "".join(f)+circle(x,y,1.8,RED)


def _curve_pts(start,segments):
    result=[start];p=start
    for c1,c2,end in segments:
        for i in range(1,21):
            t=i/20;u=1-t
            result.append(tuple(u**3*p[k]+3*u*u*t*c1[k]+3*u*t*t*c2[k]+t**3*end[k] for k in (0,1)))
        p=end
    return result


def _poly(pts):
    return "M"+"L".join(f"{x:.2f} {y:.2f}" for x,y in pts)


def petal(start,segments,width,color):
    """Folded ribbon shape sampled from an original curved centreline.
    The two edges use a varying width, with a bright interior rim.
    """
    pts=_curve_pts(start,segments)
    lengths=[0]
    for q,r in zip(pts,pts[1:]):
        lengths.append(lengths[-1]+math.hypot(r[0]-q[0],r[1]-q[1]))
    a=[];b=[];rim=[]
    for i,(x,y) in enumerate(pts):
        prev=pts[max(0,i-1)];nxt=pts[min(len(pts)-1,i+1)]
        dx=nxt[0]-prev[0];dy=nxt[1]-prev[1];mag=math.hypot(dx,dy) or 1
        nx,ny=-dy/mag,dx/mag
        t=lengths[i]/lengths[-1]
        w=.55+width*(math.sin(math.pi*t)**.73)*(1-.24*t)
        a.append((x+nx*w,y+ny*w));b.append((x-nx*w,y-ny*w))
        if i>1 and i<len(pts)-2:rim.append((x+nx*w*.49,y+ny*w*.49))
    return (path(_poly(a+b[::-1])+"Z","#e0a09b",1.3,color,'stroke-linejoin="round"')
            +path(_poly(rim),"#efb8ab",.85,extra='opacity=".86" stroke-linecap="round"')
            +path(_poly(pts),"#78313a",.55,extra='opacity=".68"'))


def _single_bloom():
    # One physical crown: six recurved tepals, curved filaments and one attached stem.
    # All starts are at the same receptacle, with no central ring or secondary hubs.
    # Six spreading stamens plus the slender central style. Filaments fan past
    # the tepal tips; slightly asymmetric front/back layering gives depth.
    branches=[
      (-180,-75,-176,-19,-64,9),
      (-151,-126,-147,-53,-54,-2),
      (-66,-172,-78,-99,-25,-22),
      (55,-176,63,-96,15,-26),
      (142,-135,133,-58,51,-8),
      (181,-67,174,-10,66,8),
      (10,-170,-9,-105,-1,-38)]
    stem=path("M-6 -3 C-4 36 -7 75 -16 146 L-6 148 C5 97 9 40 6 -3 Z","#f2b5a9",1.3,"#a34a4e")
    stem+=path("M1 3Q4 73 -10 145","#f4bcae",.75)
    back=[];front=[]
    for j,(ex,ey,cx,cy,c2x,c2y) in enumerate(branches):
        layer=front if j in (0,5,6) else back
        layer.append(path(f"M0 0C{c2x} {c2y} {cx} {cy} {ex} {ey}","#f0b5ac",1.22,extra='stroke-linecap="round"'))
        layer.append(circle(ex,ey,2.4,"#eab3a9","#7b2932"))
        layer.append(circle(ex,ey,.72,"none","#f2c0ac"))
    # Six distinct lengths and returning folds, rather than duplicated spiral ends.
    petals=[
      ([((-14,-20),(-14,-52),(-35,-85)),((-49,-108),(-71,-121),(-88,-105)),((-103,-94),(-97,-76),(-83,-75))],9.2,"#a14b4f"),
      ([((15,-18),(16,-52),(46,-89)),((68,-120),(90,-124),(101,-109)),((112,-96),(105,-87),(96,-94))],10.6,"#a95352"),
      ([((-25,-6),(-58,-20),(-91,-43)),((-119,-66),(-149,-65),(-151,-44)),((-153,-29),(-135,-24),(-123,-31))],10.4,"#a54b51"),
      ([((23,-2),(55,-8),(90,-24)),((127,-48),(146,-50),(151,-33)),((156,-18),(142,-8),(132,-15))],9.3,"#ad5152"),
      ([((-16,12),(-33,38),(-61,56)),((-86,71),(-111,65),(-119,49)),((-129,32),(-112,22),(-100,31))],11.0,"#b35b57"),
      ([((14,17),(39,45),(66,60)),((93,76),(111,64),(113,51)),((116,35),(103,28),(96,35))],9.8,"#b65c57")]
    return stem+"".join(back)+"".join(petal((0,0),shape,width,c) for shape,width,c in petals)+"".join(front)+circle(0,0,3.8,"#f8cbb8","#a95b54")



def flower_head(x,y,scale,turn,stroke=RED):
    return f'<g transform="translate({x} {y}) rotate({turn}) scale({scale})">'+_single_bloom()+"</g>"


def bloom(x,y,scale):
    return f'<g transform="translate({x} {y}) scale({scale})">'+_single_bloom()+"</g>"


def sweep_ring(cx,cy,r):
    # Positive SVG rotation is clockwise. Bright dot at the clockwise end,
    # with a dim-to-bright tail extending counterclockwise behind it.
    def pt(angle):
        a=math.radians(angle)
        return (cx+r*math.sin(a),cy-r*math.cos(a))
    b=['<g class="motion">']
    for start,end,color,width,op in [(-52,-28,"#e9ad9e",1.2,.23),(-28,-12,"#f6c2ac",1.7,.58),(-12,0,"#ffe5cf",2.4,.95)]:
        x1,y1=pt(start);x2,y2=pt(end)
        b.append(path(f"M{x1:.2f} {y1:.2f}A{r} {r} 0 0 1 {x2:.2f} {y2:.2f}",color,width,extra=f'opacity="{op}" stroke-linecap="round"'))
    b.append(circle(cx,cy-r,5.4,"none","#edac9c",extra='opacity=".24"'))
    b.append(circle(cx,cy-r,2.7,"#fff2dc","#ffe1c9"))
    b.append(f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="12s" repeatCount="indefinite"/></g>')
    return "".join(b)


BERLIN=ZoneInfo("Europe/Berlin")


def push_date(row):
    return row['pushed'].astimezone(BERLIN).date()


def local_today(now=None):
    current=now or datetime.now(BERLIN)
    if current.tzinfo is None:raise ValueError("A timezone-aware timestamp is required.")
    return current.astimezone(BERLIN).date()


def hero(rows):
    w,h=1040,605; b=[rect(16,16,w-32,h-32,"none",TRACE),rect(22,22,w-44,h-44,"none",FAINT)]
    def add(s):b.append(s)
    for x,y in [(27,27),(1013,27),(27,578),(1013,578)]:add(register(x,y))
    add(rect(23,23,994,47,"#64111c",TRACE))
    add(text(39,53,"PROFILE DRAWING · REV. 06 · NOT TO SCALE",16,PALE,spacing=.7))
    add(text(1001,53,"BOTANICAL EDITION",15,RED,anchor="end"))
    add(path("M22 492H1018M525 70V492","#9b5654",.9,extra='stroke-dasharray="4 4"'))
    add(text(44,119,"PERSONAL DEVELOPER PROFILE",19,PALE,spacing=1))
    add(text(42,199,"DjKamma420",63,INK,SANS,"bold",spacing=-3.0))
    add(text(45,241,"Vibe coding for fun.",25,INK,SANS))
    add(path("M45 266H480",TRACE,1))
    add(text(45,303,"Public projects · Creative work",19,PALE,SANS))
    cx,cy,r=767,281,187
    add(circle(cx,cy,212,"none","url(#halo)"));add(rings(cx,cy,r))
    for angle in (30,150,210,330):
        a=math.radians(angle);xx=cx+(r+12)*math.cos(a);yy=cy+(r+12)*math.sin(a)
        add(path(f"M{cx+(r-18)*math.cos(a):.1f} {cy+(r-18)*math.sin(a):.1f}L{xx:.1f} {yy:.1f}",TRACE,.65,extra='stroke-dasharray="3 4"'));add(glyph_flower(round(xx,1),round(yy,1),12))
    add(bloom(767,279,.99))
    add(dimension(576,143,576,446,6))
    add(path("M821.5 106.8L896 97H978",TRACE,.9));add(text(978,89,"01 / STAMEN",14,PALE,anchor="end"))
    add(path("M757 395L700 432H617",TRACE,.9));add(text(617,425,"02 / STEM",13,PALE))
    add(text(767,481,"Lycoris radiata · Higanbana",16,INK,SANS,anchor="middle"))
    # Only the approved, freshly verified repositories contribute to the catalogue.
    add(rect(23,492,994,90,"#57101a",TRACE))
    for x in (296,528,769):add(path(f"M{x} 492V581",TRACE,.9))
    langs=list(dict.fromkeys(v["language"] for v in rows if v["language"]))
    shown=" · ".join(langs[:2]) or "Not reported"
    if len(langs)>2:shown+=f" +{len(langs)-2}"
    specs=[(40,"HANDLE","DjKamma420"),(310,"FEATURED REPOS",str(len(rows))),(542,"STARS / FEATURED",str(sum(v["stars"] for v in rows)) if rows else "—"),(783,"FEATURED LANGUAGES",shown)]
    for x,lab,val in specs:
        add(text(x,520,lab,14,PALE,spacing=.25))
        add(text(x,556,val,min(25,240/max(len(val),1)*1.6),INK,SANS,"bold",spacing=-.45))
    add(sweep_ring(cx,cy,r))
    return svg(w,h,"DjKamma420 · Crimson Higanbana","Original red drafting board. Counters refer only to approved, currently validated public projects; the ring is decorative.","".join(b))



def circuit_trace(cx,cy,r,mode):
    b=[rings(cx,cy,r)]
    for k in (-1,1):
        for j in range(3):
            y=cy+(j-1)*23;x=cx+k*r;ex=cx+k*(r+98);middle=x+k*(18+j*4)
            endy=y+(j-1)*13
            b.append(path(f"M{x} {y}H{middle}L{middle+k*20} {endy}H{ex}",TRACE,.9))
            b.append(circle(ex,endy,3,RED))
    if mode=="grid":
        b.append(rect(cx-19,cy-17,38,34,"#701e26",RED,1));b.append(path(f"M{cx-19} {cy-6}h38M{cx-8} {cy-20}v7M{cx+8} {cy-20}v7M{cx-6} {cy-6}v23M{cx+7} {cy-6}v23M{cx-19} {cy+5}h38",RED,1))
        b.append(rect(cx-4,cy-4,7,6,"#ffc5ae"))
    elif mode=="cube":
        b.append(path(f"M{cx} {cy-29}l25 15v28l-25 15-25-15v-28zM{cx-25} {cy-14}l25 15 25-15M{cx} {cy+1}v28M{cx-12.5} {cy-21.5}l25 15v14",RED,1.2))
    else:b.append(flower_head(cx,cy,.33,0))
    return "".join(b)


def badges():
    b=[]
    specs=[("CODING","grid"),("MUSIC","cube"),("EXPERIMENTS","flower")]
    for j,(label,kind) in enumerate(specs):
        x=16+j*341
        b.append(rect(x,12,326,113,"#571019",TRACE,55))
        b.append(circle(x+66,69,32,TRACE,extra='stroke-dasharray="2 3"'))
        if kind=="grid":b.append(path(f"M{x+52} 59l-12 10 12 10M{x+79} 59l12 10-12 10M{x+70} 52l-9 34",RED,2))
        elif kind=="cube":b.append(path(f"M{x+40} 69h12l6 -22 8 42 8 -30 6 10h12",RED,2))
        else:
            for a in range(0,360,60):
                b.append(f'<g transform="translate({x+66} 69) rotate({a})">'+path("M0 0C-12 -6 -11 -21 0 -25C11 -21 12 -6 0 0Z",RED,1.1)+"</g>")
            b.append(circle(x+66,69,3,RED))
        b.append(text(x+117,76,label,20,INK,SANS,"bold",spacing=.35))
    return svg(1040,138,"Three profile interests","Coding, music, and experiments; schematic decorations only.","".join(b))



def section(code,title,note):
    return svg(1040,50,title,note,rect(16,4,1008,42,"#62131b",TRACE,5)+rect(23,10,104,30,"#e8aaa0","none",3)+text(31,31,code,16,"#4d0b13",weight="bold")+text(145,32,title,19,INK,weight="bold",spacing=.7)+text(1010,31,note,14,PALE,anchor="end"))


def card(project,i):
    v=project;w,h=506,337;b=[rect(16,4,474,329,"#5a1019",TRACE,9),rect(18,6,470,325,"url(#maj)")]
    def add(s):b.append(s)
    add(rect(29,15,94,29,"#e8aaa0","none",4));add(text(36,35,f"DWG–{i:02}",15,"#521019",weight="bold"))
    add(text(477,35,"VERIFIED PUBLIC",13,PALE,anchor="end",spacing=.65))
    add(text(29,77,v['name'],min(27,735/max(len(v['name']),1)),INK,SANS,"bold",spacing=-.45))
    add(text(29,102,v['caption'],min(19,860/max(len(v['caption']),1)),INK,SANS))
    add(path("M29 112H477",FAINT,.75,extra='stroke-dasharray="3 4"'))
    add(circuit_trace(254,182,55,v['drawing']))
    # Subtle pulse on an actual line in the original schematic, not a status signal.
    add(path("M29 231h58l14-13M426 228l12 10h38M29 140h47M29 146h35M439 130h37M450 136h26",TRACE,.85))
    add(dimension(142,247,366,247,5))
    add(path("M29 263H477",TRACE,.9))
    add(text(29,287,"LANGUAGE",14,PALE));add(text(29,314,v['language'] or "Not reported",18,INK,weight="bold"))
    add(text(191,287,"STARS",14,PALE));add(text(191,314,str(v['stars']),18,INK,weight="bold"))
    add(text(284,287,"LAST PUSH · BERLIN",13,PALE));add(text(284,314,push_date(v).isoformat(),20,INK))
    add(register(478,324,5))
    add('<g class="motion"><circle cx="101" cy="182" r="2.8" fill="#ffddc6"><animate attributeName="opacity" values=".4;.95;.4" dur="12s" repeatCount="indefinite"/></circle><animateTransform attributeName="transform" type="translate" values="0 0;98 0;0 0" dur="12s" repeatCount="indefinite"/></g>')
    return svg(w,h,v['name'],f"{v['caption']} {v['language'] or 'No reported language'}, {v['stars']} stars, last push {push_date(v)} (Berlin date).","".join(b))


def timeline(rows,as_of=None):
    today=as_of or local_today()
    w,h=1040,343;b=[rect(16,5,1008,338,"#591019",TRACE),rect(22,11,996,326,"url(#maj)",FAINT)]
    # 52 calendar-week columns, current week partial. No future cells.
    first=today-timedelta(days=today.weekday()+51*7)
    b.append(text(39,39,"LATEST PUSHES · 52 WEEKS",18,INK,weight="bold",spacing=.5))
    b.append(text(1000,39,"LAST PUSH PER FEATURED REPO",13,PALE,anchor="end"))
    b.append(text(39,65,"DAYS IN EUROPE/BERLIN",13,PALE,spacing=.45))
    x0=65;y0=98;step=17.7;cell=13.0
    counts={};moving=[]
    for v in rows:
        n=(push_date(v)-first).days
        if 0<=n<=(today-first).days:counts[n]=counts.get(n,0)+1
    for idx,lab in ((0,"M"),(2,"W"),(4,"F"),(6,"S")):b.append(text(40,y0+idx*17+10,lab,12,PALE))
    for i in range((today-first).days+1):
        week,day=divmod(i,7); x=round(x0+week*step,2);y=y0+day*17
        marked=i in counts
        b.append(rect(x,y,cell,cell,"#ffc5ae" if marked else "none","#f0aea0" if marked else "#af7774",1))
        if marked:
            b.append(text(x+cell/2,y+11,str(counts[i]),10,"#58131c",weight="bold",anchor="middle"))
            moving.append(f'<g class="motion"><rect x="{x-1.6:.2f}" y="{y-1.6}" width="16.2" height="16.2" rx="1" fill="none" stroke="#fff1d3" opacity=".3"><animate attributeName="opacity" values=".3;.95;.3" dur="12s" repeatCount="indefinite"/></rect></g>')
    b.append(dimension(65,236,980,236,5))
    b.append(text(65,260,first.isoformat(),16,INK))
    b.append(text(980,260,today.isoformat(),16,INK,anchor="end"))
    b.append(rect(39,278,15,15,"none","#af7774",1));b.append(text(65,291,"No latest push recorded",14,PALE,SANS))
    b.append(rect(390,278,15,15,"#ffc5ae","#f0aea0",1));b.append(text(416,291,"Latest push (number of featured repos)",14,INK,SANS))
    b.append(text(39,319,"Only the last push of each featured repo is plotted, not GitHub contribution or commit totals.",15,INK,SANS))
    if not rows:b.append(text(980,65,"NO VERIFIED PUBLIC REPOS",12,PALE,anchor="end"))
    for x,y in [(28,16),(1012,16),(28,330),(1012,330)]:b.append(register(x,y,5))
    b.extend(moving)
    return svg(w,h,"Latest pushes",f"Last-push dates of selected public repos from {first} to {today} (Europe/Berlin). Empty cells mean no latest-push observation, not no commits.","".join(b))



def mobile_hero(rows):
    w,h=506,666;b=[rect(8,8,490,650,"none",TRACE),rect(13,13,480,640,"none",FAINT)]
    b.append(rect(14,14,478,39,"#64111c",TRACE))
    b.append(text(26,39,"PROFILE DRAWING · REV. 06",15,PALE,spacing=.5))
    b.append(text(26,94,"DjKamma420",45,INK,SANS,"bold",spacing=-1.9))
    b.append(text(27,128,"Vibe coding for fun.",23,INK,SANS))
    b.append(path("M27 145H478",TRACE,.9))
    b.append(text(27,170,"Public projects · Creative work",17,PALE,SANS))
    cx,cy,r=253,327,145
    b.append(rings(cx,cy,r));b.append(bloom(cx,cy,.80))
    for angle in (30,150,210,330):
        a=math.radians(angle);b.append(glyph_flower(cx+(r+7)*math.cos(a),cy+(r+7)*math.sin(a),8))
    b.append(text(253,491,"Lycoris radiata · Higanbana",19,INK,SANS,anchor="middle"))
    b.append(rect(14,506,478,146,"#57101a",TRACE));b.append(path("M253 506V652M14 579H492",TRACE))
    langs=list(dict.fromkeys(v["language"] for v in rows if v["language"]))
    shown=" · ".join(langs[:2]) or "Not reported"
    if len(langs)>2:shown+=f" +{len(langs)-2}"
    for x,y,label,val in ((27,531,"HANDLE","DjKamma420"),(266,531,"FEATURED REPOS",str(len(rows))),(27,604,"STARS / FEATURED",str(sum(v["stars"] for v in rows)) if rows else "—"),(266,604,"FEATURED LANGUAGES",shown)):
        b.append(text(x,y,label,14,PALE));b.append(text(x,y+30,val,min(24,350/max(len(val),1)),INK,SANS,"bold"))
    b.append(sweep_ring(cx,cy,r))
    return svg(w,h,"DjKamma420 · Crimson Higanbana","Compact profile. Only validated selected public project fields are shown.","".join(b))


def mobile_badges():
    b=[]
    for j,(label,kind) in enumerate((("CODING",0),("MUSIC",1),("EXPERIMENTS",2))):
        x=10+j*163; cx=x+78
        b.append(rect(x,7,160,91,"#571019",TRACE,39))
        if kind==0:b.append(path(f"M{cx-13} 27l-9 8 9 8M{cx+13} 27l9 8-9 8M{cx+5} 23l-10 24",RED,2))
        elif kind==1:b.append(path(f"M{cx-23} 35h9l5 -15 5 31 7-25 6 9h12",RED,2))
        else:b.append(glyph_flower(cx,35,13))
        b.append(text(cx,76,label,17,INK,SANS,"bold",anchor="middle"))
    return svg(506,106,"Coding, music and experiments","Compact profile interests.","".join(b))


def mobile_section(code,title):
    return svg(506,50,title,title,rect(8,4,490,42,"#62131b",TRACE,5)+rect(15,10,88,30,"#e8aaa0","none",3)+text(24,31,code,15,"#4d0b13",weight="bold")+text(118,32,title,19,INK,weight="bold",spacing=.3))


def mobile_timeline(rows,as_of=None):
    today=as_of or local_today();first=today-timedelta(days=today.weekday()+51*7)
    count={}
    for v in rows:
        day=(push_date(v)-first).days
        if 0<=day<=(today-first).days:count[day]=count.get(day,0)+1
    w,h=506,462;b=[rect(8,8,490,446,"#591019",TRACE),rect(13,13,480,436,"url(#maj)",FAINT)]
    b.append(text(25,39,"LATEST PUSHES · 52 WEEKS",20,INK,weight="bold"))
    b.append(text(25,63,"Europe/Berlin · Featured repos only",16,PALE,SANS))
    moving=[];step=16.8;side=12.4
    for half in range(2):
        top=107+half*151; begin=half*182;end=min(begin+181,(today-first).days)
        a=first+timedelta(days=begin);z=first+timedelta(days=end)
        b.append(text(25,top-12,a.isoformat(),15,INK));b.append(text(480,top-12,z.isoformat(),15,INK,anchor="end"))
        for j,lab in ((0,"M"),(2,"W"),(4,"F"),(6,"S")):b.append(text(23,top+j*16+11,lab,11,PALE))
        for day in range(begin,end+1):
            week,n=divmod(day-begin,7);x=round(41+week*step,2);y=top+n*16
            marked=day in count;b.append(rect(x,y,side,side,"#ffc5ae" if marked else "none","#f0aea0" if marked else "#af7774",1))
            if marked:
                b.append(text(x+side/2,y+10,str(count[day]),10,"#58131c",weight="bold",anchor="middle"))
                moving.append(f'<g class="motion"><rect x="{x-1.6:.2f}" y="{y-1.6}" width="15.7" height="15.7" rx="1" fill="none" stroke="#fff1d3" opacity=".3"><animate attributeName="opacity" values=".3;.95;.3" dur="12s" repeatCount="indefinite"/></rect></g>')
    b.append(rect(25,384,13,13,"none","#af7774",1));b.append(text(46,396,"No latest push recorded",16,PALE,SANS))
    b.append(rect(25,409,13,13,"#ffc5ae","#f0aea0",1));b.append(text(46,421,"Latest push (featured repo count)",16,INK,SANS))
    b.append(text(25,442,"Not a commit or contribution calendar.",16,INK,SANS))
    b.extend(moving)
    return svg(w,h,"Latest pushes, compact",f"Last-push dates of selected public repos from {first} to {today} (Europe/Berlin). Empty cells mean no latest-push observation, not no commits.","".join(b))



def readme(rows):
    cards=[]
    for i,v in enumerate(rows,1):
        cards.append(f'<a href="https://github.com/DjKamma420/{v["name"]}"><img src="./assets/crimson-cad/record-{i:02d}.svg" width="412" alt="{escape(v["name"],quote=True)}: {escape(v["caption"],quote=True)}" /></a>')
    accessible="\n".join(f'- [{v["name"]}](https://github.com/DjKamma420/{v["name"]}) · {v["language"] or "Language not reported"} · {v["stars"]} star'+("" if v["stars"]==1 else "s")+f' · last push {push_date(v)} (Berlin date).' for v in rows)
    if not rows:accessible="No approved public repository could be verified during the last refresh."
    return f'''<div align="center">
<picture><source media="(min-width: 720px)" srcset="./assets/crimson-cad/identity.svg" /><img src="./assets/crimson-cad/identity-mobile.svg" width="840" alt="DjKamma420 · Crimson Higanbana · Vibe coding for fun." /></picture>
<picture><source media="(min-width: 720px)" srcset="./assets/crimson-cad/badges.svg" /><img src="./assets/crimson-cad/badges-mobile.svg" width="840" alt="Interests: coding, music and experiments." /></picture>
</div>

<p><picture><source media="(min-width: 720px)" srcset="./assets/crimson-cad/section-a.svg" /><img src="./assets/crimson-cad/section-a-mobile.svg" width="840" alt="A. Selected public repositories" /></picture></p>
<p>
{chr(10).join(cards)}
</p>

{accessible}

<p><picture><source media="(min-width: 720px)" srcset="./assets/crimson-cad/section-b.svg" /><img src="./assets/crimson-cad/section-b-mobile.svg" width="840" alt="B. Latest pushes" /></picture></p>
<p><picture><source media="(min-width: 720px)" srcset="./assets/crimson-cad/push-register.svg" /><img src="./assets/crimson-cad/push-register-mobile.svg" width="840" alt="Latest push date of each selected repository in the current 52-week window (Berlin). Not GitHub contribution totals." /></picture></p>

<sub>Original Crimson Higanbana drawings. Repository fields are snapshots from GitHub, not per-view live data. The orbit and schematic pulses are decorative. Dates use Europe/Berlin.</sub>
'''


def materialize(rows,base,as_of=None):
    as_of=as_of or local_today()
    assets=base/'assets'/'crimson-cad';assets.mkdir(exist_ok=True,parents=True)
    imgs={"identity.svg":hero(rows),"badges.svg":badges(),"section-a.svg":section("A / 01","SELECTED PUBLIC REPOSITORIES",""),"section-b.svg":section("B / 02","LATEST PUSHES","GITHUB PUBLIC REST"),"push-register.svg":timeline(rows,as_of)}
    imgs.update({"identity-mobile.svg":mobile_hero(rows),"badges-mobile.svg":mobile_badges(),"section-a-mobile.svg":mobile_section("A / 01","SELECTED PUBLIC REPOSITORIES"),"section-b-mobile.svg":mobile_section("B / 02","LATEST PUSHES"),"push-register-mobile.svg":mobile_timeline(rows,as_of)})
    imgs.update({f"record-{i:02d}.svg":card(v,i) for i,v in enumerate(rows,1)})
    for name,value in imgs.items():
        dest=assets/name;tmp=dest.with_suffix(".tmp");tmp.write_text(value,encoding="utf-8");tmp.replace(dest)
    readme_path=base/'README.md'
    # The explicitly selected theme-aware banner is a standalone profile.
    # Preserve it during catalogue refreshes, while continuing to update legacy assets.
    marker="<!-- crimson-banner: theme-aware -->"
    if not readme_path.exists() or marker not in readme_path.read_text(encoding="utf-8"):
        tmp=base/'README.md.tmp';tmp.write_text(readme(rows),encoding="utf-8");tmp.replace(readme_path)
    for p in assets.glob("record-[0-9][0-9].svg"):
        if p.name not in imgs:p.unlink()
