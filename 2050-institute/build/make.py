"""Writes every scene of The 2050 Institute (v2) and both root cuts.

The plates come from Blender (blender/), the screen corners from the JSON Blender writes next
to each still. Run:  python3 build/make.py
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STILLS = os.path.join(ROOT, "blender", "out", "stills")
COMP = os.path.join(ROOT, "compositions")
ICONS = json.load(open(os.path.join(HERE, "icons.json")))


def shapes(name):
    for n in (name, name + "_preview"):
        p = os.path.join(STILLS, n + ".json")
        if os.path.exists(p):
            return json.load(open(p))
    raise SystemExit("no shapes for " + name)


def track(shot):
    p = os.environ.get("TRACK") or os.path.join(ROOT, "blender", "out", shot, "track.json")
    d = json.load(open(p))
    n = max(int(k) for k in d)
    out = []
    last = None
    for f in range(1, n + 1):
        e = d.get(str(f), last)
        out.append({"s": e["sign"], "a": e["arch"]})
        last = e
    return out


# ---------------------------------------------------------------- shared script helpers

HELPERS = r"""
      const H = {
        solve(A, b) {
          const n = b.length, M = A.map((r, i) => r.concat([b[i]]));
          for (let c = 0; c < n; c++) {
            let p = c;
            for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
            const tmp = M[c]; M[c] = M[p]; M[p] = tmp;
            for (let r = 0; r < n; r++) {
              if (r === c) continue;
              const f = M[r][c] / M[c][c];
              for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k];
            }
          }
          return M.map((r, i) => r[n] / r[i]);
        },
        m3d(w, h, q) {
          const s = [[0, 0], [w, 0], [w, h], [0, h]], A = [], b = [];
          for (let i = 0; i < 4; i++) {
            const x = s[i][0], y = s[i][1], u = q[i][0], v = q[i][1];
            A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
            A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
          }
          const k = H.solve(A, b);
          return "matrix3d(" + [k[0], k[3], 0, k[6], k[1], k[4], 0, k[7], 0, 0, 1, 0, k[2], k[5], 0, 1].join(",") + ")";
        },
        map(id, w, h, q) { document.getElementById(id).style.transform = H.m3d(w, h, q); },
        centre(q) { return [(q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4, (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4]; },
        GL: "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789/#<>+",
        scramble(text, p, seed) {
          let out = "";
          const n = text.length, k = Math.floor(p * n);
          for (let i = 0; i < n; i++) {
            const c = text[i];
            if (i < k || c === " " || c === "·") { out += c; continue; }
            const r = Math.abs(Math.sin((i + 1) * 12.9898 + seed * 78.233 + Math.floor(p * 28) * 3.17)) * 43758.5453;
            out += H.GL[Math.floor((r - Math.floor(r)) * H.GL.length)];
          }
          return out;
        },
        decipher(tl, sel, t, dur) {
          document.querySelectorAll(sel).forEach((el, j) => {
            const text = el.textContent, o = { p: 0 };
            tl.fromTo(o, { p: 0 }, { p: 1, duration: dur, ease: "none", onUpdate: () => { el.textContent = H.scramble(text, o.p, j + text.length); } }, t);
            tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: 0.12, ease: "none" }, t);
          });
        },
        words(tl, sel, t) {
          tl.fromTo(sel + " .w", { opacity: 0, y: 22, filter: "blur(10px)" },
            { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.65, stagger: 0.07, ease: "power3.out" }, t);
        },
        out(tl, sel, t, d) {
          tl.to(sel, { opacity: 0, y: -12, filter: "blur(8px)", duration: d || 0.4, ease: "power2.in" }, t);
        },
        count(tl, sel, a, b, t, dur, suffix) {
          const el = document.querySelector(sel), o = { v: a };
          tl.fromTo(o, { v: a }, { v: b, duration: dur, ease: "power2.inOut", onUpdate: () => { el.textContent = Math.round(o.v) + (suffix || ""); } }, t);
        },
        draw(tl, sel, t, dur, ease) {
          tl.fromTo(sel, { strokeDashoffset: 100 }, { strokeDashoffset: 0, duration: dur, ease: ease || "power2.inOut", stagger: 0.08 }, t);
        },
      };
"""


def words(text):
    """'The world is <b>changing.</b>' -> spans per word, bold kept."""
    out = []
    bold = False
    for tok in text.replace("<b>", " <b> ").replace("</b>", " </b> ").split():
        if tok == "<b>":
            bold = True
            continue
        if tok == "</b>":
            bold = False
            continue
        out.append(f'<span class="w">{"<b>" + tok + "</b>" if bold else tok}</span>')
    return " ".join(out)


def corners():
    return '<i class="cn tl"></i><i class="cn tr"></i><i class="cn bl"></i><i class="cn br"></i>'


def write_scene(cid, css, html, js, variables=None, tl_vars=""):
    head = ""
    if variables is not None:
        head = "<html data-composition-variables='" + json.dumps(variables, ensure_ascii=False) + "'>\n<body>\n"
    doc = (
        head
        + "<template>\n  <style>\n"
        + css.strip()
        + "\n  </style>\n"
        + f'  <div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">\n'
        + html.strip()
        + "\n  </div>\n  <script>\n    (function () {\n"
        + HELPERS
        + tl_vars
        + "      const tl = gsap.timeline({ paused: true });\n"
        + js.rstrip()
        + f'\n      window.__timelines["{cid}"] = tl;\n    }})();\n  </script>\n</template>\n'
        + ("</body>\n</html>\n" if variables is not None else "")
    )
    open(os.path.join(COMP, cid + ".html"), "w").write(doc)


TY_CSS = """
    .ty { position: absolute; color: #f4fbf9; text-shadow: 0 2px 22px rgba(0, 0, 0, 0.55); }
    .ty::before { content: ""; display: block; width: 64px; height: 3px; background: var(--hud-gold); margin-bottom: 22px; }
"""

WALL_CSS = """
    .wall { width: 2000px; height: 840px; }
    .wall-in { position: absolute; left: 0; top: 0; width: 2000px; height: 840px; color: #e8faf6; overflow: hidden;
      background-color: #03100f;
      background-image: radial-gradient(ellipse at 50% 40%, rgba(143, 232, 216, 0.10), rgba(0, 0, 0, 0) 70%),
        linear-gradient(rgba(143, 232, 216, 0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(143, 232, 216, 0.06) 1px, transparent 1px);
      background-size: 100% 100%, 50px 50px, 50px 50px; }
    .wall-in .hd { position: absolute; left: 70px; top: 50px; font-family: "Plex Mono", monospace; font-size: 34px; letter-spacing: 0.2em; color: var(--hud); }
    .wall-in .hda { position: absolute; right: 70px; top: 40px; font-family: "Plex Arabic", sans-serif; font-size: 40px; font-weight: 600; color: var(--hud); direction: rtl; }
"""

CHAPTER_CSS = """
    .chap { position: absolute; right: 200px; top: 96px; font-family: "Plex Mono", monospace; font-size: 28px; font-weight: 500;
      letter-spacing: 0.22em; text-transform: uppercase; color: rgba(251, 246, 236, 0.85); white-space: nowrap; }
    .chap b { color: var(--hud-gold); font-weight: 500; }
"""


def chapter(cid, num, name):
    return f'<div id="{cid}-chap" class="chap"><b>{num}</b> — {name}</div>'


def chapter_js(cid, t_in=0.4, t_out=None):
    js = f'      tl.fromTo("#{cid}-chap", {{ opacity: 0, x: 20 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, {t_in});\n'
    if t_out:
        js += f'      tl.to("#{cid}-chap", {{ opacity: 0, duration: 0.4, ease: "power2.in" }}, {t_out});\n'
    return js


# ---------------------------------------------------------------- 01 arrival (0-12 s)


def arrival():
    tr = track("open_day")
    ax, ay = tr[-1]["a"]
    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #0d1a1b; }
    #ar-cam { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    #ar-vid, #ar-last { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }
    #ar-sign { width: 1260px; height: 100px; }
    #ar-sign-in { width: 1260px; height: 100px; display: flex; align-items: center; justify-content: center; gap: 40px; white-space: nowrap; opacity: 0; }
    #ar-sign .en { font-weight: 500; font-size: 50px; letter-spacing: 0.3em; color: #effffc;
      text-shadow: 0 0 14px rgba(143, 232, 216, 0.95), 0 0 36px rgba(143, 232, 216, 0.55); }
    #ar-sign .ar { font-weight: 700; font-size: 60px; color: #effffc; text-shadow: 0 0 14px rgba(143, 232, 216, 0.95), 0 0 36px rgba(143, 232, 216, 0.55); }
    #ar-sign .bar { width: 4px; height: 64px; background: var(--hud-gold); box-shadow: 0 0 12px var(--hud-gold); }
    #ar-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(180deg, rgba(4, 10, 12, 0.6) 0%, rgba(4, 10, 12, 0) 24%, rgba(4, 10, 12, 0) 46%, rgba(4, 10, 12, 0.78) 100%); }
    #ar-flash { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0;
      background: radial-gradient(circle at 50% 52%, #fffaf0 0%, #ffeccb 40%, #f6d6a2 100%); }
    #ar-l1 { left: 200px; top: 800px; }
    #ar-l2 { left: 200px; top: 760px; }
    #ar-l3 { left: 200px; top: 836px; }
    #ar-l4 { left: 200px; top: 760px; font-size: 72px; }
    #ar-lbl { left: 200px; top: 96px; color: rgba(251, 246, 236, 0.85); }
""" + CHAPTER_CSS
    html = f"""
    <div id="ar-cam">
      <video id="ar-vid" class="clip" src="assets/footage/arrival.mp4" muted playsinline data-start="0" data-duration="10.5" data-track-index="0"></video>
      <img id="ar-last" class="clip" src="assets/plates/arrival-last.jpg" alt="" data-start="10.45" data-duration="1.55" data-track-index="1" />
      <div id="ar-sign" class="map" data-layout-ignore><div id="ar-sign-in"><span class="ar">معهد 2050</span><span class="bar"></span><span class="en">THE 2050 INSTITUTE</span></div></div>
    </div>
    <div id="ar-scrim"></div>
    <div id="ar-lbl" class="lbl">The 2050 Institute · concept visualisation</div>
    {chapter("ar", "01", "Arrival")}
    <div id="ar-l1" class="cine">{words("The world is <b>changing.</b>")}</div>
    <div id="ar-l2" class="cine">{words("New professions are <b>emerging,</b>")}</div>
    <div id="ar-l3" class="cine">{words("and the capabilities we need are <b>evolving.</b>")}</div>
    <div id="ar-l4" class="cine">{words("What if you could discover your future<br>")}</div>
    <div id="ar-flash"></div>
"""
    # the 4th title needs a line break inside the spans: build by hand
    html = html.replace(
        f'<div id="ar-l4" class="cine">{words("What if you could discover your future<br>")}</div>',
        '<div id="ar-l4" class="cine">' + words("What if you could discover your future") + "<br>" + words("<b>before it arrives?</b>") + "</div>",
    )
    js = f"""
      const TR = {json.dumps(tr, separators=(",", ":"))};
      function quadAt(t) {{
        const f = Math.min(TR.length - 1, Math.max(0, t * 24)), i = Math.floor(f), j = Math.min(TR.length - 1, i + 1), u = f - i;
        return TR[i].s.map((p, k) => [p[0] + (TR[j].s[k][0] - p[0]) * u, p[1] + (TR[j].s[k][1] - p[1]) * u]);
      }}
      H.map("ar-sign", 1260, 100, quadAt(0));
      const trk = {{ t: 0 }};
      tl.fromTo(trk, {{ t: 0 }}, {{ t: 12, duration: 12, ease: "none", onUpdate: () => H.map("ar-sign", 1260, 100, quadAt(trk.t)) }}, 0);
      // the sign wakes as we approach
      tl.fromTo("#ar-sign-in", {{ opacity: 0 }}, {{ opacity: 0.55, duration: 0.06, ease: "none" }}, 2.1);
      tl.to("#ar-sign-in", {{ opacity: 0.12, duration: 0.08, ease: "none" }}, 2.2);
      tl.to("#ar-sign-in", {{ opacity: 1, duration: 0.35, ease: "power2.out" }}, 2.34);
      // labels
      tl.fromTo("#ar-lbl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.7, ease: "power3.out" }}, 0.5);
{chapter_js("ar", 0.7)}
      tl.to(["#ar-lbl", "#ar-chap"], {{ opacity: 0, duration: 0.4, ease: "power2.in" }}, 9.9);
      // titles, on the narration
      H.words(tl, "#ar-l1", 1.2);
      H.out(tl, "#ar-l1", 2.75);
      H.words(tl, "#ar-l2", 3.05);
      H.words(tl, "#ar-l3", 4.95);
      H.out(tl, ["#ar-l2", "#ar-l3"], 7.15);
      H.words(tl, "#ar-l4", 7.45);
      H.out(tl, "#ar-l4", 10.3, 0.3);
      // through the door
      tl.fromTo("#ar-cam", {{ scale: 1 }}, {{ scale: 6, duration: 1.75, ease: "power3.in", transformOrigin: "{ax:.1f}px {ay:.1f}px" }}, 10.25);
      tl.fromTo("#ar-flash", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.7, ease: "power2.in" }}, 11.3);
"""
    write_scene("arrival", css, html, js)


# ---------------------------------------------------------------- screens for the gallery

SCREEN_CSS = """
    .gs { width: 460px; height: 800px; }
    .gs-in { position: absolute; left: 0; top: 0; width: 460px; height: 800px; padding: 44px 36px; color: #effaf7; opacity: 0;
      background: radial-gradient(120% 80% at 30% 20%, #1d4a48 0%, #0c2425 55%, #061415 100%); }
    .gs-in .top { font-family: "Plex Mono", monospace; font-size: 22px; letter-spacing: 0.2em; color: var(--hud); margin-bottom: 84px; }
    .gs-in .ico { display: block; width: 150px; height: 150px; fill: none; stroke: var(--hud); stroke-width: 4; stroke-linecap: round; stroke-linejoin: round; margin: 0 0 40px -8px; }
    .gs-in .en { font-size: 46px; font-weight: 500; line-height: 1.1; margin-bottom: 18px; }
    .gs-in .arx { font-family: "Plex Arabic", sans-serif; direction: rtl; font-size: 40px; font-weight: 600; color: var(--hud); line-height: 1.4; margin-bottom: 26px; }
    .gs-in .d { font-size: 28px; font-weight: 300; line-height: 1.3; color: rgba(239, 250, 247, 0.82); }
    .gs-in .bar { position: absolute; left: 36px; right: 36px; bottom: 44px; height: 3px; background: var(--hud-line); }
    .gs-in .bar i { display: block; height: 3px; width: 100%; background: var(--hud); transform-origin: 0 0; }
    .gs-in.gold .top, .gs-in.gold .arx { color: var(--hud-gold); }
    .gs-in.gold .ico { stroke: var(--hud-gold); }
    .gs-in .newb { position: absolute; left: 36px; top: 36px; padding: 6px 14px; background: var(--hud-gold); color: #1a1406;
      font-family: "Plex Mono", monospace; font-size: 28px; font-weight: 500; letter-spacing: 0.16em; opacity: 0; }
"""


def screen_html(sid, k, role, total=10, gold=False):
    return (
        f'<div id="{sid}" class="map gs" data-layout-ignore><div id="{sid}-in" class="gs-in{" gold" if gold else ""}">'
        f'<div class="top">PROFILE {k:02d} / {total}</div>{role["icon"]}'
        f'<div class="en">{role["en"]}</div><div class="arx">{role["ar"]}</div><div class="d">{role.get("desc", "")}</div>'
        f'<div class="bar"><i></i></div></div></div>'
    )


GALLERY_ORDER = ["Climate Retrofitter", "Care Technologist", "AI Manager", "Electronic Auditor", "Workplace Redesigner",
                 "Longevity Coach", "Connection Worker", "Urban Heat Designer", "Institutional Knowledge Architect",
                 "Human Experience Guardian"]


def roles():
    by = {r["en"]: r for r in ICONS["gallery"]}
    return [by[n] for n in GALLERY_ORDER]


# ---------------------------------------------------------------- 02 gallery (12-27 s)


def gallery():
    sh = shapes("gallery")
    R = roles()
    screens = "\n".join("      " + screen_html(f"gs{k}", k + 1, R[k], gold=(k == 0)) for k in range(10))
    q0 = sh["s0"]
    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #f3e6d0; }
    #ga-plate { transform-origin: 0 0; }
    #ga-dim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #05100f; opacity: 0; }
    #ga-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(90deg, rgba(10, 8, 4, 0.62) 0%, rgba(10, 8, 4, 0.3) 38%, rgba(10, 8, 4, 0) 60%),
                  linear-gradient(0deg, rgba(10, 8, 4, 0.5) 0%, rgba(10, 8, 4, 0) 40%),
                  linear-gradient(180deg, rgba(10, 8, 4, 0.55) 0%, rgba(10, 8, 4, 0) 18%); }
    #ga-flash { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #fff6e6; }
    #ga-wash { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; opacity: 0; }
    #ga-t1 { left: 200px; top: 640px; font-size: 72px; }
    .ga-li { position: absolute; left: 200px; font-size: 36px; font-weight: 300; color: #fbf6ec; display: flex; gap: 22px; align-items: baseline;
      text-shadow: 0 2px 18px rgba(0, 0, 0, 0.5); white-space: nowrap; }
    .ga-li span { font-family: "Plex Mono", monospace; font-size: 28px; color: var(--hud-gold); letter-spacing: 0.1em; }
    #ga-li1, #ga-li2, #ga-li3 { top: 770px; font-size: 44px; }
    #ga-lbl { left: 200px; top: 96px; color: rgba(251, 246, 236, 0.9); }
    .ga-call { position: absolute; font-size: 34px; font-weight: 500; color: #fbf6ec; white-space: nowrap; opacity: 0;
      padding: 10px 20px; background: rgba(7, 24, 26, 0.72); border-left: 4px solid var(--hud); }
    .ga-call.g { border-left-color: var(--hud-gold); }
    .ga-call small { display: block; font-family: "Plex Arabic", sans-serif; font-size: 28px; font-weight: 600; color: var(--hud); }
    .ga-call.g small { color: var(--hud-gold); }
    .brk { position: absolute; border: 0 solid var(--hud); width: 40px; height: 40px; opacity: 0; }
""" + SCREEN_CSS + CHAPTER_CSS
    # brackets around the two highlighted screens
    def bbox(q, pad=18):
        xs = [p[0] for p in q]
        ys = [p[1] for p in q]
        return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad

    def brackets(prefix, q, color):
        x0, y0, x1, y1 = bbox(q)
        s = f"border-color:{color};"
        return (
            f'<i id="{prefix}a" class="brk" style="{s}left:{x0:.0f}px;top:{y0:.0f}px;border-left-width:4px;border-top-width:4px"></i>'
            f'<i id="{prefix}b" class="brk" style="{s}left:{x1 - 40:.0f}px;top:{y0:.0f}px;border-right-width:4px;border-top-width:4px"></i>'
            f'<i id="{prefix}c" class="brk" style="{s}left:{x0:.0f}px;top:{y1 - 40:.0f}px;border-left-width:4px;border-bottom-width:4px"></i>'
            f'<i id="{prefix}d" class="brk" style="{s}left:{x1 - 40:.0f}px;top:{y1 - 40:.0f}px;border-right-width:4px;border-bottom-width:4px"></i>'
        )

    b0 = bbox(sh["s0"])
    b1 = bbox(sh["s1"])
    html = f"""
    <div id="ga-plate" class="plate">
      <img class="bg" src="assets/plates/gallery.jpg" alt="" />
      <div id="ga-dim"></div>
{screens}
      {brackets("gb0", sh["s0"], "var(--hud-gold)")}
      {brackets("gb1", sh["s1"], "var(--hud)")}
    </div>
    <div id="ga-scrim"></div>
    <div id="ga-call0" class="ga-call g" style="left:{max(b0[0] - 120, 200):.0f}px;top:{b0[3] + 22:.0f}px">Climate Retrofitter<small>أخصائي التحديث المناخي</small></div>
    <div id="ga-call1" class="ga-call" style="left:{b1[0] - 60:.0f}px;top:{b1[3] + 22:.0f}px">Care Technologist<small>تقني الرعاية</small></div>
    <div id="ga-lbl" class="lbl">Future Jobs Gallery · معرض وظائف المستقبل</div>
    {chapter("ga", "02", "Gallery")}
    <div id="ga-t1" class="cine">{words("Welcome to <b>the 2050 Institute.</b>")}</div>
    <div id="ga-li1" class="ga-li">Explore tomorrow’s professions.</div>
    <div id="ga-li2" class="ga-li">Discover your potential.</div>
    <div id="ga-li3" class="ga-li">Build your own pathway into the future.</div>
    <div id="ga-wash"></div>
    <div id="ga-flash"></div>
"""
    c0 = [(q0[0][0] + q0[2][0]) / 2, (q0[0][1] + q0[2][1]) / 2]
    js = f"""
      const SH = {json.dumps(sh)};
      for (let k = 0; k < 10; k++) H.map("gs" + k, 460, 800, SH["s" + k]);
      // out of the light of the doorway
      tl.fromTo("#ga-flash", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.9, ease: "power2.out" }}, 0);
      // a slow dolly down the gallery
      tl.fromTo("#ga-plate", {{ scale: 1 }}, {{ scale: 1.07, duration: 13.6, ease: "none", transformOrigin: "980px 560px" }}, 0);
      // the screens power on, near to far
      for (let k = 0; k < 10; k++) {{
        const t = 0.5 + k * 0.32;
        tl.fromTo("#gs" + k + "-in", {{ opacity: 0, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 0.5, ease: "power2.out" }}, t);
        tl.fromTo("#gs" + k + "-in .bar i", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 2.2, ease: "power1.inOut" }}, t + 0.3);
      }}
      tl.fromTo("#ga-lbl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, 0.6);
{chapter_js("ga", 0.8)}
      // welcome, on the narration
      H.words(tl, "#ga-t1", 1.0);
      tl.fromTo("#ga-li1", {{ opacity: 0, y: 18, filter: "blur(8px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: "power3.out" }}, 4.1);
      tl.to("#ga-li1", {{ opacity: 0, filter: "blur(8px)", duration: 0.35, ease: "power2.in" }}, 6.45);
      tl.fromTo("#ga-li2", {{ opacity: 0, y: 18, filter: "blur(8px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: "power3.out" }}, 6.8);
      tl.to("#ga-li2", {{ opacity: 0, filter: "blur(8px)", duration: 0.3, ease: "power2.in" }}, 8.1);
      tl.fromTo("#ga-li3", {{ opacity: 0, y: 18, filter: "blur(8px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: "power3.out" }}, 8.4);
      H.out(tl, ["#ga-t1", "#ga-li3", "#ga-lbl"], 10.5, 0.45);
      // two of the professions step forward
      tl.to("#ga-dim", {{ opacity: 0.5, duration: 0.8, ease: "power2.inOut" }}, 10.8);
      tl.to(["#gs2-in", "#gs3-in", "#gs4-in", "#gs5-in", "#gs6-in", "#gs7-in", "#gs8-in", "#gs9-in"], {{ opacity: 0.35, duration: 0.8, ease: "power2.inOut" }}, 10.8);
      tl.fromTo("#ga-scrim", {{ opacity: 1 }}, {{ opacity: 0.4, duration: 0.8, ease: "power2.inOut" }}, 10.8);
      tl.fromTo(["#gb0a", "#gb0b", "#gb0c", "#gb0d"], {{ opacity: 0, scale: 1.6 }}, {{ opacity: 1, scale: 1, duration: 0.45, stagger: 0.05, ease: "expo.out" }}, 11.1);
      tl.fromTo(["#gb1a", "#gb1b", "#gb1c", "#gb1d"], {{ opacity: 0, scale: 1.6 }}, {{ opacity: 1, scale: 1, duration: 0.45, stagger: 0.05, ease: "expo.out" }}, 11.5);
      tl.fromTo("#ga-call0", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, 11.3);
      tl.fromTo("#ga-call1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, 11.7);
      tl.to(["#ga-call0", "#ga-call1", "#ga-chap"], {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, 13.5);
      // into the screen
      tl.to("#ga-plate", {{ scale: 9, duration: 1.4, ease: "power3.in", transformOrigin: "{c0[0]:.1f}px {c0[1]:.1f}px" }}, 13.6);
      tl.fromTo("#ga-wash", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.in" }}, 14.5);
"""
    write_scene("gallery", css, html, js)


# ---------------------------------------------------------------- 03 intelligence (27-43 s)


def intel():
    sh = shapes("observatory")
    wall = sh["wall"]
    cw = H_centre = [(wall[0][0] + wall[2][0]) / 2, (wall[0][1] + wall[2][1]) / 2]
    signals = [("Environment", "Extreme heat · water scarcity"), ("Technology", "AI agents · autonomous systems"),
               ("Health", "Longevity · prevention"), ("Society", "Ageing · social isolation")]
    jobs = ["Climate Retrofitter", "Urban Heat Designer", "Care Technologist", "Longevity Coach"]
    sig_html = ""
    for i, (a, b) in enumerate(signals):
        y = 150 + i * 165
        spark = " ".join(f"{20 + k * 22},{60 - 26 * abs(((k * 7 + i * 3) % 11) / 5.5 - 1) - (k * 1.6 if i % 2 == 0 else k * 0.8):.1f}" for k in range(17))
        sig_html += (f'<div class="sig" id="in-sig{i}" style="top:{y}px"><div class="h">{a}</div><div class="s">{b}</div>'
                     f'<svg width="400" height="70" viewBox="0 0 400 70"><polyline points="{spark}" pathLength="100" /></svg></div>')
    job_html = ""
    for i, j in enumerate(jobs):
        y = 170 + i * 165
        job_html += f'<div class="job" id="in-job{i}" style="top:{y}px"><i></i>{j}</div>'
    links = ""
    for i in range(4):
        y = 150 + i * 165 + 70
        links += f'<path class="lk" d="M 540 {y} C 760 {y}, 760 470, 870 470" pathLength="100" />'
        y2 = 170 + i * 165 + 34
        links += f'<path class="lk" d="M 1130 470 C 1240 470, 1240 {y2}, 1420 {y2}" pathLength="100" />'
    caps = ["Thermal diagnostics", "Climate risk modelling", "Low-carbon materials", "Community engagement"]
    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #041012; }
    #in-plate { transform-origin: 0 0; }
    #in-wall { width: 2000px; height: 840px; }
    #in-wall-in { position: absolute; left: 0; top: 0; width: 2000px; height: 840px; background: #03100f; color: #e8faf6; opacity: 0;
      background-image: linear-gradient(rgba(143, 232, 216, 0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(143, 232, 216, 0.06) 1px, transparent 1px);
      background-size: 50px 50px; }
    #in-wall-in .hd { position: absolute; left: 60px; top: 44px; font-family: "Plex Mono", monospace; font-size: 34px; letter-spacing: 0.22em; color: var(--hud); }
    #in-wall-in .hda { position: absolute; right: 60px; top: 34px; font-family: "Plex Arabic", sans-serif; font-size: 40px; font-weight: 600; color: var(--hud); direction: rtl; }
    #in-live { position: absolute; left: 860px; top: 50px; font-family: "Plex Mono", monospace; font-size: 24px; letter-spacing: 0.18em; color: var(--hud-gold); }
    .sig { position: absolute; left: 60px; width: 480px; height: 140px; border: 1px solid var(--hud-line); background: rgba(10, 40, 40, 0.55); padding: 14px 20px; opacity: 0; }
    .sig .h { font-size: 34px; font-weight: 500; }
    .sig .s { font-size: 24px; color: rgba(232, 250, 246, 0.7); }
    .sig svg { position: absolute; left: 40px; bottom: 4px; }
    .sig polyline { fill: none; stroke: var(--hud-gold); stroke-width: 3; stroke-dasharray: 100; stroke-dashoffset: 100; }
    .job { position: absolute; left: 1420px; width: 520px; height: 68px; display: flex; align-items: center; gap: 18px; font-size: 34px; font-weight: 500;
      border: 1px solid var(--hud-line); background: rgba(10, 40, 40, 0.55); padding: 0 22px; opacity: 0; }
    .job i { width: 14px; height: 14px; background: var(--hud); display: block; }
    #in-links { position: absolute; left: 0; top: 0; }
    .lk { fill: none; stroke: var(--hud); stroke-width: 3; stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0.8; }
    #in-eng { position: absolute; left: 870px; top: 340px; width: 260px; height: 260px; }
    #in-eng svg { position: absolute; left: 0; top: 0; }
    #in-eng .r { fill: none; stroke: var(--hud); stroke-width: 3; }
    #in-eng-l { position: absolute; left: 700px; top: 640px; width: 600px; text-align: center; font-size: 30px; font-weight: 500; opacity: 0; }
    #in-eng-l small { display: block; font-family: "Plex Arabic", sans-serif; font-size: 28px; color: var(--hud); }
    #in-vig { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: radial-gradient(ellipse at 50% 45%, rgba(0, 0, 0, 0) 55%, rgba(0, 0, 0, 0.55) 100%); }
    #in-hud { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; }
    #in-hud img.bg { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    #in-hud-plate { transform-origin: 0 0; }
    #in-vig2 { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: radial-gradient(ellipse at 50% 45%, rgba(0, 0, 0, 0) 55%, rgba(0, 0, 0, 0.5) 100%); }
    #in-helix { position: absolute; left: 300px; top: 190px; }
    #in-helix .st { fill: none; stroke-width: 4; }
    #in-helix .rg { stroke-width: 5; stroke-linecap: round; }
    #in-hd { left: 70px; top: 46px; font-size: 64px; text-shadow: none; }
    #in-hd2 { left: 70px; top: 136px; font-size: 32px; font-weight: 400; color: var(--hud); text-shadow: none; opacity: 0; }
    .cap { position: absolute; font-size: 40px; font-weight: 500; color: #effaf7; white-space: nowrap; padding: 8px 18px;
      background: rgba(7, 24, 26, 0.8); border: 1px solid var(--hud-line); opacity: 0; }
    .cap em { font-style: normal; font-family: "Plex Mono", monospace; font-size: 26px; color: var(--hud-gold); margin-left: 14px; letter-spacing: 0.14em; opacity: 0; }
    #in-stamp { position: absolute; left: 1150px; top: 730px; display: flex; align-items: center; gap: 18px; padding: 14px 28px;
      border: 2px solid var(--hud-gold); color: var(--hud-gold); font-size: 40px; font-weight: 500; background: rgba(20, 16, 6, 0.6); opacity: 0; }
    #in-stamp svg { stroke: var(--hud-gold); fill: none; stroke-width: 4; }
    #in-sent { position: absolute; left: 70px; top: 750px; font-family: "Plex Mono", monospace; font-size: 30px; letter-spacing: 0.16em; color: var(--hud); opacity: 0; }
    #in-wash { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; }
    #in-lbl { left: 200px; top: 96px; color: rgba(251, 246, 236, 0.9); }
""" + WALL_CSS + CHAPTER_CSS
    rings = ('<svg width="260" height="260" viewBox="0 0 260 260">'
             '<circle id="in-r1" class="r" cx="130" cy="130" r="120" stroke-dasharray="40 14" />'
             '<circle id="in-r2" class="r" cx="130" cy="130" r="92" stroke-dasharray="8 10" style="stroke:var(--hud-gold)" />'
             '<circle id="in-r3" class="r" cx="130" cy="130" r="62" stroke-dasharray="60 20" />'
             '<circle cx="130" cy="130" r="22" style="fill:var(--hud)" /></svg>')
    cap_pos = [(110, 250), (640, 630), (1240, 220), (1430, 610)]
    caps_html = "".join(
        f'<div class="cap" id="in-cap{i}" style="left:{x}px;top:{y}px">{c}<em>{"NEW SIGNAL" if i == 1 else ""}</em></div>'
        for i, (c, (x, y)) in enumerate(zip(caps, cap_pos)))
    html = f"""
    <div id="in-plate" class="plate">
      <img class="bg" src="assets/plates/observatory.jpg" alt="" />
      <div id="in-wall" class="map" data-layout-ignore><div id="in-wall-in">
        <div class="hd">FUTURE JOBS OBSERVATORY</div><div class="hda">مرصد وظائف المستقبل</div>
        <div id="in-live">● LIVE · SIGNALS UPDATING</div>
        <svg id="in-links" width="2000" height="840" viewBox="0 0 2000 840">{links}</svg>
        {sig_html}
        <div id="in-eng">{rings}</div>
        <div id="in-eng-l">Future Jobs Intelligence Engine<small>محرك ذكاء وظائف المستقبل</small></div>
        {job_html}
      </div></div>
    </div>
    <div id="in-vig"></div>
    <div id="in-hud">
     <div id="in-hud-plate" class="plate">
      <img class="bg" src="assets/plates/obs-wall2.jpg" alt="" />
      <div id="in-wall2" class="map wall" data-layout-ignore><div class="wall-in">
      <svg id="in-helix" width="1400" height="520" viewBox="0 0 1400 520"><g id="in-hx"></g></svg>
      <div id="in-hd" class="cine">{words("Climate Retrofitter <b>· capability profile</b>")}</div>
      <div id="in-hd2" class="cine mono">PROFILE UPDATED WITH NEW SIGNALS</div>
      {caps_html}
      <div id="in-stamp"><svg width="40" height="40" viewBox="0 0 40 40"><path d="M6 21 L16 31 L34 9" /></svg>Validated by experts and employers</div>
      <div id="in-sent">UPDATE SENT TO THE FUTURE JOBS GALLERY  →</div>
      </div></div>
     </div>
     <div id="in-vig2"></div>
    </div>
    <div id="in-lbl" class="lbl">Living intelligence · research, foresight, AI</div>
    {chapter("in", "03", "Intelligence")}
    <div id="in-wash"></div>
"""
    js = f"""
      H.map("in-wall", 2000, 840, {json.dumps(wall)});
      tl.fromTo("#in-wash", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.8, ease: "power2.out" }}, 0);
      tl.fromTo("#in-plate", {{ scale: 1 }}, {{ scale: 1.1, duration: 8.2, ease: "power1.inOut", transformOrigin: "{cw[0]:.1f}px {cw[1]:.1f}px" }}, 0);
      tl.fromTo("#in-lbl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, 0.6);
{chapter_js("in", 0.8)}
      // the wall comes alive
      tl.fromTo("#in-wall-in", {{ opacity: 0, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 0.8, ease: "power2.out" }}, 0.4);
      H.decipher(tl, "#in-wall-in .hd", 0.9, 0.9);
      tl.fromTo("#in-live", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 1.2);
      tl.to("#in-live", {{ opacity: 0.4, duration: 0.5, repeat: 13, yoyo: true, ease: "sine.inOut" }}, 1.5);
      for (let i = 0; i < 4; i++) {{
        tl.fromTo("#in-sig" + i, {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }}, 1.5 + i * 0.45);
        H.draw(tl, "#in-sig" + i + " polyline", 1.8 + i * 0.45, 1.2);
      }}
      tl.fromTo("#in-eng", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.7, ease: "expo.out" }}, 3.9);
      tl.fromTo("#in-eng-l", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, 4.3);
      tl.fromTo("#in-r1", {{ rotation: 0 }}, {{ rotation: 300, duration: 12, ease: "none", svgOrigin: "130 130" }}, 3.9);
      tl.fromTo("#in-r2", {{ rotation: 0 }}, {{ rotation: -420, duration: 12, ease: "none", svgOrigin: "130 130" }}, 3.9);
      tl.fromTo("#in-r3", {{ rotation: 0 }}, {{ rotation: 520, duration: 12, ease: "none", svgOrigin: "130 130" }}, 3.9);
      H.draw(tl, "#in-links .lk", 4.8, 1.4);
      for (let i = 0; i < 4; i++) tl.fromTo("#in-job" + i, {{ opacity: 0, x: 40 }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }}, 5.6 + i * 0.35);
      // into the data: the capability helix
      tl.to("#in-plate", {{ scale: 3.2, duration: 0.9, ease: "power3.in", transformOrigin: "{cw[0]:.1f}px {cw[1]:.1f}px" }}, 8.2);
      tl.to(["#in-lbl", "#in-chap"], {{ opacity: 0, duration: 0.3 }}, 8.2);
      H.map("in-wall2", 2000, 840, {json.dumps(shapes("obs_wall2")["wall"])});
      tl.fromTo("#in-hud", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 8.75);
      tl.fromTo("#in-hud-plate", {{ scale: 1.0 }}, {{ scale: 1.08, duration: 7.2, ease: "power1.inOut", transformOrigin: "960px 470px" }}, 8.75);
      // helix: two strands with 27 rungs, turned by a tweened phase
      const NS = "http://www.w3.org/2000/svg", G = document.getElementById("in-hx"), N = 27, W = 1400, CY = 260, A = 170;
      const s1 = document.createElementNS(NS, "path"), s2 = document.createElementNS(NS, "path");
      s1.setAttribute("class", "st"); s2.setAttribute("class", "st");
      s1.setAttribute("stroke", "#8fe8d8"); s2.setAttribute("stroke", "#e6c58c");
      const rungs = [];
      for (let i = 0; i < N; i++) {{
        const l = document.createElementNS(NS, "line");
        l.setAttribute("class", "rg");
        G.appendChild(l);
        rungs.push(l);
      }}
      G.appendChild(s1); G.appendChild(s2);
      const GOLD = [4, 9, 15, 20];
      const st = {{ ph: 0, grow: 0, gold: 0 }};
      function helix() {{
        let d1 = "", d2 = "";
        const span = st.grow * W;
        for (let x = 0; x <= span; x += 10) {{
          const a = x / 70 + st.ph;
          d1 += (x ? "L" : "M") + x + " " + (CY + A * Math.sin(a)).toFixed(1);
          d2 += (x ? "L" : "M") + x + " " + (CY - A * Math.sin(a)).toFixed(1);
        }}
        s1.setAttribute("d", d1 || "M0 0"); s2.setAttribute("d", d2 || "M0 0");
        rungs.forEach((l, i) => {{
          const x = 26 + i * (W - 52) / (N - 1), a = x / 70 + st.ph, depth = 0.35 + 0.65 * (0.5 + 0.5 * Math.cos(a));
          l.setAttribute("x1", x); l.setAttribute("x2", x);
          l.setAttribute("y1", (CY + A * Math.sin(a)).toFixed(1)); l.setAttribute("y2", (CY - A * Math.sin(a)).toFixed(1));
          const on = x <= span ? 1 : 0, isGold = GOLD.includes(i) && st.gold > 0.5;
          l.setAttribute("stroke", isGold ? "#e6c58c" : "#8fe8d8");
          l.setAttribute("opacity", (on * depth).toFixed(2));
        }});
      }}
      helix();
      tl.fromTo(st, {{ ph: 0 }}, {{ ph: 6.5, duration: 7.4, ease: "none", onUpdate: helix }}, 8.6);
      tl.fromTo(st, {{ grow: 0 }}, {{ grow: 1, duration: 1.6, ease: "power2.out", onUpdate: helix }}, 8.75);
      tl.fromTo(st, {{ gold: 0 }}, {{ gold: 1, duration: 0.1, ease: "none", onUpdate: helix }}, 10.7);
      H.words(tl, "#in-hd", 8.9);
      for (let i = 0; i < 4; i++) tl.fromTo("#in-cap" + i, {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 9.4 + i * 0.3);
      tl.fromTo("#in-hd2", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 10.6);
      H.decipher(tl, "#in-hd2", 10.6, 0.8);
      tl.fromTo("#in-cap1", {{ borderColor: "rgba(143,232,216,0.4)" }}, {{ borderColor: "#e6c58c", duration: 0.4 }}, 10.8);
      tl.fromTo("#in-cap1 em", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 10.9);
      tl.fromTo("#in-stamp", {{ opacity: 0, scale: 1.3 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "expo.out" }}, 13.2);
      tl.fromTo("#in-sent", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "power3.out" }}, 13.5);
      tl.to("#in-hud", {{ opacity: 0, duration: 0.45, ease: "power2.in" }}, 15.5);
"""
    write_scene("intel", css, html, js)


# ---------------------------------------------------------------- 04 choose (43-50 s)


def choose():
    sh = shapes("portals")
    warm, teal = sh["warm"], sh["teal"]

    def poly(pts):
        return "polygon(" + ", ".join(f"{x:.1f}px {y:.1f}px" for x, y in pts) + ")"

    def centre(pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(xs), max(xs), min(ys), max(ys)

    cwx, cwy, wx0, wx1, wy0, wy1 = centre(warm)
    tabq = [[x * 1120 / 1920, y * 630 / 1080] for x, y in shapes("home")["tablet"]]
    ctx, cty, tx0, tx1, ty0, ty1 = centre(teal)
    rim = lambda pts: " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #f0e4cf; }
    #ch-plate { transform-origin: 0 0; }
    .ch-port { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    .ch-port img { position: absolute; }
    #ch-rims { position: absolute; left: 0; top: 0; }
    #ch-tab { width: 886px; height: 600px; }
    .ch-ui { position: absolute; left: 0; top: 0; width: 886px; height: 600px; background: radial-gradient(circle at 50% 45%, #12403e 0%, #061a1b 75%); }
    .ch-ui .q { position: absolute; left: 0; width: 886px; top: 90px; text-align: center; font-size: 52px; font-weight: 300; color: #eaf7f4; }
    .ch-ui .mic { position: absolute; left: 383px; top: 250px; width: 120px; height: 120px; border-radius: 50%; background: #8fe8d8; box-shadow: 0 0 60px #8fe8d8; }
    #ch-rims polyline { fill: none; stroke-width: 6; stroke-dasharray: 100; stroke-dashoffset: 100; }
    .ch-name { position: absolute; width: 640px; text-align: center; font-size: 38px; font-weight: 500; color: #fbf6ec; opacity: 0;
      text-shadow: 0 2px 16px rgba(0, 0, 0, 0.55); }
    .ch-name small { display: block; font-family: "Plex Arabic", sans-serif; font-size: 32px; font-weight: 600; color: var(--hud-gold); }
    .ch-name.t small { color: var(--hud); }
    #ch-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(180deg, rgba(10, 8, 4, 0.55) 0%, rgba(10, 8, 4, 0) 30%, rgba(10, 8, 4, 0) 62%, rgba(10, 8, 4, 0.55) 100%); }
    #ch-t1 { left: 0; width: 1920px; top: 160px; text-align: center; font-size: 62px; }
    #ch-t2 { left: 0; width: 1920px; top: 160px; text-align: center; font-size: 62px; }
    #ch-sel { position: absolute; font-family: "Plex Mono", monospace; font-size: 28px; letter-spacing: 0.2em; padding: 8px 16px; opacity: 0;
      background: var(--hud-gold); color: #1a1406; }
    #ch-wash { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; }
    #ch-in { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; }
""" + CHAPTER_CSS
    html = f"""
    <div id="ch-plate" class="plate">
      <img class="bg" src="assets/plates/portals.jpg" alt="" />
      <div class="ch-port" style="clip-path:{poly(warm)}"><img id="ch-iw" src="assets/plates/district-before.jpg" alt="" style="left:{cwx - 560:.0f}px;top:{cwy - 330:.0f}px;width:1120px;height:630px" /></div>
      <div class="ch-port" style="clip-path:{poly(teal)}"><div id="ch-it" style="position:absolute;left:{ctx - 560:.0f}px;top:{cty - 315:.0f}px;width:1120px;height:630px">
        <img src="assets/plates/home.jpg" alt="" style="position:absolute;left:0;top:0;width:1120px;height:630px" />
        <div id="ch-tab" class="map" data-layout-ignore><div class="ch-ui"><div class="q">How can I help you today?</div><div class="mic"></div></div></div></div></div>
      <svg id="ch-rims" width="1920" height="1080" viewBox="0 0 1920 1080">
        <polyline id="ch-rw" points="{rim(warm)}" pathLength="100" style="stroke:#f2c27a" />
        <polyline id="ch-rt" points="{rim(teal)}" pathLength="100" style="stroke:#8fe8d8" />
      </svg>
    </div>
    <div id="ch-scrim"></div>
    <div id="ch-nw" class="ch-name" style="left:{cwx - 320:.0f}px;top:{min(wy1 + 30, 900):.0f}px">Climate Retrofitter<small>أخصائي التحديث المناخي</small></div>
    <div id="ch-nt" class="ch-name t" style="left:{ctx - 320:.0f}px;top:{min(ty1 + 30, 900):.0f}px">Care Technologist<small>تقني الرعاية</small></div>
    <div id="ch-t1" class="cine">{words("Two possibilities. <b>Two different futures.</b>")}</div>
    <div id="ch-t2" class="cine">{words("Which would <b>you</b> choose?")}</div>
    <div id="ch-sel">SELECTED</div>
    {chapter("ch", "04", "Choice")}
    <div id="ch-wash"></div>
    <div id="ch-in"></div>
"""
    js = f"""
      const vars = (window.__hyperframes && window.__hyperframes.getVariables && window.__hyperframes.getVariables()) || {{}};
      const pick = vars.pick === "b" ? "b" : "a";
      const P = pick === "a" ? {{ x: {cwx:.1f}, y: {cwy:.1f}, top: {wy0:.1f}, rim: "#ch-rw", other: "#ch-rt", name: "#ch-nw", oname: "#ch-nt", wash: "#2a1a08" }}
                             : {{ x: {ctx:.1f}, y: {cty:.1f}, top: {ty0:.1f}, rim: "#ch-rt", other: "#ch-rw", name: "#ch-nt", oname: "#ch-nw", wash: "#071a1b" }};
      document.getElementById("ch-sel").style.left = (P.x - 70) + "px";
      document.getElementById("ch-sel").style.top = (P.top - 70) + "px";
      document.getElementById("ch-wash").style.background = P.wash;
      H.map("ch-tab", 886, 600, {json.dumps(tabq)});
      tl.fromTo("#ch-in", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.7, ease: "power2.out" }}, 0);
      tl.fromTo("#ch-plate", {{ scale: 1.06 }}, {{ scale: 1, duration: 6, ease: "power1.out", transformOrigin: "960px 600px" }}, 0);
      tl.fromTo(["#ch-iw", "#ch-it"], {{ scale: 1.15 }}, {{ scale: 1, duration: 7, ease: "none" }}, 0);
{chapter_js("ch", 0.5)}
      H.draw(tl, "#ch-rims polyline", 0.5, 1.2);
      tl.fromTo(["#ch-nw", "#ch-nt"], {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.6, stagger: 0.15, ease: "power3.out" }}, 1.2);
      H.words(tl, "#ch-t1", 1.0);
      H.out(tl, "#ch-t1", 3.2, 0.35);
      H.words(tl, "#ch-t2", 3.5);
      // the choice
      tl.to(P.rim, {{ strokeWidth: 12, duration: 0.35, ease: "expo.out" }}, 5.6);
      tl.to([P.other, P.oname], {{ opacity: 0.25, duration: 0.4, ease: "power2.out" }}, 5.6);
      tl.fromTo("#ch-sel", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "expo.out" }}, 5.65);
      tl.to(["#ch-t2", "#ch-sel", P.name, "#ch-chap"], {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, 6.0);
      tl.to("#ch-plate", {{ scale: 6, duration: 1.0, ease: "power3.in", transformOrigin: P.x + "px " + P.y + "px" }}, 6.0);
      tl.fromTo("#ch-wash", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.in" }}, 6.65);
"""
    variables = [{"id": "pick", "type": "enum", "label": "Chosen path", "default": "a",
                  "options": [{"value": "a", "label": "Climate Retrofitter"}, {"value": "b", "label": "Care Technologist"}]}]
    write_scene("choose", css, html, js, variables)


# ---------------------------------------------------------------- 05 discover and match (50-65 s)

MATCH_CSS = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #071a1b; }
    .plate { transform-origin: 0 0; }
    #mt-in { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    #mt-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(90deg, rgba(4, 10, 12, 0.75) 0%, rgba(4, 10, 12, 0.25) 42%, rgba(4, 10, 12, 0) 60%),
                  linear-gradient(0deg, rgba(4, 10, 12, 0.55) 0%, rgba(4, 10, 12, 0) 35%); }
    #mt-card { left: 200px; top: 640px; width: 760px; }
    #mt-card .t { font-size: 60px; font-weight: 400; }
    #mt-card .a { font-family: "Plex Arabic", sans-serif; font-size: 40px; font-weight: 600; color: var(--hud); direction: rtl; text-align: left; }
    #mt-card .d { font-size: 30px; font-weight: 300; line-height: 1.35; margin-top: 12px; color: rgba(234, 247, 244, 0.86); }
    #mt-lbl { left: 200px; top: 96px; }
    #mt-p2 { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; }
    #mt-p2-vig { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: radial-gradient(ellipse at 50% 45%, rgba(0, 0, 0, 0) 55%, rgba(0, 0, 0, 0.5) 100%), linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0) 20%); }
    #mt-p2-lbl { left: 200px; top: 96px; }
    #mw-consent { position: absolute; left: 0; top: 0; width: 2000px; height: 840px; }
    #mw-consent .k { position: absolute; left: 0; width: 2000px; top: 170px; text-align: center; font-family: "Plex Mono", monospace; font-size: 34px; letter-spacing: 0.24em; color: var(--hud-gold); }
    #mw-consent .q { position: absolute; left: 260px; width: 1480px; top: 250px; text-align: center; font-size: 66px; font-weight: 300; line-height: 1.25; }
    #mw-consent .btns { position: absolute; left: 0; width: 2000px; top: 560px; display: flex; gap: 40px; justify-content: center; }
    #mw-consent .b { font-size: 44px; padding: 20px 64px; border: 2px solid var(--hud-line); color: #eaf7f4; }
    #mw-consent .b.ok { background: var(--hud); color: #04201d; border-color: var(--hud); font-weight: 500; }
    #mw-tap { position: absolute; left: 1080px; top: 560px; width: 140px; height: 140px; margin: -30px 0 0 -10px; border-radius: 50%; border: 4px solid #fff6e0; opacity: 0; }
    #mw-match { position: absolute; left: 0; top: 0; width: 2000px; height: 840px; opacity: 0; }
    .mw-row { position: absolute; left: 70px; font-size: 38px; font-weight: 400; display: flex; align-items: center; gap: 20px; opacity: 0; white-space: nowrap; }
    .mw-row i { width: 14px; height: 14px; background: var(--hud); display: block; }
    #mt-hx { position: absolute; left: 760px; top: 150px; }
    #mt-hx line { stroke-width: 6; stroke-linecap: round; }
    #mt-hx .st { fill: none; stroke-width: 4; }
    .mt-col { position: absolute; font-size: 38px; line-height: 1.5; color: #eaf7f4; opacity: 0; }
    .mt-col h4 { font-family: "Plex Mono", monospace; font-size: 30px; font-weight: 500; letter-spacing: 0.2em; color: var(--hud); margin-bottom: 8px; }
    .mt-col.g h4 { color: var(--hud-gold); }
    #mt-st { left: 780px; top: 520px; } #mt-gp { left: 1200px; top: 520px; }
    #mt-fit { position: absolute; left: 1620px; top: 520px; width: 260px; height: 260px; opacity: 0; }
    #mt-fit svg { position: absolute; left: 0; top: 0; }
    #mt-fit .v { position: absolute; left: 0; top: 80px; width: 260px; text-align: center; font-size: 80px; font-weight: 300; color: #eaf7f4; }
    #mt-fit .l { position: absolute; left: -60px; top: -60px; width: 380px; text-align: center; font-size: 30px; }
    #mt-out { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; opacity: 0; }
""" + TY_CSS + WALL_CSS + CHAPTER_CSS

CURSOR = ('<svg id="mt-cursor" viewBox="0 0 46 46" width="46" height="46"><path d="M6 4 L6 38 L15 29 L21 43 L28 40 L22 26 L35 26 Z" '
          'fill="#ffffff" stroke="#0b1516" stroke-width="2.5" stroke-linejoin="round" /></svg>')


def match(path):
    a = path == "a"
    cid = f"{path}-match"
    name = "Climate Retrofitter" if a else "Care Technologist"
    ar = "أخصائي التحديث المناخي" if a else "تقني الرعاية"
    desc = ("Adapts existing buildings to tomorrow’s environmental conditions." if a
            else "Helps older generations navigate emerging technologies.")
    strengths = ["Sustainability knowledge", "Data analysis", "Project coordination"] if a else ["Communication", "Problem-solving", "Digital skills"]
    gaps = ["Building diagnostics", "Thermal performance", "Retrofit methods"] if a else ["Assistive technology", "Accessibility design", "Safeguarding"]
    fit = 78 if a else 81
    profile = ["BSc Environmental Science", "Interest: sustainability", "Interest: technology", "Interest: community wellbeing",
               "Volunteer: community programmes", "Internship: smart-city team"]
    chips = "".join(f'<div class="mw-row" id="mt-pc{i}" style="top:{170 + i * 92}px"><i></i>{p}</div>' for i, p in enumerate(profile))
    css = MATCH_CSS
    if a:
        tools = [("Shade canopies", 1060, 560), ("Cool roofs", 1440, 680), ("Insulation", 1120, 820)]
        css += """
    #mt-therm { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    #mt-therm img { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0.88; }
    #mt-scan { position: absolute; left: 0; top: 0; width: 6px; height: 1080px; background: #fff6e0; box-shadow: 0 0 30px 10px rgba(255, 220, 160, 0.7); }
    #mt-legend { left: 1180px; top: 170px; width: 540px; }
    #mt-legend::before { display: none; }
    #mt-legend .bar { height: 14px; margin: 14px 0 8px; background: linear-gradient(90deg, #1c3f6e, #2f8f9d, #e2c35a, #e2703a, #b8261f); }
    #mt-legend .ends { display: flex; justify-content: space-between; font-size: 28px; color: rgba(234, 247, 244, 0.8); }
    #mt-legend .h { font-size: 28px; font-weight: 500; }
    #mt-peak { position: absolute; left: 1180px; top: 380px; font-size: 64px; font-weight: 300; color: #ffd9a6; opacity: 0; text-shadow: 0 2px 18px rgba(0,0,0,0.6); }
    #mt-peak small { font-family: "Plex Mono", monospace; font-size: 28px; letter-spacing: 0.16em; color: var(--hud-gold); margin-left: 12px; }
    .tool { position: absolute; display: flex; align-items: center; gap: 12px; opacity: 0; }
    .tool .dot { width: 22px; height: 22px; border-radius: 50%; border: 3px solid #fff6e0; box-shadow: 0 0 14px rgba(255, 246, 224, 0.9); }
    .tool .lab { font-size: 30px; font-weight: 500; color: #eaf7f4; padding: 8px 16px; background: rgba(7, 24, 26, 0.8); border-left: 4px solid var(--hud-gold); white-space: nowrap; }
"""
        p1 = f"""
      <div id="mt-plate" class="plate">
        <img class="bg" src="assets/plates/district-before.jpg" alt="" />
        <div id="mt-therm"><img src="assets/plates/thermal-before.jpg" alt="" /></div>
        <div id="mt-scan"></div>
      </div>
      <div id="mt-scrim"></div>
      <div id="mt-legend" class="ty"><div class="h">Surface temperature</div><div class="bar"></div><div class="ends"><span>Cool</span><span>Hot</span></div><div class="tag-illus" style="position:static;margin-top:10px">Illustrative</div></div>
      <div id="mt-peak">54°C<small>PEAK · ILLUSTRATIVE</small></div>
      {"".join(f'<div class="tool" id="mt-tool{i}" style="left:{x}px;top:{y}px"><div class="dot"></div><div class="lab">{t}</div></div>' for i, (t, x, y) in enumerate(tools))}
"""
        p1js = """
      tl.fromTo("#mt-plate", { scale: 1.12, x: 0 }, { scale: 1.02, x: -40, duration: 7, ease: "power1.out", transformOrigin: "960px 540px" }, 0);
      // thermal scan sweeps across the neighbourhood
      tl.fromTo("#mt-therm", { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 1.8, ease: "power1.inOut" }, 1.4);
      
      tl.fromTo("#mt-scan", { x: -90 }, { x: 2010, duration: 1.8, ease: "power1.inOut" }, 1.4);
      tl.fromTo("#mt-legend", { opacity: 0, y: -16 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }, 2.4);
      tl.fromTo("#mt-peak", { opacity: 0 }, { opacity: 1, duration: 0.4 }, 3.0);
      H.count(tl, "#mt-peak", 38, 54, 3.0, 0.9, "°C");
      for (let i = 0; i < 3; i++) tl.fromTo("#mt-tool" + i, { opacity: 0, scale: 0.7 }, { opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2)" }, 4.0 + i * 0.5);
"""
        p1_note = "Site analysis · illustrative"
    else:
        tab = shapes("home")["tablet"]
        css += """
    #mt-card { left: 1340px; top: 170px; width: 400px; }
    #mt-card .t { font-size: 52px; }
    #mt-scrim { background: linear-gradient(270deg, rgba(4, 10, 12, 0.7) 0%, rgba(4, 10, 12, 0.2) 34%, rgba(4, 10, 12, 0) 50%),
      linear-gradient(180deg, rgba(4, 10, 12, 0.5) 0%, rgba(4, 10, 12, 0) 24%); }
    #mt-tab { width: 886px; height: 600px; }
    #mt-tab-in { position: absolute; left: 0; top: 0; width: 886px; height: 600px; background: #f6f3ee; color: #1b2a2b; overflow: hidden; }
    .ui { position: absolute; left: 0; top: 0; width: 886px; height: 600px; }
    #ui-form { padding: 30px 36px; }
    #ui-form h3 { font-size: 30px; font-weight: 600; margin-bottom: 16px; }
    #ui-form .f { height: 34px; border: 1px solid #b9b2a6; margin-bottom: 10px; font-size: 16px; color: #8a8378; padding: 6px 10px; }
    #ui-form .row { display: flex; gap: 10px; } #ui-form .row .f { flex: 1; }
    #ui-err { position: absolute; left: 36px; right: 36px; bottom: 30px; padding: 16px 20px; background: #fbe3df; color: #9b2c1f; font-size: 24px; border-left: 5px solid #c0392b; opacity: 0; }
    #ui-voice { background: radial-gradient(circle at 50% 40%, #12403e 0%, #061a1b 75%); color: #eaf7f4; opacity: 0; text-align: center; }
    #ui-voice .q { position: absolute; left: 0; width: 886px; top: 70px; font-size: 44px; font-weight: 300; }
    #ui-voice .mic { position: absolute; left: 383px; top: 170px; width: 120px; height: 120px; border-radius: 50%; background: var(--hud); }
    #ui-voice .ring { position: absolute; left: 353px; top: 140px; width: 180px; height: 180px; border-radius: 50%; border: 3px solid var(--hud); opacity: 0; }
    #ui-voice .said { position: absolute; left: 0; width: 886px; top: 340px; font-size: 40px; font-style: italic; color: var(--hud-gold); opacity: 0; }
    #ui-voice .done { position: absolute; left: 0; width: 886px; top: 430px; font-size: 44px; font-weight: 500; opacity: 0; }
    #ui-voice .wave { position: absolute; left: 293px; top: 314px; display: flex; gap: 8px; align-items: center; height: 30px; }
    #ui-voice .wave i { display: block; width: 8px; height: 12px; background: var(--hud); }
    #mt-tools { position: absolute; left: 1340px; top: 600px; }
    #mt-tools .tl { position: relative; margin-bottom: 18px; opacity: 0; font-size: 32px; color: #f4fbf9; padding-left: 18px; border-left: 3px solid var(--hud);
      text-shadow: 0 2px 16px rgba(0, 0, 0, 0.6); }
"""
        labels = ["Full name", "Emirates ID", "Date of birth", "Card number", "Mobile", "Email", "Emirate", "Area",
                  "Nationality", "Policy number", "Expiry date", "Preferred clinic"]
        fields = "".join(f'<div class="row"><div class="f">{labels[i * 2]}</div><div class="f">{labels[i * 2 + 1]}</div></div>' for i in range(6))
        wave = "".join(f"<i></i>" for _ in range(30))
        p1 = f"""
      <div id="mt-plate" class="plate">
        <img class="bg" src="assets/plates/home.jpg" alt="" />
        <div id="mt-tab" class="map" data-layout-ignore><div id="mt-tab-in">
          <div id="ui-form" class="ui"><h3>Renew health card</h3>{fields}<div class="f">Reference number (see letter, section 4b)</div>
            <div id="ui-err">Session expired. Please try again.</div></div>
          <div id="ui-voice" class="ui"><div class="q">How can I help you today?</div><div class="ring"></div><div class="mic"></div>
            <div class="wave">{wave}</div><div class="said">“Renew my health card”</div><div class="done">✓  Done. Your card is renewed.</div></div>
        </div></div>
      </div>
      <div id="mt-scrim"></div>
      <div id="mt-tools"><div class="tl" id="mt-tl0">Large text</div><div class="tl" id="mt-tl1">Voice control</div><div class="tl" id="mt-tl2">Simple steps</div></div>
"""
        p1js = f"""
      H.map("mt-tab", 886, 600, {json.dumps(tab)});
      tl.fromTo("#mt-plate", {{ scale: 1.1 }}, {{ scale: 1.02, duration: 7, ease: "power1.out", transformOrigin: "1000px 450px" }}, 0);
      tl.fromTo("#ui-err", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "power3.out" }}, 2.2);
      tl.fromTo("#ui-form", {{ x: 0 }}, {{ x: 10, duration: 0.06, repeat: 5, yoyo: true, ease: "none" }}, 2.25);
      tl.to("#ui-form", {{ opacity: 0, duration: 0.4 }}, 3.3);
      tl.fromTo("#ui-voice", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 3.4);
      tl.fromTo("#ui-voice .ring", {{ opacity: 0.9, scale: 0.7 }}, {{ opacity: 0, scale: 1.5, duration: 1.1, repeat: 2, ease: "power1.out" }}, 3.7);
      tl.fromTo("#ui-voice .wave i", {{ scaleY: 0.3 }}, {{ scaleY: 2.6, duration: 0.18, stagger: {{ each: 0.03, repeat: 7, yoyo: true }}, ease: "sine.inOut" }}, 4.0);
      tl.fromTo("#ui-voice .said", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 4.2);
      tl.fromTo("#ui-voice .done", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 5.5);
      for (let i = 0; i < 3; i++) tl.fromTo("#mt-tl" + i, {{ opacity: 0, x: 30 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: "expo.out" }}, 4.4 + i * 0.4);
"""
        p1_note = "Accessibility test · voice-enabled service"
    # helix match: two strands, strengths in teal, gaps in gold dashed
    hx_rungs = ""
    for i in range(16):
        x = 20 + i * 44
        gap = i in (3, 7, 11, 14)
        hx_rungs += f'<line id="mt-r{i}" x1="{x}" x2="{x}" y1="40" y2="240" stroke="{"#e6c58c" if gap else "#8fe8d8"}" {"stroke-dasharray=\"8 10\"" if gap else ""} />'
    html = f"""
    <div id="mt-p1">
{p1}
      <div id="mt-card" class="ty"><div class="t">{name}</div><div class="a">{ar}</div><div class="d">{desc}</div></div>
      <div id="mt-lbl" class="lbl">{p1_note}</div>
    </div>
    <div id="mt-p2">
      <div id="mt-p2-plate" class="plate">
        <img class="bg" src="assets/plates/obs-wall.jpg" alt="" />
        <div id="mt-wall" class="map wall" data-layout-ignore><div class="wall-in">
          <div id="mw-consent"><div class="k">PERMISSION REQUEST</div>
            <div class="q">Share my qualifications, experience and interests with the 2050 Institute?</div>
            <div class="btns"><div class="b">Not now</div><div class="b ok" id="mt-allow">Allow</div></div><div id="mw-tap"></div></div>
          <div id="mw-match"><div class="hd">CAPABILITY PROFILE · SHARED WITH CONSENT</div><div class="hda">ملف القدرات</div>
      {chips}
      <svg id="mt-hx" width="820" height="320" viewBox="0 0 720 280">
        <path id="mt-hs1" class="st" stroke="#8fe8d8" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"
          d="M20 40 C 130 40, 130 240, 240 240 S 350 40, 460 40 S 570 240, 680 240" />
        <path id="mt-hs2" class="st" stroke="#e6c58c" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"
          d="M20 240 C 130 240, 130 40, 240 40 S 350 240, 460 240 S 570 40, 680 40" />
        {hx_rungs}
      </svg>
      <div id="mt-st" class="mt-col"><h4>STRENGTHS</h4>{"<br>".join(strengths)}</div>
      <div id="mt-gp" class="mt-col g"><h4>TO DEVELOP</h4>{"<br>".join(gaps)}</div>
      <div id="mt-fit"><svg width="260" height="260" viewBox="0 0 260 260"><circle cx="130" cy="130" r="112" fill="none" stroke="rgba(143,232,216,0.2)" stroke-width="12" />
        <circle id="mt-arc" cx="130" cy="130" r="112" fill="none" stroke="#8fe8d8" stroke-width="12" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100" transform="rotate(-90 130 130)" /></svg>
        <div class="v" id="mt-fv">0%</div><div class="l tag-illus" style="position:absolute">Illustrative fit</div></div>
          </div>
        </div></div>
      </div>
      <div id="mt-p2-vig"></div>
      <div id="mt-p2-lbl" class="lbl">Future Jobs Observatory · your match</div>
    </div>
    {chapter("mt", "05", "Discover")}
    <div id="mt-in"></div>
    <div id="mt-out"></div>
"""
    hide_rungs = "".join(f'"#mt-r{i}", ' for i in range(16))
    js = f"""
      tl.fromTo("#mt-in", {{ opacity: 1, backgroundColor: "{"#2a1a08" if a else "#071a1b"}" }}, {{ opacity: 0, duration: 0.8, ease: "power2.out" }}, 0);
{p1js}
      tl.fromTo("#mt-lbl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, 0.5);
{chapter_js("mt", 0.6)}
      tl.fromTo("#mt-card", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, 1.0);
      // phase 2: consent, profile, match
      tl.to("#mt-p1", {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, 6.6);
      H.map("mt-wall", 2000, 840, {json.dumps(shapes("obs_wall")["wall"])});
      tl.fromTo("#mt-p2", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 6.7);
      tl.fromTo("#mt-p2-plate", {{ scale: 1.0 }}, {{ scale: 1.1, duration: 8.3, ease: "power1.inOut", transformOrigin: "1100px 500px" }}, 6.7);
      tl.fromTo("#mt-p2-lbl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, 7.0);
      tl.fromTo("#mw-consent", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 7.0);
      tl.fromTo("#mw-tap", {{ opacity: 0.9, scale: 0.5 }}, {{ opacity: 0, scale: 1.6, duration: 0.6, ease: "power2.out" }}, 9.35);
      tl.to("#mt-allow", {{ backgroundColor: "#e6c58c", borderColor: "#e6c58c", duration: 0.15 }}, 9.4);
      tl.to("#mw-consent", {{ opacity: 0, duration: 0.35, ease: "power2.in" }}, 9.8);
      tl.fromTo("#mw-match", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 10.0);
      H.decipher(tl, "#mw-match .hd", 10.0, 0.8);
      for (let i = 0; i < 6; i++) tl.fromTo("#mt-pc" + i, {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "expo.out" }}, 10.3 + i * 0.12);
      H.draw(tl, ["#mt-hs1", "#mt-hs2"], 11.2, 1.0);
      tl.fromTo([{hide_rungs}], {{ opacity: 0, scaleY: 0 }}, {{ opacity: 1, scaleY: 1, duration: 0.3, stagger: 0.05, ease: "power2.out", svgOrigin: "0 140" }}, 11.5);
      tl.fromTo("#mt-st", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.4 }}, 12.4);
      tl.fromTo("#mt-gp", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.4 }}, 12.7);
      tl.fromTo("#mt-fit", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 12.6);
      tl.fromTo("#mt-arc", {{ strokeDashoffset: 100 }}, {{ strokeDashoffset: {100 - fit}, duration: 1.2, ease: "power2.out" }}, 12.7);
      H.count(tl, "#mt-fv", 0, {fit}, 12.7, 1.2, "%");
      tl.to("#mt-chap", {{ opacity: 0, duration: 0.3 }}, 14.4);
      tl.fromTo("#mt-out", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, ease: "power2.in" }}, 14.6);
"""
    write_scene(cid, css, html, js)


# ---------------------------------------------------------------- 06 career kit (65-83 s)


def kit():
    variables = [
        {"id": "path", "type": "string", "label": "Profession", "default": "Climate Retrofitter"},
        {"id": "m1", "type": "string", "label": "Module 1 (knowledge)", "default": "Study guide: climate adaptation"},
        {"id": "m2", "type": "string", "label": "Module 2 (learning)", "default": "Building diagnostics &amp; thermal performance"},
        {"id": "m2new", "type": "string", "label": "Module 2 after update", "default": "Thermal performance + AI heat mapping"},
        {"id": "m3", "type": "string", "label": "Module 3 (credential)", "default": "Relevant sustainability credentials"},
        {"id": "m4", "type": "string", "label": "Module 4 (training)", "default": "Specialist training: retrofit methods"},
        {"id": "m4new", "type": "string", "label": "Module 4 after update", "default": "Retrofit for extreme-heat materials"},
        {"id": "m5", "type": "string", "label": "Module 5 (experience)", "default": "Supervised municipal retrofit project"},
        {"id": "partner4", "type": "string", "label": "Fourth partner tile", "default": "Sector specialists"},
    ]
    sh = shapes("kit_screen")
    q = sh["s4"]
    cx, cy = (q[0][0] + q[2][0]) / 2, (q[0][1] + q[2][1]) / 2
    kinds = ["Knowledge", "Learning", "Credential", "Training", "Experience"]
    rows = ""
    for i in range(5):
        n = i + 1
        new = ""
        if n in (2, 4):
            new = f'<div class="n" data-var-text="m{n}new">{variables[3 if n == 2 else 6]["default"]}</div>'
        upd = f'<div class="upd" id="kt-u{n}">UPDATED</div>' if n in (2, 4) else ""
        rows += (f'<div class="mod" id="kt-m{n}" style="top:{186 + i * 112}px"><div class="no">0{n} · {kinds[i].upper()}</div>{upd}'
                 f'<div class="tx"><div class="o" data-var-text="m{n}">{variables[[1, 2, 4, 5, 7][i]]["default"]}</div>{new}</div></div>')
    ambient = roles()[5]
    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #071a1b; }
    #kt-plate { transform-origin: 0 0; }
    #kt-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(90deg, rgba(10, 8, 4, 0.72) 0%, rgba(10, 8, 4, 0.45) 30%, rgba(10, 8, 4, 0) 46%),
                  linear-gradient(180deg, rgba(10, 8, 4, 0.4) 0%, rgba(10, 8, 4, 0) 22%); }
    #kt-in { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; }
    #kt-out { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; opacity: 0; }
    #kt-scr { width: 460px; height: 800px; }
    #kt-scr-in { position: absolute; left: 0; top: 0; width: 460px; height: 800px; color: #effaf7; overflow: hidden;
      background: radial-gradient(120% 80% at 30% 15%, #1d4a48 0%, #0c2425 55%, #061415 100%); }
    #kt-scr-in .k { position: absolute; left: 30px; top: 34px; font-family: "Plex Mono", monospace; font-size: 22px; letter-spacing: 0.2em; color: var(--hud-gold); }
    #kt-scr-in .p { position: absolute; left: 30px; top: 74px; width: 400px; font-size: 40px; font-weight: 500; line-height: 1.1; }
    .mod { position: absolute; left: 30px; width: 400px; height: 100px; border-top: 1px solid rgba(143, 232, 216, 0.35); padding-top: 10px; opacity: 0; }
    .mod .no { font-family: "Plex Mono", monospace; font-size: 18px; letter-spacing: 0.14em; color: var(--hud); }
    .mod .tx { position: relative; height: 70px; margin-top: 6px; overflow: hidden; }
    .mod .o, .mod .n { position: absolute; left: 0; top: 0; width: 400px; font-size: 26px; line-height: 1.2; color: #eef9f6; }
    .mod .n { opacity: 0; color: #fff3da; }
    .mod .upd { position: absolute; right: 0; top: 10px; font-family: "Plex Mono", monospace; font-size: 16px; letter-spacing: 0.14em; padding: 2px 8px;
      background: var(--hud-gold); color: #1a1406; opacity: 0; }
    #kt-ready { position: absolute; left: 0; top: 0; width: 460px; height: 800px; display: flex; flex-direction: column; align-items: center; justify-content: center;
      gap: 18px; background: linear-gradient(160deg, #164443, #071c1d); visibility: hidden; }
    #kt-ready .t { font-size: 44px; font-weight: 300; text-align: center; line-height: 1.2; }
    #kt-ready .s { font-family: "Plex Mono", monospace; font-size: 20px; letter-spacing: 0.2em; color: var(--hud-gold); }
    #kt-h { left: 200px; top: 150px; font-size: 56px; }
    #kt-path { left: 200px; top: 226px; font-size: 40px; color: var(--hud-gold); font-weight: 400; }
    #kt-pl { left: 200px; top: 420px; }
    .kt-pn { position: absolute; left: 200px; font-size: 38px; font-weight: 300; color: #fbf6ec; text-shadow: 0 2px 18px rgba(0, 0, 0, 0.55); opacity: 0; white-space: nowrap; }
    #kt-tbc { left: 200px; top: 720px; }
    #kt-ev { left: 200px; top: 820px; font-size: 46px; width: 640px; }
""" + SCREEN_CSS + CHAPTER_CSS
    pn = ["Dubai Future Academy", "Emirates Skills", "FAHR"]
    pn_html = "".join(f'<div class="kt-pn" id="kt-p{i}" style="top:{480 + i * 56}px">{t}</div>' for i, t in enumerate(pn))
    pn_html += '<div class="kt-pn" id="kt-p3" style="top:648px" data-var-text="partner4">Sector specialists</div>'
    html = f"""
    <div id="kt-plate" class="plate">
      <img class="bg" src="assets/plates/kit-screen.jpg" alt="" />
      <div id="kt-scr" class="map" data-layout-ignore><div id="kt-scr-in">
        <div class="k">FUTURE CAREER KIT</div><div class="p" data-var-text="path">Climate Retrofitter</div>
        {rows}
        <div id="kt-ready"><div class="t">Kit ready.<br>Your pathway<br>starts here.</div><div class="s">FUTURE CAREER KIT</div></div>
      </div></div>
    </div>
    <div id="kt-scrim"></div>
    <div id="kt-h" class="cine">{words("Your <b>Future Career Kit</b>")}</div>
    <div id="kt-path" class="cine" data-var-text="path">Climate Retrofitter</div>
    <div id="kt-pl" class="lbl">Proposed learning partners</div>
    {pn_html}
    <div id="kt-tbc" class="tag-illus">To be confirmed with each partner</div>
    <div id="kt-ev" class="cine">{words("As the profession evolves,")}<br>{words("<b>so does your pathway.</b>")}</div>
    {chapter("kt", "06", "Career Kit")}
    <div id="kt-in"></div>
    <div id="kt-out"></div>
"""
    js = f"""
      H.map("kt-scr", 460, 800, {json.dumps(q)});
      tl.fromTo("#kt-in", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.8, ease: "power2.out" }}, 0);
      tl.fromTo("#kt-plate", {{ scale: 1.0, x: 110 }}, {{ scale: 1.36, x: 0, duration: 17.2, ease: "power1.inOut", transformOrigin: "0px {cy:.1f}px" }}, 0);
{chapter_js("kt", 0.6, 17.0)}
      H.words(tl, "#kt-h", 0.9);
      tl.fromTo("#kt-path", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }}, 1.6);
      [3.2, 4.2, 5.0, 6.0, 7.2].forEach((t, i) => {{
        tl.fromTo("#kt-m" + (i + 1), {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }}, t);
      }});
      tl.fromTo("#kt-pl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.5, ease: "power3.out" }}, 7.7);
      tl.fromTo(".kt-pn", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.5, stagger: 0.14, ease: "power3.out" }}, 7.9);
      tl.fromTo("#kt-tbc", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5 }}, 8.6);
      H.words(tl, "#kt-ev", 9.3);
      function update(n, t) {{
        tl.to("#kt-m" + n + " .o", {{ y: -40, opacity: 0, duration: 0.3, ease: "power3.in" }}, t);
        tl.set("#kt-m" + n + " .o", {{ visibility: "hidden" }}, t + 0.31);
        tl.fromTo("#kt-m" + n + " .n", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.45, ease: "expo.out" }}, t + 0.22);
        tl.fromTo("#kt-u" + n, {{ opacity: 0, scale: 1.3 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "expo.out" }}, t + 0.3);
        tl.fromTo("#kt-m" + n, {{ backgroundColor: "rgba(230,197,140,0.28)" }}, {{ backgroundColor: "rgba(230,197,140,0)", duration: 1.4, ease: "power2.out" }}, t + 0.25);
      }}
      update(2, 9.6);
      update(4, 11.4);
      tl.to(["#kt-h", "#kt-path", "#kt-ev"], {{ opacity: 0, duration: 0.4, ease: "power2.in" }}, 13.5);
      tl.fromTo("#kt-ready", {{ clipPath: "inset(0 0 100% 0)", visibility: "visible" }}, {{ clipPath: "inset(0 0 0% 0)", visibility: "visible", duration: 0.7, ease: "power3.inOut" }}, 13.9);
      tl.to(["#kt-pl", ".kt-pn", "#kt-tbc"], {{ opacity: 0, duration: 0.4, ease: "power2.in" }}, 16.6);
      tl.to("#kt-plate", {{ scale: 1.5, duration: 0.8, ease: "power2.in" }}, 17.2);
      tl.fromTo("#kt-out", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.in" }}, 17.45);
"""
    write_scene("kit", css, html, js, variables)


# ---------------------------------------------------------------- 07 become (83-105 s)


def become(path):
    a = path == "a"
    cid = f"{path}-become"
    steps = ["Learn", "Practise", "Demonstrate", "Transition"]
    vig = (["Climate adaptation", "Material testing", "Thermal inspection"] if a
           else ["Accessible design", "Supervised practice", "Device configuration"])
    verbs = ["studied", "practised", "demonstrated"] if a else ["studied", "completed", "demonstrated"]
    strip = "".join(f'<div class="ms" id="bc-s{i}"><i></i><span>{s}</span></div>' for i, s in enumerate(steps))
    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #071a1b; }
    #bc-in { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #071a1b; }
    #bc-bg { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    #bc-strip { position: absolute; left: 200px; top: 150px; width: 1520px; height: 60px; }
    #bc-line { position: absolute; left: 12px; top: 11px; width: 1496px; height: 2px; background: rgba(143, 232, 216, 0.25); }
    #bc-fill { position: absolute; left: 12px; top: 11px; width: 1496px; height: 2px; background: var(--hud); transform-origin: 0 0; }
    .ms { position: absolute; top: 0; display: flex; flex-direction: column; gap: 14px; font-family: "Plex Mono", monospace; font-size: 28px;
      letter-spacing: 0.18em; text-transform: uppercase; color: rgba(234, 247, 244, 0.5); }
    .ms i { width: 24px; height: 24px; border: 2px solid var(--hud); background: #071a1b; display: block; }
    #bc-s0 { left: 0; } #bc-s1 { left: 490px; } #bc-s2 { left: 980px; } #bc-s3 { left: 1472px; }
    .vg { position: absolute; left: 200px; top: 290px; width: 1520px; height: 640px; opacity: 0; }
    .vg .lab { position: absolute; left: 0; bottom: -10px; font-size: 40px; font-weight: 300; color: #f1fbf8; }
    .vg .lab b { font-weight: 500; color: var(--hud-gold); }
    .vg .card { position: absolute; }
    #bc-year { position: absolute; left: 0; top: 330px; width: 1920px; text-align: center; font-family: "Plex Mono", monospace; font-size: 220px; font-weight: 400;
      color: #f1fbf8; letter-spacing: 0.06em; opacity: 0; }
    #bc-year small { display: block; font-size: 26px; letter-spacing: 0.3em; color: var(--hud-gold); margin-top: 10px; }
    #bc-hero { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; }
    #bc-hero .plate { transform-origin: 0 0; }
    #bc-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(90deg, rgba(4, 10, 12, 0.78) 0%, rgba(4, 10, 12, 0.35) 45%, rgba(4, 10, 12, 0) 66%),
                  linear-gradient(0deg, rgba(4, 10, 12, 0.75) 0%, rgba(4, 10, 12, 0) 46%); }
    #bc-title { left: 200px; top: 700px; font-size: 84px; line-height: 1.05; }
    #bc-cap { left: 200px; top: 900px; }
    #bc-out { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #fff6e6; opacity: 0; }
    .bar2 { height: 12px; background: rgba(143, 232, 216, 0.2); margin-top: 16px; }
    .bar2 i { display: block; height: 12px; background: var(--hud); transform-origin: 0 0; }
    .k-h { font-family: "Plex Mono", monospace; font-size: 28px; letter-spacing: 0.2em; color: var(--hud); }
    .k-t { font-size: 44px; font-weight: 400; color: #f1fbf8; margin-top: 10px; }
    .k-s { font-size: 28px; color: rgba(241, 251, 248, 0.7); margin-top: 8px; }
""" + CHAPTER_CSS
    if a:
        css += """
    #bc-after { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
    #bc-tafter { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; }
    #bc-scan { position: absolute; left: 0; top: 0; width: 6px; height: 1080px; background: #fff6e0; box-shadow: 0 0 30px 10px rgba(255, 220, 160, 0.7); }
    #bc-temp { left: 1230px; top: 150px; width: 520px; padding: 30px; opacity: 0;
      background: radial-gradient(ellipse at 40% 55%, rgba(4, 10, 12, 0.62) 0%, rgba(4, 10, 12, 0.3) 55%, rgba(4, 10, 12, 0) 75%); }
    #bc-temp .v { font-size: 92px; font-weight: 300; color: #f1fbf8; }
    #bc-temp .l { font-family: "Plex Mono", monospace; font-size: 28px; letter-spacing: 0.18em; color: var(--hud); }
    .gain { position: absolute; display: flex; align-items: center; gap: 12px; opacity: 0; }
    .gain .dot { width: 20px; height: 20px; border-radius: 50%; background: var(--hud); box-shadow: 0 0 14px var(--hud); }
    .gain .lab { font-size: 28px; padding: 6px 14px; color: #eaf7f4; background: rgba(7, 24, 26, 0.8); border-left: 4px solid var(--hud); white-space: nowrap; }
"""
        hero = """
        <div id="bc-hp" class="plate">
          <img class="bg" src="assets/plates/district-before.jpg" alt="" />
          <div id="bc-after"><img class="bg" src="assets/plates/district-after.jpg" alt="" style="position:absolute;left:0;top:0;width:1920px;height:1080px" /></div>
          <img id="bc-tafter" src="assets/plates/thermal-after.jpg" alt="" />
          <div id="bc-scan"></div>
        </div>
        <div id="bc-scrim"></div>
        <div id="bc-temp" class="ty"><div class="l">PEAK SURFACE TEMPERATURE</div><div class="v" id="bc-tv">54°C</div><div class="tag-illus" style="position:static">Illustrative</div></div>
        <div class="gain" id="bc-g0" style="left:1160px;top:520px"><div class="dot"></div><div class="lab">Cool roofs</div></div>
        <div class="gain" id="bc-g1" style="left:1420px;top:700px"><div class="dot"></div><div class="lab">Shade &amp; street trees</div></div>
        <div class="gain" id="bc-g2" style="left:980px;top:380px"><div class="dot"></div><div class="lab">Rooftop solar</div></div>
        <div id="bc-title" class="cine">""" + words("A more <b>climate-resilient</b>") + "<br>" + words("UAE") + """</div>
        <div id="bc-cap" class="lbl">Climate Retrofitter · an illustrative future</div>
"""
        vg_cards = [
            '<div class="holo card" style="left:0;top:0;width:900px;height:420px;padding:40px">' + corners()
            + '<div class="k-h">MODULE 3 OF 8</div><div class="k-t">Climate adaptation</div><div class="k-s">Heat risk, materials, passive cooling</div>'
              '<div class="bar2"><i id="bc-p0"></i></div></div>',
            '<img class="card" src="assets/plates/thermal-before.jpg" alt="" style="left:0;top:0;width:1000px;height:563px" />'
            '<div class="holo card" style="left:1060px;top:60px;width:440px;padding:30px">' + corners()
            + '<div class="k-h">MATERIAL TEST</div><div class="k-t">Cool coating</div><div class="k-s">−11°C surface · lab sample</div></div>',
            '<div class="holo card" style="left:0;top:0;width:900px;height:420px;padding:40px">' + corners()
            + '<div class="k-h">CREDENTIAL · ILLUSTRATIVE</div><div class="k-t">Thermal inspection</div><div class="k-s">Assessed on a live building · supervised</div>'
              '<div class="k-h" style="margin-top:40px;color:var(--hud-gold)">✓ DEMONSTRATED</div></div>',
        ]
        hero_js = """
      tl.fromTo("#bc-hp", { scale: 1.1 }, { scale: 1.0, duration: 14, ease: "power1.out", transformOrigin: "960px 540px" }, 8.4);
      tl.fromTo("#bc-after", { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 2.0, ease: "power1.inOut" }, 9.0);
      
      tl.fromTo("#bc-scan", { x: -90 }, { x: 2010, duration: 2.0, ease: "power1.inOut" }, 9.0);
      tl.fromTo("#bc-temp", { opacity: 0, y: -16 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }, 9.6);
      H.count(tl, "#bc-tv", 54, 41, 10.0, 1.8, "°C");
      for (let i = 0; i < 3; i++) tl.fromTo("#bc-g" + i, { opacity: 0, scale: 0.7 }, { opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2)" }, 10.4 + i * 0.4);
      H.words(tl, "#bc-title", 10.6);
      tl.fromTo("#bc-cap", { opacity: 0 }, { opacity: 1, duration: 0.5 }, 12.2);
      // the heat map of the retrofitted streets
      tl.fromTo("#bc-tafter", { opacity: 0 }, { opacity: 0.85, duration: 1.2, ease: "power2.inOut" }, 14.2);
      tl.to("#bc-tafter", { opacity: 0, duration: 1.2, ease: "power2.inOut" }, 17.6);
"""
    else:
        tab = shapes("home")["tablet"]
        css += """
    #bc-tab { width: 886px; height: 600px; }
    #bc-tab-in { position: absolute; left: 0; top: 0; width: 886px; height: 600px; background: #0b1d1e; color: #eaf7f4; overflow: hidden; }
    #bc-call { position: absolute; left: 0; top: 0; width: 886px; height: 600px; }
    #bc-call .st { position: absolute; left: 0; width: 886px; top: 40px; text-align: center; font-family: "Plex Mono", monospace; font-size: 26px; letter-spacing: 0.2em; color: var(--hud); }
    #bc-call .av { position: absolute; width: 180px; height: 180px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
      font-size: 64px; font-weight: 500; color: #04201d; }
    #bc-call .nm { position: absolute; font-size: 30px; }
    #bc-call .tile { position: absolute; top: 120px; width: 400px; height: 300px; border-radius: 12px; overflow: hidden; opacity: 0;
      background: radial-gradient(circle at 50% 35%, #e7c79a 0%, #8f6b49 60%, #3b2b20 100%); }
    #bc-call .tile.b { background: radial-gradient(circle at 50% 35%, #cfe9e4 0%, #4f8a83 60%, #173634 100%); }
    #bc-call .tile span { position: absolute; left: 16px; bottom: 12px; font-size: 24px; color: #fff; text-shadow: 0 1px 6px rgba(0,0,0,0.6); }
    #bc-call .cc { position: absolute; left: 40px; right: 40px; bottom: 40px; padding: 14px 18px; background: rgba(0, 0, 0, 0.55); font-size: 30px; opacity: 0; }
    #bc-ring { position: absolute; left: 323px; top: 170px; width: 240px; height: 240px; border-radius: 50%; border: 3px solid var(--hud); opacity: 0; }
    .gain { position: absolute; display: flex; align-items: center; gap: 12px; opacity: 0; }
    .gain .lab { font-size: 28px; padding: 6px 14px; color: #eaf7f4; background: rgba(7, 24, 26, 0.8); border-left: 4px solid var(--hud); white-space: nowrap; }
    #bc-title { left: 1340px; top: 640px; font-size: 62px; }
    #bc-cap { left: 1340px; top: 820px; width: 380px; white-space: normal; line-height: 1.4; }
    #bc-cap::before { display: none; }
    #bc-scrim { background: linear-gradient(270deg, rgba(4, 10, 12, 0.78) 0%, rgba(4, 10, 12, 0.3) 36%, rgba(4, 10, 12, 0) 52%),
      linear-gradient(0deg, rgba(4, 10, 12, 0.55) 0%, rgba(4, 10, 12, 0) 36%); }
    #bc-call .tile img { position: absolute; left: -80px; top: -40px; width: 640px; height: 360px; }
    #bc-call .tile .ini { position: absolute; left: 140px; top: 90px; width: 120px; height: 120px; border-radius: 50%; display: flex; align-items: center;
      justify-content: center; font-size: 48px; font-weight: 500; color: #04201d; background: #e6c58c; }
    #bc-call .tile.b .ini { background: #8fe8d8; }
"""
        hero = """
        <div id="bc-hp" class="plate">
          <img class="bg" src="assets/plates/home.jpg" alt="" />
          <div id="bc-tab" class="map" data-layout-ignore><div id="bc-tab-in"><div id="bc-call">
            <div class="st" id="bc-st">CALLING MARIAM…</div>
            <div id="bc-ring"></div>
            <div class="av" id="bc-av" style="left:353px;top:200px;background:#8fe8d8">M</div>
            <div class="tile" id="bc-t0" style="left:30px"><img src="assets/plates/gallery-soft.jpg" alt="" /><div class="ini">M</div><span>Mariam</span></div>
            <div class="tile b" id="bc-t1" style="left:456px"><img src="assets/plates/home-soft.jpg" alt="" /><div class="ini">R</div><span>Rashid · you</span></div>
            <div class="cc" id="bc-cc">Large captions on · “Hello, Grandad! Can you see me?”</div>
          </div></div></div>
        </div>
        <div id="bc-scrim"></div>
        <div class="gain" id="bc-g0" style="left:1340px;top:300px"><div class="lab">Voice control</div></div>
        <div class="gain" id="bc-g1" style="left:1340px;top:380px"><div class="lab">Large captions</div></div>
        <div class="gain" id="bc-g2" style="left:1340px;top:460px"><div class="lab">One-tap calling</div></div>
        <div id="bc-title" class="cine">""" + words("An opportunity") + "<br>" + words("for <b>everyone.</b>") + """</div>
        <div id="bc-cap" class="lbl">Illustrative future</div>
"""
        vg_cards = [
            '<div class="holo card" style="left:0;top:0;width:900px;height:420px;padding:40px">' + corners()
            + '<div class="k-h">MODULE 3 OF 8</div><div class="k-t">Accessible design</div><div class="k-s">Ageing, cognition, inclusive interfaces</div>'
              '<div class="bar2"><i id="bc-p0"></i></div></div>',
            '<div class="holo card" style="left:0;top:0;width:900px;height:420px;padding:40px">' + corners()
            + '<div class="k-h">PLACEMENT · SUPERVISED</div><div class="k-t">Community digital clinic</div><div class="k-s">12 residents supported · illustrative</div>'
              '<div class="k-h" style="margin-top:40px">TEXT XL · VOICE ON · 3 STEPS</div></div>',
            '<div class="holo card" style="left:0;top:0;width:900px;height:420px;padding:40px">' + corners()
            + '<div class="k-h">CREDENTIAL · ILLUSTRATIVE</div><div class="k-t">Device configuration</div><div class="k-s">Smart-home safety set-up, assessed</div>'
              '<div class="k-h" style="margin-top:40px;color:var(--hud-gold)">✓ DEMONSTRATED</div></div>',
        ]
        hero_js = f"""
      H.map("bc-tab", 886, 600, {json.dumps(tab)});
      tl.fromTo("#bc-hp", {{ scale: 1.26 }}, {{ scale: 1.16, duration: 14, ease: "power1.out", transformOrigin: "1920px 540px" }}, 8.4);
      tl.fromTo("#bc-ring", {{ opacity: 0.9, scale: 0.75 }}, {{ opacity: 0, scale: 1.35, duration: 0.9, repeat: 2, ease: "power1.out" }}, 8.6);
      tl.to(["#bc-av", "#bc-ring"], {{ opacity: 0, duration: 0.3 }}, 11.2);
      tl.call(() => {{}}, null, 11.2);
      tl.fromTo(["#bc-t0", "#bc-t1"], {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.5, stagger: 0.12, ease: "expo.out" }}, 11.3);
      tl.fromTo("#bc-cc", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 12.2);
      for (let i = 0; i < 3; i++) tl.fromTo("#bc-g" + i, {{ opacity: 0, x: 30 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: "expo.out" }}, 12.6 + i * 0.3);
      H.words(tl, "#bc-title", 10.6);
      tl.fromTo("#bc-cap", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5 }}, 12.2);
"""
    # three moments of the pathway, each a real place in the story with one line of type
    years = ["2027 · Learn", "2028 · Practise", "2030 · Demonstrate"]
    wall_css = WALL_CSS + """
    .vg { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; overflow: hidden; }
    .vg .plate { transform-origin: 0 0; }
    .vg .sc { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(0deg, rgba(4, 10, 12, 0.7) 0%, rgba(4, 10, 12, 0) 40%), linear-gradient(180deg, rgba(4, 10, 12, 0.45) 0%, rgba(4, 10, 12, 0) 20%); }
    .vg .lab { position: absolute; left: 200px; top: 880px; font-size: 56px; font-weight: 300; color: #f1fbf8; text-shadow: 0 2px 22px rgba(0, 0, 0, 0.55); white-space: nowrap; }
    .vg .lab b { font-weight: 500; color: var(--hud-gold); }
    .vg .yr { left: 200px; top: 96px; }
    .rt { position: absolute; border: 3px solid #fff6e0; box-shadow: 0 0 18px rgba(255, 246, 224, 0.6); }
    .rt-tag { position: absolute; font-family: "Plex Mono", monospace; font-size: 28px; letter-spacing: 0.14em; color: #fff6e0; white-space: nowrap;
      text-shadow: 0 2px 12px rgba(0, 0, 0, 0.7); }
    .mw { position: absolute; left: 70px; top: 150px; width: 820px; }
    .mw .t { font-size: 76px; font-weight: 300; line-height: 1.1; }
    .mw .d { font-size: 40px; color: rgba(232, 250, 246, 0.75); margin-top: 20px; }
    .mw .bar { height: 10px; background: rgba(143, 232, 216, 0.2); margin-top: 50px; width: 700px; }
    .mw .bar i { display: block; height: 10px; background: var(--hud); transform-origin: 0 0; }
    .mw .ok { font-family: "Plex Mono", monospace; font-size: 44px; letter-spacing: 0.16em; color: var(--hud-gold); margin-top: 50px; }
    #bc-year { position: absolute; left: 0; top: 380px; width: 1920px; text-align: center; font-family: "Plex", sans-serif; font-size: 240px; font-weight: 200;
      color: #f6f1e6; letter-spacing: 0.02em; text-shadow: 0 0 60px rgba(0, 0, 0, 0.75), 0 4px 30px rgba(0, 0, 0, 0.6); opacity: 0; }
    #bc-year small { display: block; font-family: "Plex Mono", monospace; font-size: 28px; letter-spacing: 0.3em; color: var(--hud-gold); margin-top: 0; }
"""
    css_extra = wall_css
    obsw, obsw2, kq = shapes("obs_wall")["wall"], shapes("obs_wall2")["wall"], shapes("kit_screen")["s4"]
    tab = shapes("home")["tablet"]

    def wall_div(vid, inner):
        return f'<div id="{vid}-w" class="map wall" data-layout-ignore><div class="wall-in">{inner}</div></div>'

    if a:
        vplates = [
            ("obs-wall", wall_div("bc-v0", '<div class="hd">MODULE 3 OF 8 · LEARN</div>'
             '<div class="mw"><div class="t">Climate adaptation</div><div class="d">Heat risk · materials · passive cooling</div>'
             '<div class="bar"><i id="bc-p0"></i></div></div>'
             '<img src="assets/plates/thermal-before.jpg" alt="" style="position:absolute;left:980px;top:160px;width:920px;height:518px" />'),
             ("bc-v0-w", 2000, 840, obsw)),
            ("thermal-before", '<div class="rt" style="left:820px;top:380px;width:300px;height:220px"></div>'
             '<div class="rt-tag" style="left:820px;top:330px">COOL COATING · −11°C · LAB SAMPLE</div>', None),
            ("district-before", '<div class="rt" style="left:900px;top:420px;width:260px;height:200px"></div>'
             '<div class="rt-tag" style="left:900px;top:370px">THERMAL INSPECTION · PASSED ✓</div>', None),
        ]
    else:
        vplates = [
            ("kit-screen", '<div id="bc-v0-w" class="map gs" data-layout-ignore><div class="gs-in" style="opacity:1">'
             '<div class="top">MODULE 3 OF 8</div><div class="en">Accessible design</div>'
             '<div class="d">Ageing, cognition and inclusive interfaces</div><div class="bar"><i id="bc-p0"></i></div></div></div>',
             ("bc-v0-w", 460, 800, kq)),
            ("home", '<div id="bc-v1-w" class="map" data-layout-ignore style="width:886px;height:600px"><div style="position:absolute;left:0;top:0;width:886px;height:600px;'
             'background:#f6f3ee;color:#1b2a2b;padding:44px 56px">'
             '<div style="font-size:40px;font-weight:600;margin-bottom:34px">Settings · set up with Rashid</div>'
             '<div style="font-size:36px;line-height:2.1">Text size <b style="float:right">Extra large</b><br>Voice control <b style="float:right;color:#1f8a78">On</b><br>'
             'Steps per task <b style="float:right">3</b><br>Emergency contact <b style="float:right">Mariam</b></div></div></div>',
             ("bc-v1-w", 886, 600, tab)),
            ("obs-wall2", wall_div("bc-v2", '<div class="mw" style="width:1400px;top:260px"><div class="hd" style="position:static;margin-bottom:24px">CREDENTIAL · ILLUSTRATIVE</div><div class="t">Device configuration</div><div class="d">Smart-home safety set-up · assessed under supervision</div>'
             '<div class="ok">✓ DEMONSTRATED</div></div>'),
             ("bc-v2-w", 2000, 840, obsw2)),
        ]
    vgs = ""
    vmaps = ""
    for i, (plate, inner, mp) in enumerate(vplates):
        vgs += (f'<div class="vg" id="bc-v{i}"><div class="plate" id="bc-vp{i}"><img class="bg" src="assets/plates/{plate}.jpg" alt="" />{inner}</div>'
                f'<div class="sc"></div><div class="lbl yr">{years[i]}</div><div class="lab">{vig[i]} · <b>{verbs[i]}</b></div></div>')
        if mp:
            vmaps += f'      H.map("{mp[0]}", {mp[1]}, {mp[2]}, {json.dumps(mp[3])});\n'
    css += css_extra + SCREEN_CSS + TY_CSS
    if not a:
        css += """
    #bc-year { left: 1340px; width: 420px; top: 600px; text-align: left; font-size: 170px; }
"""
    html = f"""
    {vgs}
    <div id="bc-hero">
{hero}
    </div>
    <div id="bc-year">2027<small>FOUR YEARS ON · ILLUSTRATIVE</small></div>
    {chapter("bc", "07", "Become")}
    <div id="bc-in"></div>
    <div id="bc-out"></div>
"""
    status_js = ""
    if not a:
        status_js = """
      const stEl = document.getElementById("bc-st"), sto = { v: 0 };
      tl.fromTo(sto, { v: 0 }, { v: 1, duration: 0.01, onUpdate: () => { stEl.textContent = sto.v > 0.5 ? "CONNECTED · 00:03" : "CALLING MARIAM…"; } }, 11.2);
"""
    js = f"""
{vmaps}
      tl.fromTo("#bc-in", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.5, ease: "power2.out" }}, 0);
{chapter_js("bc", 0.5)}
      // three moments, hard cuts between them, each with its own slow push
      [[0, 2.6], [2.6, 4.6], [4.6, 6.7]].forEach((w, i) => {{
        tl.fromTo("#bc-v" + i, {{ opacity: 0 }}, {{ opacity: 1, duration: i === 0 ? 0.01 : 0.12, ease: "none" }}, w[0]);
        tl.fromTo("#bc-vp" + i, {{ scale: 1.0 }}, {{ scale: 1.1, duration: w[1] - w[0] + 0.3, ease: "none", transformOrigin: "960px 540px" }}, w[0]);
        tl.fromTo("#bc-v" + i + " .lab", {{ opacity: 0, y: 18, filter: "blur(8px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: "power3.out" }}, w[0] + 0.25);
        tl.fromTo("#bc-v" + i + " .yr", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, w[0] + 0.1);
        if (i < 2) tl.set("#bc-v" + i, {{ opacity: 0 }}, w[1] + 0.12);
      }});
      tl.fromTo("#bc-p0", {{ scaleX: 0.2 }}, {{ scaleX: 0.75, duration: 1.8, ease: "power1.inOut" }}, 0.4);
      tl.fromTo(".rt", {{ opacity: 0, scale: 1.4 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "expo.out", stagger: 2.0 }}, 2.9);
      tl.fromTo(".rt-tag", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, stagger: 2.0 }}, 3.1);
      // four years on: the result, with the year turning over the picture
      tl.fromTo("#bc-hero", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 6.7);
      tl.set("#bc-v2", {{ opacity: 0 }}, 7.3);
      const yEl = document.getElementById("bc-year"), yo = {{ v: 2027 }};
      tl.fromTo("#bc-year", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 6.8);
      tl.fromTo(yo, {{ v: 2027 }}, {{ v: 2031, duration: 1.0, ease: "power1.inOut",
        onUpdate: () => {{ yEl.firstChild.textContent = String(Math.round(yo.v)); }} }}, 6.9);
      tl.to("#bc-year", {{ opacity: 0, filter: "blur(10px)", duration: 0.5, ease: "power2.in" }}, 8.5);
{hero_js}
{status_js}
      tl.to("#bc-chap", {{ opacity: 0, duration: 0.3 }}, 20.8);
      tl.fromTo("#bc-out", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6, ease: "power2.in" }}, 21.4);
"""
    write_scene(cid, css, html, js)


# ---------------------------------------------------------------- 08 closing (105-124 s)


def closing():
    sh = shapes("gallery_close")
    # only the screens that face this camera
    VIS = [k for k in range(10) if sh[f"s{k}"][0][0] < sh[f"s{k}"][1][0] and all(-50 < x < 1970 and -50 < y < 1130 for x, y in sh[f"s{k}"])]
    assert 6 in VIS and 7 in VIS, VIS
    by = {r["en"]: r for r in ICONS["gallery"]}
    newp = {r["en"]: r for r in ICONS["closing"]}
    order = ["Climate Retrofitter", "Care Technologist", "AI Manager", "Electronic Auditor", "Workplace Redesigner",
             "Longevity Coach", "Connection Worker", "Urban Heat Designer", "Institutional Knowledge Architect", "Human Experience Guardian"]
    screens = ""
    for k in VIS:
        r = by[order[k]]
        screens += "      " + screen_html(f"cs{k}", k + 1, r, total=10) + "\n"
    n1, n2 = newp["Thermal Resilience Specialist"], newp["Water Futures Designer"]

    def nscreen(sid, k, r):
        return (f'<div id="{sid}" class="map gs" data-layout-ignore><div id="{sid}-in" class="gs-in gold">'
                f'<div class="top">PROFILE {k:02d} / 12</div>{r["icon"].replace("ga-ico", "ico")}'
                f'<div class="en">{r["en"]}</div><div class="arx">{r["ar"]}</div><div class="d">Added from new research signals</div>'
                f'<div class="newb">NEW PROFILE</div></div></div>')

    css = """
    #root { position: absolute; inset: 0; overflow: hidden; background: #071a1b; }
    #cl-in { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; background: #fff6e6; }
    #cl-plate { transform-origin: 0 0; }
    #cl-scrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(0deg, rgba(10, 8, 4, 0.6) 0%, rgba(10, 8, 4, 0) 42%), linear-gradient(180deg, rgba(10, 8, 4, 0.45) 0%, rgba(10, 8, 4, 0) 22%); }
    #cl-lbl { left: 200px; top: 96px; color: rgba(251, 246, 236, 0.92); }
    #cl-cnt { position: absolute; left: 200px; top: 150px; font-family: "Plex Mono", monospace; font-size: 26px; letter-spacing: 0.14em; color: var(--hud-gold); opacity: 0; }
    .cl-new { position: absolute; left: 200px; display: flex; align-items: center; gap: 22px; opacity: 0; white-space: nowrap; }
    .cl-new .b { font-family: "Plex Mono", monospace; font-size: 28px; font-weight: 500; letter-spacing: 0.16em; padding: 8px 14px; background: var(--hud-gold); color: #1a1406; }
    .cl-new .t { font-size: 52px; font-weight: 400; color: #fbf6ec; text-shadow: 0 2px 18px rgba(0, 0, 0, 0.55); }
    .cl-new .a { font-family: "Plex Arabic", sans-serif; font-size: 40px; font-weight: 600; color: var(--hud-gold); text-shadow: 0 2px 18px rgba(0, 0, 0, 0.55); }
    #cl-n1 { top: 800px; } #cl-n2 { top: 890px; }
    #cl-ext { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; opacity: 0; }
    #cl-vid, #cl-last { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }
    #cl-dscrim { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
      background: linear-gradient(180deg, rgba(2, 8, 14, 0.7) 0%, rgba(2, 8, 14, 0.1) 34%, rgba(2, 8, 14, 0) 55%, rgba(2, 8, 14, 0.75) 100%); }
    #cl-lock { position: absolute; left: 0; top: 150px; width: 1920px; display: flex; justify-content: center; align-items: center; gap: 44px; white-space: nowrap; color: #f6f1e6; }
    #cl-lock .ar { font-family: "Plex Arabic", sans-serif; font-size: 96px; font-weight: 700; direction: rtl; }
    #cl-lock .bar { width: 4px; height: 110px; background: var(--hud-gold); box-shadow: 0 0 16px var(--hud-gold); }
    #cl-lock .en { font-size: 62px; font-weight: 500; letter-spacing: 0.2em; }
    #cl-tag { position: absolute; left: 0; top: 820px; width: 1920px; display: flex; justify-content: center; gap: 34px; font-size: 50px; font-weight: 300; color: #f6f1e6; white-space: nowrap; }
    #cl-tag span { opacity: 0; }
    #cl-tag b { font-weight: 500; color: var(--hud-gold); }
    #cl-foot { position: absolute; left: 0; top: 930px; width: 1920px; text-align: center; font-size: 26px; font-weight: 300; color: rgba(191, 238, 230, 0.92); opacity: 0; }
""" + SCREEN_CSS + CHAPTER_CSS
    html = f"""
    <div id="cl-plate" class="plate">
      <img class="bg" src="assets/plates/gallery-close.jpg" alt="" />
{screens}      {nscreen("cn6", 11, n1)}
      {nscreen("cn7", 12, n2)}
    </div>
    <div id="cl-scrim"></div>
    <div id="cl-lbl" class="lbl">Future Jobs Gallery · update</div>
    <div id="cl-cnt">PROFILES  10 → 12</div>
    <div class="cl-new" id="cl-n1"><span class="b">NEW PROFILE</span><span class="t">Thermal Resilience Specialist</span><span class="a">أخصائي المرونة الحرارية</span></div>
    <div class="cl-new" id="cl-n2"><span class="b">NEW PROFILE</span><span class="t">Water Futures Designer</span><span class="a">مصمم مستقبل المياه</span></div>
    {chapter("cl", "08", "What comes next")}
    <div id="cl-ext">
      <video id="cl-vid" class="clip" src="assets/footage/closing-dusk.mp4" muted playsinline data-start="8" data-duration="11" data-hf-media-start-basis="local" data-track-index="0"></video>
      <div id="cl-dscrim"></div>
      <div id="cl-lock"><span class="ar">معهد 2050</span><span class="bar"></span><span class="en">THE 2050 INSTITUTE</span></div>
      <div id="cl-tag"><span id="cl-w1">Discover the future.</span><span id="cl-w2">Develop your potential.</span><span id="cl-w3"><b>Become what comes next.</b></span></div>
      <div id="cl-foot">Concept proposal for discussion · Partners, programmes and outcomes shown are illustrative</div>
    </div>
    <div id="cl-in"></div>
"""
    js = f"""
      const SH = {json.dumps(sh)};
      const VIS = {json.dumps(VIS)};
      VIS.forEach(k => {{ if (k !== 6 && k !== 7) H.map("cs" + k, 460, 800, SH["s" + k]); }});
      ["cs6", "cn6"].forEach(id => H.map(id, 460, 800, SH.s6));
      ["cs7", "cn7"].forEach(id => H.map(id, 460, 800, SH.s7));
      tl.fromTo("#cl-in", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.8, ease: "power2.out" }}, 0);
      tl.fromTo("#cl-plate", {{ scale: 1.0 }}, {{ scale: 1.08, duration: 8.6, ease: "none", transformOrigin: "960px 560px" }}, 0);
      VIS.forEach(k => tl.fromTo("#cs" + k + "-in", {{ opacity: 1 }}, {{ opacity: k === 6 || k === 7 ? 1 : 0.85, duration: 0.1 }}, 0));
      tl.fromTo("#cl-lbl", {{ opacity: 0, x: -20 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "power3.out" }}, 0.4);
{chapter_js("cl", 0.5, 7.6)}
      // first new profile: the old screen hands over, the new one deciphers in
      tl.to("#cs6-in", {{ opacity: 0, duration: 0.25, ease: "power2.in" }}, 0.9);
      tl.fromTo("#cn6-in", {{ opacity: 0, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 0.6, ease: "power2.out" }}, 1.1);
      tl.fromTo("#cn6-in .newb", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2, repeat: 3, yoyo: true }}, 1.6);
      tl.set("#cn6-in .newb", {{ opacity: 1 }}, 2.45);
      tl.fromTo("#cl-cnt", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 1.2);
      tl.fromTo("#cl-n1", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, 1.4);
      H.decipher(tl, "#cl-n1 .t", 1.4, 0.9);
      // second new profile
      tl.to("#cs7-in", {{ opacity: 0, duration: 0.25, ease: "power2.in" }}, 2.9);
      tl.fromTo("#cn7-in", {{ opacity: 0, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 0.6, ease: "power2.out" }}, 3.1);
      tl.fromTo("#cn7-in .newb", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2, repeat: 3, yoyo: true }}, 3.6);
      tl.set("#cn7-in .newb", {{ opacity: 1 }}, 4.45);
      tl.fromTo("#cl-n2", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, 3.4);
      H.decipher(tl, "#cl-n2 .t", 3.4, 0.9);
      tl.to(["#cl-n1", "#cl-n2", "#cl-cnt", "#cl-lbl"], {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, 7.7);
      // the institute at dusk
      tl.fromTo("#cl-ext", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.9, ease: "power2.inOut" }}, 8.0);
      tl.fromTo("#cl-lock", {{ opacity: 0, y: 20, filter: "blur(12px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 1.0, ease: "power3.out" }}, 8.7);
      tl.fromTo("#cl-w1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }}, 10.9);
      tl.fromTo("#cl-w2", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }}, 12.4);
      tl.fromTo("#cl-w3", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }}, 14.0);
      tl.fromTo("#cl-foot", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.8, ease: "power2.out" }}, 15.6);
"""
    write_scene("closing", css, html, js)


# ---------------------------------------------------------------- roots


SFX = [
    # (id, file, start, duration, volume)
    ("sfx-sign", "arwes-info.mp3", 2.15, 0.61, 0.35),
    ("sfx-door", "whoosh-cinematic.mp3", 10.4, 2.6, 0.45),
    ("sfx-on1", "arwes-click.mp3", 12.6, 0.144, 0.3),
    ("sfx-on2", "arwes-click.mp3", 13.24, 0.144, 0.25),
    ("sfx-on3", "arwes-click.mp3", 13.88, 0.144, 0.22),
    ("sfx-focus", "arwes-info.mp3", 23.1, 0.61, 0.35),
    ("sfx-screen", "whoosh.mp3", 25.6, 0.57, 0.4),
    ("sfx-wall", "arwes-type.mp3", 27.9, 0.54, 0.3),
    ("sfx-dive", "whoosh-short.mp3", 35.2, 0.57, 0.3),
    ("sfx-new", "arwes-info.mp3", 37.7, 0.61, 0.3),
    ("sfx-valid", "arwes-info.mp3", 40.2, 0.61, 0.38),
    ("sfx-whip1", "whoosh-short.mp3", 42.5, 0.57, 0.3),
    ("sfx-pick", "arwes-click.mp3", 48.6, 0.144, 0.45),
    ("sfx-portal", "whoosh.mp3", 49.0, 0.57, 0.4),
    ("sfx-scan", "arwes-type.mp3", 51.4, 0.54, 0.3),
    ("sfx-allow", "click-soft.mp3", 59.38, 0.37, 0.55),
    ("sfx-prof", "arwes-info.mp3", 60.2, 0.61, 0.3),
    ("sfx-m1", "arwes-click.mp3", 68.2, 0.144, 0.35),
    ("sfx-m2", "arwes-click.mp3", 69.2, 0.144, 0.35),
    ("sfx-m3", "arwes-click.mp3", 70.0, 0.144, 0.35),
    ("sfx-m4", "arwes-click.mp3", 71.0, 0.144, 0.35),
    ("sfx-m5", "arwes-click.mp3", 72.2, 0.144, 0.35),
    ("sfx-u2", "arwes-info.mp3", 74.8, 0.61, 0.32),
    ("sfx-u4", "arwes-info.mp3", 76.6, 0.61, 0.32),
    ("sfx-close", "pop.mp3", 78.9, 0.3, 0.3),
    ("sfx-whip2", "whoosh-short.mp3", 82.4, 0.57, 0.3),
    ("sfx-v1", "arwes-click.mp3", 85.6, 0.144, 0.3),
    ("sfx-v2", "arwes-click.mp3", 87.6, 0.144, 0.3),
    ("sfx-yr", "arwes-type.mp3", 89.75, 0.54, 0.3),
    ("sfx-hero", "whoosh.mp3", 91.3, 0.57, 0.3),
    ("sfx-n1", "arwes-info.mp3", 106.1, 0.61, 0.4),
    ("sfx-n2", "arwes-info.mp3", 108.6, 0.61, 0.4),
    ("sfx-dusk", "whoosh-cinematic.mp3", 112.8, 2.6, 0.25),
]


def root(path, out):
    a = path == "a"
    title = "The 2050 Institute — Path A: Climate Retrofitter" if a else "The 2050 Institute — Path B: Care Technologist"
    kitvars = (
        {"path": "Climate Retrofitter", "m1": "Study guide: climate adaptation", "m2": "Building diagnostics &amp; thermal performance",
         "m2new": "Thermal performance + AI heat mapping", "m3": "Relevant sustainability credentials",
         "m4": "Specialist training: retrofit methods", "m4new": "Retrofit for extreme-heat materials",
         "m5": "Supervised municipal retrofit project", "partner4": "Sector specialists"} if a else
        {"path": "Care Technologist", "m1": "Healthy ageing &amp; digital inclusion guide", "m2": "Assistive technology &amp; accessibility",
         "m2new": "Accessibility for AI voice assistants", "m3": "Relevant safeguarding credentials", "m4": "Practical device workshops",
         "m4new": "Smart-home safety device workshops", "m5": "Supervised community placement", "partner4": "Care-sector specialists"})
    vo = [("o1", 1.2, 9.22), ("o2", 13.0, 9.47), ("o3", 28.0, 12.84), ("o4", 44.0, 3.52),
          (f"{path}1", 51.0, 12.12 if a else 11.46), (f"{path}2", 66.0, 12.12 if a else 10.97), (f"{path}3", 85.0, 9.83 if a else 8.77),
          ("c1a", 105.4, 4.75), ("c1b", 113.6, 6.68)]

    def host(cid, src, start, dur, vars_=None):
        v = f" data-variable-values='{json.dumps(vars_)}'" if vars_ else ""
        return (f'      <div id="{cid}" data-composition-id="{cid}" data-composition-src="{src}"{v} data-start="{start}" '
                f'data-duration="{dur}" data-track-index="0" data-track-kind="graphics" data-width="1920" data-height="1080"></div>')

    hosts = [
        host("arrival", "compositions/arrival.html", 0, 12),
        host("gallery", "compositions/gallery.html", 12, 15),
        host("intel", "compositions/intel.html", 27, 16),
        host("choose", "compositions/choose.html", 43, 7, {"pick": path}),
        host(f"{path}-match", f"compositions/{path}-match.html", 50, 15),
        host("kit", "compositions/kit.html", 65, 18, kitvars),
        host(f"{path}-become", f"compositions/{path}-become.html", 83, 22),
        host("closing", "compositions/closing.html", 105, 19),
    ]
    audio = [f'      <audio id="music" class="clip" src="assets/music/score-{path}.mp3" data-start="0" data-duration="124" data-volume="0.5" data-track-index="4"></audio>']
    for (n, s, d) in vo:
        audio.append(f'      <audio id="vo-{n}" class="clip" src="assets/voice/{n}.wav" data-start="{s}" data-duration="{d}" data-volume="1" data-track-index="1"></audio>')
    for k, (i, f, s, d, v) in enumerate(SFX):
        audio.append(f'      <audio id="{i}" class="clip" src="assets/sfx/{f}" data-start="{s}" data-duration="{d}" data-volume="{v}" data-track-index="{2 + k % 2}"></audio>')
    doc = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>{title}</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <link rel="stylesheet" href="assets/theme.css" />
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="124" data-width="1920" data-height="1080">
{chr(10).join(hosts)}
{chr(10).join(audio)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    open(os.path.join(ROOT, out), "w").write(doc)


if __name__ == "__main__":
    arrival()
    gallery()
    intel()
    choose()
    match("a")
    match("b")
    kit()
    become("a")
    become("b")
    closing()
    root("a", "index.html")
    root("b", "variants/care-technologist.html")
    print("scenes written")
