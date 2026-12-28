"""calendar_add.py - put a "date to watch" into the phone's own calendar, which then does the reminding.

On Android this opens the calendar app's "new event" page, filled in; the user presses Save there, so the app needs
no calendar or notification permission and works offline. On desktop (tests) an .ics file is written instead."""
import datetime as _dt
import os
import re


def _ms(day):
    """Milliseconds at 00:00 UTC, which is what Android expects for all-day events."""
    return int(_dt.datetime(day.year, day.month, day.day, tzinfo=_dt.timezone.utc).timestamp() * 1000)


def ics_text(title, description, start, end):
    esc = lambda s: s.replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")
    after = end + _dt.timedelta(days=1)
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//VedicAstrology//EN", "BEGIN:VEVENT",
        f"UID:{start:%Y%m%d}{end:%Y%m%d}-{abs(hash(title))}@vedicastrology",
        f"DTSTAMP:{_dt.datetime.now(_dt.timezone.utc):%Y%m%dT%H%M%SZ}",
        f"DTSTART;VALUE=DATE:{start:%Y%m%d}", f"DTEND;VALUE=DATE:{after:%Y%m%d}",
        f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(description)}",
        "BEGIN:VALARM", "TRIGGER:-PT15H", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", ""])


def add(title, description, start, end, fallback_dir):
    """Returns ("opened", None), ("file", path) or ("failed", None)."""
    try:
        from jnius import autoclass
    except Exception:  # noqa: BLE001 - not on Android
        autoclass = None
    if autoclass is None:
        folder = os.path.join(fallback_dir, "reminders")
        os.makedirs(folder, exist_ok=True)
        name = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_") or "date"
        path = os.path.join(folder, f"{name}_{start:%Y%m%d}.ics")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(ics_text(title, description, start, end))
        return "file", path
    try:
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        Intent, Uri, Bundle = (autoclass(n) for n in ("android.content.Intent", "android.net.Uri", "android.os.Bundle"))
        extras = Bundle()
        extras.putString("title", title)
        extras.putString("description", description)
        extras.putLong("beginTime", _ms(start))
        extras.putLong("endTime", _ms(end + _dt.timedelta(days=1)))
        extras.putBoolean("allDay", True)
        intent = Intent(Intent.ACTION_INSERT)
        intent.setData(Uri.parse("content://com.android.calendar/events"))
        intent.putExtras(extras)
        activity.startActivity(intent)
        return "opened", None
    except Exception:  # noqa: BLE001 - no calendar app, or an unusual phone
        from kivy.logger import Logger
        Logger.exception("VedicAstro: could not open the calendar")
        return "failed", None
