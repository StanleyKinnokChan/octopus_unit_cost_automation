"""GET /api/board: next buses at one stop, plus the next bin collection."""
import json
import os
import re
from datetime import date, datetime, timedelta
from html import unescape
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

STOP = "3390CL101"
UK = ZoneInfo("Europe/London")
ICS = Path(__file__).resolve().parent.parent / "events.en-GB.ics"


def fetch(url):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; home-dashboard)"})
    with urlopen(req, timeout=8) as r:
        return r.read().decode("utf-8", "replace")


def text(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def at(day, hhmm, now):
    """UK clock time as an aware datetime; times long past belong to the next day."""
    t = datetime.combine(day, datetime.strptime(hhmm, "%H:%M").time(), UK)
    return t + timedelta(days=1) if t < now - timedelta(hours=6) else t


def ms(t):
    return int(t.timestamp() * 1000) if t else None


def parse_nct(html, now):
    """NCT board: the link holds the scheduled time, the cell holds a live countdown."""
    buses = []
    for item in html.split('<li class="departure-board__item"')[1:]:
        def cell(name):
            return text(re.search(rf'single-visit__{name}">(.*?)</div>', item, re.S)[1])

        hhmm = re.search(r"[?&;]time=(\d\d:\d\d)", item)[1]
        day = re.search(r"[?&;]date=(\d{4}-\d\d-\d\d)", item)
        sched = at(date.fromisoformat(day[1]) if day else now.date(), hhmm, now)
        live = None
        if "single-visit--expected" in item:
            shown = cell("arrival-time__cell")
            mins = re.match(r"(\d+)\s*min", shown)
            if mins:
                live = now + timedelta(minutes=int(mins[1]))
            elif re.match(r"due|now", shown, re.I):
                live = now
            elif re.fullmatch(r"\d\d:\d\d", shown):
                live = at(now.date(), shown, now)
        buses.append({"route": cell("name"), "to": cell("description"),
                      "sched": ms(sched), "live": ms(live),
                      "cancelled": "cancelled" in text(item).lower()})
    return buses


def parse_bustimes(html, now):
    """bustimes.org table, used for scheduled times only."""
    buses = []
    for row in re.findall(r"<tr>(.*?)</tr>", html.partition("<tbody>")[2], re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 3:
            continue
        hhmm = re.search(r"\d\d:\d\d", text(cells[2]))
        if hhmm:
            buses.append({"route": text(cells[0]), "to": text(cells[1].split("<div")[0]),
                          "sched": ms(at(now.date(), hhmm[0], now)), "live": None,
                          "cancelled": "cancelled" in text(row).lower()})
    return buses


def get_buses(now):
    """Returns (source, buses); source is None when neither site could be read."""
    reached = None
    for source, url, parse in (
        ("nctx.co.uk", f"https://www.nctx.co.uk/stops/{STOP}", parse_nct),
        ("bustimes.org", f"https://bustimes.org/stops/{STOP}/departures", parse_bustimes),
    ):
        try:
            buses = parse(fetch(url), now)
        except Exception as e:
            print(f"{source} failed: {e!r}")
            continue
        if buses:
            return source, buses
        reached = source
    return reached, []


def next_bin(ics, today):
    """Next collection date, with every collection due that day; None once the file runs out."""
    events = []
    for block in ics.split("BEGIN:VEVENT")[1:]:
        day = re.search(r"^DTSTART[^:\n]*:(\d{8})", block, re.M)
        what = re.search(r"^SUMMARY:(.*)$", block, re.M)
        if day and what:
            d = datetime.strptime(day[1], "%Y%m%d").date()
            if d >= today:
                events.append((d, what[1].strip()))
    if not events:
        return None
    first = min(events)[0]
    return {"date": first.isoformat(), "types": [w for d, w in events if d == first]}


def read_ics():
    """The council's live calendar link if one is set, otherwise the file in the repo."""
    # Kept in an environment variable because the link identifies a home address.
    url = os.getenv("BIN_ICS_URL", "").strip().replace("webcal://", "https://", 1)
    if url:
        try:
            ics = fetch(url)
            if "BEGIN:VEVENT" in ics:
                return ics
            print("bin calendar link returned no events")
        except Exception as e:
            print(f"bin calendar link failed: {type(e).__name__}")
    return ICS.read_text(encoding="utf-8")


def board():
    now = datetime.now(UK)
    source, buses = get_buses(now)
    return {"fetched": ms(now), "source": source, "buses": buses,
            "bin": next_bin(read_ics(), now.date())}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data = board()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "s-maxage=60" if data["source"] else "no-store")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())


if __name__ == "__main__":  # self-check, no network
    now = datetime(2026, 12, 30, 23, 50, tzinfo=UK)

    def visit(kind, time, day, shown):
        return (f'<li class="departure-board__item"><a class="single-visit single-visit--{kind}" '
                f'href="/j?atcoCode=X&amp;time={time}" data-journey="/n?date={day}">'
                f'<div class="single-visit__name">54</div>'
                f'<div class="single-visit__description">Arnold &amp; QMC</div>'
                f'<div class="single-visit__arrival-time__cell">{shown}</div></a></li>')

    a, b, c, d = parse_nct(visit("expected", "23:48", "2026-12-30", "5 mins")
                           + visit("expected", "23:50", "2026-12-30", "Due")
                           + visit("aimed", "00:10", "2026-12-30", "00:10")
                           + visit("aimed", "07:00", "2026-12-31", "07:00"), now)
    assert a["to"] == "Arnold & QMC" and a["live"] == ms(now + timedelta(minutes=5))
    assert a["sched"] == ms(now - timedelta(minutes=2))
    assert b["live"] == ms(now)
    assert c["live"] is None and c["sched"] == ms(now + timedelta(minutes=20))
    assert d["sched"] == ms(datetime(2026, 12, 31, 7, 0, tzinfo=UK))
    e, = parse_bustimes('<tbody><tr><td><a>55A</a></td><td>Silverdale<div>271</div></td>'
                        '<td><a>\n23:55\n</a></td></tr></tbody>', now)
    assert (e["route"], e["to"], e["sched"]) == ("55A", "Silverdale", ms(now + timedelta(minutes=5)))
    ics = "BEGIN:VEVENT\nDTSTART;VALUE=DATE:20261214\nSUMMARY:General waste\nEND:VEVENT\n"
    assert next_bin(ics, date(2026, 12, 14)) == {"date": "2026-12-14", "types": ["General waste"]}
    assert next_bin(ics, date(2026, 12, 15)) is None
    print("board ok")
