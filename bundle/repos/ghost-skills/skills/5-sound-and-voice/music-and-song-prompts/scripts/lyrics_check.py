#!/usr/bin/env python3
"""Can these lyrics be sung? Counts syllables, compares verses, looks at line ends and works out the length.

  python3 scripts/lyrics_check.py demo  OUT_FOLDER
  python3 scripts/lyrics_check.py check lyrics.txt [--bpm 92] [--bars 2] [--seconds 150] [--hook "spare key"]

lyrics.txt has a line in square brackets before each part: [Verse 1], [Chorus], [Bridge].
A part with no lines, like [Intro] or [Solo], counts as 4 bars. A [Chorus] with no lines repeats the first one.
English only; the count of syllables is a rule of thumb, right for about 19 of 20 common words, so read a line
that is named here aloud before you change it. Python 3.10+, nothing to install. Exit code 1 if a line is named.
"""
import argparse, re, sys
from pathlib import Path

ODD = dict(anyway=3, area=3, being=2, business=2, cafe=2, create=2, different=2, doing=2, evening=2, every=2, everyone=3,
           everybody=4, family=2, fire=1, going=2, hour=1, hundred=2, idea=3, interesting=3, knowing=2, growing=2, lion=2,
           loneliness=3, naked=2, our=1, piano=3, poem=2, poet=2, real=1, recipe=3, rhythm=2, sacred=2, seeing=2, showing=2,
           throwing=2, blowing=2, flowing=2, saying=2, playing=2, staying=2, trying=2, flying=2, dying=2, crying=2, lying=2,
           whole=1, wicked=2, theater=3, giant=2, diary=3, video=3, science=2, cruel=2, fuel=2)
JOINED = re.compile(r"(some|home|base|life|fire|time|side|name|love|every)([b-df-hj-np-tv-z]\w{2,})")    # some-thing
WEAK = set("a an the of to and or but at from with as is was my your his her our their if than".split())
CHECKED = {"kettle": 2, "wanted": 2, "looked": 1, "houses": 2, "makes": 1, "remember": 3, "kindness": 2, "serious": 3, "everywhere": 3, "you've": 1,
           "there's": 1, "radio": 3, "sideways": 2, "table": 2, "horses": 2, "danced": 1, "somebody's": 3, "beautiful": 3,
           "window": 2, "strange": 1, "yellow": 2, "umbrella": 3, "didn't": 2, "washing": 2, "nothing": 2, "careful": 2}


def syllables(word):
    w = re.sub(r"[^a-z']", "", word.lower().replace("’", "'")).strip("'")
    if not w:
        return 0
    bare = re.sub(r"'(s|ve|re|ll|d|m)$", "", w)
    if bare in ODD:
        return ODD[bare]
    extra = 1 if re.search(r"[^aeiou]n't$", w) and w not in ("aren't", "weren't", "can't", "won't", "don't") else 0
    bare = re.sub(r"n?'\w*$", "", bare)
    for ending in ("ness", "less", "ful", "ly", "ment", "ways", "times"):     # care-ful, side-ways
        if bare.endswith("e" + ending) and len(bare) > len(ending) + 2:
            return syllables(bare[:-len(ending)]) + 1 + extra
    if joined := JOINED.fullmatch(bare):
        return syllables(joined[1]) + syllables(joined[2]) + extra
    count = len(re.findall(r"[aeiouy]+", bare))
    count += len(re.findall(r"[^tcsgxln]i[aou]|i[oe]t|[^gq]ui[nd]|eum|[ts]ual|etly$", bare))     # stud-i-o, ru-in
    if re.search(r"[^aeiouy]e$", bare) and not re.search(r"[^aeiouylr]le$", bare):
        count -= 1                                                            # silent e: name, but not: table
    if re.search(r"[^aeiouytd]ed$", bare) and not re.search(r"[^aeiouylr]led$", bare):
        count -= 1                                                            # looked, but not: wanted
    if re.search(r"[^aeiouysxzcg]es$", bare) and not re.search(r"(sh|ch|[^aeiouylr]l)es$", bare):
        count -= 1                                                            # makes, but not: houses
    return max(1, count) + extra


def parts_of(text):
    parts = []
    for line in text.splitlines():
        line = line.strip()
        if head := re.fullmatch(r"\[(.+?)\]", line):
            parts.append((head[1], []))
        elif line and not parts:
            sys.exit("Write the name of the part first, for example [Verse 1].")
        elif line:
            parts[-1][1].append(line)
    first = {}
    for name, lines in parts:
        kind = re.sub(r"[\s\d]+$", "", name).lower()
        if kind == "chorus" and not lines:
            lines += first.get(kind, [])
        first.setdefault(kind, lines)
    return parts


def look(text, bpm, bars, goal=None, hook=None):
    """Returns what to print and what to mend."""
    out, wrong, first, seconds = [], [], {}, 0.0
    parts = parts_of(text)
    bar = 4 * 60 / bpm
    for name, lines in parts:
        kind = re.sub(r"[\s\d]+$", "", name).lower()
        long = (len(lines) * bars or 4) * bar
        seconds += long
        out.append(f"\n[{name}]  {long:.0f} s")
        counts = [sum(syllables(w) for w in re.split(r"[\s-]+", re.sub(r"\(.*?\)", "", l))) for l in lines]
        for i, (line, n) in enumerate(zip(lines, counts)):
            out.append(f"  {n:>2}  {line}")
            if n > 6 * bars:
                wrong.append(f"{name}, line {i + 1}: {n} syllables in {bars} bars is a gabble. At most {6 * bars}: {line}")
            last = re.sub(r"[^\w']", "", line.split()[-1]).lower()
            if last in WEAK:
                wrong.append(f"{name}, line {i + 1}: ends on the small word '{last}', so the long note has no weight.")
        if kind == "verse" and kind in first:
            old = first[kind]
            if len(old) != len(counts):
                wrong.append(f"{name}: {len(counts)} lines, the first verse has {len(old)}. The tune will not fit.")
            for i, (a, b) in enumerate(zip(old, counts), 1):
                if abs(a - b) > 1:
                    wrong.append(f"{name}, line {i}: {b} syllables, the same line of the first verse has {a}.")
        if lines:
            first.setdefault(kind, counts)
    if "chorus" not in first:
        wrong.append("There is no [Chorus]: nothing comes back to sing along to.")
    if hook:
        times = sum(" ".join(re.findall(r"[\w']+", l.lower())).count(hook.lower()) for _, lines in parts for l in lines)
        out.append(f"\nThe hook '{hook}' is sung {times} times.")
        if times < 3:
            wrong.append("The hook must come at least 3 times.")
    out.append(f"\nAbout {int(seconds // 60)}:{round(seconds % 60):02} at {bpm:g} beats a minute, {bars} bars for a line.")
    if goal and abs(seconds - goal) > goal * 0.15:
        wrong.append(f"The song is {seconds:.0f} s long, wanted are {goal:g} s: change the number of parts, not the speed.")
    return out, list(dict.fromkeys(wrong))       # a chorus that comes back is named once


DEMO = """\
[Intro]
[Verse 1]
Four flights up and the light is blown,
the stairs remember your feet.
Somebody's washing, someone's phone,
a radio down the street.
[Chorus]
There's a spare key under the wrong pot,
the one with nothing growing.
I never ask you why, or what,
or how long, or where you're going.
Spare key, spare key. Come on in.
[Verse 2]
Two years gone and you've lost your coat,
there's something you will not say.
I burned the soup, I kept your note,
there's a bowl out anyway.
[Chorus]
[Bridge]
I could have changed the lock.
I bought the lock.
It's in its box behind the clock.
[Chorus]
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("job", choices=["demo", "check"])
    p.add_argument("path", type=Path)
    p.add_argument("--bpm", type=float, default=92, help="beats a minute")
    p.add_argument("--bars", type=int, default=2, help="bars of 4 beats for one line")
    p.add_argument("--seconds", type=float, help="the length you want")
    p.add_argument("--hook", help="the words that must stay in the ear")
    a = p.parse_args()
    if a.bpm <= 0 or a.bars <= 0:
        p.error("--bpm and --bars must be over 0")
    if a.job == "check":
        if not a.path.is_file():
            sys.exit(f"Stopped: not found: {a.path}")
        out, wrong = look(a.path.read_text(encoding="utf-8-sig", errors="replace"), a.bpm, a.bars, a.seconds, a.hook)
    else:
        out, wrong = look(DEMO, 92, 2, 150, "spare key")
        a.path.mkdir(parents=True, exist_ok=True)
        (a.path / "lyrics.txt").write_text(DEMO, encoding="utf-8")
        wrong += [f"'{w}' has {n} syllables, counted {syllables(w)}." for w, n in CHECKED.items() if syllables(w) != n]
        broken = DEMO.replace("I burned the soup, I kept your note,", "I burned the soup and then I kept every note you wrote for the")
        if len(look(broken, 92, 2)[1]) < 2:
            wrong.append("The check did not see a broken line.")
    print("\n".join(out))
    print("\nTo mend:\n" + "\n".join(wrong) if wrong else "\nEvery line can be sung.")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
