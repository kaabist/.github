"""Writes the animated SVGs of the organisation profile, light and dark:

  profile/assets/banner-{theme}.svg  four terminal scenes with the kaab CLI's real output format
  profile/assets/heal-{theme}.svg    a locator that moves, and how a job finds it again

Scene 1 is a real run (examples/books.schema.json against books.toscrape.com); the others show
programs of a shop and a portal with the exact lines the CLI prints for them.

Run: python3 scripts/banner.py
"""

from pathlib import Path

THEMES = {
    "dark": dict(
        bg="#0d1117", card="#161b22", border="#30363d", text="#e6edf3", dim="#8b949e",
        faint="#484f58", accent="#4d8ef7", ok="#3fb950", warn="#d29922", bad="#f85149",
        key="#79c0ff", str="#a5d6ff", num="#ffa657", page="#1c2330",
        dots=("#ff5f57", "#febc2e", "#28c840"),
    ),
    "light": dict(
        bg="#ffffff", card="#f6f8fa", border="#d0d7de", text="#1f2328", dim="#656d76",
        faint="#afb8c1", accent="#2563eb", ok="#1a7f37", warn="#9a6700", bad="#cf222e",
        key="#0550ae", str="#0a3069", num="#953800", page="#ffffff",
        dots=("#ff5f57", "#febc2e", "#28c840"),
    ),
}

MARK = (
    "M71.9 0C32.2 0 0 32.1 0 71.8C0 111.5 32.2 143.7 71.9 143.7C86.8 143.7 100.7 139.2 112.1 "
    "131.4C113.5 138.9 120 144.5 127.8 144.5C136.6 144.5 143.8 137.3 143.8 128.6V67.6C143.8 66.4 "
    "143.667 65.2 143.4 64C139.5 28 109 0 71.9 0ZM71.9 112.4C49.9 112.4 32 94.6 32 72.5C32 50.4 "
    "49.9 32.6 71.9 32.6C94 32.6 111.9 50.4 111.9 72.5C111.9 94.6 94 112.4 71.9 112.4Z"
    "M238 0.2C200.9 0.2 170.4 28.3 166.5 64.3C166.233 65.433 166.1 66.633 166.1 67.9V128.8C166.1 "
    "137.6 173.3 144.8 182 144.8C189.8 144.8 196.4 139.1 197.7 131.7C209.2 139.4 223.1 144 238 "
    "144C277.7 144 309.8 111.8 309.8 72.1C309.8 32.4 277.6 0.2 238 0.2ZM236.3 112.7C214.2 112.7 "
    "196.4 94.8 196.4 72.7C196.4 50.7 214.2 32.8 236.3 32.8C258.4 32.8 276.2 50.7 276.2 72.7C276.2 "
    "94.8 258.4 112.7 236.3 112.7Z"
)

MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Anim:
    """Collects CSS keyframes on one loop; every time is in seconds from the loop's start."""

    def __init__(self, cycle: float):
        self.cycle = cycle
        self.css: list[str] = []
        self.n = 0

    def p(self, t: float) -> str:
        return f"{max(0.0, min(t, self.cycle)) / self.cycle * 100:.3f}%"

    def _rule(self, frames: str, timing: str = "linear") -> str:
        self.n += 1
        k = f"a{self.n}"
        self.css.append(f"@keyframes {k}{{{frames}}}.{k}{{animation:{k} {self.cycle}s {timing} infinite}}")
        return k

    def window(self, on: float, off: float, fade: float = 0.25, rise: bool = False) -> str:
        """Hidden, then visible from `on` to `off`, then hidden again."""
        hidden = "opacity:0;transform:translateY(5px)" if rise else "opacity:0"
        return self._rule(
            f"0%,{self.p(on)}{{{hidden}}}{self.p(on + fade)},{self.p(off)}{{opacity:1;transform:none}}"
            f"{self.p(off + fade)},100%{{opacity:0}}"
        )

    def typing(self, on: float, done: float, off: float, width: float, chars: int) -> str:
        """A clip rectangle that uncovers a command one character at a time."""
        return self._rule(
            f"0%,{self.p(on)}{{width:0;animation-timing-function:steps({chars},end)}}"
            f"{self.p(done)},{self.p(off)}{{width:{width:.0f}px}}{self.p(off + 0.01)},100%{{width:0}}"
        )

    def pulse(self, at: float, length: float = 2.0, peak: float = 0.18) -> str:
        return self._rule(
            f"0%,{self.p(at)}{{opacity:0}}{self.p(at + 0.3)}{{opacity:{peak}}}"
            f"{self.p(at + length)},100%{{opacity:0}}",
            "ease-out",
        )

    def grow(self, on: float, off: float, width: float) -> str:
        return self._rule(
            f"0%,{self.p(on)}{{width:0}}{self.p(off)}{{width:{width:.0f}px}}{self.p(off + 0.01)},100%{{width:0}}"
        )

    def style(self) -> str:
        return (
            "<style>"
            f"text{{font-family:{MONO};font-size:15px}}.s{{font-family:{SANS}}}"
            "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1s step-end infinite}"
            + "".join(self.css)
            + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        )


# ── the terminal banner ─────────────────────────────────────────────────────────────────────────

JOB = "job_01m8xyq3d7k2v9c4n6t8w0r5za"
PRP = "prp_01m8xyr6b2f4h8j0m3p5s7v9xc"


def j(indent: int, key: str | None, value: str | None = None, kind: str = "str", tail: str = ""):
    """One line of pretty-printed JSON, as (text, colour) runs."""
    runs = [(" " * indent, "text")]
    if key is not None:
        runs += [(f'"{key}"', "key"), (": ", "text")]
    if value is not None:
        runs.append((value, kind if kind in ("str", "num") else "text"))
    if tail:
        runs.append((tail, "text"))
    return runs


def cmd(s: str):
    return ("$", s)


SCENES = [
    dict(
        title="Any page into typed JSON.",
        note="A real run: twenty books, parsed prices, one credit.",
        lines=[
            cmd("kaab jobs run --url https://books.toscrape.com --extract @books.schema.json --wait 30 | jq '.books[0]'"),
            [("job_01m8xxwvs9svwqxajqsf5qsnwj ", "dim"), ("succeeded", "ok"), (" in 1.1 s · http · 1 credit", "dim")],
            [("{", "text")],
            j(2, "in_stock", "true", "num", ","),
            j(2, "price", "{", "punct"),
            j(4, "amount", "51.77", "num", ","),
            j(4, "currency", '"GBP"'),
            [("  },", "text")],
            j(2, "title", '"A Light in the Attic"', tail=","),
            j(2, "url", '"https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"'),
            [("}", "text")],
        ],
        highlight=5,
        length=10.0,
    ),
    dict(
        title="A site changed overnight.",
        note="The price's selector stopped matching. The job found it anyway.",
        lines=[
            cmd("kaab jobs run --program shop-prices@production --wait 30 --json | jq '{status, data, warnings: [.warnings[].code]}'"),
            [("{", "text")],
            j(2, "status", '"succeeded"', tail=","),
            j(2, "data", "{", "punct"),
            j(4, "title", '"Headphones Classic 101"', tail=","),
            j(4, "price", "{", "punct"),
            j(6, "amount", "1337.4", "num", ","),
            j(6, "currency", '"TRY"'),
            [("    }", "text")],
            [("  },", "text")],
            j(2, "warnings", "[", "punct"),
            j(4, None, '"healed_locator_used"'),
            [("  ]", "text")],
            [("}", "text")],
        ],
        highlight=11,
        length=11.0,
    ),
    dict(
        title="Keep the fix.",
        note="Healing filed a proposal. One approval publishes it as a new version.",
        lines=[
            cmd("kaab proposals list"),
            [("ID                              KIND      STATUS   PROGRAM      TARGET         CONFIDENCE  SOURCE", "dim")],
            [(f"{PRP}  relocate  ", "text"), ("pending", "warn"), ("  shop-prices  extract.price  ", "text"),
             ("0.94", "num"), ("        heuristic", "text")],
            cmd(f"kaab proposals approve {PRP} --promote"),
            [(f"{PRP} ", "text"), ("approved", "ok")],
        ],
        highlight=4,
        length=10.0,
    ),
    dict(
        title="A login asks for a code.",
        note="The job parks until a person answers, then finishes the run.",
        lines=[
            cmd("kaab jobs run --program portal-invoices@production --session acme --wait 60"),
            [(f"{JOB} ", "dim"), ("awaiting_input", "warn"), (" in 8.2 s · browser", "dim")],
            [(f'{JOB} is waiting for "otp": kaab jobs input {JOB} otp=<value>', "dim")],
            cmd(f"kaab jobs input {JOB} otp=482913"),
            [(f"{JOB} ", "text"), ("running", "accent")],
            cmd(f"kaab jobs get {JOB} --json | jq '{{status, invoices: (.data.invoices | length)}}'"),
            [("{", "text")],
            j(2, "status", '"succeeded"', tail=","),
            j(2, "invoices", "12", "num"),
            [("}", "text")],
        ],
        highlight=7,
        length=15.0,
    ),
]

CHAR_W = 9.03  # one 15 px monospace cell
LINE_H = 24


def terminal_banner(c: dict) -> str:
    W, H = 1280, 640
    a = Anim(sum(sc["length"] for sc in SCENES))
    tx, ty = 88, 222
    body: list[str] = []

    start = 0.0
    for si, scene in enumerate(SCENES):
        if si:
            start += SCENES[si - 1]["length"]
        end = start + scene["length"] - 0.6
        t = start + 0.6
        rows: list[str] = []
        lines = scene["lines"]
        for li, line in enumerate(lines):
            y = ty + li * LINE_H
            if isinstance(line, tuple):
                text = line[1]
                dur = min(2.0, 0.022 * len(text) + 0.35)
                clip = f"c{si}_{li}"
                k = a.typing(t, t + dur, end, (len(text) + 1) * CHAR_W, len(text))
                vis = a.window(t, end, 0.01)
                last = li == len(lines) - 1
                cur = a.window(t + dur, end if last else t + dur + 0.7, 0.01)
                rows.append(
                    f'<clipPath id="{clip}"><rect class="{k}" x="{tx + 2 * CHAR_W:.1f}" y="{y - 17}" height="{LINE_H}" width="0"/></clipPath>'
                    f'<g class="{vis}"><text x="{tx}" y="{y}" fill="{c["accent"]}" font-weight="700">$</text>'
                    f'<text x="{tx + 2 * CHAR_W:.1f}" y="{y}" fill="{c["text"]}" clip-path="url(#{clip})" xml:space="preserve">{esc(text)}</text></g>'
                    f'<g class="{cur}"><rect class="blink" x="{tx + (len(text) + 3) * CHAR_W:.1f}" y="{y - 14}" width="8" height="18" fill="{c["accent"]}"/></g>'
                )
                t += dur + 0.6
            else:
                k = a.window(t, end, 0.12, rise=True)
                spans = "".join(f'<tspan fill="{c[col]}">{esc(s)}</tspan>' for s, col in line)
                rows.append(f'<text class="{k}" x="{tx}" y="{y}" xml:space="preserve">{spans}</text>')
                if li == scene["highlight"]:
                    p = a.pulse(t + 0.1, 2.4)
                    rows.insert(0, f'<rect class="{p}" x="{tx - 14}" y="{y - 18}" width="{W - 2 * tx + 28}" height="{LINE_H + 2}" rx="5" fill="{c["accent"]}"/>')
                t += 0.09
        body.append("".join(rows))

        cap = a.window(start + 0.2, end, 0.35, rise=True)
        body.append(
            f'<g class="{cap}"><text class="s" x="{W - 60}" y="76" text-anchor="end" fill="{c["text"]}" font-weight="600" style="font-size:20px">'
            f'<tspan fill="{c["accent"]}">{si + 1:02d}</tspan>  {esc(scene["title"])}</text>'
            f'<text class="s" x="{W - 60}" y="104" text-anchor="end" fill="{c["dim"]}" style="font-size:15px">{esc(scene["note"])}</text></g>'
        )
        gap = 12
        seg = (W - 120 - gap * (len(SCENES) - 1)) / len(SCENES)
        sx = 60 + si * (seg + gap)
        g = a.grow(start, start + scene["length"] - 0.05, seg)
        body.append(
            f'<rect x="{sx:.1f}" y="{H - 36}" width="{seg:.1f}" height="4" rx="2" fill="{c["border"]}"/>'
            f'<rect class="{g}" x="{sx:.1f}" y="{H - 36}" height="4" rx="2" fill="{c["accent"]}" width="0"/>'
        )

    dots = "".join(f'<circle cx="{82 + i * 22}" cy="166" r="6.5" fill="{d}"/>' for i, d in enumerate(c["dots"]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Kaabist: web automation that keeps working when sites change. Four kaab CLI sessions: a page read into JSON, a job that heals a moved selector, the fix approved, and a login that waits for a one-time code.">
{a.style()}
<defs>
<radialGradient id="g" cx="0.9" cy="0" r="0.9"><stop offset="0" stop-color="{c['accent']}" stop-opacity=".18"/><stop offset="1" stop-color="{c['accent']}" stop-opacity="0"/></radialGradient>
<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{c['border']}"/></pattern>
</defs>
<rect width="{W}" height="{H}" rx="18" fill="{c['bg']}"/>
<rect width="{W}" height="{H}" rx="18" fill="url(#grid)" opacity=".5"/>
<rect width="{W}" height="{H}" rx="18" fill="url(#g)"/>
<g transform="translate(60 50) scale(0.27)" fill="{c['text']}"><path d="{MARK}"/></g>
<text class="s" x="160" y="80" fill="{c['text']}" font-weight="700" style="font-size:34px;letter-spacing:-.5px">Kaabist</text>
<text class="s" x="160" y="108" fill="{c['dim']}" style="font-size:18px">Web automation that keeps working when sites change.</text>
<rect x="60" y="140" width="{W - 120}" height="{H - 196}" rx="12" fill="{c['card']}" stroke="{c['border']}"/>
{dots}
<line x1="60" y1="188" x2="{W - 60}" y2="188" stroke="{c['border']}"/>
<text x="{W - 80}" y="171" fill="{c['dim']}" text-anchor="end" style="font-size:13px">kaab</text>
{"".join(body)}
</svg>
"""


# ── the healing explainer ───────────────────────────────────────────────────────────────────────


def heal_svg(c: dict) -> str:
    W, H = 1280, 470
    a = Anim(15.0)
    px, py, pw, ph = 60, 40, 600, 390

    def box(x, y, w, h, colour, cls, dash=True, label=None, label_colour=None, label_y=None):
        d = ' stroke-dasharray="6 5"' if dash else ""
        lab = ""
        if label:
            ly = label_y if label_y is not None else y - 8
            lab = f'<text x="{x}" y="{ly}" fill="{label_colour or colour}" font-weight="600" style="font-size:13px">{esc(label)}</text>'
        return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" '
                f'stroke="{colour}" stroke-width="2"{d}/>{lab}</g>')

    redesign = 4.0
    end = 14.4
    before = a.window(0, redesign, 0.35)
    after = a.window(redesign, end, 0.35)
    img = c["border"]
    page_before = (
        f'<g class="{before}">'
        f'<rect x="{px + 30}" y="{py + 70}" width="230" height="230" rx="8" fill="{img}" opacity=".6"/>'
        f'<text class="s" x="{px + 285}" y="{py + 100}" fill="{c["text"]}" font-weight="700" style="font-size:21px">Headphones Classic 101</text>'
        f'<rect x="{px + 285}" y="{py + 118}" width="260" height="10" rx="5" fill="{c["faint"]}"/>'
        f'<rect x="{px + 285}" y="{py + 138}" width="210" height="10" rx="5" fill="{c["faint"]}"/>'
        f'<text class="s" x="{px + 296}" y="{py + 214}" fill="{c["text"]}" font-weight="700" style="font-size:28px">₺1.337,40</text>'
        f'<rect x="{px + 285}" y="{py + 252}" width="140" height="38" rx="8" fill="{c["accent"]}"/>'
        f'<text class="s" x="{px + 355}" y="{py + 277}" fill="#fff" text-anchor="middle" style="font-size:15px">Add to cart</text>'
        "</g>"
    )
    page_after = (
        f'<g class="{after}">'
        f'<text class="s" x="{px + 30}" y="{py + 96}" fill="{c["text"]}" font-weight="700" style="font-size:21px">Headphones Classic 101</text>'
        f'<text class="s" x="{px + 40}" y="{py + 141}" fill="{c["text"]}" font-weight="700" style="font-size:26px">₺1.337,40</text>'
        f'<rect x="{px + 212}" y="{py + 121}" width="86" height="24" rx="12" fill="{c["ok"]}" opacity=".2"/>'
        f'<text class="s" x="{px + 255}" y="{py + 138}" fill="{c["ok"]}" text-anchor="middle" style="font-size:13px">In stock</text>'
        f'<rect x="{px + 30}" y="{py + 172}" width="300" height="190" rx="8" fill="{img}" opacity=".6"/>'
        f'<rect x="{px + 350}" y="{py + 178}" width="220" height="10" rx="5" fill="{c["faint"]}"/>'
        f'<rect x="{px + 350}" y="{py + 198}" width="180" height="10" rx="5" fill="{c["faint"]}"/>'
        f'<rect x="{px + 350}" y="{py + 218}" width="200" height="10" rx="5" fill="{c["faint"]}"/>'
        f'<rect x="{px + 350}" y="{py + 322}" width="150" height="40" rx="8" fill="{c["accent"]}"/>'
        f'<text class="s" x="{px + 425}" y="{py + 348}" fill="#fff" text-anchor="middle" style="font-size:15px">Add to cart</text>'
        "</g>"
    )

    old_ok = box(px + 285, py + 184, 172, 42, c["ok"], a.window(0.8, redesign, 0.2), label=".price-box  ✓", label_y=py + 177)
    old_miss = box(px + 285, py + 184, 172, 42, c["bad"], a.window(redesign + 0.4, 7.2, 0.2), label=".price-box  ✗ not found", label_y=py + 177)
    cands = [
        box(px + 22, py + 72, 290, 34, c["faint"], a.window(6.0, 8.2, 0.15), label="title  0.12", label_colour=c["dim"], label_y=py + 66),
        box(px + 206, py + 116, 98, 34, c["faint"], a.window(6.4, 8.2, 0.15), label="badge  0.31", label_colour=c["dim"], label_y=py + 166),
        box(px + 344, py + 314, 162, 56, c["faint"], a.window(6.8, 8.2, 0.15), label="button  0.08", label_colour=c["dim"], label_y=py + 308),
        box(px + 30, py + 113, 168, 40, c["faint"], a.window(7.2, 8.2, 0.15)),
    ]
    found = box(px + 30, py + 113, 168, 40, c["accent"], a.window(8.2, end, 0.2), dash=False,
                label='[data-testid="price"]  0.94', label_colour=c["accent"], label_y=py + 168)
    glow = a.pulse(8.2, 1.6, 0.25)
    found_glow = f'<rect class="{glow}" x="{px + 24}" y="{py + 107}" width="180" height="52" rx="9" fill="{c["accent"]}"/>'

    a.n += 1
    sweep = f"a{a.n}"
    a.css.append(
        f"@keyframes {sweep}{{0%,{a.p(5.0)}{{transform:translateY(0)}}{a.p(8.0)},100%{{transform:translateY({ph - 70}px)}}}}"
        f".{sweep}{{animation:{sweep} {a.cycle}s ease-in-out infinite}}"
    )
    scan = a.window(5.0, 8.0, 0.2)
    beam = (
        f'<g class="{scan}"><g class="{sweep}"><rect x="{px + 1}" y="{py + 20}" width="{pw - 2}" height="32" fill="url(#beam)"/>'
        f'<rect x="{px + 1}" y="{py + 50}" width="{pw - 2}" height="2" fill="{c["accent"]}"/></g></g>'
    )

    rx = px + pw + 50
    events = [
        (0.8, redesign, "goto", "shop.example.com/p/1", "ok", "ok"),
        (1.4, redesign, "extract", "price  .price-box", "ok", "ok"),
        (redesign + 0.5, end, "goto", "shop.example.com/p/1", "ok", "ok"),
        (redesign + 1.0, end, "extract", "price  .price-box", "moved", "warn"),
        (5.4, end, "heal", "scoring the page's candidates", "", "dim"),
        (8.3, end, "heal", '[data-testid="price"]  0.94', "healed", "accent"),
        (9.2, end, "warning", "healed_locator_used", "", "warn"),
        (10.1, end, "proposal", "relocate  extract.price", "pending", "warn"),
        (11.8, end, "proposal", "approved, published as v4", "approved", "ok"),
    ]
    slots = [0, 1, 0, 1, 2, 3, 4, 5, 6]
    tl = [
        f'<text class="s" x="{rx}" y="{py + 20}" fill="{c["dim"]}" font-weight="600" style="font-size:12px;letter-spacing:1.5px">WHAT THE JOB RECORDS</text>',
        f'<line x1="{rx + 5}" y1="{py + 52}" x2="{rx + 5}" y2="{py + 56 + 6 * 46}" stroke="{c["border"]}" stroke-width="2"/>',
    ]
    for (on, off, act, what, status, col), slot in zip(events, slots):
        y = py + 62 + slot * 46
        k = a.window(on, off, 0.25, rise=True)
        badge = f'<text x="{W - 60}" y="{y}" text-anchor="end" fill="{c[col]}" font-weight="700">{esc(status)}</text>' if status else ""
        dot = c["faint"] if col == "dim" else c[col]
        tl.append(
            f'<g class="{k}"><circle cx="{rx + 5}" cy="{y - 5}" r="6" fill="{c["bg"]}" stroke="{dot}" stroke-width="3"/>'
            f'<text x="{rx + 24}" y="{y}" fill="{c["dim"]}">{esc(act)}</text>'
            f'<text x="{rx + 114}" y="{y}" fill="{c["text"]}">{esc(what)}</text>{badge}</g>'
        )
    run_label = [
        (a.window(0, redesign, 0.2), "run 1 · yesterday"),
        (a.window(redesign, end, 0.2), "run 2 · after the redesign"),
    ]
    labels = "".join(
        f'<text class="s {k}" x="{W - 60}" y="{py + 20}" text-anchor="end" fill="{c["accent"]}" font-weight="600" style="font-size:13px">{esc(s)}</text>'
        for k, s in run_label
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="A product page is redesigned and the price moves. The job's selector no longer matches; it scores the page's candidates, finds the price with confidence 0.94, finishes, and files a proposal that is approved as a new version.">
{a.style()}
<defs><linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c['accent']}" stop-opacity="0"/><stop offset="1" stop-color="{c['accent']}" stop-opacity=".2"/></linearGradient></defs>
<rect width="{W}" height="{H}" rx="18" fill="{c['bg']}" stroke="{c['border']}"/>
<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="12" fill="{c['page']}" stroke="{c['border']}"/>
<path d="M{px} {py + 34}V{py + 12}a12 12 0 0 1 12-12H{px + pw - 12}a12 12 0 0 1 12 12V{py + 34}Z" fill="{c['card']}"/>
<line x1="{px}" y1="{py + 34}" x2="{px + pw}" y2="{py + 34}" stroke="{c['border']}"/>
<rect x="{px + 120}" y="{py + 8}" width="{pw - 240}" height="18" rx="9" fill="{c['bg']}" stroke="{c['border']}"/>
<text x="{px + pw / 2}" y="{py + 21}" text-anchor="middle" fill="{c['dim']}" style="font-size:12px">shop.example.com/p/1</text>
{page_before}{page_after}
{beam}{found_glow}
{old_ok}{old_miss}{"".join(cands)}{found}
{labels}
{"".join(tl)}
</svg>
"""


out = Path(__file__).resolve().parent.parent / "profile" / "assets"
out.mkdir(parents=True, exist_ok=True)
for name, theme in THEMES.items():
    (out / f"banner-{name}.svg").write_text(terminal_banner(theme))
    (out / f"heal-{name}.svg").write_text(heal_svg(theme))
print("\n".join(str(p) for p in sorted(out.glob("*.svg"))))
