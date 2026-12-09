"""Five-functions cut: writes compositions/functions.html. usage: python3 build/functions.py build/functions.css"""
import json, os, sys
P = "/home/user/hyperframes-futurejobs/2050-institute"
ST = P + "/blender/out/stills/"
def q(name, key): return json.load(open(ST + name + ".json"))[key]

HELP = open(P + "/build/make.py").read().split('HELPERS = r"""')[1].split('"""')[0]

scenes = []  # (id, start, dur, plate, html, js)
css = []

def wall(name, key, w, h, inner, idn):
    return f'<div class="map" id="{idn}" style="width:{w}px;height:{h}px" data-layout-ignore>{inner}</div>', f'H.map("{idn}", {w}, {h}, {json.dumps(q(name,key))});'

def chap(idn, num, en, ar):
    return f'<div class="chap" id="{idn}"><span class="n">{num}</span><span class="en">{en}</span><span class="ar">{ar}</span></div>'

def line(idn, text, top, size=54, left=150):
    return f'<div class="ln" id="{idn}" style="top:{top}px;left:{left}px;font-size:{size}px">{text}</div>'

# timeline js accumulates
JS = []
def T(s): JS.append(s)

HTML = []
def push(plate, idn, t0, dur, s0=1.0, s1=1.08, ox="50%", oy="50%", scrim=False, close=False):
    HTML.append(f'<div class="scn" id="{idn}" style="transform-origin:{ox} {oy}"><img class="pl" src="../assets/plates/{plate}">' + ('<div class="scrimT"></div>' if scrim else ''))
    T(f'tl.set("#{idn}", {{opacity:0}}, 0); tl.to("#{idn}", {{opacity:1, duration:0.6, ease:"power2.out"}}, {t0}); tl.fromTo("#{idn}", {{scale:{s0}}}, {{scale:{s1}, duration:{dur}, ease:"none"}}, {t0}); tl.to("#{idn}", {{opacity:0, duration:0.5}}, {t0+dur-0.5});')
    if close: HTML.append('</div>')
def end(): HTML.append('</div>')

def show(sel, t, d=0.7, y=24, out=None):
    T(f'tl.fromTo("{sel}", {{opacity:0, y:{y}}}, {{opacity:1, y:0, duration:{d}, ease:"expo.out"}}, {t});')
    if out is not None:
        T(f'tl.to("{sel}", {{opacity:0, duration:0.4, ease:"power2.in"}}, {out});')

# ---------------- S1 floors 0-13
fl = json.load(open(ST + "floors.json"))
push("floors.jpg", "p-floors", 0, 13.4, 1.0, 1.07, "50%", "40%")
HTML.append('<div class="scrimL" id="sc1"></div>')
T('tl.set("#sc1",{opacity:0},0); tl.to("#sc1",{opacity:1,duration:1},0.5); tl.to("#sc1",{opacity:0,duration:0.5},12.9);')
labels = [("f1","01","Future Jobs Gallery","معرض وظائف المستقبل"),("f2","02","Future Jobs Observatory","مرصد وظائف المستقبل"),
          ("f3","03","Human Potential Lab","مختبر الإمكانات البشرية"),("f4","04","Future Capabilities Studio","استوديو قدرات المستقبل"),
          ("f5","05","Future Jobs Sandbox","بيئة تجريب وظائف المستقبل")]
for i,(k,n,en,ar) in enumerate(labels):
    x,y = fl[k][0]
    x2 = 1200
    HTML.append(f'<div class="dot" id="d{k}" style="left:{x-7}px;top:{y-7}px"></div>'
                f'<div class="lead" id="l{k}" style="left:{x+10}px;top:{y}px;width:{x2-x-20}px"></div>'
                f'<div class="fl" id="t{k}" style="left:{x2}px;top:{y-26}px"><span class="n">{n}</span>{en}</div>')
    t = 2.4 + i*0.7
    T(f'tl.fromTo("#d{k}",{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(2)"}},{t});'
      f'tl.fromTo("#l{k}",{{scaleX:0}},{{scaleX:1,duration:0.5,ease:"expo.out"}},{t+0.1});'
      f'tl.fromTo("#t{k}",{{opacity:0,x:-16}},{{opacity:1,x:0,duration:0.6,ease:"expo.out"}},{t+0.25});')
    T(f'tl.to(["#d{k}","#l{k}","#t{k}"],{{opacity:0,duration:0.4}},12.8);')
end()
HTML.append(line("s1a", "Five functions. <b>One continuous loop.</b>", 860, 58))
HTML.append('<div class="sub" id="s1b" style="top:948px;left:150px">The Future Jobs Intelligence Engine connects every floor</div>')
show("#s1a", 8.6, out=12.7); show("#s1b", 9.3, out=12.7)

# ---------------- S2 Observatory 13-28.5
push("obs-wall.jpg", "p-obs", 13, 15.6, 1.0, 1.06, "60%", "45%")
sig = [("Technology","AI agents · robotics · autonomous systems",0.62),("Environment","Extreme heat · water scarcity · adaptation",0.94),
       ("Healthcare","Longevity · preventive health",0.55),("Society","Ageing · isolation · digital inclusion",0.48),
       ("Economy","Emerging industries · new markets",0.4),("Government","Agentic operations · human oversight",0.7),("Culture","Digital heritage · knowledge preservation",0.33)]
rows = "".join(f'<div class="srow" id="sr{i}"><span class="d">{d}</span><span class="s">{s}</span><span class="bar"><i id="sb{i}" style="width:{int(v*100)}%"></i></span></div>' for i,(d,s,v) in enumerate(sig))
inner = (f'<div class="wl"><div class="wh">FUTURE JOBS OBSERVATORY<span>· LIVE SIGNALS · 7 DOMAINS</span></div>{rows}</div>'
         '<div class="wr" id="chain"><div class="ck" id="c1"><em>SIGNAL</em>Increasing extreme heat</div><div class="arr" id="a1"></div>'
         '<div class="ck" id="c2"><em>NATIONAL NEED</em>Climate-resilient, liveable cities</div><div class="arr" id="a2"></div>'
         '<div class="ck gold" id="c3"><em>EMERGING PROFESSIONS</em>Climate Retrofitter<br>Urban Heat Designer<br>Thermal Resilience Specialist</div>'
         '<div class="cat" id="c4">→ UAE Future Professions Catalogue · updated continuously</div></div>')
h, j = wall("obs_wall", "wall", 2000, 840, f'<div class="wall-in obs">{inner}</div>', "w-obs")
HTML.append(h); T(j)
T('tl.set("#w-obs",{opacity:0},0); tl.to("#w-obs",{opacity:1,duration:0.8},13.6); tl.to("#w-obs",{opacity:0,duration:0.5},28.0);')
for i in range(7):
    T(f'tl.fromTo("#sr{i}",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.5,ease:"expo.out"}},{14.4+i*0.35}); tl.fromTo("#sb{i}",{{scaleX:0}},{{scaleX:1,duration:1.2,ease:"expo.out"}},{14.6+i*0.35});')
T('tl.to("#sr1",{backgroundColor:"rgba(230,197,140,0.18)",duration:0.5},19.6);')
for i,t in ((1,20.2),(2,21.6),(3,22.9),(4,24.6)):
    show(f"#c{i}", t, 0.6, 18)
T('tl.fromTo("#a1",{scaleY:0},{scaleY:1,duration:0.5},21.1); tl.fromTo("#a2",{scaleY:0},{scaleY:1,duration:0.5},22.5);')
end()
HTML.append(chap("ch2","01","Future Jobs Observatory","مرصد وظائف المستقبل"))
show("#ch2", 13.6, out=27.9)
HTML.append('<div class="sub low" id="s2a">Discovering what work the future will need</div>'); show("#s2a", 14.2, out=27.9)

# ---------------- S3 Engine 28.5-40.5
push("obs-wall2.jpg", "p-eng", 28.5, 12.4, 1.04, 1.0, "40%", "50%")
cols = [("OCCUPATIONAL INTELLIGENCE","What work will be needed","#609FBD"),("TALENT INTELLIGENCE","What people could become","#E6C58C"),("LEARNING INTELLIGENCE","How they can get there","#6FC3AE")]
cc = "".join(f'<div class="ecol" id="ec{i}" style="border-color:{c}"><em style="color:{c}">{a}</em>{b}</div>' for i,(a,b,c) in enumerate(cols))
inner = (f'<div class="wh" style="position:absolute;left:90px;top:70px">FUTURE JOBS INTELLIGENCE ENGINE<span>· محرك ذكاء وظائف المستقبل</span></div>'
         f'<div class="ecols">{cc}</div><div class="econv" id="econv"></div>'
         '<div class="eout" id="eout"><em>OUTPUT</em>Career recommendations &amp; personalised pathways</div>'
         '<div class="eprof" id="eprof">PROFILE · Climate Retrofitter — capabilities, employers, training, demand horizon, confidence <b>· evolves as evidence arrives</b></div>'
         '<div class="eval" id="eval">AI supports identification · experts &amp; employers validate</div>')
h, j = wall("obs_wall2", "wall", 2000, 840, f'<div class="wall-in">{inner}</div>', "w-eng")
HTML.append(h); T(j)
T('tl.set("#w-eng",{opacity:0},0); tl.to("#w-eng",{opacity:1,duration:0.8},29.0); tl.to("#w-eng",{opacity:0,duration:0.5},40.4);')
for i in range(3): show(f"#ec{i}", 29.8+i*0.9, 0.6, 30)
T('tl.fromTo("#econv",{scaleY:0},{scaleY:1,duration:0.7,ease:"expo.out"},33.2);'); show("#eout", 33.6); show("#eprof", 35.6); show("#eval", 37.6)
end()
HTML.append(chap("ch3","02","Intelligence Engine","محرك الذكاء").replace('class="chap"','class="chap" style="top:960px"')); show("#ch3", 29.0, out=40.3)

# ---------------- S4 Human Potential Lab 40.5-54.5
push("potential-lab.jpg", "p-hpl", 40.5, 14.4, 1.0, 1.14, "55%", "45%", scrim=True)
port = [("Climate Retrofitter","84"),("Thermal Resilience Specialist","76"),("Workplace Redesigner","68"),("Institutional Knowledge Architect","63")]
pr = "".join(f'<div class="prow" id="pr{i}"><span>{a}</span><b>{b}%</b></div>' for i,(a,b) in enumerate(port))
inner = ('<div class="wh" style="position:absolute;left:80px;top:60px">DYNAMIC HUMAN CAPABILITY PROFILE<span>· ILLUSTRATIVE</span></div>'
         '<div class="hp-l" id="hpl"><div class="k">Participant</div><div class="v">Facilities manager · government entity</div>'
         '<div class="k">Experience</div><div class="v">9 years · building operations</div><div class="k">Interests</div><div class="v">Sustainability · problem-solving</div></div>'
         f'<div class="hp-r"><div class="k">POTENTIAL FUTURES · FIT (FICTIONAL SCORES)</div>{pr}</div>'
         '<div class="hp-c" id="hpc">Chosen with a career adviser → Climate Retrofitter</div>')
h, j = wall("potential_lab", "wall", 2000, 786, f'<div class="wall-in">{inner}</div>', "w-hpl")
HTML.append(h); T(j)
T('tl.set("#w-hpl",{opacity:0},0); tl.to("#w-hpl",{opacity:1,duration:0.8},41.2); tl.to("#w-hpl",{opacity:0,duration:0.5},54.4);')
show("#hpl", 42.0, 0.7, 20)
for i in range(4): show(f"#pr{i}", 44.5+i*0.5, 0.5, 16)
T('tl.to("#pr0",{backgroundColor:"rgba(230,197,140,0.25)",duration:0.5},49.8);'); show("#hpc", 50.6)
end()
HTML.append(chap("ch4","03","Human Potential Lab","مختبر الإمكانات البشرية")); show("#ch4", 41.0, out=54.3)
HTML.append(line("s4a","They choose. <b>No one is assigned.</b>", 900, 54)); show("#s4a", 51.6, out=54.3)

# ---------------- S5 Studio 54.5-70.5
push("studio.jpg", "p-std", 54.5, 16.4, 1.0, 1.12, "55%", "45%", scrim=True)
inner = ('<div class="wh" style="position:absolute;left:80px;top:56px">CLIMATE RETROFITTER · PERSONALISED PATHWAYS</div>'
         '<div class="pa" id="pa"><em>PARTICIPANT A · MECHANICAL ENGINEER</em>Climate adaptation<br>Sustainable materials<br>Environmental policy</div>'
         '<div class="pb" id="pb"><em>PARTICIPANT B · FACILITIES MANAGER</em>Energy auditing<br>Building systems<br>Climate risk assessment</div>'
         '<div class="po" id="po">Common outcome · demonstrated professional competencies</div>'
         '<div class="pp" id="pp"><em>PROPOSED PARTNERS · TO BE CONFIRMED</em>Dubai Future Academy · FAHR · Emirates Skills · Universities · Industry</div>')
h, j = wall("studio", "wall", 2000, 756, f'<div class="wall-in">{inner}</div>', "w-std")
HTML.append(h); T(j)
T('tl.set("#w-std",{opacity:0},0); tl.to("#w-std",{opacity:1,duration:0.8},55.2); tl.to("#w-std",{opacity:0,duration:0.5},70.4);')
show("#pa", 56.4); show("#pb", 58.0); show("#po", 60.2); show("#pp", 62.6)
end()
HTML.append(chap("ch5","04","Future Capabilities Studio","استوديو قدرات المستقبل")); show("#ch5", 55.0, out=70.3)
HTML.append(line("s5a","Future Skills Passport", 880, 54)); HTML.append('<div class="sub" id="s5b" style="top:960px;left:150px">Projects · simulations · practical assessments · experience</div>')
show("#s5a", 65.0, out=70.3); show("#s5b", 65.6, out=70.3)

# ---------------- S6 Sandbox room 70.5-80.5
push("sandbox.jpg", "p-sbx", 70.5, 10.4, 1.0, 1.1, "60%", "50%", scrim=True)
inner = ('<div class="wh" style="position:absolute;left:80px;top:60px">FUTURE JOBS SANDBOX · PILOT CHALLENGE</div>'
         '<div class="sx" id="sx1">Cool a neighbourhood for tomorrow\'s heat</div>'
         '<div class="sx2" id="sx2">Host · municipality (proposed) &nbsp;·&nbsp; Team · Climate Retrofitter cohort</div>')
h, j = wall("sandbox", "wall", 2000, 760, f'<div class="wall-in">{inner}</div>', "w-sbx")
HTML.append(h); T(j)
pil = q("sandbox", "pilot")
HTML.append(f'<div class="map" id="m-pil" style="width:400px;height:400px" data-layout-ignore><div class="pil"></div></div>'); T(f'H.map("m-pil",400,400,{json.dumps(pil)});')
T('tl.set("#w-sbx",{opacity:0},0); tl.to("#w-sbx",{opacity:1,duration:0.8},71.0); tl.to("#w-sbx",{opacity:0,duration:0.5},80.4);')
T('tl.set("#m-pil",{opacity:0},0); tl.to("#m-pil",{opacity:1,duration:0.6,repeat:3,yoyo:true},73.4); tl.to("#m-pil",{opacity:0,duration:0.4},80.0);')
show("#sx1", 72.0); show("#sx2", 73.0)
end()
HTML.append(chap("ch6","05","Future Jobs Sandbox","بيئة تجريب وظائف المستقبل")); show("#ch6", 70.9, out=80.3)
HTML.append('<div class="sub low" id="s6a">A real-world pilot space</div>'); show("#s6a", 71.6, out=80.3)

# ---------------- S7 district 80.5-93
push("thermal-before.jpg", "p-tb", 80.5, 5.2, 1.0, 1.05, close=True)
push("thermal-after.jpg", "p-ta", 85.2, 4.4, 1.05, 1.09, close=True)
push("district-after.jpg", "p-da", 89.1, 4.0, 1.0, 1.05, close=True)
HTML.append('<div class="scrimB" id="sc7"></div>'); T('tl.set("#sc7",{opacity:0},0); tl.to("#sc7",{opacity:1,duration:0.6},80.6); tl.to("#sc7",{opacity:0,duration:0.4},92.8);')
HTML.append('<div class="tag" id="tg1">PILOT DISTRICT · SURFACE HEAT · BEFORE</div><div class="tag" id="tg2">AFTER RETROFIT · ILLUSTRATIVE</div>')
show("#tg1", 81.0, out=85.2); show("#tg2", 85.6, out=89.0)
HTML.append(line("q1","Is the person ready?", 760, 64)); HTML.append(line("q2","Is the profession <b>valuable enough to exist?</b>", 850, 64))
show("#q1", 87.2, out=92.7); show("#q2", 89.6, out=92.7)

DUR = 93.0
style = open(sys.argv[1]).read()
html = f'''<template>
  <style>
{style}
  </style>
  <div id="root" data-composition-id="functions" data-start="0" data-duration="{DUR}" data-width="1920" data-height="1080">
    {"".join(HTML)}
  </div>
  <script>
{HELP}
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join("    "+x for x in JS)}
    tl.set({{}}, {{}}, {DUR});
    window.__timelines = window.__timelines || {{}};
    window.__timelines["functions"] = tl;
  </script>
</template>
'''
open(P + "/compositions/functions.html", "w").write(html)
print("ok", len(html))
