#!/usr/bin/env python3
"""Deals chance cards, so that ideas do not all come from the same first thought.

  python3 deal_cards.py demo OUT_FOLDER
  python3 deal_cards.py deal OUT_FOLDER --question "more guests on Tuesday" [--cards 9] [--round 2]

Every card has one look, one person, one moment, one limit and one borrowed rule.
The same question and round give the same cards. Another round gives new ones.
Writes cards.txt. Needs only Python 3.10 or newer.
"""
import argparse
import hashlib
import random
import sys
from pathlib import Path

LOOKS = [
    "TURN IT ROUND: the guest does your part, or you do theirs",
    "MIX TWO: join it with the borrowed rule below, use both halves",
    "TAKE AWAY: remove the part everybody thinks it needs",
    "ONE ODD PERSON: make it only for the person below",
    "A LIMIT: obey the limit below, and make it the best part",
    "OTHER TIME: do it before, after, or while they wait",
    "USE THE REST: start from what is thrown away or stands empty",
    "SHOW THE HIDDEN: let people see what goes on behind the door",
    "TOO BIG, TOO SMALL: ten times as large, or fit for a matchbox",
    "PASS IT ON: it gets better each time somebody hands it over",
    "LET IT FAIL: what if it goes wrong, and that is the fun",
    "MAKE IT A HABIT: same day, same minute, one tiny thing",
]
PEOPLE = [
    "a night nurse whose morning is at four in the afternoon",
    "a father with a baby asleep on one arm",
    "somebody who moved here last week and knows no one",
    "a retired electrician who misses being asked",
    "a courier with both hands full",
    "somebody who comes every day and never speaks",
    "a very shy expert",
    "a guest with a large wet dog",
    "somebody who said no last year",
    "a left-handed cook",
    "somebody in bed for a week",
    "two sisters who share one purse",
    "a person who is proud of never buying new",
    "somebody who cannot read small print",
    "a choir on a bus",
    "a lorry driver with ten minutes and no table",
]
MOMENTS = [
    "ten minutes before closing", "on the bus, with no signal", "while the kettle boils",
    "in the rain, under one roof", "the day after the feast", "when it is sold out",
    "in the dark", "in a queue of nine people", "at ten past six on a Monday",
    "in a lift between two floors", "on the last page of the calendar",
    "when the power is gone", "on the way home, with a heavy bag", "in the break between two halves",
]
LIMITS = [
    "it costs nothing", "one sentence is all you may say", "no screen",
    "gone after one day", "it works with eyes shut", "only things already lying about",
    "only seven people can have it", "ready within the hour", "no words at all",
    "you get it only by giving something", "it must fit in a coat pocket",
    "nobody may be asked to sign up", "it is done standing up", "one colour only",
]
RULES = [
    "a departures board (what comes, at which minute)", "a library (you bring it back)",
    "a relay race (hand it on)", "a lost property office (describe it, then get it)",
    "a weather forecast (it says how tomorrow will be)", "a cloakroom ticket (half for you, half for us)",
    "a jury (twelve strangers decide)", "a calendar with little doors (one a day)",
    "a knockout cup (two go in, one goes on)", "a map with a white spot (go and fill it)",
    "a choir (many small voices, one sound)", "a guest book (the last one writes to the next)",
    "a vending machine (one coin, one surprise)", "a repair shop (bring it broken)",
    "a night watch (somebody is always awake)", "a seed packet (nothing yet, more later)",
]


def deal(question: str, count: int, turn: int) -> list[dict]:
    seed = hashlib.sha256(f"{question.strip().lower()}|{turn}".encode()).hexdigest()
    chance = random.Random(seed)
    decks = {}
    for key, deck in (("look", LOOKS), ("person", PEOPLE), ("moment", MOMENTS), ("limit", LIMITS), ("rule", RULES)):
        pile: list[str] = []
        while len(pile) < count:            # a deck is used up before a card comes twice
            pile += chance.sample(deck, len(deck))
        decks[key] = pile[:count]
    return [{key: decks[key][i] for key in decks} for i in range(count)]


def as_text(question: str, turn: int, cards: list[dict]) -> str:
    lines = [f"Question: {question}", f"Round {turn}. One idea for each card. Use the look and at least one more line.", ""]
    for number, card in enumerate(cards, 1):
        lines += [f"{number}. {card['look']}", f"   person: {card['person']}", f"   moment: {card['moment']}",
                  f"   limit:  {card['limit']}", f"   borrow: {card['rule']}", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Deal chance cards for finding ideas.")
    parser.add_argument("job", choices=["demo", "deal"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--question", default="A bakery wants more guests on Tuesday afternoon")
    parser.add_argument("--cards", type=int, default=9)
    parser.add_argument("--round", type=int, default=1, dest="turn")
    args = parser.parse_args()
    if not 1 <= args.cards <= 24:
        print("WRONG: --cards must be 1 to 24")
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    cards = deal(args.question, args.cards, args.turn)
    text = as_text(args.question, args.turn, cards)
    (args.out / "cards.txt").write_text(text, encoding="utf-8")
    print(text)

    wrong = []
    if cards != deal(args.question, args.cards, args.turn):
        wrong.append("the same question gave other cards")
    if cards == deal(args.question, args.cards, args.turn + 1):
        wrong.append("a new round gave the same cards")
    if args.cards <= len(LOOKS) and len({c["look"] for c in cards}) != args.cards:
        wrong.append("a look came twice")
    for line in wrong:
        print("WRONG:", line)
    if not wrong:
        print(f"OK: {len(cards)} cards in {args.out / 'cards.txt'}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
