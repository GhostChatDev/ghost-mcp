#!/usr/bin/env python3
"""Prints one HTML page to a PDF with a browser of the Chrome family. sheet.py and invoice.py use it by themselves.

  python3 page_to_pdf.py page.html [out.pdf]    without a second name the PDF lies next to the page
  python3 page_to_pdf.py demo OUT               prints a small page, checks itself

No browser here: it says so, and the person prints the page: Print, Save as PDF, headers off, background on.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"]
PLACES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
          "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "C:/Program Files/Google/Chrome/Application/chrome.exe",
          "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"]


def print_pdf(page, out=None):
    """-> the PDF, or None if there is no browser or it did not work"""
    page = Path(page).resolve()
    out = Path(out).resolve() if out else page.with_suffix(".pdf")
    tool = next(filter(None, map(shutil.which, NAMES)), None) or next((p for p in PLACES if Path(p).is_file()), None)
    if not tool:
        return None
    root = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []  # without this it does not start for the user root
    with tempfile.TemporaryDirectory() as t:
        made = Path(t) / "page.pdf"
        try:
            subprocess.run([tool, "--headless", "--disable-gpu", *root, f"--user-data-dir={t}/profile", "--no-first-run", "--disable-background-networking",
                            "--disable-component-update", "--host-resolver-rules=MAP * ~NOTFOUND", "--proxy-server=direct://",  # nothing goes to the internet
                            "--no-pdf-header-footer", f"--print-to-pdf={made}", page.as_uri()], capture_output=True, timeout=45)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if not made.is_file() or made.read_bytes()[:4] != b"%PDF":
            return None
        shutil.copyfile(made, out)
    return out


def finish(page):
    """What the other scripts say after they wrote a page."""
    pdf = print_pdf(page)
    print(f"{page}\n" + (str(Path(page).with_suffix('.pdf')) if pdf else "no PDF: no browser was found. Open the page and print it: Save as PDF, headers off, background on."))


def in_plain_words(problem):
    """One clear line for the person instead of a page of program text."""
    if isinstance(problem, json.JSONDecodeError):
        return f"STOP  the JSON has a mistake in line {problem.lineno}, near letter {problem.colno}: {problem.msg}"
    if isinstance(problem, FileNotFoundError):
        return f"STOP  there is no file {problem.filename}"
    if isinstance(problem, KeyError):
        return f"STOP  {problem} is missing in the JSON. The command 'example' shows where it belongs."
    if isinstance(problem, (TypeError, AttributeError)):
        return f"STOP  something in the JSON has the wrong shape, compare it with 'example' ({problem})"
    return f"STOP  {problem}"


def main(a):
    if len(a) == 2 and a[0] == "demo":
        out = Path(a[1])
        out.mkdir(parents=True, exist_ok=True)
        page = out / "Caf\u00e9 page.html"
        page.write_text('<!doctype html><meta charset="utf-8"><title>Small page</title><h1>One page</h1>', "utf-8")
        pdf = print_pdf(page)
        print(f"ok    {pdf}" if pdf else "no browser of the Chrome family here, so nothing was printed")
        return 0
    if len(a) not in (1, 2) or a[0].startswith("-"):
        print(__doc__)
        return 2
    if not Path(a[0]).is_file():
        print(f"STOP  there is no file {a[0]}")
        return 1
    pdf = print_pdf(*a)
    print(pdf or "STOP  no browser was found, or it could not print the page")
    return 0 if pdf else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
