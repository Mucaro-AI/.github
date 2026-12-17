# Builds the art for the Tinta and Plumín READMEs: a banner for each and an
# animated demo (SVG + SMIL, so it plays inside a README <img>), in dark and
# light variants on a transparent background.
# Rebuild: python3 tools/repo_art.py tools/raster-repos.json OUT_DIR
# raster-repos.json holds text rasterized in Schibsted Grotesk by a browser;
# the demo completions are real Plumín 2026.12 outputs (`tinta --complete`).
import base64, json, struct, sys

R = json.load(open(sys.argv[1])); OUT = sys.argv[2]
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
            if k in open_:
                done.append(open_[k])
            open_[k] = [x, y, 1, n]
    done += open_.values()
    return "".join(f"M{x} {y}h{n}v{h}h-{n}z" for x, y, h, n in done)


def text(key, x, baseline, color, anchor="start", extra=""):
    t = R[key]
    if anchor == "middle":
        x -= t["w"] / 2
    if anchor == "end":
        x -= t["w"]
    paths = "".join(f'<path fill-opacity="{o}" d="{rects(runs(l))}"/>' for o, l in zip(OPACITY, t["lv"]) if l)
    return f'<g fill="{color}" transform="translate({x:.2f} {baseline}) scale({1 / t["ss"]})"{extra}>{paths}</g>'


def owl(x, y, p):
    return (f'<g transform="translate({x} {y}) scale(2)">'
            f'<circle cx="6.5" cy="7" r="6" fill="none" stroke="{p["INK"]}" stroke-width="1.2"/>'
            f'<circle cx="19.5" cy="7" r="6" fill="none" stroke="{p["INK"]}" stroke-width="1.2"/>'
            f'<rect x="5" y="5.5" width="3" height="3" fill="{p["AMBER"]}"/>'
            f'<rect x="18" y="5.5" width="3" height="3" fill="{p["AMBER"]}"/></g>')


def svg(w, h, label, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'<style>{style}@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important }} }}</style>\n{body}\n</svg>\n')


def discrete(attr, dur, steps):
    """SMIL animation holding each (time, value) until the next; times in seconds."""
    steps = sorted(steps)
    if steps[0][0] > 0:
        steps.insert(0, (0, steps[0][1]))
    kt = ";".join(f"{t / dur:.4f}" for t, _ in steps)
    vs = ";".join(str(v) for _, v in steps)
    return f'<animate attributeName="{attr}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vs}"/>'


def fade(dur, out_at):
    """Whole-loop opacity: visible, then fading out at the end of the loop."""
    return (f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
            f'keyTimes="0;{out_at / dur:.4f};{(out_at + .4) / dur:.4f};1" values="1;1;0;0"/>')


BLINK = ".caret { animation: blink 1.1s steps(1) infinite; } @keyframes blink { 0%, 55% { opacity: 1 } 56%, 100% { opacity: 0 } }"


def tinta_demo(p):
    """Typing in a text field; three real suggestions appear and Tab accepts each."""
    s, x0, base, char = R["sentence"], 40, 63, 0.085
    pre = s["pre"]
    # (typed up to index, ghost key, accepted up to index)
    beats = [(18, "g1", 23), (32, "g2", 35), (44, "g3", 46)]
    t, at, width, caret, ghosts = 0.5, 0, [], [], []
    for upto, g, acc in beats:
        for i in range(at + 1, upto + 1):
            t += char
            width.append((t, pre[i]))
        show, press = t + 0.3, t + 1.5
        ghosts.append((g, pre[upto], show, press, press + 0.18))
        t = press + 0.18
        width.append((t, pre[acc]))
        at = acc
        t += 0.35
    end = t + 2.2
    dur = round(end + 0.8, 2)
    width = [(0, 0)] + width
    clip = discrete("width", dur, [(tt, f"{w + 3:.1f}" if w < pre[-1] else "2000") for tt, w in width])
    cx = discrete("x", dur, [(tt, f"{x0 + w + 2:.1f}") for tt, w in width])
    parts = [f'<clipPath id="typed"><rect x="{x0 - 6}" y="0" height="100" width="0">{clip}</rect></clipPath>',
             f'<rect x="1" y="2" width="1278" height="96" rx="14" fill="{p["FILL"]}" stroke="{p["LINE"]}" stroke-width="1.5"/>',
             f'<g clip-path="url(#typed)">{text("sentence", x0, base, p["INK"])}</g>']
    for g, gx, show, press, gone in ghosts:
        x = x0 + gx + 5
        kx = x + R[g]["w"] + 18
        kw = R["tab"]["w"] + 26
        vis = discrete("opacity", dur, [(0, 0), (show, 1), (gone, 0)])
        hit = discrete("stroke", dur, [(0, p["KEY"]), (press, p["AMBER"]), (gone, p["KEY"])])
        parts.append(f'<g opacity="0">{vis}{text(g, x, base, p["GHOST"])}'
                     f'<rect x="{kx:.1f}" y="{base - 26}" width="{kw:.1f}" height="34" rx="8" fill="none" stroke="{p["KEY"]}" stroke-width="1.5">{hit}</rect>'
                     f'{text("tab", kx + 13, base - 3, p["MUTED"])}</g>')
    parts.append(f'<rect class="caret" x="{x0 + 2}" y="{base - 31}" width="2.5" height="40" fill="{p["AMBER"]}">{cx}</rect>')
    body = f'<g>{fade(dur, end)}{"".join(parts)}</g>'
    return svg(1280, 100, "Tinta demo: typing 'Can you help me wr', the gray suggestion 'ite a' appears and Tab accepts it; then 'ail' and 'am'.", body, BLINK)


def plumin_demo(p):
    """Three languages: a prompt is typed, Plumín's real completion appears with its latency."""
    rows = [("EN", "en", "en_c", "ms_en"), ("ES", "es", "es_c", "ms_es"), ("FR", "fr", "fr_c", "ms_fr")]
    x0, char, t, parts, row_h = 70, 0.06, 0.5, [], 70
    timeline = []
    for i, (lang, k, c, ms) in enumerate(rows):
        n = len(R[k]["pre"]) - 1
        steps = [(0, 0)]
        for j in range(1, n + 1):
            t += char
            steps.append((t, R[k]["pre"][j]))
        timeline.append((i, lang, k, c, ms, steps, t + 0.25))
        t += 0.9
    end = t + 2.2
    dur = round(end + 0.8, 2)
    for i, lang, k, c, ms, steps, done in timeline:
        base = 44 + i * row_h
        full = R[k]["pre"][-1]
        clip = discrete("width", dur, [(tt, f"{w + 3:.1f}" if w < full else "2000") for tt, w in steps])
        show = discrete("opacity", dur, [(0, 0), (done, 1)])
        pill_w = R[lang]["w"] + 20
        parts.append(f'<rect x="1" y="{base - 25}" width="{pill_w:.1f}" height="30" rx="15" fill="none" stroke="{p["LINE"]}" stroke-width="1.5"/>'
                     f'{text(lang, 11, base - 4, p["MUTED"])}'
                     f'<clipPath id="row{i}"><rect x="{x0 - 6}" y="{base - 40}" height="60" width="0">{clip}</rect></clipPath>'
                     f'<g clip-path="url(#row{i})">{text(k, x0, base, p["INK"])}</g>'
                     f'<g opacity="0">{show}{text(c, x0 + R[k]["w"], base, p["GHOST"])}{text(ms, 1278, base - 2, p["AMBER"], "end")}</g>')
        if i < 2:
            parts.append(f'<rect x="0" y="{base + 23}" width="1280" height="1" fill="{p["LINE"]}"/>')
    body = f'<g>{fade(dur, end)}{"".join(parts)}</g>'
    return svg(1280, 44 + 2 * row_h + 24, "Plumín completing prompts in English, Spanish and French, each in a few milliseconds.", body)


def banner(p, name, tag, extra_h=0, caret=False):
    w = R[name]["w"]
    body = owl(1, 20, p) + text("brand", 69, 45, p["INK"])
    body += text(name, 640, 205, p["INK"], "middle")
    if caret:
        body += f'<rect class="caret" x="{640 + w / 2 + 8:.1f}" y="118" width="5" height="98" fill="{p["AMBER"]}"/>'
    body += text(tag, 640, 268, p["MUTED"], "middle")
    return body, 300 + extra_h


for theme, p in THEMES.items():
    body, h = banner(p, "tinta", "tinta_tag", caret=True)
    open(f"{OUT}/tinta-banner-{theme}.svg", "w").write(svg(1280, h, "tinta: ghost-text autocomplete for the whole Linux desktop.", body, BLINK))
    body, h = banner(p, "plumin", "plumin_tag", extra_h=130)
    for i, (num, lab) in enumerate([("s1", "s1l"), ("s2", "s2l"), ("s3", "s3l")]):
        cx = 640 + (i - 1) * 340
        body += text(num, cx, 360, p["INK"], "middle") + text(lab, cx, 392, p["MUTED"], "middle")
    open(f"{OUT}/plumin-banner-{theme}.svg", "w").write(svg(1280, h, "plumín: a 4 MB language model that finishes your sentences. 4 MB with its tokenizer, 0.5 ms per token on one CPU thread, 19% fewer keystrokes.", body))
    open(f"{OUT}/tinta-demo-{theme}.svg", "w").write(tinta_demo(p))
    open(f"{OUT}/plumin-demo-{theme}.svg", "w").write(plumin_demo(p))
