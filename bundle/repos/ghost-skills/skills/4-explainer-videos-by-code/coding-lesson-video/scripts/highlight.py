#!/usr/bin/env python3
"""A small highlighter of our own: colours for one line of Python or JavaScript, also while the line is only half typed.

  python3 highlight.py demo OUT_FOLDER      writes colours.html to look at, and checks that no letter is lost
  from highlight import tokens              for text, colour in tokens("total += p"): ...
"""
import html
import re
import sys
from pathlib import Path

INK, CARD = "#f4f1ff", "#17132b"        # plain letters, and the dark card they stand on
COLOUR = {"comment": "#a39ccc", "string": "#ffd479", "number": "#8be9c0", "word": "#ff9dbb", "call": "#8cc8ff", "sign": "#d8d2f7", "plain": INK}
WORDS = set("""and as assert async await break case catch class const continue def del do elif else except export extends finally fn for from
 function global if import in is lambda let new not or pass raise return static switch throw try var void while with yield
 True False None true false null undefined self this""".split())
TOKEN = re.compile(r"""(?P<comment>\#.*|//(?!=|\s*\d).*)|(?P<string>[rbf]?"[^"]*"?|[rbf]?'[^']*'?|`[^`]*`?)|(?P<number>\b\d[\d_.]*)
 |(?P<name>[A-Za-z_$][\w$]*)(?P<open>(?=\())?|(?P<sign>[^\w\s])|(?P<space>\s+)|(?P<other>.)""", re.X)


def tokens(line):
    for m in TOKEN.finditer(line):
        if m["name"]:
            kind = "word" if m["name"] in WORDS else "call" if m["open"] is not None else "plain"
        else:
            kind = m.lastgroup
        yield m[0], COLOUR.get(kind, INK)


def contrast(a, b):
    def light(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(k * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for k, x in zip((.2126, .7152, .0722), v))
    x, y = sorted((light(a), light(b)))
    return (y + .05) / (x + .05)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    code = ['def greet(name="Mo"):  # say hello', '    return f"Hi {name}, {7 // 2} apples"', "const übrig = prices.filter(p => p !== 0); // JS", "x = 'half typed"]
    for line in code:
        for n in range(len(line) + 1):
            if "".join(t for t, _ in tokens(line[:n])) != line[:n]:
                sys.exit(f"WRONG: letters lost in {line[:n]!r}")
    if low := [k for k, c in COLOUR.items() if contrast(c, CARD) < 7]:
        sys.exit(f"WRONG: too weak on the card: {low}")
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows = "\n".join("".join(f'<span style="color:{c}">{html.escape(t)}</span>' for t, c in tokens(line)) for line in code)
    (out / "colours.html").write_text(f'<!doctype html><meta charset="utf-8"><pre style="background:{CARD};padding:1em;font:700 28px/1.6 monospace">{rows}</pre>', encoding="utf-8")
    print(f"GOOD: no letter lost, every colour 7:1 or better on the card. {out / 'colours.html'}")
