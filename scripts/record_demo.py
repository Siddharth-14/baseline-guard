"""Record the demo video from the deployed site. Run only after the storyboard is approved.

    uv pip install --python .venv/bin/python playwright    # free, Apache-2.0
    .venv/bin/python -m playwright install ffmpeg          # the encoder Playwright records with
    .venv/bin/python scripts/record_demo.py                # --deck-pages if the PDF records blank

Uses the installed Google Chrome with a new empty profile for every beat, so nothing private is on
screen. Fixed waits; ffmpeg trims, joins and captions the clips. Writes video/demo.mp4.
"""
import argparse
import html
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
WORK = VIDEO / "work"
OUT = VIDEO / "demo.mp4"
SITE = "https://baseline-guard.netlify.app/"
DECK = ("https://www.pjm.com/-/media/DotCom/committees-groups/committees/mic/2026/20261007/"
        "20261007-item-05-3---winter-peak-load-calculation---presentation---voltus.pdf")
SIZE = {"width": 1920, "height": 1080}
ZOOM = 1.35  # page text has to be legible at 1080p
DAY = 'button.panel[data-day="2026-01-27"]'
EVAL_TAB = "nav a[data-view=eval]"

CAPTION = """<body style="margin:0;height:1080px;display:flex;align-items:flex-end;justify-content:center">
<div style="margin-bottom:64px;padding:20px 44px;max-width:1800px;border-radius:14px;color:#fff;
background:rgba(8,16,22,.9);font:700 60px/1.25 'Avenir Next',Arial,sans-serif;text-align:center">TEXT</div>"""
END_CARD = """<body style="margin:0;height:1080px;padding-bottom:180px;box-sizing:border-box;display:flex;
flex-direction:column;align-items:center;justify-content:center;background:#14232e;color:#fff;
font-family:'Avenir Next',Arial,sans-serif">
<div style="font:700 150px 'DIN Alternate','Arial Narrow',sans-serif">baseline-guard</div>
<div style="font-size:64px;color:#ffb48a;margin-top:24px">baseline-guard.netlify.app</div>
<div style="font-size:36px;color:#cfd9df;margin-top:48px">Not a registration tool. Not affiliated with Voltus or PJM.</div>"""
DECK_PAGES = """<!doctype html><meta charset="utf-8"><body style="margin:0;background:#333">
<div style="position:fixed;top:0;left:0;right:0;padding:12px 24px;background:#000;color:#fff;
font:22px Arial,sans-serif">Source: URL</div><div style="padding-top:60px">IMAGES</div>"""


def read_srt(path=VIDEO / "captions.srt"):
    """[(start seconds, end seconds, text)]"""
    def seconds(stamp):
        h, m, s = stamp.strip().replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)

    cues = []
    for block in path.read_text().strip().split("\n\n"):
        _, times, *text = block.split("\n")
        start, end = times.split("-->")
        cues.append((seconds(start), seconds(end), " ".join(text)))
    return cues


# --- beats: each gets to its first frame, calls start(), then acts at fixed times -------------

def open_site(page):
    page.goto(SITE, wait_until="networkidle")
    page.wait_for_selector("h1")
    page.evaluate(f"document.documentElement.style.zoom = {ZOOM}")


def ring(page, selector, on=True):
    """Mark what is about to be clicked: a recorded page shows no mouse pointer."""
    page.evaluate("([s, on]) => { const e = document.querySelector(s); if (e) e.style.boxShadow = "
                  "on ? '0 0 0 9px rgba(232,89,12,.55)' : '' }", [selector, on])


def result_first(page, start, at):
    open_site(page)
    start()


def deck_viewer(page, start, at):
    page.goto(DECK)
    page.wait_for_timeout(6000)  # the PDF viewer needs a moment to draw
    start()
    at(2.0)
    page.mouse.move(960, 540)
    for _ in range(18):  # one slow scroll; 720 px puts the summary slide just under the toolbar
        page.mouse.wheel(0, 40)
        page.wait_for_timeout(80)


def deck_pages(page, start, at):
    """Fallback if the PDF viewer records blank: the same file from pjm.com, drawn by pdftoppm."""
    (WORK / "deck.pdf").write_bytes(page.request.get(DECK).body())
    subprocess.run(["pdftoppm", "-png", "-r", "138", "-f", "1", "-l", "3",
                    str(WORK / "deck.pdf"), str(WORK / "slide")], check=True)
    images = "".join(f'<img style="display:block;margin:0 auto 24px" src="{p.name}">'
                     for p in sorted(WORK.glob("slide-*.png")))
    (WORK / "deck.html").write_text(DECK_PAGES.replace("URL", DECK).replace("IMAGES", images))
    page.goto((WORK / "deck.html").as_uri(), wait_until="load")
    start()
    at(2.0)
    page.evaluate("document.images[1].scrollIntoView({behavior: 'smooth', block: 'center'})")


def open_a_low_day(page, start, at):
    open_site(page)
    start()
    at(3.0)
    ring(page, DAY)
    at(5.0)
    page.click(DAY)  # the page itself scrolls to the evidence
    at(16.0)
    page.evaluate("window.scrollBy({top: 430, behavior: 'smooth'})")


def honest_limit(page, start, at):
    open_site(page)
    start()
    at(0.5)
    ring(page, EVAL_TAB)
    at(1.5)
    page.click(EVAL_TAB)
    ring(page, EVAL_TAB, on=False)
    at(5.5)
    page.evaluate("document.querySelector('.failure').scrollIntoView({behavior: 'smooth'})")


def end_card(page, start, at):
    page.set_content(END_CARD)
    start()


BEATS = [(5, result_first), (7, deck_viewer), (23, open_a_low_day), (15, honest_limit), (8, end_card)]


# --- recording and assembly -------------------------------------------------------------------

def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], check=True)


def record(playwright, index, seconds, beat):
    """Record one beat; return the raw clip and where its first wanted frame is."""
    with tempfile.TemporaryDirectory() as profile:
        context = playwright.chromium.launch_persistent_context(
            profile, channel="chrome", headless=False, viewport=SIZE,
            record_video_dir=WORK / f"beat{index}", record_video_size=SIZE)
        page = context.new_page()
        opened = time.monotonic()
        mark = {}

        def start():
            page.wait_for_timeout(500)  # a change is drawn a moment after the call making it returns
            mark["t"] = time.monotonic()

        def at(offset):
            page.wait_for_timeout(max(0.0, mark["t"] + offset - time.monotonic()) * 1000)

        beat(page, start, at)
        at(seconds + 0.5)
        video = page.video
        context.close()
        return Path(video.path()), mark["t"] - opened


def trim(raw, offset, seconds, out):
    ffmpeg("-ss", f"{offset:.2f}", "-i", raw, "-vf",
           "fps=30,scale=1920:1080,format=yuv420p,tpad=stop_mode=clone:stop_duration=5",
           "-frames:v", seconds * 30,  # by count: cutting by time (-t) can lose a frame
           "-an", "-c:v", "libx264", "-crf", "18", out)


def caption_cards(playwright, cues):
    browser = playwright.chromium.launch(channel="chrome")
    page = browser.new_page(viewport=SIZE)
    cards = []
    for i, (_, _, text) in enumerate(cues):
        page.set_content(CAPTION.replace("TEXT", html.escape(text, quote=False)))
        cards.append(WORK / f"caption{i}.png")
        page.screenshot(path=cards[-1], omit_background=True)
    browser.close()
    return cards


def assemble(clips, cards, cues, out):
    listing = WORK / "clips.txt"
    listing.write_text("".join(f"file '{clip.resolve()}'\n" for clip in clips))
    joined = WORK / "joined.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", joined)
    chain, last = [], "0:v"
    for i, (start, end, _) in enumerate(cues, 1):
        chain.append(f"[{last}][{i}:v]overlay=enable='gte(t,{start})*lt(t,{end})'[v{i}]")
        last = f"v{i}"
    inputs = [arg for path in (joined, *cards) for arg in ("-i", path)]
    ffmpeg(*inputs, "-filter_complex", ";".join(chain), "-map", f"[{last}]", "-an", "-c:v", "libx264",
           "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out)


def report(path):
    duration = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True).stdout)
    size = path.stat().st_size
    print(f"{path}\n{duration:.1f} s, {size / 1e6:.1f} MB")
    assert duration < 60 and size < 100e6, "the video must be under 60 s and under 100 MB"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deck-pages", action="store_true", help="draw the deck locally for beat 2")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright  # only recording needs it

    cues = read_srt()
    assert [end - start for start, end, _ in cues] == [s for s, _ in BEATS], "captions and beats differ"
    WORK.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        clips = []
        for index, (seconds, beat) in enumerate(BEATS, 1):
            if beat is deck_viewer and args.deck_pages:
                beat = deck_pages
            raw, offset = record(playwright, index, seconds, beat)
            clips.append(WORK / f"beat{index}.mp4")
            trim(raw, offset, seconds, clips[-1])
            print(f"beat {index}: {beat.__name__}, {seconds} s", flush=True)
        cards = caption_cards(playwright, cues)
    assemble(clips, cards, cues, OUT)
    report(OUT)


if __name__ == "__main__":
    main()
