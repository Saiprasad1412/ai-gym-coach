"""Original lightweight vector movement guides; not a personal form assessment."""
from base64 import b64encode
from html import escape
import streamlit as st

# head, shoulders, hips, elbows, hands, knees, ankles (left/right).
def front(h,s,hip,e,w,k,a):return (h,s[0],s[1],hip[0],hip[1],e[0],e[1],w[0],w[1],k[0],k[1],a[0],a[1])
def side(h,s,hip,e,w,k,a,far=None):
    offset=lambda p:(p[0]-9,p[1]+4)
    es,ws,ks,ans=far if far else (offset(e),offset(w),offset(k),offset(a))
    return front(h,(s,offset(s)),(hip,offset(hip)),(e,es),(w,ws),(k,ks),(a,ans))
S=side((123,25),(122,48),(115,91),(145,76),(170,73),(119,121),(120,151))
SQ=side((155,48),(146,72),(105,110),(168,85),(190,79),(153,127),(120,151))
PU=side((64,70),(82,87),(147,113),(73,119),(72,151),(188,132),(220,151))
PD=side((52,111),(78,118),(144,133),(101,135),(72,151),(185,144),(220,151))
PL=side((60,91),(81,108),(147,124),(81,150),(111,150),(187,137),(220,151))
CR0=side((50,132),(72,143),(129,146),(100,133),(78,125),(173,96),(202,151))
CR1=side((95,86),(91,109),(129,146),(115,106),(98,99),(173,96),(202,151))
GB0=side((51,137),(74,145),(126,145),(89,153),(118,153),(173,100),(200,151))
GB1=side((51,137),(74,145),(129,110),(89,153),(118,153),(173,100),(200,151))
L0=side((126,26),(125,48),(125,91),(135,75),(142,91),(155,119),(172,151),((116,78),(110,95),(89,120),(79,151)))
L1=side((126,51),(125,73),(125,116),(135,95),(143,110),(173,117),(172,151),((116,94),(110,109),(82,143),(79,151)))
def f(h=(130,26),s=((108,49),(152,49)),hip=((117,92),(143,92)),e=((103,78),(157,78)),w=((101,109),(159,109)),k=((116,121),(144,121)),a=((113,151),(147,151))):return front(h,s,hip,e,w,k,a)
BASE=f()
CURL=f(e=((101,83),(159,83)),w=((89,112),(171,112)))
CURLUP=f(e=((101,83),(159,83)),w=((89,48),(171,48)))
PRESS=f(e=((79,62),(181,62)),w=((80,31),(180,31)))
PRESSUP=f(e=((99,27),(161,27)),w=((97,8),(163,8)))
JACK=f(h=(130,20),s=((108,43),(152,43)),hip=((118,86),(142,86)),e=((90,25),(170,25)),w=((101,1),(159,1)),k=((91,115),(169,115)),a=((70,151),(190,151)))
K0=side((122,25),(120,48),(119,91),(99,72),(91,102),(119,121),(119,151),((148,68),(164,58),(158,90),(146,119)))
K1=side((122,25),(120,48),(119,91),(146,68),(162,57),(160,91),(148,119),((97,72),(88,102),(113,122),(110,151)))
LAT=f(e=((72,53),(188,53)),w=((40,58),(220,58)))
MOVES={
    "Squats":([S,SQ,S],"Lower hips back and down; stand tall.",False,3.4),
    "Push-ups":([PU,PD,PU],"Lower your chest with a straight body; press up.",False,3.6),
    "Biceps Curls (Dumbbell)":([CURL,CURLUP,CURL],"Keep elbows close; curl slowly, then lower.",True,3.2),
    "Shoulder Press":([PRESS,PRESSUP,PRESS],"Press overhead; lower with control.",True,3.2),
    "Lunges":([L0,L1,L0],"Lower both knees comfortably; rise steadily.",False,3.5),
    "Jumping Jacks":([BASE,JACK,BASE],"Step or jump out as arms rise; return.",False,1.8),
    "High Knees":([S,K0,S,K1,S],"Alternate knees; keep your torso upright.",False,2.0),
    "Lateral Raises":([BASE,LAT,BASE],"Raise arms toward shoulder height; lower slowly.",True,3.4),
    "Crunches":([CR0,CR1,CR0],"Lift shoulders gently; avoid pulling your neck.",False,3.5),
    "Glute Bridges":([GB0,GB1,GB0],"Lift hips; lower them under control.",False,3.5),
    "Plank":([PL,PL],"Hold a straight, steady line; breathe normally.",False,4.0),
}

# Explicit reference phases make the direction legible even in still mode.
PHASES={
 "Squats":("Stand tall","Hips back & down","Stand tall"),
 "Push-ups":("Arms extended","Chest lowers","Press up"),
 "Biceps Curls (Dumbbell)":("Arms down","Curl up","Lower slowly"),
 "Shoulder Press":("Weights at shoulders","Press overhead","Lower slowly"),
 "Lunges":("Split stance","Lower both knees","Rise steadily"),
 "Jumping Jacks":("Feet together","Arms up / feet out","Return"),
 "High Knees":("Stand tall","Left knee up","Stand tall","Right knee up","Return"),
 "Lateral Raises":("Arms down","Raise to shoulders","Return"),
 "Crunches":("Shoulders down","Curl shoulders up","Lower slowly"),
 "Glute Bridges":("Hips down","Lift hips","Lower slowly"),
 "Plank":("Hold straight line","Hold straight line"),
}
SIDE={"Squats","Push-ups","Lunges","High Knees","Crunches","Glute Bridges","Plank"}

def svg(exercise, animate=False):
    allposes,cue,weights,duration=MOVES[exercise]
    phases=PHASES[exercise]
    index=1 if exercise=="High Knees" else len(allposes)//2
    poses=allposes if animate else [allposes[index]]
    def anim(attr,values):
        if len(values)==1 or len(set(values))==1:return ''
        # Smooth acceleration/deceleration with stable end poses.
        spline=";".join([".38 0 .62 1"]*(len(values)-1))
        times=";".join(str(i/(len(values)-1)) for i in range(len(values)))
        return f'<animate attributeName="{attr}" values="{";".join(values)}" keyTimes="{times}" keySplines="{spline}" dur="{duration}s" repeatCount="indefinite" calcMode="spline"/>'
    def line(indices,stroke,width,fill="none",close=False,outline=False):
        values=["M "+" L ".join(f"{p[i][0]} {p[i][1]}" for i in indices)+(" Z" if close else "") for p in poses]
        def draw(color,w,f):
            return f'<path d="{values[0]}" fill="{f}" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round">{anim("d",values)}</path>'
        return (draw("#111712",width+3,"none") if outline else "")+draw(stroke,width,fill)
    def circle(i,r,fill,stroke=None):
        xs=[str(p[i][0]) for p in poses];ys=[str(p[i][1]) for p in poses]
        border=f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
        return f'<circle cx="{xs[0]}" cy="{ys[0]}" r="{r}" fill="{fill}"{border}>{anim("cx",xs)}{anim("cy",ys)}</circle>'
    def translated(i,content):
        coords=[f"{p[i][0]} {p[i][1]}" for p in poses]
        movement=''
        if len(set(coords))>1:
            times=";".join(str(j/(len(coords)-1)) for j in range(len(coords)))
            splines=";".join([".38 0 .62 1"]*(len(coords)-1))
            movement=f'<animateTransform attributeName="transform" type="translate" values="{";".join(coords)}" keyTimes="{times}" keySplines="{splines}" calcMode="spline" dur="{duration}s" repeatCount="indefinite"/>'
        return f'<g transform="translate({coords[0]})">{content}{movement}</g>'
    def shoe(i,far=False):
        color="#8e9a81" if far else "#daff8e"
        return translated(i,f'<path d="M-7 -3Q-4 -6 2 -3L9 -1Q13 1 11 4H-8Q-10 2 -7 -3Z" fill="{color}" stroke="#101712" stroke-width="1.5"/><path d="M-8 4H11" stroke="#f0f2e9" stroke-width="1.3"/>')
    def dumbbell(i):
        return translated(i,'<path d="M-10 0H10" stroke="#e1e6db" stroke-width="4"/><rect x="-13" y="-7" width="6" height="14" rx="2" fill="#d1d7ca" stroke="#293028"/><rect x="7" y="-7" width="6" height="14" rx="2" fill="#d1d7ca" stroke="#293028"/>')
    def neck():
        if exercise in SIDE:return line([0,1],"#e9dabe",8)
        values=[f"M {p[0][0]} {p[0][1]} L {(p[1][0]+p[2][0])/2} {(p[1][1]+p[2][1])/2}" for p in poses]
        return f'<path d="{values[0]}" stroke="#e9dabe" stroke-width="8" stroke-linecap="round">{anim("d",values)}</path>'
    def head():
        # Profile and forward views both have a readable head, neck and hair silhouette.
        nose='<path d="M8 -2l5 3-5 2" fill="#e7d9ba" stroke="#c4ab87" stroke-width=".7"/>' if exercise in SIDE else '<path d="M-4 2h.6M4 2h.6" stroke="#4c493d" stroke-width="1.4" stroke-linecap="round"/>'
        return translated(0,'<ellipse rx="11.6" ry="13" fill="#eddcc0" stroke="#181e16" stroke-width="1.5"/><path d="M-10 -4Q-14 -16 0 -14Q12 -14 11 -5Q3 -10 -9 -4" fill="#424b3e"/>'+nose+'<path d="M-4 6Q0 8 4 6" fill="none" stroke="#b9a17e" stroke-width="1.1"/>')
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 280 204" role="img">','<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#30392a"/><stop offset="1" stop-color="#131912"/></linearGradient><radialGradient id="glow"><stop stop-color="#c8f76a" stop-opacity=".12"/><stop offset="1" stop-color="#c8f76a" stop-opacity="0"/></radialGradient></defs><rect width="280" height="204" rx="15" fill="url(#bg)"/><circle cx="140" cy="86" r="95" fill="url(#glow)"/><path d="M20 170H260 M25 174H255" stroke="#74805a" opacity=".55" stroke-width="1.2"/><path d="M14 24V14H24M256 14H266V24" fill="none" stroke="#c9f765" opacity=".6" stroke-width="2"/><g transform="translate(10 15)">']
    # Render back limbs separately and muted, outline the near limbs and use
    # distinct shorts/jersey colours instead of overlapping same-color strokes.
    parts += [line([4,10],"#667565",14,outline=True),line([10,12],"#8d9b85",10,outline=True),shoe(12,True),
              line([2,6],"#9c9d82" if exercise in SIDE else "#d7c5a8",10,outline=True),line([6,8],"#aeb39b" if exercise in SIDE else "#e1d1b6",8,outline=True),circle(8,4.2,"#bcc2a7" if exercise in SIDE else "#e1d1b6","#222b21")]
    if weights:parts.append(dumbbell(8))
    parts += [line([3,9],"#8ca28d",15,outline=True),line([9,11],"#dde4d1",10,outline=True),circle(9,5,"#b4c6b0","#252f22"),shoe(11),
              neck(),line([1,2,4,3],"#a9d84d",10,"#bbed68",True,True),
              line([3,4],"#54684d",14,outline=True),line([1,5],"#eddcc1",10,outline=True),line([5,7],"#eddcc1",8,outline=True),circle(5,3.9,"#f1e5cf","#2c3326"),circle(7,4.4,"#eddcc1","#232b21"),head()]
    if weights:parts.append(dumbbell(7))
    parts.append('</g><rect x="9" y="181" width="262" height="16" rx="7" fill="#131a12" stroke="#465a3b" stroke-width=".6"/>')
    def phase_label(text,opacity,content=""):
        return f'<text x="140" y="192.5" text-anchor="middle" font-family="system-ui,sans-serif" font-size="8.7" font-weight="700" fill="#d7f5a3" opacity="{opacity}">{escape(text)}{content}</text>'
    if animate and len(set(phases))>1:
        # The label describes the direction of the current movement segment.
        phases=phases[1:]+(phases[1],)
        n=len(phases)
        for i,label in enumerate(phases):
            values=['1' if j==i else '0' for j in range(n)]
            times=";".join(str(j/(n-1)) for j in range(n))
            a=f'<animate attributeName="opacity" values="{";".join(values)}" keyTimes="{times}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/>'
            parts.append(phase_label(label,values[0],a))
    else:parts.append(phase_label(phases[index],"1"))
    if animate:
        parts.append(f'<rect x="11" y="199" width="3" height="2" rx="1" fill="#c9f765"><animate attributeName="width" values="3;258" dur="{duration}s" repeatCount="indefinite"/></rect>')
    parts.append('</svg>')
    return ''.join(parts)

def image_uri(exercise,animate=False):
    return 'data:image/svg+xml;base64,'+b64encode(svg(exercise,animate).encode()).decode()

def motion_image(exercise,animate=False,compact=False):
    static=image_uri(exercise)
    label=escape(exercise,quote=True)
    cls="movement-thumb" if compact else "movement-visual"
    image=f'<img class="{cls}" src="{image_uri(exercise,animate)}" alt="{label} movement illustration"/>'
    if animate:image=f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="{static}"/>{image}</picture>'
    st.markdown(image,unsafe_allow_html=True)

def exercise_demo(exercise,active=False):
    st.markdown('<div class="demo-label">MOVEMENT GUIDE <span>FORM REFERENCE</span></div>',unsafe_allow_html=True)
    animate=st.toggle("Play movement animation",value=True,key="demo_motion",help="Turn off to see a still illustration.")
    motion_image(exercise,animate=animate)
    st.caption(MOVES[exercise][1] + (" Hold rather than repeat." if exercise=="Plank" else " Use a comfortable pace."))
