"""Reconstruct the WM-100 display in English, with artwork and examples from the scan."""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont, ImageOps

from pdft.fonts import font_path


@lru_cache(maxsize=32)
def font(size, bold=False):
    return ImageFont.truetype(font_path("bold" if bold else "regular"), size)


def portion(im, bounds):
    x, y, r, b = bounds
    return im.crop((round(im.width*x/100), round(im.height*y/100),
                    round(im.width*r/100), round(im.height*b/100)))


BG = "#25292d"
CELL = "#34393d"
EDGE = "#52585d"
FG = "#f3f5f6"
GREEN = "#d0e58c"
ACTIVE = "#516d32"


class Screen:
    def __init__(self, size=(1080, 620)):
        self.im = Image.new("RGB", size, BG)
        self.draw = ImageDraw.Draw(self.im)

    def label(self, rect, text, size=22, *, bold=False, bg=None, fg=FG, center=False):
        x, y, r, b = rect
        if bg:
            self.draw.rectangle(rect, fill=bg, outline=EDGE, width=2)
        words = str(text).split()
        if not words:
            return
        for pts in range(size, 10, -1):
            face = font(pts, bold)
            lines = [words[0]]
            for word in words[1:]:
                if face.getlength(lines[-1] + " " + word) <= r-x-14:
                    lines[-1] += " " + word
                else:
                    lines.append(word)
            if (pts+4)*len(lines) <= b-y-2 and max(map(face.getlength, lines)) <= r-x-9:
                break
        else:
            raise ValueError(f"Screen label does not fit {rect}: {text}")
        line_y = y+(b-y-(pts+4)*len(lines))/2
        for line in lines:
            left = (x+r-face.getlength(line))/2 if center else x+8
            self.draw.text((left, line_y), line, font=face, fill=fg)
            line_y += pts+4

    def picture(self, im, rect):
        x, y, r, b = rect
        fit = ImageOps.contain(im, (round(r-x), round(b-y)), Image.Resampling.LANCZOS)
        self.im.paste(fit, (round((x+r-fit.width)/2), round((y+b-fit.height)/2)))

    def row(self, rect, cells, selected="", size=21):
        x, y, r, b = rect
        w = (r-x)/len(cells)
        for i, t in enumerate(cells):
            self.label((x+i*w,y,x+(i+1)*w-1,b), t, size, center=True,
                       bg=ACTIVE if t==selected and t else CELL)

    def chrome(self, title, *, side=(), bottom=(), active="", tabs=False):
        self.label((0,0,550,48), title, 22, bold=True, bg=CELL)
        self.row((550,0,1080,48), ["Machining","Tools","Program","Home"] if tabs else ["Home"])
        if side:
            h = min(79,480/len(side))
            for i, name in enumerate(side):
                self.label((913,51+i*h,1077,49+(i+1)*h),name,19,center=True,
                           bg=ACTIVE if name==active else CELL)
        if bottom:
            self.row((2,550,1078,619),bottom,active,19)

    def table(self, rect, headings, rows, *, widths=None, selected=-1, size=21):
        x,y,r,b = rect
        widths = widths or [1/len(headings)]*len(headings)
        h = min(59, (b-y)/(len(rows)+1))
        for i, row in enumerate([headings, *rows]):
            left = x
            for value, fraction in zip(row, widths):
                right = left+(r-x)*fraction
                self.label((left,y+i*h,right-1,y+(i+1)*h-1),value,size,
                           bg=("#4f595e" if i==0 else "#425d83" if i-1==selected else CELL),
                           bold=i==0, fg=FG if i==0 else "#d7e3bb")
                left = right

    def badge(self, n, x, y):
        self.draw.ellipse((x-14,y-14,x+14,y+14),fill="#536f31",outline="#d6e6b3",width=2)
        self.draw.text((x,y),str(n),font=font(18,True),anchor="mm",fill="white")


# Display crops are relative to the upright scan, including on the rotated A4 sheets.
SCREENS = {
    16:(19.8,17.8,81,47.5), 19:(11,23.7,72.9,53.8), 20:(20,23.3,82,53.6),
    21:(11,23.5,72.9,53.8), 22:(19.4,23.8,84.5,54.1), 23:(10,22,75.2,52.2),
    24:(20,24.9,82,55),25:(10.7,22.9,74.1,53.3),35:(14,54.3,58.7,84.9),
    36:(21.6,44.5,63.2,64.7),39:(16.6,25.6,72,52.5),40:(23.3,25,72.8,48.3),
    51:(11.5,31.7,80.2,64.8),52:(18.5,64.7,70,89.7),53:(12.8,43,36,54.8),
    54:(19.9,23.1,76.1,50.7),55:(10,18.6,66.6,45.6),56:(22.8,40.6,51,50.5),
    57:(10.8,44.9,73.6,75),59:(10,25.3,61.5,50.2),60:(22.4,49.7,66.9,71),
    61:(13.6,31.2,58,52.4),63:(9.8,47,81.4,81.4),64:(15.9,24,86.2,58),
    66:(15.9,26.6,86.2,60.7),68:(17,44,87.4,78.1),69:(11.3,21.7,82,55.7),
    70:(17.6,19.5,87.7,53.6),71:(9.5,17.6,80,51.7),72:(17.6,20.8,58.4,40.9),
    73:(9.3,21.5,55.5,43.6),75:(9.8,19.8,58.7,43.6),76:(19.4,58,68,81.4),
    77:(9.5,26.2,65.7,53.4),78:(17.4,64.5,64.7,87.3),79:(9.8,70,50.8,89.8),
    80:(17.9,66.6,65.2,89.5),81:(9.5,20.3,65.2,47.2),
    83:(9.8,62.3,61,87),84:(20.9,62.7,71.5,87.2),85:(9.8,24.2,65.5,51.1),
    86:(14.6,47.2,72.3,72.6),87:(11.5,65,68.3,90.3),88:(17,16.5,65.4,38.2),
}


class Artwork:
    def __init__(self, source):
        self.source = source

    @lru_cache(maxsize=4)
    def scan(self, n):
        return self.source[n-1].get_pixmap(dpi=200).pil_image()

    def screen(self, n):
        return portion(self.scan(n), SCREENS[n])

    def detail(self, n, bounds):
        return portion(self.screen(n), bounds)


PRO = ["Tool Measure","TSM","Workpiece Positioning","MDI","Auto Program"]
PROGRAM = ["Local Files","User Macros","USB","Program Editor","Load File","Toolpath Preview"]
MONITOR = ["Digital I/O","Analog I/O","Drives","Probe","Oscilloscope"]
MODES = ["Professional Mode","Programming-Free Mode","Guided Mode"]
DESCRIPTIONS = ["Full control for custom machining","Quick machining of basic shapes",
                "Step-by-step machining for beginners"]
HOME = ["Tool Magazine","Program Manager","Alarm Log","System Settings"]
SETTINGS = ["HMI Settings","Machine Configuration","Monitoring","Calibration and Measurement",
            "Peripherals","Update Center","Network","Help Center"]


def home_art(a, index):
    shot = a.screen(51)
    tile = portion(shot,(index*33.33+0.6,25.7,(index+1)*33.33-0.4,68.5))
    if index==1:
        d=ImageDraw.Draw(tile)
        x,y=tile.width*.5,tile.height*.43
        d.rectangle((x-41,y-16,x+41,y+17),fill="#597342")
        d.text((x,y),"Quick Mill",font=font(14,True),anchor="mm",fill="white")
    return tile


def main_menu(a, kind, n):
    if kind.endswith("_card"):
        i = ["pro_card","free_card","guide_card"].index(kind)
        u=Screen((650,520))
        u.label((12,8,638,85),MODES[i],38,bold=True)
        u.label((12,79,638,138),DESCRIPTIONS[i],25)
        u.picture(home_art(a,i),(1,142,649,519))
        return u.im
    u=Screen()
    u.picture(a.detail(51,(0.6,0.9,99.5,8)),(4,0,1076,48))
    for i,name in enumerate(MODES):
        x=i*360
        u.label((x+1,50,x+358,107),name,26,bold=True,bg=CELL)
        u.label((x+1,108,x+358,167),DESCRIPTIONS[i],20,bg=CELL)
        u.picture(home_art(a,i),(x+1,168,x+358,422))
    for i,name in enumerate(HOME):
        x=i*270
        u.picture(a.detail(51,(9.8+i*25,76,15.7+i*25,86)),(x+100,438,x+170,518))
        u.label((x+1,522,x+268,615),name,24,bold=True,center=True,bg=CELL)
    if n==18:
        for i,(x,y) in enumerate([(18,20),(16,118),(375,118),(736,118),(18,451),(555,451)],1):
            u.badge(i,x,y)
    return u.im


def home_grid(a, kind, n):
    u=Screen()
    if kind=="settings":
        names=SETTINGS; cols=3; pic=a.screen(24); start=8; bottom=99
        u.chrome("System Settings")
    else:
        if n==20:
            names=["Face","Rectangular pocket","Circular pocket","Polygon pocket","Rectangular boss",
                   "Circular boss","Polygon boss","Open slot","Longitudinal slot","Arc slot",
                   "Oblong pocket","Center drilling","Tapping"]
            pic=a.detail(20,(7,10,95.3,98))
        else:
            names=["Face","Rectangular pocket","Circular pocket","Polygon pocket","Longitudinal slot",
                   "Open slot","Oblong pocket","Rectangular boss","Circular boss","Polygon boss",
                   "Face","Center drilling","Tapping"];pic=a.screen(63)
        cols=5;start=8;bottom=99
        u.chrome("Step 1   Select the milling operation")
    for i, name in enumerate(names):
        col, row=i%cols,i//cols
        x=col*1080/cols;y=51+row*189
        u.draw.rectangle((x+1,y,x+1080/cols-2,y+187),fill=CELL,outline=EDGE,width=2)
        l=100*col/cols;r=100*(col+1)/cols
        t=start+row*(bottom-start)/3;b=t+(bottom-start)/3
        # The lower right part holds the original icon, below and beside the Chinese name.
        bounds=(l+(r-l)*.44,t+(b-t)*.35,r-.7,b-1)
        u.picture(portion(pic,bounds),(x+1080/cols*.38,y+62,x+1080/cols-6,y+181))
        u.label((x+3,y+1,x+1080/cols-3,y+63),name,24,bold=True)
    if n in (20,24):
        for i,pt in enumerate([(18,20),(1060,20),(18,138)],1):u.badge(i,*pt)
    return u.im


def pro_screen(a, kind, n):
    u=Screen()
    active={"pro":"TSM","homed":"Workpiece Positioning","measure":"Tool Measure",
            "measure_confirm":"Tool Measure","tsm":"TSM","offsets":"TSM","center":"Workpiece Positioning",
            "position":"Workpiece Positioning","mdi":"MDI","auto_control":"Auto Program",
            "auto_file":"Auto Program","classic":"Classic View"}[kind]
    default=["Switch Coord.","Relative Coord.","Time","FS Override","Program Control","Resume","All G Codes","Next Page"]
    lower={
        "pro":["Select Tool","Select Offset","Switch Coord.","Relative Coord.","G Codes","M Codes","Auxiliary"],
        "tsm":["Select Tool","Select Offset","Switch Coord.","Relative Coord.","G Codes","M Codes"],
        "center":["Select Offset","Save X1","Save X2","Save Y1","Save Y2","Save Z","Set Offset","Back"],
        "position":["Optical","Single Axis","Cuboid","Cylinder","Ring","Right Angle"],
        "measure":["Select Tool","Tool Setting","Probe Calib.","Spindle Orient.","Optical Calib."],
        "mdi":["Switch Coord.","Relative Coord.","FS Override","Program Control","All G Codes","G Codes","M Codes","Clear"],
        "homed":["Tool Positioning","Probe Positioning"],"offsets":["Select Offset","Confirm","Cancel"],
    }
    lower["measure_confirm"]=lower["measure"]
    u.chrome("AUTO   Auto" if kind=="classic" else "JOG   Manual / Home",
             side=PRO if kind!="classic" else ["Classic View","Graphic View","Edit Program"],
             bottom=lower.get(kind,default)+["Help"],active=active,tabs=True)
    coords=[[axis,"0.0000","0.0000","mm" if axis in "XYZ" else "deg"] for axis in "XYZAC"]
    if kind=="classic":
        coords[-1][1:3]=["12.0146","17.9854"]
    u.table((5,53,457,277),["Axis","Position","To go","Unit"],coords,
            widths=[.14,.33,.33,.20],size=19)
    u.label((463,53,908,93),"Status    /    Tool · Feed · Spindle",21,bold=True,bg=CELL)
    # Numeric tool fields are set from the illustrated state, never from an inferred toolpath.
    length={"pro":"−40.0000","homed":"−45.4151","measure":"−54.0000","measure_confirm":"−54.0000",
            "tsm":"−54.0000","offsets":"−54.0000","center":"−54.0000","position":"−45.4151",
            "mdi":"−50.0000","auto_control":"−45.0376","classic":"−45.4151",
            "auto_file":"−74.0000" if n==71 else "−50.0000"}[kind]
    u.table((463,94,908,277),["Tool","Length H","Radius RS"],[["#8" if n==71 else "#1",length,"0.0000"],
            ["F","519" if kind=="classic" else "0","mm/min"],["S","800" if kind=="center" else "0","rpm"]],widths=[.17,.43,.4],size=19)
    if kind in ("pro","tsm"):
        u.table((8,288,905,533),["TSM","Setting"],[["Select Tool","#1"],["Spindle Speed","1000" if kind=="tsm" else ""],
                ["Spindle M Function","M03"],["Select Offset","G54"]])
    elif kind=="offsets":
        u.table((8,288,905,536),["Select Offset","X","Y","Z","A","C"],
                [["G54","","","","",""],["G55","","","","",""]],selected=0)
    elif kind in ("measure","measure_confirm"):
        u.table((8,289,905,530),["Tool Measure","Value"],[["Tool No. T","#1"],["Tool Length H","−54.0000"],
                ["Radius Comp. RS","0.0000"]])
        if kind=="measure_confirm":
            u.label((325,320,875,490),"Start tool setting? Check that the path to the tool setter is clear.     Cancel     Confirm",24,bg=CELL)
    elif kind=="homed":
        u.label((8,288,905,385),"Workpiece Positioning",25,bold=True,bg=CELL)
        u.row((8,398,905,530),["Tool Positioning","Probe Positioning"],size=22)
    elif kind=="center":
        u.table((8,288,525,535),["G54","Offset","Save point"],[["X","−61.6000","X1 / X2"],
                ["Y","−109.2000","Y1 / Y2"],["Z","−66.2000","Z"],["A / C","0.0000",""]],size=18)
        u.picture(a.screen(56),(533,289,905,531))
    elif kind=="position":
        u.label((8,288,903,350),"Workpiece Positioning",25,bold=True)
        u.row((8,360,903,525),lower[kind],size=18)
    elif kind=="mdi":
        u.label((7,286,905,533),"MDI",25,bg=CELL)
    elif kind=="auto_control":
        u.picture(a.detail(59,(1.8,57.5,43.3,83)),(10,298,498,529))
        u.table((500,293,903,532),["Program Control"],[["M01 Stop"],["Handwheel Trial"],["Single Block"]])
    else:
        if kind=="classic":
            name="TEST.NC"
            lines=["G01 G54 F520","C30","M30"]
        else:
            name="3-Axis / "+("millingCycles_19700101000215(2).ngc" if n==71 else "millingCycles_19700101010825.ngc")
            lines=["%","N1 G40 G17 G49 G80 G90 G94 G21","N2 G91 G28 Z0","N3 G91 G28 X0 Y0",
                   "N4 G90 G53 G0 A0 C0","N5 T1 M6"]
        u.table((7,288,905,536),[name],[[line] for line in lines],
                selected=1 if kind=="classic" else 0,size=19)
    if n==19:
        for i,pt in enumerate([(16,20),(580,20),(1061,20),(18,75),(889,76),(882,305),
                               (16,535),(18,602),(1060,523)],1):u.badge(i,*pt)
    return u.im


def tools_screen(a, kind, n):
    u=Screen()
    u.chrome("Tool Magazine",side=["Tool List","Offsets","Probe Sleep"],
             bottom=["Details","Tool Change","Release Spindle","Clamp Spindle",
                     "Retract Magazine" if n in (22,30,32) else "Extend Magazine","Help"],active="Tool List")
    if n==72:
        rows=[["Spindle","8","Probe","−74.0000","0.0000","Yes"]]
        rows.extend([[str(i),"","","","",""] for i in range(1,7)])
    elif kind=="tool_details":
        rows=[["Spindle","1","End mill","−45.0000","0.0000","Yes"]]
    else:
        rows=[["Spindle","1","End mill","−45.4151","0.0000","Yes"]]
        types=["End mill","End mill","End mill","Ball end mill","Reamer","Bull-nose mill"]
        for i,name in enumerate(types,1):
            if n==30 and i not in (2,3):
                rows.append([str(i),"","","","",""])
            else:
                rows.append([str(i),str(i),name,"−45.4151" if i==1 else "0.0000","0.0000","Yes"])
    u.table((6,61,907,448),["Position","Tool No.","Type","Length H","Radius RS","Present"],rows,
            widths=[.14,.12,.24,.18,.18,.14],size=20)
    if kind=="tool_details":
        u.table((202,178,892,541),["Details","Value"],[["Tool length offset","−45.0000"],
                ["Radius compensation","0.0000"],["Cutting diameter FD","4.0000"],["Cutting length FL","20.5000"],
                ["Shank diameter D","4.0000"],["Flutes N","2"]])
    if n==22:
        for i,pt in enumerate([(15,19),(760,20),(1060,82),(15,596),(18,139),(18,523)],1):u.badge(i,*pt)
    return u.im


def programs(a, kind, n):
    u=Screen()
    is_preview=kind=="preview_file"
    u.chrome("Program Manager",side=PROGRAM,bottom=["Preview","New","Open","Select","Next Page","Help"],
             active="Load File" if is_preview else "USB" if kind=="usb" or n==73 else "Local Files")
    if is_preview:
        u.table((7,65,418,528),["Local Files"],[["TEST.NC"],["XMachine.xconf"]],selected=0)
        u.label((424,65,907,113),"TEST.NC",23,bg=CELL)
        u.table((424,121,907,360),["Preview"],[["G01 G54 F520"],["C30"],["M30"]])
        for number, (x, y) in enumerate([(393,149),(1060,391),(881,149)],1):
            u.badge(number,x,y)
    else:
        names=(["5-AXIS","AppUploadFile","King boy","King boy 2","MIP","MIP (2)","SC"] if n==23
               else ["0415 HXBJJE","0506JP","2875","GCode-20260423-133607","gyq","hjs","industry"])
        u.table((6,65,907,535),["Name","Type"],[[name,"Folder"] for name in names],widths=[.7,.3])
    if n==23:
        for i,pt in enumerate([(16,20),(1058,20),(1060,84),(20,597),(18,143),(18,525)],1):u.badge(i,*pt)
    return u.im

def alarms(a,n):
    u=Screen()
    u.chrome("Alarm Log",bottom=["Active Alarms","Alarm History","Clear Alarms"])
    if n==25:
        errors=[("PW00062","X-axis drive fault"),("PW00062","X-axis drive fault"),
                ("HL00014","C-axis following error"),("SL00006","Handwheel: upper software limit"),
                ("HL00014","C-axis following error"),("HL00014","C-axis following error"),
                ("PW00062","Spindle drive fault"),("PW00062","Spindle drive fault"),
                ("PW00062","Spindle drive fault [line 9N]"),("PW00062","Spindle drive fault [line 7N]")]
    else:
        errors=[("PW00062","X-axis drive fault"),("HL00011","Probe switch triggered during homing"),
                ("PW00061","X-axis drive enable timeout"),("PW00061","X-axis drive enable timeout"),
                ("SM00001","Command unavailable during E-stop"),("PW00062","X-axis drive fault"),
                ("PW00062","X-axis drive fault"),("PW00062","X-axis drive fault"),
                ("SL00007","Handwheel: lower software limit"),("PW00062","X-axis drive fault")]
    u.table((4,56,751,532),["Error code","Description"],errors,widths=[.22,.78],selected=0,size=20)
    u.label((754,56,1076,96),"Alarm time",22,bg=CELL)
    u.picture(a.detail(n,(65,12.5,84.8,79.7)),(756,99,1070,525))
    if n==25:
        for i,pt in enumerate([(16,20),(1060,20),(15,125),(20,568),(1060,583)],1):u.badge(i,*pt)
    return u.im


def guide_screen(a,kind,n):
    u=Screen()
    if kind=="guide_file":
        u.chrome("Step 3   Select the machining program",side=["Local Files","USB","Tool Setting",
                 "Release Spindle","Toolpath Preview","Load File"],active="Local Files")
        u.label((5,57,465,105),"Local Files  /  3-Axis",23,bg=CELL)
        u.label((469,57,907,105),"NC program preview",23,bg=CELL)
        u.picture(a.detail(70,(2,13,42.5,90)),(5,112,465,540))
        u.picture(a.detail(70,(45.5,12,87.6,90)),(469,110,907,540))
        return u.im
    center=kind=="guide_center"
    u.chrome("Step 2   Locate the workpiece" if center else "Step 1   Clamp the blank",
             side=["Start Positioning","Next"] if center else ["Clamp Workpiece","Home Axes","Next"])
    coords=["0.0000"]*5 if n in (68,69) else ["−14.4328","−4.8400","−206.2200","0.0000","0.0000"]
    u.table((5,63,255,398),["G53","Position"],list(zip("XYZAC",coords)),widths=[.3,.7])
    u.label((5,405,255,540),"Current Tool   /   "+("Probe #8" if n in (68,69) else "Tool"),21,bg=CELL)
    if center:
        u.row((265,64,907,130),["Optical","Cuboid","Cylinder"],"Optical")
        u.label((266,134,597,344),"Scan the reference features and correct the workpiece coordinate offset.",23)
        u.table((602,140,907,420),["Offset","G54"],[["X","−65.8150"],["Y","−103.3300"],["Z","−88.1059"]])
        u.picture(a.detail(69,(31,63,53,90)),(284,346,595,575))
    else:
        u.label((265,65,907,131),"Machining instructions",25,bold=True,bg=CELL)
        u.label((268,135,903,296),"1. Clean the fixture and table.   2. Position the workpiece against the datum.   3. Check that the workpiece is securely clamped, level and free of play.",22)
        u.picture(a.detail(68,(43,60,67,89)),(374,299,777,570))
    if n==21:
        for i,pt in enumerate([(18,20),(1060,20),(18,129),(885,159),(18,459),(18,584),(1060,137)],1):u.badge(i,*pt)
    return u.im


def parameter_screen(a):
    u=Screen()
    u.chrome("Step 2   Set the machining parameters",side=["Find Center","Release Spindle","Tool Setting",
             "Generate Toolpath","Toolpath Preview","Load File"])
    u.table((4,56,218,347),["G54","Position"],list(zip("XYZAC",
            ["−14.4328","−4.8400","−206.2200","0.0000","0.0000"])),widths=[.28,.72])
    u.picture(a.detail(64,(3,46,22,71)),(10,350,218,500))
    u.table((223,58,909,534),["Parameter","Value","Parameter","Value"],[
        ["Reference point","","Stock length","50.000 mm"],["","","Stock width","50.000 mm"],
        ["Stock height","75.000 mm","Tool diameter","4.000 mm"],
        ["Return height","10.000 mm","Safe clearance","2.000 mm"],
        ["Depth","10.000 mm","Stepover","0.200 mm"],
        ["Max. depth/pass","1.000 mm","Finish allowance","0.000 mm"],
        ["Direction","Climb milling","Feed","1000 mm/min"],["Entry","Vertical","Spindle","1000 rpm"]],
        widths=[.25,.25,.26,.24],size=19)
    return u.im


def settings_screen(a,kind,n):
    u=Screen()
    if kind=="digital":
        u.chrome("Monitoring",bottom=MONITOR,active="Digital I/O")
        signals=["Magazine retracted","Magazine extended","Spindle released","Spindle clamped"]+[
            "Pocket "+str(i) for i in range(1,7)]
        enabled={1,3,4,5,6,7,8,9} if n in (32,36) else {0,3}
        u.table((4,53,1074,542),["Signal","Type","State"],[[s,"DI","ON" if i in enabled else "OFF"]
                for i,s in enumerate(signals)],widths=[.55,.18,.27],size=20)
    elif kind=="hmi":
        u.chrome("HMI Settings",side=["HMI Settings","Light Strip"],bottom=["Export Log","Export Points","Clear Data","Next Page"])
        u.table((4,57,905,542),["Section","Setting"],[["About","Serial number / software version / firmware version"],
                ["Basic settings","Door protection"],["","Air blast during tool setting"],["","Sound"],
                ["Preferences","Language: Simplified Chinese / English"],["","Brightness"],["","System time"]],widths=[.3,.7])
    elif kind=="lights":
        u.chrome("HMI Settings",side=["HMI Settings","Light Strip"],active="Light Strip")
        for i,(name,col) in enumerate([("Moonlight White","#eeeeee"),("Dynamic Yellow","#d5a82f"),
                    ("Deep Blue","#3979b5"),("Field Green","#85ab46"),("Multicolor","#9065b0")]):
            y=59+i*99;u.draw.rectangle((6,y,904,y+94),fill=CELL,outline=EDGE)
            u.draw.ellipse((30,y+22,77,y+69),fill=col)
            u.label((91,y+1,879,y+92),name,27)
    elif kind=="config":
        u.chrome("Machine Configuration",bottom=["Save","Reset","Import Configuration","Export Configuration"])
        settings=[
            ["20160","C-axis rotary speed","135.000000","rpm"],
            ["30011","X-axis maximum rapid acceleration","5000.000000","mm/s²"],
            ["30012","X-axis maximum rapid speed","250.000000","mm/s"],
            ["30013","X-axis maximum acceleration","700.000000","mm/s²"],
            ["30014","X-axis maximum G00 speed","150.000000","mm/s"],
            ["30015","X-axis maximum G01 speed","150.000000","mm/s"],
            ["30061","Y-axis maximum rapid acceleration","5000.000000","mm/s²"],
            ["30062","Y-axis maximum rapid speed","250.000000","mm/s"],
            ["30063","Y-axis maximum acceleration","700.000000","mm/s²"]]
        u.table((5,57,1074,533),["ID","Parameter","Value","Unit","Effective"],
                [row+["After reset"] for row in settings],widths=[.11,.38,.20,.13,.18],size=20)
    elif kind=="sampling":
        u=Screen((960,274))
        u.label((4,3,956,61),"Sampling settings   /   Select up to four signals",27,bg=CELL)
        u.row((5,66,953,136),list("XYZACUV"))
        u.row((5,139,953,200),["On","On","On","On","Off","Off","Off"])
        u.label((4,205,956,270),"Sampling period    1 ms",25,bg=CELL)
    elif kind in ("scope","scope_view"):
        bottom=(["Sampling","Start Monitoring","Cursor A/B","Cursor Left","Cursor Right","View","Y Display","Back"]
                if kind=="scope" else ["X Axis","Zoom In","Zoom Out","Shift Left","Shift Right","Auto Scale","Sample Points","Back"])
        u.chrome("Monitoring  /  Oscilloscope",bottom=bottom)
        u.picture(a.detail(83 if kind=="scope" else 84,(1,8,89,65)),(6,54,1072,424))
        u.table((6,425,1072,541),["Signal","Unit","A","B","ΔT","Maximum","Minimum","Mean"],[["","","0","0","0","0","0","0"]],size=18)
    elif kind=="probe_status":
        u=Screen((1080,330))
        for i, state in enumerate(["Disconnected","Connected"]):
            x=i*540
            u.label((x+3,4,x+535,63),"Monitoring   /   Probe",24,bg=CELL)
            u.label((x+4,67,x+532,140),state,32,fg=GREEN if i else FG,bold=True)
            pic=portion(a.scan(83),(32 if not i else 68.5,24.3,40 if not i else 76.5,32.1))
            u.picture(pic,(x+320,145,x+510,319))
            u.label((x+4,143,x+320,325),"Pairing status   /   Firmware   /   Probe and receiver serial numbers   /   Trigger signal (DI)",22)
    elif kind=="calibration":
        u.chrome("Calibration and Measurement",side=["Axis Calibration","Advanced Calibration","Axis Measurement"],
                 bottom=["Start"],active="Axis Calibration")
        u.label((15,74,902,172),"Axis calibration",38,bold=True,fg=GREEN)
        u.label((15,179,900,466),"Correct the machine axes to reduce machining errors.    1. Install the probe.    2. Start calibration.    Estimated duration: 05:10.",29)
    elif kind=="peripheral":
        u.chrome("Peripherals",side=["Spray Settings","Probe Pairing"],bottom=["Pair","Refresh List","Disable Bluetooth"],active="Spray Settings")
        u.table((5,66,900,350),["Spray Settings","State"],[["Bluetooth","Enabled"]])
    elif kind=="pairing":
        u.chrome("Peripherals  /  Probe Pairing",side=["Spray Settings","Probe Pairing"],bottom=["Pair"],active="Probe Pairing")
        u.label((5,61,905,190),"Remove the battery. Reinsert it after 5 seconds and wait for the green light to flash.",25,bg=CELL)
        u.label((5,193,905,324),"While the green light flashes, quickly deflect the stylus to enter pairing mode.",25,bg=CELL)
        for i,x in enumerate([164,575]):
            u.label((x-100,335,x+260,400),["Pairing mode","Paired"][i],24,bold=True)
            for j in range(3):
                col=("#8aad57" if not i or j==2 else "#8a7db9")
                if i and j==2:u.draw.rectangle((x+43,440,x+117,461),fill=col)
                else:u.draw.ellipse((x-64+j*51,436,x-43+j*51,457),fill=col)
        u.label((4,480,905,541),"Dot: short flash     Bar: long flash     Pairing mode: 5 s",22)
    elif kind=="update":
        u.chrome("Update Center",bottom=["Online Update","USB Update"])
        u.table((5,57,1070,251),["System version","Firmware version","Module version"],[["V0.0.4","V0.0.4","V1.1.3"]])
        u.label((60,263,500,425),"System software",30)
        u.label((65,430,430,518),"Update",24,bg=ACTIVE,center=True)
    elif kind=="network":
        u.chrome("Network  /  WLAN",bottom=["Refresh List"])
        u.table((5,58,1069,535),["Network","Connection"],[[name,"Connected" if i==0 else "Not connected"]
                for i,name in enumerate(["XMachineNet","XMachineNet_IoT","XH_PRT","XH_TEMP","iPhone","XH_GUEST","RX-7176D124","XH_OPC","XH_DD"])],widths=[.65,.35],size=20)
    else:
        raise ValueError(kind)
    return u.im


def display(a,kind,n):
    if kind=="home" or kind.endswith("_card"):return main_menu(a,kind,n)
    if kind in ("shapes","settings"):return home_grid(a,kind,n)
    if kind in ("tools","tool_details"):return tools_screen(a,kind,n)
    if kind in ("programs","preview_file","usb"):return programs(a,kind,n)
    if kind in ("guide","guide_center","guide_file"):return guide_screen(a,kind,n)
    if kind=="parameters":return parameter_screen(a)
    if kind=="alarms":return alarms(a,n)
    if kind in ("pro","homed","measure","measure_confirm","tsm","offsets","center","position","mdi","auto_control","auto_file","classic"):
        return pro_screen(a,kind,n)
    if kind=="boot":
        u=Screen()
        u.picture(a.detail(16,(12,25,88,54)),(100,105,980,315))
        u.draw.rectangle((318,366,766,391),fill=EDGE)
        u.draw.rectangle((318,366,595,391),fill=ACTIVE)
        u.label((130,400,950,485),"Initializing control panel…",29,center=True)
        return u.im
    if kind=="probe_fields":
        u=Screen((740,288))
        u.table((3,4,736,285),["Probe","Value"],[["Tool number T","#8"],["Tool length H","−84.471"],
                ["Radius compensation RS","0.000"],["Ruby radius","0.75"]],widths=[.72,.28])
        return u.im
    if kind=="toolpath":
        u=Screen();u.chrome("Program Manager",side=PROGRAM,active="Toolpath Preview",
            bottom=["View","Zoom","Pan","Rotate","Single Block","Override","Tool Axis Vector","Back"])
        u.picture(a.detail(75,(2,18,87,75)),(5,63,906,499))
        return u.im
    if kind=="graphic":
        u=Screen();u.chrome("AUTO   Auto",side=["Classic View","Graphic View"],active="Graphic View")
        g54=["42.1650","119.8806","55.8235","0.0000","20.3303"]
        pos=["0.0000","0.0000","8.9000","0.0000","20.2999"]
        rem=["0.0000","0.0000","−0.0000","0.0000","9.7001"]
        u.table((6,59,645,372),["Axis","G54","Position","To go"],list(zip("XYZAC",g54,pos,rem)),
                widths=[.13,.29,.29,.29],size=20)
        u.label((6,380,645,458),"End mill    T #1    F 519    S 0    RS 0.0000    H −45.4151",22,bg=CELL)
        u.label((6,464,645,592),"TEST.NC     [2/3]    33%      00:00:02  /  00:00:04",24,bg=CELL)
        for i,(name,percent,color) in enumerate([("Feed override",100,"#87a835"),("Spindle override",90,"#536dc8")]):
            y=76+i*252
            u.draw.arc((689,y+12,870,y+193),140,400,fill=EDGE,width=15)
            u.draw.arc((689,y+12,870,y+193),140,140+260*percent//120,fill=color,width=15)
            u.label((704,y+58,855,y+143),str(percent)+"%",35,bold=True,center=True)
            u.label((655,y+179,907,y+233),name,21,center=True)
        return u.im
    return settings_screen(a,kind,n)
