#!/usr/bin/env python3
"""Turns a small plan into a text for the phone, a picture and a calendar file, and checks the sums.

  python3 plan_card.py demo OUT_FOLDER
  python3 plan_card.py make OUT_FOLDER --plan plan.json

plan.json: {"goal": "...", "date": "2027-03-27", "start": "2027-02-26", "limits": "900 euros, evenings only",
  "hours_a_week": {"Ana": 4, "Ben": 5},
  "today": {"do": "...", "minutes": 10},
  "steps": [{"do": "...", "who": "Ana", "minutes": 40, "days_before": 29, "after": []}],
  "risks": [{"if": "...", "then": "..."}]}
You give "days_before" the goal; dates and weekdays are worked out here. "after" holds numbers of steps that come first.
Writes plan.txt, plan.png (1080 wide), plan.ics. Needs Python 3.10 or newer and Pillow 10.1 or newer.
"""
import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DAYS, MONTHS = "Mon Tue Wed Thu Fri Sat Sun".split(), "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
FONTS = {
    True: ["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"],
    False: ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf"],
}
DEMO = {
    "goal": "First night in the new flat, nothing left in the old one", "date": "2027-03-27", "start": "2027-02-26",
    "limits": "900 euros, evenings and Saturdays, nothing over 20 kg alone",
    "hours_a_week": {"Ana": 5, "Ben": 5, "All": 9},
    "today": {"do": "Photograph every cupboard, open. That is the list of what comes along.", "minutes": 10},
    "steps": [
        {"do": "Book the van and four friends, both for the 27th", "who": "Ben", "minutes": 40, "days_before": 28},
        {"do": "Give away what you did not touch for a year", "who": "Ana", "minutes": 180, "days_before": 21},
        {"do": "New address: bank, work, doctor, post, power", "who": "Ana", "minutes": 90, "days_before": 14},
        {"do": "Pack books and winter things, room name on two sides", "who": "Ben", "minutes": 240, "days_before": 7, "after": [2]},
        {"do": "Read the meters and film every empty wall of the new flat", "who": "Ana", "minutes": 45, "days_before": 5},
        {"do": "Pack the first-night bag: bedding, kettle, tools, lamp", "who": "Ben", "minutes": 30, "days_before": 1},
        {"do": "Beds first, then kitchen, then stop and eat", "who": "All", "minutes": 480, "days_before": 0, "after": [1, 4, 6]},
    ],
    "risks": [
        {"if": "a friend drops out on Thursday", "then": "pay one helper for three hours, 90 euros are kept for it"},
        {"if": "the sofa does not fit the stairs", "then": "measure the turn this week, while there is time to sell it"},
    ],
}


def font(size: int, bold: bool = False):
    for name in FONTS[bold]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def say(day: date) -> str:
    return f"{DAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]}"


def length(minutes: int) -> str:
    if minutes < 100:
        return f"{minutes} min"
    return f"{minutes // 60} h" + (f" {minutes % 60}" if minutes % 60 else "")


def work_out(plan: dict) -> tuple[list[dict], list[str]]:
    end, start = date.fromisoformat(plan["date"]), date.fromisoformat(plan["start"])
    steps, wrong = [], []
    if not 3 <= len(plan["steps"]) <= 9:
        wrong.append("a plan for a phone has 3 to 9 steps")
    if plan["today"]["minutes"] > 15:
        wrong.append("the step for today takes over 15 minutes: make it smaller")
    if not plan.get("risks"):
        wrong.append("say at least one thing that can go wrong")
    for number, step in enumerate(plan["steps"], 1):
        by = end - timedelta(days=step["days_before"])
        steps.append({**step, "number": number, "by": by})
        if not start <= by <= end:
            wrong.append(f"step {number} is due {say(by)}, outside {say(start)} to {say(end)}")
        if step["who"] not in plan["hours_a_week"]:
            wrong.append(f"step {number}: nobody said how many hours a week {step['who']} has")
    for step in steps:
        for other in step.get("after", []):
            if not 1 <= other <= len(steps) or steps[other - 1]["by"] > step["by"]:
                wrong.append(f"step {step['number']} is due before step {other}, which must come first")
    for who, hours in plan["hours_a_week"].items():
        weeks: dict[int, int] = {}
        for step in steps:
            if step["who"] == who:
                week = (step["by"] - start).days // 7
                weeks[week] = weeks.get(week, 0) + step["minutes"]
        for week, minutes in weeks.items():
            if minutes > hours * 60:
                wrong.append(f"{who} needs {length(minutes)} in week {week + 1} and has {hours} h: move, drop or share a step")
    return sorted(steps, key=lambda s: (s["by"], s["number"])), wrong


def as_text(plan: dict, steps: list[dict]) -> str:
    end = date.fromisoformat(plan["date"])
    lines = [f"{plan['goal']}. By {say(end)}.", f"Limits: {plan['limits']}.", "",
             f"TODAY, {plan['today']['minutes']} min: {plan['today']['do']}", ""]
    lines += [f"{s['number']}. {say(s['by'])}, {s['who']}, {length(s['minutes'])}: {s['do']}" for s in steps]
    return "\n".join(lines + [""] + [f"If {r['if']}: {r['then'].rstrip('.')}{'' if r['then'].endswith('?') else '.'}" for r in plan["risks"]]) + "\n"


def as_calendar(plan: dict, steps: list[dict]) -> str:
    clean = lambda t: t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//plan-anything//EN"]
    for s in steps:
        lines += ["BEGIN:VEVENT", f"UID:{plan['date']}-{s['number']}@plan-anything", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{s['by']:%Y%m%d}", f"DTEND;VALUE=DATE:{s['by'] + timedelta(days=1):%Y%m%d}",
                  f"SUMMARY:{clean(s['who'] + ': ' + s['do'])}", "END:VEVENT"]
    folded = []
    for line in lines + ["END:VCALENDAR"]:
        while len(line.encode()) > 74:          # the calendar format wants short lines
            cut = 74
            while len(line[:cut].encode()) > 74:
                cut -= 1
            folded.append(line[:cut])
            line = " " + line[cut:]
        folded.append(line)
    return "\r\n".join(folded) + "\r\n"


def wrap(draw, text: str, face, width: int) -> list[str]:
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if draw.textlength(trial, font=face) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def picture(plan: dict, steps: list[dict], out: Path) -> None:
    ink, paper, soft = "#1B2140", "#FFFFFF", "#6A7090"
    colours = ["#0B7A75", "#C4501B", "#5B4BB7", "#A3265F", "#2C6E9B"]
    people = {who: colours[i % len(colours)] for i, who in enumerate(plan["hours_a_week"])}
    image = Image.new("RGB", (1080, 3200), paper)
    draw = ImageDraw.Draw(image)

    def block(x: int, y: int, text: str, size: int, bold: bool, fill: str, width: int, gap: int = 8) -> int:
        for line in wrap(draw, text, font(size, bold), width):
            draw.text((x, y), line, font=font(size, bold), fill=fill)
            y += size + gap
        return y

    end = date.fromisoformat(plan["date"])
    head = 48 + 66 * len(wrap(draw, plan["goal"], font(56, True), 960)) + 50 + 38 * len(wrap(draw, plan["limits"], font(28), 960)) + 34
    draw.rectangle((0, 0, 1080, head), fill=ink)
    y = block(60, 48, plan["goal"], 56, True, "#FFFFFF", 960, 10)
    y = block(60, y + 8, f"By {say(end)}", 34, True, "#FFC94A", 960)
    block(60, y, plan["limits"], 28, False, "#C9CDE4", 960, 10)
    y = head + 34
    lines = wrap(draw, plan["today"]["do"], font(36, True), 900)
    draw.rectangle((60, y, 1020, y + 86 + 46 * len(lines)), fill="#FFC94A")
    draw.text((90, y + 22), f"Today, {plan['today']['minutes']} minutes", font=font(28), fill=ink)
    y = block(90, y + 62, plan["today"]["do"], 36, True, ink, 900, 10) + 60
    for n, s in enumerate(steps):
        lines = wrap(draw, s["do"], font(36, True), 750)
        tall = max(112, 46 * len(lines) + 48)
        if n + 1 < len(steps):
            draw.line((141, y + 100, 141, y + tall + 40), fill="#CDD0E0", width=4)
        draw.rectangle((86, y, 196, y + 104), fill=people[s["who"]])
        for text, size, down in ((str(s["by"].day), 52, 6), (f"{DAYS[s['by'].weekday()]} {MONTHS[s['by'].month - 1]}", 23, 68)):
            wide = draw.textlength(text, font=font(size, True))
            draw.text((141 - wide / 2, y + down), text, font=font(size, True), fill="#FFFFFF")
        after = block(228, y - 2, s["do"], 36, True, ink, 750, 10)
        draw.text((228, after + 2), s["who"], font=font(28, True), fill=people[s["who"]])
        draw.text((228 + draw.textlength(s["who"], font=font(28, True)) + 14, after + 2), length(s["minutes"]), font=font(28), fill=soft)
        y += tall + 30
    y += 10
    draw.line((60, y, 1020, y), fill="#CDD0E0", width=3)
    y += 28
    for risk in plan["risks"]:
        y = block(60, y, f"If {risk['if']}:", 30, True, ink, 960, 10)
        y = block(60, y, risk["then"], 30, False, soft, 960, 10) + 18
    image.crop((0, 0, 1080, min(3200, y + 30))).save(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Make a plan for the phone.")
    parser.add_argument("job", choices=["demo", "make"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--plan", type=Path)
    args = parser.parse_args()
    if args.job == "make" and not args.plan:
        print("WRONG: give --plan plan.json")
        return 1
    plan = DEMO if args.job == "demo" else json.loads(args.plan.read_text(encoding="utf-8"))
    steps, wrong = work_out(plan)
    if args.job == "demo":                      # the check must also see a week that is too full
        if not any("needs" in line for line in work_out({**DEMO, "hours_a_week": {"Ana": 1, "Ben": 5, "All": 9}})[1]):
            wrong.append("the check did not see a week that is too full")
    text = as_text(plan, steps)
    print(text)
    for line in wrong:
        print("WRONG:", line)
    if wrong:
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "plan.txt").write_text(text, encoding="utf-8")
    (args.out / "plan.ics").write_bytes(as_calendar(plan, steps).encode("utf-8"))
    picture(plan, steps, args.out / "plan.png")
    print(f"OK: {len(steps)} steps, {len(text)} letters, files in {args.out}")
    return 0


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the plan is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    sys.exit(main())
