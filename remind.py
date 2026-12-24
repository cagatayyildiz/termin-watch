#!/usr/bin/env python3
"""Queue weekday-morning ntfy reminders to check Berlin Anmeldung slots by hand.

service.berlin.de blocks automated access, so this never touches the booking site.
GitHub's cron can be hours late, so reminders are queued ahead with ntfy's scheduled delivery.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

BOOK_URL = "https://service.berlin.de/terminvereinbarung/termin/all/120686/"
TITLE = "Berlin Anmeldung: randevuya bak"
BODY = "1 Ocak ve sonrası için boş randevu var mı? Sayfayı açmak için dokun."
TZ = ZoneInfo("Europe/Berlin")
TIMES = [dt.time(8, 0), dt.time(10, 0)]
LAST_DAY = dt.date(2027, 1, 31)
HOLIDAYS = {dt.date(2026, 12, 25), dt.date(2027, 1, 1)}
AHEAD = dt.timedelta(hours=71)  # ntfy accepts at most 3 days
TOPIC_URL = f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}"


def due(now):
    for i in range(4):
        day = now.date() + dt.timedelta(days=i)
        if day.weekday() >= 5 or day in HOLIDAYS or day > LAST_DAY:
            continue
        for t in TIMES:
            at = dt.datetime.combine(day, t, TZ)
            if dt.timedelta(minutes=1) < at - now < AHEAD:
                yield at


def queued():
    with urllib.request.urlopen(f"{TOPIC_URL}/json?poll=1&since=all&scheduled=1", timeout=30) as r:
        msgs = [json.loads(line) for line in r if line.strip()]
    return {m["time"] for m in msgs if m.get("title") == TITLE}


def send(title, body, at=None):
    headers = {"Title": title.encode("utf-8"), "Priority": "high", "Tags": "calendar", "Click": BOOK_URL}
    if at:
        headers["At"] = str(int(at.timestamp()))
    urllib.request.urlopen(urllib.request.Request(TOPIC_URL, data=body.encode(), headers=headers), timeout=30)


def main():
    if "--test" in sys.argv:
        send("Berlin hatırlatması kuruldu", "Hafta içi 08:00 ve 10:00'da haber vereceğim.")
    done = queued()
    for at in due(dt.datetime.now(TZ)):
        if int(at.timestamp()) in done:
            print(f"already queued {at:%a %d.%m.%Y %H:%M}")
        else:
            send(TITLE, BODY, at)
            print(f"queued {at:%a %d.%m.%Y %H:%M}")


if __name__ == "__main__":
    main()
