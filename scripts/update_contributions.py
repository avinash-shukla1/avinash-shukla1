"""Refresh the public README contribution calendar totals from GitHub."""
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

LOGIN = "avinash-shukla1"
FIRST_YEAR = 2022
START = "<!-- contributions:start -->"
END = "<!-- contributions:end -->"
ROOT = Path(__file__).resolve().parents[1]

class CalendarHeading(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.parts = []
        self.matches = 0

    def handle_starttag(self, tag, attrs):
        if tag == "h2" and dict(attrs).get("id") == "js-contribution-activity-description":
            self.active = True
            self.matches += 1

    def handle_endtag(self, tag):
        if tag == "h2":
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)

def parse_count(html, year):
    parser = CalendarHeading()
    parser.feed(html)
    heading = " ".join(" ".join(parser.parts).split())
    match = re.fullmatch(r"(\d[\d,]*) contributions? in " + str(year), heading)
    if parser.matches != 1 or not match:
        raise ValueError(f"Unexpected public contribution calendar for {year}; keeping old README")
    return int(match.group(1).replace(",", ""))

def get_count(year, today):
    end = min(date(year, 12, 31), today)
    params = urlencode({"from": f"{year}-01-01", "to": end.isoformat()})
    req = Request(f"https://github.com/users/{LOGIN}/contributions?{params}",
                  headers={"User-Agent": "Public profile README calendar updater", "Accept": "text/html"})
    with urlopen(req, timeout=30) as response:
        return parse_count(response.read().decode("utf-8"), year)

def render(counts, stamp):
    years = list(counts)
    links = [
        f"[{y}](https://github.com/{LOGIN}?tab=overview&from={y}-01-01&to={y}-12-31)"
        for y in years
    ]
    return "\n".join([
        START,
        f"**{sum(counts.values()):,} total contributions** on my public GitHub calendar since November 2022.",
        "",
        "| " + " | ".join(links) + " |",
        "| " + " | ".join("---:" for _ in years) + " |",
        "| " + " | ".join(f"{counts[y]:,}" for y in years) + " |",
        "",
        f"Automatically checked every 6 hours. Last counts change: {stamp}. "
        f"[Live GitHub calendar](https://github.com/{LOGIN}?tab=overview).",
        END,
    ])

def update_readme(original, counts, today):
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("Expected exactly one contribution section")
    start = original.index(START)
    end = original.index(END, start) + len(END)
    old = original[start:end]
    previous_stamp = re.search(r"Last counts change: (\d{4}-\d{2}-\d{2})\.", old)
    if previous_stamp and old == render(counts, previous_stamp.group(1)):
        return original
    return original[:start] + render(counts, today.isoformat()) + original[end:]

def main():
    today = datetime.now(timezone.utc).date()
    counts = {year: get_count(year, today) for year in range(FIRST_YEAR, today.year + 1)}
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8")
    updated = update_readme(original, counts, today)
    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="\n")
    print("Verified public calendar:", counts, "Total:", sum(counts.values()))

if __name__ == "__main__":
    main()
