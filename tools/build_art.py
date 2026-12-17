# Builds profile/assets/*.svg. Usage: build_art.py RASTER.json OUT_DIR, where RASTER.json
# holds text rasterized in Schibsted Grotesk by a browser (runs per alpha level).
# Rebuild: python3 tools/build_art.py tools/raster.json profile/assets
import base64, json, struct, sys
R = json.load(open(sys.argv[1])); OUT = sys.argv[2]
# Transparent background, so the art sits on GitHub's own page color; one
# palette per GitHub theme (the README picks with prefers-color-scheme).
THEMES = {
    "dark": dict(INK="#ece8df", MUTED="#a9a59b", GHOST="#7d7a72", LINE="#30363d", KEY="#484f58", FILL="#ffffff06", AMBER="#f2a93b"),
    "light": dict(INK="#1f2328", MUTED="#59636e", GHOST="#9198a1", LINE="#d1d9e0", KEY="#c8d1da", FILL="#f6f8fa", AMBER="#d4891a"),
}
OPACITY = [0.38, 0.62, 0.82, 1]

def runs(b64):
    b = base64.b64decode(b64)
    return [struct.unpack_from("<3h", b, i) for i in range(0, len(b), 6)]

def rects(rs):
    """Merge runs with the same x and length in consecutive rows into rectangles."""
    open_, done = {}, []
    for x, y, n in sorted(rs, key=lambda r: (r[1], r[0])):
        k = (x, n)
        if k in open_ and open_[k][1] + open_[k][2] == y:
            open_[k][2] += 1
        else:
            if k in open_: done.append(open_[k])
            open_[k] = [x, y, 1, n]
    done += open_.values()
    return "".join(f"M{x} {y}h{n}v{h}h-{n}z" for x, y, h, n in done)

def text(key, x, baseline, color, anchor="start"):
    t = R[key]; ss = t["ss"]
    if anchor == "middle": x -= t["w"] / 2
    if anchor == "end": x -= t["w"]
    paths = "".join(f'<path fill-opacity="{o}" d="{rects(runs(l))}"/>' for o, l in zip(OPACITY, t["lv"]) if l)
    return f'<g fill="{color}" transform="translate({x:.2f} {baseline}) scale({1/ss})">{paths}</g>'

def cells(cs, cell):
    rows = {}
    for x, y in cs: rows.setdefault(y, set()).add(x)
    d = []
    for y, xs in rows.items():
        xs = sorted(xs); i = 0
        while i < len(xs):
            j = i
            while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1: j += 1
            d.append(f"M{xs[i]*cell} {y*cell}h{(j-i+1)*cell}v{cell}h-{(j-i+1)*cell}z"); i = j + 1
    return "".join(d)

for theme, pal in THEMES.items():
    globals().update(pal)
    OWL = (f'<g transform="translate(1 20) scale(2)" aria-hidden="true">'
           f'<circle cx="6.5" cy="7" r="6" fill="none" stroke="{INK}" stroke-width="1.2"/>'
           f'<circle cx="19.5" cy="7" r="6" fill="none" stroke="{INK}" stroke-width="1.2"/>'
           f'<rect class="eye" x="5" y="5.5" width="3" height="3" fill="{AMBER}"/>'
           f'<rect class="eye" x="18" y="5.5" width="3" height="3" fill="{AMBER}"/></g>')

    # Banner: the site's hero in one frame, with the wordmark caught mid-scatter.
    w = R["word"]
    ink = [(c[0], c[1]) for c in w["cells"] if not c[2]]
    amber = [(c[0], c[1]) for c in w["cells"] if c[2]]
    banner = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 340" width="1280" height="340" role="img" aria-label="Mucaro. Small models, sharp sight. An AI lab building small models that punch well above their size.">
    <style>
    .eye {{ animation: blink 6s steps(1) infinite; transform-box: fill-box; transform-origin: center; }}
    @keyframes blink {{ 0%, 96% {{ transform: scaleY(1) }} 97%, 98% {{ transform: scaleY(.15) }} }}
    @media (prefers-reduced-motion: reduce) {{ .eye {{ animation: none }} }}
    </style>
    {OWL}
    {text("brand", 69, 45, INK)}
    {text("email", 1278, 43, MUTED, "end")}
    {text("h1a", 640, 176, INK, "middle")}
    {text("h1b", 640, 247, INK, "middle")}
    {text("lede", 640, 306, MUTED, "middle")}
    </svg>
    '''
    open(f"{OUT}/banner-{theme}.svg", "w").write(banner)

    # Tinta: a text field with a suggestion in gray after an amber caret.
    typed, ghost, tab = R["typed"], R["ghost"], R["tab"]
    x0, base = 40, 63
    cx = x0 + typed["w"] + 3
    gx = cx + 5
    kx = gx + ghost["w"] + 18
    kw = tab["w"] + 26
    tinta = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 100" width="1280" height="100" role="img" aria-label="Tinta: typing 'Can you help me wr' shows 'ite a' in gray after the caret; Tab accepts it.">
    <style>
    .caret {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes blink {{ 0%, 55% {{ opacity: 1 }} 56%, 100% {{ opacity: 0 }} }}
    @media (prefers-reduced-motion: reduce) {{ .caret {{ animation: none }} }}
    </style>
    <rect x="1" y="2" width="1278" height="96" rx="14" fill="{FILL}" stroke="{LINE}" stroke-width="1.5"/>
    {text("typed", x0, base, INK)}
    <rect class="caret" x="{cx:.1f}" y="{base-31}" width="2.5" height="40" fill="{AMBER}"/>
    {text("ghost", gx, base, GHOST)}
    <rect x="{kx:.1f}" y="{base-26}" width="{kw:.1f}" height="34" rx="8" fill="none" stroke="{KEY}" stroke-width="1.5"/>
    {text("tab", kx + 13, base - 3, MUTED)}
    </svg>
    '''
    open(f"{OUT}/tinta-{theme}.svg", "w").write(tinta)
