#!/usr/bin/env python3
"""How sure may the answer be? Weighs what was found, works out the sums, writes the answer.

  python3 claims.py example            prints an example JSON to copy
  python3 claims.py OUT claims.json    writes OUT/answer.md, tells what is weak; ends with 1 if a sum is wrong
  python3 claims.py demo OUT           an invented question, checks itself
  python3 claims.py sum "4*(12.50+1.95)*1.2"

It cannot know if a page is right. It only stops you from saying "sure" with one old page, two copies of
one press text, or a search result that nobody opened.
Each claim: "kind" is fact, number, price, law, health, news. Each place: "url", "opened" true or false,
"date" (of the page, "" if none), "seen" (when you opened it), "first" true if it comes from the one who decides or
measured it, "origin" if it only passes on what somebody else said, "against" true if it says something else.
"""
import ast, json, re, sys
from datetime import date
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

FRESH = {"news": 7, "price": 60, "law": 550, "health": 1100, "number": 1100, "fact": 3650}  # days, our starting values
FIRST = {"price": "the seller's own page", "law": "the text of the law or the office", "health": "a health office, a guideline or a doctor"}
EXAMPLE = {"question": "What do 4 day tickets for the Brookfield swimming hall cost, and may the dog come along?", "today": "2026-05-12",
  "short": "4 day tickets cost 46.00 euros. Dogs are most likely not let in; ask at the desk.",
  "claims": [
    {"text": "A day ticket costs 11.50 euros.", "kind": "price", "places": [
      {"name": "Swimming hall, prices", "url": "https://hall.example.org/prices", "date": "2026-04-01", "seen": "2026-05-12", "opened": True, "first": True},
      {"name": "Town page", "url": "https://town.example.net/sport", "date": "2026-04-20", "seen": "2026-05-12", "opened": True}]},
    {"text": "Dogs are not let in.", "kind": "fact", "places": [
      {"name": "Visitor board", "url": "https://board.example.com/t/81", "date": "2023-07-02", "seen": "2026-05-12", "opened": True}]},
    {"text": "The hall is shut in July.", "kind": "news", "places": [
      {"name": "Search result, not opened", "url": "https://paper.example.com/a", "date": "", "seen": "2026-05-12", "opened": False}]}],
  "sums": [{"text": "4 tickets", "do": "4 * 11.50", "gives": "46.00"}],
  "not_found": ["Whether there is a cheaper ticket after 18:00: the price page does not say."]}


def work(expression):
    """+ - * / ** and brackets with exact fractions; nothing else is let in."""
    def go(n):
        if isinstance(n, ast.Constant) and re.fullmatch(r"\d{1,60}(\.\d{0,60})?|\.\d{1,60}", ast.get_source_segment(expression, n)):
            return Fraction(ast.get_source_segment(expression, n))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -go(n.operand) if isinstance(n.op, ast.USub) else go(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and b.denominator == 1 and abs(b) <= 400 and a.numerator.bit_length() < 200 and a.denominator.bit_length() < 200:
                return a ** int(b)
            for kind, f in ((ast.Add, lambda: a + b), (ast.Sub, lambda: a - b), (ast.Mult, lambda: a * b), (ast.Div, lambda: a / b)):
                if isinstance(n.op, kind):
                    return f()
        raise ValueError(f"only numbers like 11.50 (with a point), + - * / ** and brackets, not: {expression[:80]}")
    expression = expression.strip()
    if len(expression) > 2000 or not re.fullmatch(r"[\d.+\-*/() ]+", expression):
        raise ValueError(f"only numbers like 11.50 (with a point), + - * / ** and brackets, not: {expression[:80]!r}. 20 % of 80 is 80*20/100")
    try:
        return go(ast.parse(expression, mode="eval").body)
    except SyntaxError:
        raise ValueError(f"this sum is not complete: {expression[:80]}") from None
    except ZeroDivisionError:
        raise ValueError(f"this divides by zero: {expression[:80]}") from None


def a_day(text, what):
    try:
        return date.fromisoformat(text)
    except (ValueError, TypeError):
        raise ValueError(f'{what}: write the date as 2026-05-12, not "{text}"') from None


def same_value(want, given):
    """Right to the places that are given: 46.00 stands for 45.995 up to 46.005."""
    if not re.fullmatch(r"-?\d+(\.\d+)?", given):
        raise ValueError(f'"gives" must be a number like 1234.50, not "{given}"')
    places = len(given.split(".")[1]) if "." in given else 0
    return abs(want - Fraction(given)) <= Fraction(1, 2 * 10 ** places)


def house(place):
    """Who stands behind it: the origin if it passes something on, else the site without www or shop."""
    if place.get("origin"):
        return place["origin"].strip().lower()
    host = (urlsplit(place.get("url", "")).hostname or place.get("name", "")).lower().split(".")
    return ".".join(host[-3:] if len(host) > 2 and len(host[-1]) == 2 and len(host[-2]) <= 3 else host[-2:])


def weigh(claim, today):
    """-> (sure | likely | not proved | places disagree, [why])"""
    kind, why, places = claim.get("kind", "fact"), [], claim.get("places", [])
    if kind not in FRESH:
        raise ValueError(f'"kind" must be one of {", ".join(FRESH)}, not "{kind}"')
    opened = [p for p in places if p.get("opened")]
    if len(opened) < len(places):
        why.append("a place was seen only as a search result: open it")
    if any(p.get("against") for p in opened):
        return "places disagree", why + ["say both, and which is newer or closer to the source"]
    fresh = []
    for p in opened:
        stamp = p.get("date") or (p.get("seen") if p.get("first") else "")
        if not stamp:
            why.append(f'{p["name"]}: no date on the page')
        elif a_day(stamp, p["name"]) > today:
            why.append(f'{p["name"]}: the date {stamp} lies in the future, look again')
        elif (today - a_day(stamp, p["name"])).days > FRESH.get(kind, 1100) and not (kind in ("price", "law") and p.get("first") and p.get("seen") == today.isoformat()):
            why.append(f'{p["name"]}: from {stamp}, old for this kind')
        else:
            fresh.append(p)
    houses, first = {house(p) for p in fresh}, any(p.get("first") for p in fresh)
    if len(opened) > 1 and len({house(p) for p in opened}) == 1:
        why.append("all places go back to one source, so they count as one")
    if kind in FIRST and not first:
        why.append(f"for this kind look at {FIRST[kind]}")
    if first and (len(houses) >= 2 or kind not in ("health", "news")) or len(houses) >= 2 and kind not in FIRST:
        return "sure", why
    if len(houses) == 1:
        why.append("one place only")
    return ("likely" if opened else "not proved"), why


def answer(d):
    today = a_day(d["today"], "today")
    marks, sums, wrong = [weigh(c, today) for c in d["claims"]], [], []
    for s in d.get("sums", []):
        value = work(s["do"])
        sums.append(f'- {s["text"]}: {s["do"]} = {s["gives"]}')
        if not same_value(value, str(s["gives"])):
            wrong.append(f'{s["text"]}: {s["do"]} is {float(value):.6g}, not {s["gives"]}')
    rows = [f'**{d["short"]}**', "", "How sure:"]
    links = []
    for c, (mark, why) in zip(d["claims"], marks):
        numbers = []
        for p in (p for p in c.get("places", []) if p.get("opened")):
            line = f'[{p["name"]}]({p["url"]}), ' + (f'page from {p["date"]}' if p.get("date") else "no date on the page") + f', opened {p["seen"]}' + (", the source itself" if p.get("first") else "")
            links += [] if line in links else [line]
            numbers.append(str(links.index(line) + 1))
        rows.append(f'- {c["text"]} {mark.capitalize()}' + (f' ({"; ".join(why)})' if why and mark != "sure" else "") + (f' [{", ".join(numbers)}]' if numbers else ""))
    rows += (["", "Sums:"] + sums if sums else []) + (["", "Not found:"] + [f"- {x}" for x in d["not_found"]] if d.get("not_found") else [])
    return "\n".join(rows + (["", "Where from:"] + [f"{n}. {x}" for n, x in enumerate(links, 1)] if links else [])) + "\n", marks, wrong


def main(a):
    if a == ["example"]:
        print(json.dumps(EXAMPLE, indent=1))
        return 0
    if len(a) == 2 and a[0] == "sum":
        value = work(a[1])
        print(value if value.denominator == 1 else f"{float(value):.10g}")
        return 0
    if len(a) != 2:
        print(__doc__)
        return 2
    demo, out = a[0] == "demo", Path(a[1] if a[0] == "demo" else a[0])
    text, marks, wrong = answer(EXAMPLE if demo else json.loads(Path(a[1]).read_text("utf-8")))
    out.mkdir(parents=True, exist_ok=True)
    (out / "answer.md").write_text(text, "utf-8")
    print(text)
    print("\n".join("WRONG " + w for w in wrong) or "every sum is right")
    if not demo:
        return 1 if wrong else 0
    page = lambda url, **k: {"name": url, "url": f"https://{url}/x", "date": "2026-05-01", "seen": "2026-05-12", "opened": True, **k}
    mark = lambda kind, *places: weigh({"text": "x", "kind": kind, "places": places}, date(2026, 5, 12))[0]
    tests = {"example: sure, likely, not proved": [m[0] for m in marks] == ["sure", "likely", "not proved"], "sum": not wrong and work("0.1+0.2") == Fraction(3, 10),
             "two copies count as one": mark("fact", page("a.com", origin="Press text"), page("b.com", origin="press text")) == "likely",
             "two pages of one site count as one": mark("fact", page("a.co.uk"), page("shop.a.co.uk")) == "likely", "a law needs its source": mark("law", page("a.com"), page("b.com")) == "likely",
             "the law itself, seen today": mark("law", page("a.com", first=True, date="2009-01-01")) == "sure", "health needs both": mark("health", page("a.com", first=True)) == "likely",
             "two houses": mark("fact", page("a.com"), page("b.com")) == "sure", "disagreement is told": mark("fact", page("a.com"), page("b.com", against=True)) == "places disagree",
             "a wrong sum is caught": bool(answer({**EXAMPLE, "sums": [{"text": "x", "do": "4*11.5", "gives": "46.50"}]})[2])}
    try:
        work("__import__('os')")
        tests["only numbers are let in"] = False
    except ValueError:
        tests["only numbers are let in"] = True
    for name, ok in tests.items():
        print("ok   " if ok else "WRONG", name)
    return 0 if all(tests.values()) else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyError as problem:
        sys.exit(f"STOP  {problem} is missing in the JSON. The command 'example' shows where it belongs.")
    except (OSError, ValueError, TypeError, AttributeError, ArithmeticError, RecursionError) as problem:
        sys.exit(f"STOP  there is no file {problem.filename}" if isinstance(problem, FileNotFoundError) else f"STOP  {problem}")
