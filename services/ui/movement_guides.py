"""Original lightweight vector movement guides; not a personal form assessment."""
from base64 import b64encode
from html import escape
import json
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

# Original short instructions, matched to the existing movement illustrations.
DEMO_STEPS={
    "Squats":("Stand with feet about shoulder-width apart.","Sit hips back and down, keeping knees in line with toes.","Press through your feet to stand tall. Repeat slowly."),
    "Push-ups":("Start in a high plank with hands under shoulders.","Bend your elbows and lower your chest with your body straight.","Press back to the starting position."),
    "Biceps Curls (Dumbbell)":("Stand tall holding light dumbbells by your sides.","Keep elbows near your ribs and curl the weights toward your shoulders.","Lower them slowly without swinging."),
    "Shoulder Press":("Hold light dumbbells at shoulder height with wrists straight.","Press upward comfortably without arching your back.","Lower the weights slowly to shoulder height."),
    "Lunges":("Step one foot forward and stand tall.","Bend both knees within a comfortable range and keep the front knee aligned with the foot.","Push through your front foot to rise."),
    "Jumping Jacks":("Stand tall with feet together and arms at your sides.","Step or jump feet apart as arms rise overhead.","Return to the start and land softly."),
    "High Knees":("Stand upright with feet hip-width apart.","Lift one knee toward a comfortable height, then lower it.","Alternate legs at a controlled pace."),
    "Lateral Raises":("Stand tall with light weights by your sides.","Lift arms out toward shoulder height with elbows slightly bent.","Lower them with control; avoid swinging."),
    "Crunches":("Lie on your back, knees bent, feet on the floor.","Gently lift shoulders using your abdominal muscles.","Lower slowly without pulling your neck."),
    "Glute Bridges":("Lie on your back with knees bent and feet planted.","Press through your feet and lift hips into a comfortable straight line.","Lower slowly without arching your back."),
    "Plank":("Place elbows below shoulders and extend your legs.","Keep shoulders, hips and ankles in a comfortable straight line.","Breathe normally. Stop the hold when form becomes difficult."),
}
def narrated_demo_html(exercise):
    # The original vector animation is seekable. Speech is initiated only by
    # the viewer, with a written caption for every step and no external media.
    script=json.dumps({"static":image_uri(exercise),"animated":svg(exercise,True),"steps":DEMO_STEPS[exercise]})
    return """<!doctype html><html><head><meta charset="utf-8"><style>
    *{box-sizing:border-box}body{margin:0;font:14px system-ui,sans-serif;background:#19241f;color:#f0f5eb}main{padding:13px;background:linear-gradient(145deg,#26362a,#19241f);border:1px solid #52684b;border-radius:15px}
    .frame{display:grid;place-items:center;background:#17201b;border-radius:12px;padding:5px;overflow:hidden}.frame svg,.frame img{width:100%;height:245px;display:block;object-fit:contain}
    .caption{margin-top:8px;min-height:44px;padding:9px 12px;background:#17251e;border-radius:8px;color:#e9f3df;font-size:13px;line-height:1.4;text-align:center}
    .timebar{display:flex;align-items:center;gap:9px;margin:12px 0 10px}.timebar input{flex:1;min-width:0;accent-color:#d1f866;cursor:pointer}.timebar span{font-size:11px;color:#d2dfca;white-space:nowrap;font-variant-numeric:tabular-nums}
    .actions{display:flex;align-items:center;justify-content:center;gap:7px;flex-wrap:wrap}button{border-radius:9px;padding:10px 12px;font-size:13px;font-weight:700;cursor:pointer;border:1px solid #627853;background:#26372c;color:#ecf5e2}#play{background:#d1f866;color:#1b281b;border-color:#d1f866;min-width:48px}button:disabled{opacity:.5;cursor:default}#status{font-size:11px;line-height:1.4;color:#c5d5bf;margin:10px 0 0;min-height:16px;text-align:center}
    @media(max-width:480px){.frame svg,.frame img{height:185px}main{padding:10px}.actions{gap:5px}button{padding:9px 7px;font-size:12px}#play{min-width:44px}}
    .actions button{display:grid;place-items:center;min-width:44px;height:44px;padding:8px 10px!important}.actions button svg{width:23px;height:23px;display:block}.actions #play svg{width:25px;height:25px}
    </style></head><body><main><div class="frame" id="motion" aria-label="Animated exercise demonstration"></div><div class="caption" id="caption"></div><div class="timebar"><span id="elapsed">0:00</span><input id="seek" type="range" min="0" max="18" step=".1" value="0" aria-label="Seek demo"><span>0:18</span></div><div class="actions"><button id="back" aria-label="Back 5 seconds"></button><button id="play" aria-label="Play narrated demo"></button><button id="forward" aria-label="Forward 5 seconds"></button><button id="replay" aria-label="Replay"></button><button id="voice" aria-label="Mute" aria-pressed="false"></button></div><div id="status" role="status">Press play for a short spoken movement guide.</div></main>
    <script>const data=CONFIG;const el=id=>document.getElementById(id),speech=window.speechSynthesis,DURATION=18;
    el('motion').innerHTML=data.animated;const vector=el('motion').querySelector('svg');let playing=false,voice=true,current=0,started=0,timer=null,lastCue=-1,utterance=null;
    const icons={play:'<path d="M7 4l14 8L7 20z" fill="currentColor" stroke="none"/>',pause:'<path d="M8 5v14M16 5v14" stroke-width="4"/>',back:'<path d="M11 3a9 9 0 1 0 8.4 5.5M11 3l-4 4m4-4 4 4"/><text x="12" y="16" stroke="none" fill="currentColor" text-anchor="middle" font-size="10" font-weight="700">5</text>',forward:'<path d="M13 3a9 9 0 1 1-8.4 5.5M13 3l4 4m-4-4-4 4"/><text x="12" y="16" stroke="none" fill="currentColor" text-anchor="middle" font-size="10" font-weight="700">5</text>',replay:'<path d="M4 11a8.5 8.5 0 1 1 2.2 6.1M4 11V5m0 6h6"/>',voice:'<path d="M3 9h4l5-4v14l-5-4H3z"/><path d="M16 8a5 5 0 0 1 0 8m3-11a9 9 0 0 1 0 14"/>',mute:'<path d="M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6"/>',};
    function control(id,icon,label){const button=el(id);button.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[icon]+'</svg>';button.setAttribute('aria-label',label);button.title=label}
    control('back','back','Back 5 seconds');control('play','play','Play narrated demo');control('forward','forward','Forward 5 seconds');control('replay','replay','Replay');control('voice','voice','Mute');
    function visual(t){if(vector?.setCurrentTime){vector.setCurrentTime(t);vector.pauseAnimations()}else{if(!el('motion').querySelector('img')){const img=document.createElement('img');img.src=data.static;img.alt='Movement illustration';el('motion').replaceChildren(img)}}}
    function speakStep(i){if(!voice||!speech||!('SpeechSynthesisUtterance'in window))return; speech.cancel();utterance=new SpeechSynthesisUtterance(data.steps[i]);utterance.lang='en-US';utterance.rate=1;const voices=speech.getVoices(),v=voices.find(v=>v.localService&&v.lang.toLowerCase().startsWith('en'))||voices.find(v=>v.lang.toLowerCase().startsWith('en'));if(v)utterance.voice=v;utterance.onerror=e=>{if(e.error!=='interrupted'&&e.error!=='canceled')el('status').textContent='Voice unavailable. Follow the on-screen cue.'};speech.speak(utterance)}
    function update(t){current=Math.max(0,Math.min(DURATION,t));visual(current);el('seek').value=current;el('elapsed').textContent='0:'+String(Math.floor(current)).padStart(2,'0');let i=Math.min(2,Math.floor(current/6));el('caption').textContent=data.steps[i];if(playing&&i!==lastCue){lastCue=i;speakStep(i)}}
    function pause(finished=false){playing=false;clearInterval(timer);timer=null;if(speech)speech.cancel();control('play','play',finished?'Play again':'Resume demo');el('status').textContent=finished?'Demo complete. Replay to practice.':'Paused. Resume or seek to another point.'}
    function play(){if(current>=DURATION)current=0;playing=true;lastCue=-1;started=performance.now()-current*1000;control('play','pause','Pause');el('status').textContent='Follow the animation and spoken cues.';update(current);clearInterval(timer);timer=setInterval(()=>{update((performance.now()-started)/1000);if(current>=DURATION)pause(true)},80)}
    function seek(t){if(speech)speech.cancel();lastCue=-1;update(t);if(playing)started=performance.now()-current*1000;el('status').textContent=playing?'Follow the animation and spoken cues.':'Seeked. Press Resume to continue.'}
    el('play').onclick=()=>playing?pause():play();el('back').onclick=()=>seek(current-5);el('forward').onclick=()=>seek(current+5);el('seek').oninput=e=>seek(Number(e.target.value));el('replay').onclick=()=>{seek(0);if(!playing)play()};el('voice').onclick=()=>{voice=!voice;control('voice',voice?'voice':'mute',voice?'Mute':'Unmute');el('voice').setAttribute('aria-pressed',String(!voice));if(!voice&&speech)speech.cancel();if(voice&&playing){lastCue=-1;update(current)}};
    window.addEventListener('pagehide',()=>{clearInterval(timer);if(speech)speech.cancel()});document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing)pause()});update(0);
    </script></body></html>""".replace("CONFIG",script,1)
