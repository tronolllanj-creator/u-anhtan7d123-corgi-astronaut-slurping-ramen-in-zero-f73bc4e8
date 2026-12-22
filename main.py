import math
import random
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W = 1024
SS = 2
S = W * SS
INK = '#172f39'
CABIN = '#244c51'
PANEL_LIGHT = '#527273'
BRASS = '#d6a773'
IVORY = '#fff0cf'
SUIT_WHITE = '#eee5d0'
CORGI_GOLD = '#e9a050'
CORGI_CREAM = '#fff1ce'
NOODLE_GOLD = '#ffc867'
CUP_RED = '#cd5544'
TAU = 2 * math.pi


def sc(v):
    return int(round(v * SS))


def box(x0, y0, x1, y1):
    return tuple(sc(v) for v in (x0, y0, x1, y1))


def pts(list_of_xy):
    return [(sc(x), sc(y)) for x, y in list_of_xy]


def _style(kw):
    if 'width' in kw:
        kw['width'] = max(1, sc(kw['width']))
    return kw


def ell(d, xy_box, **kw):
    d.ellipse(box(*xy_box), **_style(kw))


def circ(d, cx, cy, r, **kw):
    ell(d, (cx-r, cy-r, cx+r, cy+r), **kw)


def line(d, points, width, fill):
    p = pts(points)
    if len(p) < 2:
        return
    d.line(p, fill=fill, width=max(1, sc(width)), joint='curve')
    rad = sc(width) // 2
    for x, y in (p[0], p[-1]):
        d.ellipse((x-rad, y-rad, x+rad, y+rad), fill=fill)


def poly(d, points, **kw):
    d.polygon(pts(points), **_style(kw))


def rrect(d, xy_box, radius, **kw):
    d.rounded_rectangle(box(*xy_box), radius=sc(radius), **_style(kw))


def wavy(x0, y0, x1, y1, amp, waves, phase=0):
    dx, dy = x1-x0, y1-y0
    length = math.hypot(dx, dy) or 1
    n = max(20, int(length/3), int(abs(waves)*24))
    out = []
    for i in range(n+1):
        t = i/n
        a = amp * math.sin(TAU*waves*t+phase) * min(1, 10*t, 10*(1-t))
        out.append((x0+dx*t-dy*a/length, y0+dy*t+dx*a/length))
    return out


def spiral(cx, cy, r0, r1, turns, phase=0):
    n = max(24, int(abs(turns)*64))
    return [(cx+(r0+(r1-r0)*i/n)*math.cos(phase+TAU*turns*i/n),
             cy+(r0+(r1-r0)*i/n)*math.sin(phase+TAU*turns*i/n)) for i in range(n+1)]


def soft(img, xy_box, rgba):
    x0, y0, x1, y1 = box(*xy_box)
    blur = max(1, min(x1-x0, y1-y0)*0.15)
    pad = math.ceil(blur*3)
    tile = Image.new('L', (x1-x0+2*pad+1, y1-y0+2*pad+1))
    ImageDraw.Draw(tile).ellipse((pad, pad, x1-x0+pad, y1-y0+pad), fill=rgba[3])
    tint = Image.new('RGBA', tile.size, rgba[:3])
    tint.putalpha(tile.filter(ImageFilter.GaussianBlur(blur)))
    img.alpha_composite(tint, (x0-pad, y0-pad))


def _mix(a, b, t):
    t = max(0, min(1, t))
    return tuple(round(x+(y-x)*t) for x, y in zip(a, b))


def _wash(fn):
    # Smooth low-frequency lighting field, sampled at pixel centres.
    n = 256
    im = Image.new('RGB', (n, n))
    im.putdata([fn(4*x+2, 4*y+2) for y in range(n) for x in range(n)])
    return im.resize((S, S), Image.Resampling.BICUBIC).convert('RGBA')


def _bolt(d, x, y, r):
    circ(d, x, y+1, r+1, fill='#112e38')
    circ(d, x, y, r, fill='#96a6a0')
    circ(d, x-.15*r, y-.21*r, .73*r, fill='#beccc0')
    line(d, [(x-.43*r,y+.23*r),(x+.43*r,y-.23*r)], 1.25, '#4c686a')


def draw_background(img, d):
    def enamel(x, y):
        lamp = math.exp(-((x-180)/610)**2-((y-95)/460)**2)
        edge = min(1, ((x-500)/730)**2+((y-490)/770)**2)
        return _mix(_mix((33,74,78), (106,119,100), lamp), (13,41,48), edge*.76)
    img.paste(_wash(enamel))
    seams = [[(-8,240),(152,80),(407,80),(466,-8)],
             [(-8,690),(83,625),(83,390),(-8,312)],
             [(-8,905),(116,905),(221,1003),(611,1003),(665,955),(1030,955)],
             [(905,1030),(905,798),(1030,688)]]
    for path in seams:
        line(d, [(x,y+2) for x,y in path], 3, '#4b6968')
        line(d, path, 3, '#213f45')
    for x,y in [(26,241),(157,96),(394,96),(65,400),(65,617),(30,887),(239,985),(599,985),(929,814),(998,976)]:
        _bolt(d, x, y, 3.4)
    soft(img, (-110,-44,265,90), (255,196,119,66))
    rrect(d, (-24,35,154,57), 10, fill=INK)
    rrect(d, (-20,39,148,51), 5, fill='#ab8971')
    rrect(d, (-18,40,141,47), 3, fill='#ffe0a8')


def _coast(d, points, color):
    # Two corner cuts soften the chart-like silhouettes without losing capes.
    p = points
    for _ in range(2):
        q = []
        for (x,y),(u,v) in zip(p, p[1:]+p[:1]):
            q.extend([(x*.83+u*.17,y*.83+v*.17),(x*.17+u*.83,y*.17+v*.83)])
        p = q
    poly(d, [(x-1,y+2) for x,y in p], fill='#6db6ac')
    poly(d, p, fill=color)


def draw_window_earth(img, d):
    cx, cy = 705, 355
    soft(img, (401,62,1018,676), (5,20,29,210))
    for radius, color in [(305,INK),(301,'#b4bdb0'),(297,'#667f80'),(291,'#3e5a63'),(285,'#7a9090'),(278,'#acb5a8'),(274,'#506b72'),(270,'#243f4d'),(265,'#102631')]:
        circ(d, cx, cy, radius, fill=color)
    for radius, a, b, color, width in [(301,198,301,'#eee2c4',3),(297,15,119,'#435b62',3),(277,185,290,'#ccd2c2',2)]:
        d.arc(box(cx-radius,cy-radius,cx+radius,cy+radius), a,b,fill=color,width=sc(width))
    for i in range(20):
        a = TAU*(i+.5)/20
        _bolt(d, cx+288*math.cos(a), cy+288*math.sin(a), 4.3)
    glass = Image.new('L', img.size)
    circ(ImageDraw.Draw(glass), cx, cy, 262, fill=255)
    sky = _wash(lambda x,y: _mix((9,19,43),(41,66,91), (y-80)/555))
    sd = ImageDraw.Draw(sky)
    rng = random.Random(73)
    for i in range(570):
        x,y = rng.uniform(443,967),rng.uniform(93,617)
        r = rng.choices([.55,.9,1.45,2.0], [49,34,15,2])[0]
        c = rng.choice(['#a9bccb','#eff0d4','#92bbdb','#f8d9b7'])
        circ(sd,x,y,r,fill=c)
        if r == 2:
            line(sd,[(x,y-4),(x,y+4)],1,c)
            line(sd,[(x-3,y),(x+3,y)],1,c)
    ex, ey, er = 705, 480, 240
    globe = Image.new('L', img.size)
    circ(ImageDraw.Draw(globe), ex, ey, er, fill=255)
    halo = Image.new('RGBA',img.size,(108,216,255,0))
    halo.putalpha(globe.filter(ImageFilter.GaussianBlur(sc(6))))
    sky.alpha_composite(halo)
    earth = _wash(lambda x,y: _mix((22,83,150),(58,178,200), .9*math.exp(-((x-631)/220)**2-((y-341)/165)**2)))
    ed = ImageDraw.Draw(earth)
    lands = [([(494,346),(526,310),(570,285),(602,282),(592,299),(572,306),(587,319),(562,333),(552,350),(527,358),(518,383),(536,399),(530,410),(509,393),(498,367)], '#77ad83'),
             ([(528,410),(551,403),(573,417),(583,432),(612,440),(601,466),(581,488),(571,519),(555,536),(547,569),(539,549),(544,516),(540,486),(528,465),(515,439)], '#78af76'),
             ([(588,279),(610,261),(644,254),(640,272),(616,293),(601,298)], '#bfdbcb'),
             ([(675,364),(687,345),(715,340),(736,346),(755,344),(767,364),(780,388),(797,394),(783,413),(770,422),(758,454),(736,482),(721,478),(711,447),(700,431),(697,410),(673,407),(657,391)], '#a6bd83'),
             ([(677,334),(686,316),(702,314),(698,301),(713,279),(723,276),(714,302),(723,309),(736,288),(758,278),(786,265),(823,278),(850,300),(897,335),(905,367),(882,377),(865,403),(850,387),(836,380),(821,404),(810,411),(801,381),(781,371),(777,382),(761,371),(753,347),(731,337),(714,342),(704,327),(693,335)], '#8eb38c')]
    for path,color in lands:
        _coast(ed,path,color)
    _coast(ed,[(674,362),(693,349),(733,353),(754,361),(763,379),(735,376),(718,384),(689,377),(668,383)], '#d6bf85')
    _coast(ed,[(776,432),(782,425),(780,446),(771,457)], '#aac38b')
    _coast(ed,[(588,257),(650,234),(739,231),(775,249),(747,256),(721,252),(696,261),(666,255),(633,268)], '#e1eee1')
    for x,y,length,tilt in [(553,319,97,-17),(611,363,82,-18),(742,307,109,12),(787,417,95,-20),(600,507,137,-25),(690,539,120,10),(478,386,68,9)]:
        for j in range(4):
            path = wavy(x+j*4,y+j*3,x+length-j*6,y+tilt+j*3,5+j,1.05,.55)
            line(ed,path,1.3 if j else 3.4,'#d6e9df' if j%2 else '#eaf3e8')
    for x,y in [(627,410),(835,346)]:
        p = spiral(0,0,2,29,1.42)
        line(ed,[(x+u,y+.44*v-.19*u) for u,v in p],3,'#e0f1eb')
    night = _wash(lambda x,y: (round(190*max(0,min(1,((x-710)/235+(y-420)/650)))**1.55),)*3).convert('L')
    earth.paste((17,36,75), (0,0,S,S), night)
    circ(ed,ex,ey,er,outline='#97dcec',width=2)
    ed.arc(box(465,240,945,720),209,301,fill='#e1fffa',width=sc(3))
    sky.paste(earth,(0,0),globe)
    sd.arc(box(443,93,967,617),190,333,fill='#132837',width=sc(4))
    sd.arc(box(451,101,959,609),219,249,fill='#819ba8',width=sc(1.5))
    sd.arc(box(447,97,963,613),17,61,fill='#99b7bc',width=sc(2))
    img.paste(sky,(0,0),glass)


def draw_corgi(img, d):
    ink = '#483239'
    seam = '#647580'
    snow = '#fff9e7'
    suit = '#e4ede7'
    shade = '#adc5c6'
    orange = '#f77b37'
    ember = '#bb5335'
    gold = '#efa04c'
    cream = '#fff1cc'
    pink = '#f5a198'

    # Sample a closed silhouette made of cubic segments in illustration space.
    def shape(start, segments, fill, stroke=ink, weight=5):
        p = start
        path = [p]
        for a, b, q in segments:
            for k in range(1, 17):
                t = k / 16
                u = 1 - t
                path.append(tuple(u*u*u*p[j] + 3*u*u*t*a[j] + 3*u*t*t*b[j] + t*t*t*q[j] for j in (0, 1)))
            p = q
        poly(d, path, fill=fill)
        if stroke:
            line(d, path + [start], weight, stroke)

    def disk(x, y, r, fill, rim=ink, w=3):
        circ(d, x, y, r, fill=fill, outline=rim, width=sc(w))

    def boxy(bounds, r, fill, rim=ink, w=4):
        rrect(d, bounds, r, fill=fill, outline=rim, width=sc(w))

    # Ribbed life-support pack, with an enamel inspection stripe.
    boxy((140, 554, 294, 733), 33, '#778e96', w=6)
    boxy((153, 564, 275, 716), 24, shade)
    boxy((151, 583, 178, 690), 11, orange)
    for y in (598, 617, 636, 655, 674):
        line(d, [(156, y), (171, y)], 3, ember)
    boxy((188, 576, 246, 610), 8, seam)
    for x in (199, 211, 223, 235):
        line(d, [(x, 584), (x-3, 601)], 3, shade)
    disk(171, 703, 5, snow)

    # Fox-brush tail: pointed cream tip kicked up in free fall.
    shape((298, 736), [((256, 743), (231, 714), (201, 710)),
          ((186, 710), (161, 710), (143, 691)),
          ((141, 708), (148, 726), (157, 734)),
          ((148, 734), (138, 730), (132, 728)),
          ((141, 751), (160, 768), (181, 772)),
          ((174, 775), (168, 775), (162, 776)),
          ((210, 810), (280, 790), (298, 756)),
          ((302, 748), (302, 741), (298, 736))], gold)
    poly(d, [(146,699),(162,713),(181,716),(197,713),(216,721),(201,728),(216,735),(194,739),(205,750),(183,749),(191,762),(172,757),(156,748),(141,735),(165,740),(155,727)], fill=cream)
    line(d, [(217,772),(239,768),(258,758)], 4, '#d57739')

    # Back arm stretches down toward the lunch; small curled glove.
    shape((466, 675), [((496, 658), (526, 673), (542, 690)),
          ((563, 698), (580, 696), (591, 703)),
          ((604, 722), (585, 747), (558, 747)),
          ((519, 751), (480, 735), (462, 715)),
          ((451, 704), (454, 685), (466, 675))], shade)
    poly(d, [(532,689),(549,696),(540,740),(524,738)], fill=orange)
    shape((563, 700), [((573,688),(582,683),(588,689)),
          ((593,694),(586,699),(588,703)), ((612,693),(621,699),(615,710)),
          ((628,710),(615,722),(608,726)), ((592,740),(572,744),(558,733)),
          ((551,723),(556,709),(563,700))], snow, weight=4)
    line(d, [(610,710),(599,715)], 3, seam)

    # Two short legs point in different directions.
    shape((296,744), [((325,727),(364,754),(360,782)),
          ((357,805),(333,831),(312,841)), ((283,847),(257,826),(264,805)),
          ((271,783),(277,755),(296,744))], suit)
    shape((416,761), [((440,739),(481,749),(493,779)),
          ((509,802),(503,834),(487,850)), ((467,868),(432,857),(425,836)),
          ((418,815),(403,782),(416,761))], shade)
    line(d, [(276,792),(293,801),(318,805),(339,803)], 6, shade)
    line(d, [(427,809),(450,805),(475,798),(492,788)], 5, seam)
    shape((271,802), [((284,814),(308,822),(330,819)),
          ((337,836),(317,859),(292,862)), ((271,866),(244,855),(242,843)),
          ((240,829),(254,822),(261,822)), ((263,814),(265,808),(271,802))], orange)
    shape((427,829), [((444,833),(473,821),(489,810)),
          ((499,817),(503,831),(505,837)), ((526,846),(524,863),(507,871)),
          ((486,884),(451,878),(443,868)), ((434,857),(430,842),(427,829))], orange)
    line(d, [(246,844),(260,853),(282,857),(303,854)], 5, ember)
    line(d, [(451,865),(466,872),(491,872),(512,862)], 5, ember)
    line(d, [(255,835),(265,829),(273,830)], 4, '#ffcb77')
    line(d, [(487,837),(496,836),(501,840)], 4, '#ffcb77')

    # Pear-shaped pressure suit; asymmetric shadow follows its leaning axis.
    shape((277,568), [((318,537),(398,537),(443,567)),
          ((482,593),(506,641),(516,693)), ((536,755),(507,791),(458,804)),
          ((407,823),(341,813),(308,779)), ((280,746),(255,690),(251,644)),
          ((247,612),(255,586),(277,568))], suit, weight=7)
    shape((260,632), [((270,679),(302,743),(343,771)),
          ((392,802),(481,788),(511,750)), ((501,790),(451,808),(410,808)),
          ((353,810),(319,788),(300,758)), ((276,716),(259,672),(260,632))], shade, None)
    shape((276,601), [((291,579),(314,573),(332,575)),
          ((307,591),(290,615),(277,646)), ((269,640),(267,621),(276,601))], snow, None)
    shape((286,732), [((347,760),(450,744),(516,705)),
          ((518,712),(519,721),(517,731)), ((451,772),(353,782),(300,762)),
          ((294,751),(289,743),(286,732))], seam, weight=4)
    poly(d, [(364,753),(410,747),(413,768),(367,774)], fill=snow, outline=ink)
    line(d, [(376,761),(401,757)], 5, orange)
    # Tilted flight computer with recessed green phosphor display.
    panel = [(324,637),(418,615),(435,689),(342,711)]
    poly(d, panel, fill=shade)
    line(d, panel + [panel[0]], 5, ink)
    screen = [(335,645),(411,628),(416,653),(341,671)]
    poly(d, screen, fill='#274b59')
    line(d, [(343,658),(355,655),(360,645),(368,657),(374,648),(400,641)], 3, '#8ff0cb')
    for x,y,col in [(354,686,orange),(375,681,'#ffd86c'),(397,676,'#70d4bd')]:
        disk(x,y,6,col,w=2)
        circ(d,x-1,y-2,1.6,fill=snow)
    # A tiny ringed planet on the mission patch.
    disk(292,662,17,'#39586b',w=3)
    circ(d,291,662,7,fill='#ffcb71')
    line(d, [(279,669),(287,668),(298,661),(304,655)], 3, snow)
    # Flexible return hose with pale ribs.
    hose = [(193,686),(191,709),(200,725),(218,731),(240,729),(255,716),(264,697)]
    line(d,hose,17,ink)
    line(d,hose,10,'#83999a')
    for x,y in [(192,698),(195,715),(207,727),(223,731),(241,728),(255,714)]:
        line(d,[(x-2,y-4),(x+2,y+4)],3,shade)
    disk(265,695,10,orange)

    # Forward sleeve and paw, with a thumb poised over the sticks.
    shape((429,607), [((443,576),(473,572),(493,582)),
          ((512,596),(528,602),(551,588)), ((572,581),(585,600),(576,621)),
          ((550,648),(509,660),(480,650)), ((455,644),(430,631),(429,607))], snow)
    shape((466,636), [((499,647),(545,626),(568,608)),
          ((571,633),(523,655),(492,649)), ((478,647),(472,643),(466,636))], shade, None)
    poly(d,[(493,586),(505,594),(485,646),(472,639)],fill=orange)
    line(d,[(532,600),(539,613),(540,630)],4,shade)
    shape((545,591), [((560,577),(572,578),(577,586)),
          ((588,598),(590,612),(581,620)), ((572,627),(561,632),(555,627)),
          ((555,615),(551,601),(545,591))], orange, weight=4)
    shape((564,582), [((568,572),(581,562),(590,565)),
          ((600,567),(595,577),(590,582)), ((606,574),(617,581),(616,590)),
          ((624,598),(616,610),(605,615)), ((595,622),(582,622),(575,615)),
          ((566,608),(559,590),(564,582))], cream, weight=4)
    line(d,[(613,588),(601,590),(596,597)],3,'#be885f')
    line(d,[(615,600),(607,602),(601,608)],3,'#be885f')

    # A faint aqua atmosphere, transparent enough to see the cabin through it.
    glass = img.copy()
    circ(ImageDraw.Draw(glass),355,385,218,fill='#95dfdf')
    img.paste(Image.blend(img,glass,0.10))
    circ(d,355,385,218,outline=ink,width=sc(6))
    circ(d,355,385,212,outline='#98c3c6',width=sc(3))
    # Fluffy head silhouette: a long, low face below two unmistakable ears.
    shape((234,364), [((213,334),(207,256),(222,218)),
          ((230,196),(277,246),(304,291)), ((326,283),(345,283),(366,288)),
          ((384,254),(412,211),(428,210)), ((445,212),(452,268),(443,316)),
          ((460,327),(476,346),(484,367)), ((495,387),(491,410),(496,423)),
          ((508,450),(497,475),(478,491)), ((458,524),(417,548),(373,552)),
          ((324,567),(270,545),(246,516)), ((235,507),(220,498),(209,481)),
          ((222,486),(225,484),(230,485)), ((211,470),(197,450),(192,432)),
          ((202,437),(212,439),(218,438)), ((202,416),(206,383),(234,364))], gold, weight=6)
    shape((237,339), [((224,308),(220,256),(230,232)),
          ((248,238),(280,278),(289,302)), ((272,310),(253,324),(237,339))], pink, '#a75a45', 4)
    shape((378,294), [((390,264),(413,235),(425,227)),
          ((437,249),(436,286),(431,307)), ((412,297),(394,292),(378,294))], pink, '#a75a45', 4)
    line(d,[(233,248),(236,277),(244,298)],4,'#dc7979')
    line(d,[(423,242),(415,257),(410,273)],4,'#dc7979')
    # Scalloped white bib sweeps up to meet the white mask.
    shape((215,451), [((244,467),(269,457),(290,446)),
          ((315,429),(345,426),(366,430)), ((391,436),(422,472),(478,466)),
          ((477,500),(437,534),(394,544)), ((346,564),(296,544),(267,520)),
          ((280,525),(282,521),(284,521)), ((251,508),(237,490),(230,477)),
          ((246,481),(251,479),(255,479)), ((234,472),(223,461),(215,451))], cream, None)
    shape((399,296), [((396,315),(404,332),(406,346)),
          ((409,369),(400,388),(405,404)), ((410,422),(433,436),(455,438)),
          ((471,442),(482,437),(488,427)), ((473,413),(451,406),(440,389)),
          ((429,372),(429,353),(422,336)), ((417,323),(405,308),(399,296))], snow, None)
    # Dark raised brows, almond eye sockets, right-shifted espresso pupils.
    line(d,[(353,353),(360,346),(371,342),(380,343)],6,ink)
    line(d,[(447,352),(455,350),(465,354)],5,ink)
    for x,y,rx,ry in [(383,376,21,24),(464,383,16,20)]:
        ell(d,(x-rx,y-ry,x+rx,y+ry),fill=snow,outline=ink,width=sc(4))
        ell(d,(x-5,y-ry+5,x+rx-2,y+ry-3),fill='#704531')
        ell(d,(x-1,y-ry+8,x+rx-2,y+ry-6),fill='#2d2830')
        circ(d,x+5,y-8,4.5,fill='white')
        circ(d,x+rx-6,y+6,2,fill='white')
    ell(d,(326,405,362,425),fill='#ee9a78')
    ell(d,(464,405,486,419),fill='#f2ac80')
    # Laughing pocket mouth with a strawberry tongue poking toward lunch.
    shape((379,448), [((405,459),(446,466),(482,442)),
          ((482,471),(465,495),(440,500)), ((411,507),(393,481),(379,448))], '#642f38', weight=5)
    shape((417,485), [((427,474),(442,471),(450,473)),
          ((465,470),(478,460),(480,467)), ((485,480),(463,496),(445,498)),
          ((433,501),(423,495),(417,485))], '#f48f94', '#863e47', 3)
    line(d,[(448,484),(457,481),(465,475)],3,'#cd666e')
    shape((370,435), [((381,412),(402,405),(422,410)),
          ((445,408),(463,416),(478,421)), ((495,421),(505,433),(499,445)),
          ((494,460),(477,464),(465,457)), ((444,472),(416,471),(397,459)),
          ((386,453),(380,447),(370,446)), ((367,443),(368,438),(370,435))], cream, weight=4)
    shape((473,429), [((478,422),(497,421),(504,427)),
          ((509,435),(497,448),(489,449)), ((482,448),(470,437),(473,429))], '#372c32', weight=3)
    ell(d,(480,426,494,432),fill='#ada3a1')
    for x,y in [(424,443),(435,438),(439,450),(453,444)]:
        circ(d,x,y,2.4,fill='#976451')
    for x,y in [(246,377),(257,371),(277,475),(288,478)]:
        line(d,[(x,y),(x+7,y-4)],3,'#d19352')
    # Gasket and ceramic collar follow the bottom arc of the sphere.
    shape((191,520), [((254,595),(406,625),(510,529)),
          ((519,526),(525,537),(519,548)), ((442,638),(274,635),(189,544)),
          ((181,534),(182,525),(191,520))], snow, weight=6)
    shape((192,535), [((276,618),(424,628),(517,539)),
          ((516,547),(510,555),(505,560)), ((419,638),(269,626),(192,542)),
          ((190,540),(190,537),(192,535))], orange, None)
    disk(256,576,7,seam,w=2)
    disk(464,579,6,seam,w=2)
    # Final specular pass: translucent strokes rather than opaque white bars.
    glint = Image.new('RGBA',img.size,(0,0,0,0))
    gd = ImageDraw.Draw(glint)
    line(gd,[(167,338),(174,316),(185,292),(199,270)],9,(255,255,255,145))
    line(gd,[(181,343),(187,328),(193,316)],4,(255,255,255,110))
    line(gd,[(452,211),(468,220),(482,231)],6,(255,255,255,90))
    ell(gd,(200,250,211,262),fill=(255,255,255,172))
    line(gd,[(542,465),(535,480),(525,495)],4,(240,255,255,125))
    img.alpha_composite(glint)


import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFont


# Lacquer, toasted edges, and reflected cabin light.
_CUP_INK = '#482d3a'
_CUP_RED = '#ec5037'
_CUP_CREAM = '#fff0c5'
_PASTA_EDGE = '#87502e'
_PASTA = '#ffc85b'
_PASTA_LIGHT = '#fff3a7'


def _cubic(p, a, b, q, steps=25):
    out = []
    for i in range(steps + 1):
        t = i / steps
        s = 1 - t
        out.append(tuple(s**3*p[k] + 3*s*s*t*a[k] + 3*s*t*t*b[k] + t**3*q[k] for k in (0, 1)))
    return out


def _ribbon(d, path, width=7):
    line(d, [(x+1, y+2) for x, y in path], width+2, _PASTA_EDGE)
    line(d, path, width, _PASTA)
    line(d, [(x, y-1) for x, y in path], max(1.4, width*.28), _PASTA_LIGHT)


def _drop(d, x, y, r):
    circ(d, x, y, r, fill='#905034')
    circ(d, x-.07*r, y-.09*r, .84*r, fill='#ed9847')
    circ(d, x-.28*r, y-.31*r, .24*r, fill='#fff1bb')
    line(d, [(x+.25*r,y+.54*r),(x+.51*r,y+.31*r)], 1, '#ffd17e')


def _onion(d, x, y, size, angle):
    def oval(rx, ry, dy):
        out = []
        for i in range(28):
            t = i*math.tau/28
            u, v = rx*math.cos(t), ry*math.sin(t)
            out.append((x+u*math.cos(angle)-v*math.sin(angle), y+dy+u*math.sin(angle)+v*math.cos(angle)))
        return out
    poly(d, oval(size, size*.53, 2), fill='#226146')
    poly(d, oval(size, size*.53, 0), fill='#8cd47b')
    poly(d, oval(size*.55, size*.22, 0), fill='#438658')


def draw_cup(img, d):
    # Local paper coordinates: the entire print, lip and garnish share one cant.
    a = math.radians(6)
    def P(u, v):
        return (745 + u*math.cos(a)-v*math.sin(a), 690 + u*math.sin(a)+v*math.cos(a))
    def shape(points, colour):
        poly(d, [P(*p) for p in points], fill=colour)
    def stroke(points, w, colour):
        line(d, [P(*p) for p in points], w, colour)
    def arc(rx, ry, v, start, end, n=56):
        return [(rx*math.cos(t), v+ry*math.sin(t)) for t in [start+(end-start)*i/n for i in range(n+1)]]
    def oval(u, v, rx, ry, colour):
        shape([(u+x,y) for x,y in arc(rx,ry,v,0,math.tau)], colour)
    def band(v0, v1, r0, r1, col):
        shape(arc(r0,23,v0,0,math.pi)+arc(r1,19,v1,math.pi,0), col)

    soft(img, (600,844,873,944), (255,152,67,65))
    band(-2,201,159,114,_CUP_INK)
    band(1,196,155,111,'#bc3837')
    band(2,189,153,109,_CUP_RED)
    shape([(-149,12),(-124,28),(-89,194),(-108,186)], '#ff8050')
    band(43,132,145,126,_CUP_CREAM)
    band(48,51,144,143,'#eba35d')
    band(124,128,128,127,'#eba35d')
    # A repeating rising-sun chevron at the base of the sleeve.
    for x in range(-96,100,24):
        yy = 163 + 13*(1-(x/120)**2)
        stroke([(x-8,yy-6),(x,yy),(x+8,yy-6)], 3, '#ffb078')
    stroke(arc(110,16,189,.13,math.pi-.13), 3, '#ff9c6d')
    try:
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', sc(48))
    except OSError:
        font = None
    if font is not None:
        tile = Image.new('RGBA',(sc(245),sc(74)),(0,0,0,0))
        td = ImageDraw.Draw(tile)
        td.text((tile.width//2,tile.height//2),'RAMEN',font=font,anchor='mm',fill='#a63534',stroke_width=sc(1),stroke_fill='#a63534')
        tile = tile.rotate(-6, Image.Resampling.BICUBIC, expand=True)
        cx, cy = P(0,109)
        img.alpha_composite(tile,(sc(cx)-tile.width//2,sc(cy)-tile.height//2))

    # Foil peeled up on the far right, creases radiating from its hinge.
    flap = [(73,-24),(90,-43),(118,-71),(144,-87),(163,-90),(177,-82),(171,-61),(155,-32),(134,-11)]
    shape(flap,_CUP_INK)
    shape([(78,-24),(119,-68),(145,-84),(162,-87),(173,-81),(165,-59),(133,-15)],'#aec4cf')
    shape([(84,-24),(160,-84),(145,-53)], '#f3eee0')
    shape([(89,-23),(168,-72),(151,-39)], '#8199ad')
    stroke([(109,-29),(152,-54),(165,-68)],2,'#fff7de')
    oval(0,0,161,39,_CUP_INK)
    oval(0,-2,158,35,'#fff0c9')
    oval(0,-3,149,28,'#973e31')
    oval(0,-2,144,24,'#db783c')
    # Rows of wriggling strands taper toward the crown of the mound.
    for j in range(7):
        half = 65 + 11*j
        path = []
        for i in range(84):
            t = i/83
            x = -half+2*half*t
            y = -37+6*j+13*(2*t-1)**2 + 4.5*math.sin(t*math.tau*(4+j*.23)+j*2)
            path.append(P(x,y))
        _ribbon(d,path,5)
    # Jammy egg, standing on edge.
    oval(64,-40,34,39,'#ac693c')
    oval(63,-42,32,38,'#fff1cd')
    oval(65,-38,21,23,'#f7a239')
    oval(63,-39,17,19,'#ffbb45')
    stroke([(54,-46),(56,-50),(61,-52)],3,'#ffdc82')
    for u,v,r in [(-78,-22,20),(108,-6,15)]:
        petals = []
        for i in range(96):
            t = math.tau*i/96
            rr = r*(1+.07*math.cos(12*t))
            petals.append((u+rr*math.cos(t),v+.76*rr*math.sin(t)))
        shape(petals,'#fff2dc')
        swirl = []
        for i in range(65):
            t = i/64
            swirl.append((u+r*.66*t*math.cos(9*t),v+r*.52*t*math.sin(9*t)))
        stroke(swirl,3,'#ec8190')
    for u,v,r in [(-109,-2,7),(-48,-34,9),(14,-23,8),(39,5,7),(82,9,6),(-31,3,6)]:
        _onion(d,*P(u,v),r,random.uniform(-1,1))
    stroke(arc(156,32,0,.14,math.pi-.14),4,'#fff6e2')
    for x,y,r in [(888,625,7),(902,607,3),(642,650,4)]:
        _drop(d,x,y,r)


def draw_noodles(img, d):
    # Continuous Beziers: a slack bight, a loop-de-loop, then a taut bite.
    def route(start, segments):
        out = [start]
        for a,b,q in segments:
            out.extend(_cubic(out[-1],a,b,q)[1:])
        return out
    airborne = route((700,668), [((663,641),(695,588),(648,563)),
        ((600,539),(567,506),(600,468)),((639,424),(670,487),(624,500)),
        ((566,518),(561,427),(516,451)),((492,463),(483,489),(455,465))])
    _ribbon(d,airborne,8)
    second = route((724,665), [((697,647),(739,595),(708,575)),
        ((685,560),(664,583),(643,561)),((617,534),(650,511),(663,533)),
        ((674,552),(645,552),(640,532))])
    _ribbon(d,second,6)
    # Squared lacquered handles, blunt but much narrower tips.
    def stick(x,y,X,Y):
        length = math.hypot(X-x,Y-y)
        nx,ny = -(Y-y)/length,(X-x)/length
        def p(t,w):
            return (x+(X-x)*t+w*nx,y+(Y-y)*t+w*ny)
        poly(d,[p(0,-5),p(1,-2.4),p(1,2.4),p(0,5)],fill='#673b36')
        poly(d,[p(.006,-3.5),p(.99,-1.2),p(.99,1),p(.006,3)],fill='#e79d60')
        line(d,[p(.03,-2),p(.94,-.8)],1.6,'#ffe3a9')
        for t in [.04,.075,.11]:
            line(d,[p(t,-4),p(t,3.5)],2,'#bd4940')
    stick(552,576,745,680)
    stick(548,590,700,665)
    # Two overhand coils: leave gaps in the back portion where wood occludes it.
    wrapped = route((742,659), [((720,633),(690,672),(668,647)),
        ((648,622),(672,606),(680,626)),((692,656),(652,649),(653,626))])
    _ribbon(d,wrapped,5.5)
    # Mitten with three curled ginger toes clasping both handles.
    ell(d,(557,580,606,619),fill='#774b3d')
    ell(d,(558,578,604,615),fill='#de9959')
    for x,y in [(578,585),(589,590),(599,596)]:
        ell(d,(x-7,y-8,x+7,y+8),fill='#ac704b')
        ell(d,(x-7,y-9,x+6,y+5),fill='#ffe2af')
    for x,y,r,turns in [(568,412,16,1.04),(731,524,12,1.17)]:
        _ribbon(d,spiral(x,y,r,2,turns,.4),4.5)
    for x,y,r in [(536,432,6),(553,387,3),(687,482,8),(700,469,3),(722,556,4),(603,537,3)]:
        _drop(d,x,y,r)
    _onion(d,597,418,8,-.8)
    _onion(d,690,528,6,.6)
    # A tiny tumbling sachet, with crimped seams and a chili pictogram.
    def pkt(u,v):
        return (777+.91*u+.41*v,564-.41*u+.91*v)
    edge = [(-19+i*4,-24+(i%2)*3) for i in range(11)]
    edge += [(21-i*4,24-(i%2)*3) for i in range(11)]
    poly(d,[pkt(*p) for p in edge],fill='#884449')
    poly(d,[pkt(*p) for p in [(-18,-18),(20,-18),(20,18),(-18,18)]],fill='#fff1ce')
    pepper = [(-12,6),(-4,6),(1,2),(5,-6),(10,-6),(11,-1),(7,6),(0,10),(-7,10)]
    poly(d,[pkt(*p) for p in pepper],fill='#d74836')
    line(d,[pkt(7,-6),pkt(8,-10),pkt(12,-11)],3,'#52865b')


def main():
    random.seed(7)
    img = Image.new('RGBA',(S,S),(0,0,0,255))
    d = ImageDraw.Draw(img)
    draw_background(img,d)
    draw_window_earth(img,d)
    draw_corgi(img,d)
    draw_cup(img,d)
    draw_noodles(img,d)
    for x, y, r in ((158, 747, 4), (145, 762, 2), (271, 890, 3), (291, 910, 5), (317, 919, 2), (491, 911, 4), (510, 894, 2)): circ(d, x, y, r, fill='#FFE3A0'); circ(d, x-r//3, y-r//3, max(1, r//3), fill='#FFFAE5')
    out = sys.argv[1] if len(sys.argv)>1 else '/output/entry.png'
    os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True)
    img.convert('RGB').resize((W,W),Image.Resampling.LANCZOS).save(out)


if __name__ == '__main__':
    main()
