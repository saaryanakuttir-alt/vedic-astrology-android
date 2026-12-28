"""daily.py - the "Today and this month" card on Home, the calendar reminder button, and the
"Check against your past" screen."""
import datetime

from kivy.clock import Clock
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

import i18n
from i18n import tr, tx
from ui import calendar_add, theme
from ui.app_state import PROFILE_LABELS
from ui.tabs_insights import _InsightPage
from ui.theme import ThemedButton, ThemedSpinner
from ui.widgets import Callout, ReadingCard


def chart_from_inputs(inp):
    """A chart from saved birth details (the same inputs the New Chart screen uses)."""
    from birth_chart import compute_birth_chart
    kwargs = dict(name=(inp.get("name") or "").strip() or "Self",
                  birth_date=(int(inp["year"]), int(inp["month"]), int(inp["day"])),
                  birth_time=(int(inp.get("hour") or 12), int(inp.get("minute") or 0), int(inp.get("second") or 0)),
                  place_name=(inp.get("place") or "").strip(), country_hint=(inp.get("country") or "").strip() or None,
                  sex=inp.get("sex") or None)
    if inp.get("use_manual_coords"):
        kwargs.update(latitude=float(inp["lat"]), longitude=float(inp["lon"]), tz_name=inp["tz"])
    return compute_birth_chart(**kwargs)


def my_chart(store):
    """(chart, name) of the phone owner: the Self profile, else the person last generated as Self, else the newest saved."""
    data = store.profiles["self"]
    if data["chart"] is not None:
        return data["chart"], (data["inputs"].get("name") or "").strip()
    record = store.saved.get(store.settings.get("my_saved_id")) or next(iter(store.saved.all()), None)
    if record is None:
        return None, ""
    return chart_from_inputs(record["inputs"]), (record["inputs"].get("name") or "").strip()


def reminder_button(store, title, start, end):
    """A button that puts the date range start..end into the phone's calendar."""
    start = min(max(start, datetime.date.today()), end)        # a range already running starts today
    day = lambda d: tr('{0:%d %b %Y}', d)
    label = tr('Remind me: {0}', tr('{0} to {1}', day(start), day(end)))
    button = ThemedButton(text=label, variant="secondary", size_hint_y=None, height=dp(42), font_size="13sp")

    def press(*_):
        note = tx("A date to watch from your chart. It is a time to pay attention, not a promise that something will happen.")
        state, path = calendar_add.add(tr('Astrology: {0}', tx(title)), note, start, end, store.data_dir)
        if state == "file":
            button.text = tx("Calendar file saved")
        elif state == "failed":
            button.text = tx("No calendar app found on this phone")

    button.bind(on_release=press)
    return button


class TodayCard(BoxLayout):
    """Empty until there is a person to read for; rebuilt when the day, person or language changes."""

    def __init__(self, store, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", 0)
        super().__init__(orientation="vertical", spacing=dp(8), **kwargs)
        self.bind(minimum_height=self.setter("height"))
        self.store = store
        self._shown = None
        self._pending = None

    def update(self):
        data = self.store.profiles["self"]["inputs"]
        newest = next(iter(self.store.saved.all()), {})
        key = (datetime.date.today(), i18n.get_language(), self.store.settings.get("my_saved_id"), newest.get("saved_at"),
               data.get("name"), data.get("day"), data.get("month"), data.get("year"))
        if key != self._shown and self._pending is None:
            self._pending = Clock.schedule_once(lambda _dt: self.build(key), 0.4)   # let Home draw first

    def build(self, key=None):
        self._pending = None
        self._shown = key
        self.clear_widgets()
        try:
            chart, name = my_chart(self.store)
            if chart is not None:
                self._fill(chart, name or tx(PROFILE_LABELS["self"]))
        except Exception:  # noqa: BLE001 - Home must open even if this card fails
            Logger.exception("VedicAstro: could not build the Today card")

    def _fill(self, chart, name):
        import today
        now = datetime.date.today()
        card = ReadingCard(tr('Today and this month - {0}', name), tone=0)
        card.add_callout(tr('Today, {0:%d %b}', now), today.today(chart)["text"])
        lines = today.month(chart, now)
        card.add_callout(tr('This month, {0:%B}', now),
                         "\n".join(lines) if lines else tx("A quiet month: keep your routine and finish what is open."))
        dates = today.upcoming_dates(chart, now)
        if dates:
            card.add_text(tx("Next dates to watch"))
            for item in dates:
                card.add_text(tx(item["title"]))
                card.add_widget(reminder_button(self.store, item["title"], item["start"], item["end"]))
        self.add_widget(card)


class PastEventsTab(_InsightPage):
    caption = ("Add things that already happened to you. The app checks whether its timing method would have marked "
               "those months, and compares that with plain luck. This tells you how far to trust its future dates.")
    uses_mode = False

    def _person(self):
        inp = self.store.current["inputs"]
        return "|".join(str(inp.get(k) or "").strip().lower()
                        for k in ("name", "year", "month", "day", "hour", "minute"))

    def _events(self):
        return list(self.store.settings.get("past_events", {}).get(self._person(), []))

    def _save(self, events):
        everyone = dict(self.store.settings.get("past_events", {}))
        everyone[self._person()] = events
        self.store.settings.set("past_events", everyone)

    def _build(self, chart, reading):
        import past_check
        now = datetime.date.today()
        born = int(chart["birth_input"]["birth_date"][:4])
        keys = list(past_check.EVENT_BY_KEY)
        titles = [tx(past_check.EVENT_BY_KEY[k][1]) for k in keys]
        months = [tr('{0:%B}', datetime.date(2000, m, 1)) for m in range(1, 13)]
        years = [str(y) for y in range(now.year, born, -1)]

        form = ReadingCard(tx("Add an event"), tone=0)
        what = ThemedSpinner(text=titles[0], values=titles, size_hint_y=None, height=dp(44))
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        month = ThemedSpinner(text=months[0], values=months)
        year = ThemedSpinner(text=years[min(1, len(years) - 1)], values=years)
        row.add_widget(month)
        row.add_widget(year)
        add = ThemedButton(text="Add", variant="primary", size_hint_y=None, height=dp(44))

        def on_add(*_):
            entry = {"type": keys[list(what.values).index(what.text)],
                     "month": list(month.values).index(month.text) + 1, "year": int(year.text)}
            events = self._events()
            if entry not in events and (entry["year"], entry["month"]) <= (now.year, now.month):
                self._save(sorted(events + [entry], key=lambda e: (e["year"], e["month"])))
                self.refresh()

        add.bind(on_release=on_add)
        for widget in (what, row, add):
            form.add_widget(widget)
        self._card(form)

        events = self._events()
        if not events:
            self._text(tx("No events added yet. Three or more give a fairer picture. They stay on this phone."))
            return
        result = past_check.check(chart, events)
        summary = ReadingCard(tx("How well it matched"), tone=1)
        summary.add_text(tr('{0} of your {1} events fell in a month the method marks as likely.',
                            result["matched"], result["count"]))
        summary.add_text(tr('By luck alone you would expect about {0}.', "{:.1f}".format(result["expected"])))
        summary.add_callout(tx("What this means for you"), tx({
            "few": "Too few events to judge. Add at least three.",
            "better": "The timing matched your life better than luck. You can give its future dates some weight, "
                      "though a handful of events is still a small test.",
            "luck": "The timing did no better than luck on your events. Treat the future dates as ideas, not as a "
                    "plan.",
            "worse": "The timing did worse than luck on your events. Do not rely on its future dates. Check that your "
                     "birth time is right.",
        }[result["verdict"]]))
        self._card(summary)

        for number, row_data in enumerate(result["rows"]):
            title = past_check.EVENT_BY_KEY[row_data["type"]][1]
            card = ReadingCard(tr('{0} - {1:%B %Y}', tx(title), row_data["when"]), tone=number + 2)
            if row_data["marked"]:
                head = tx("Matched: the method marks this month as likely.")
            elif row_data["strength"]:
                head = tx("Partly: the method only calls this month possible.")
            else:
                head = tx("Missed: the method does not mark this month.")
            card.add_text(head)
            card.add_text(tr('It marks about {0} of every 100 months for this kind of event.',
                             round(row_data["share"] * 100)))
            card.add_widget(Callout(tx("Why"), "\n".join(f"{h}: {t}" for h, t in row_data["steps"]), tone=number + 3))
            remove = ThemedButton(text="Delete", variant="ghost", size_hint_y=None, height=dp(34), font_size="12sp")
            entry = {k: row_data[k] for k in ("type", "month", "year")}
            remove.bind(on_release=lambda _b, e=entry: (self._save([x for x in self._events() if x != e]),
                                                        self.refresh()))
            card.add_widget(remove)
            self._card(card)
