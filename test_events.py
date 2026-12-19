"""Offline regression tests. No local game files, network or display required."""
from pathlib import Path
import runpy
import unittest
from unittest.mock import MagicMock, patch
import tkinter as tk

module = runpy.run_path(str(Path(__file__).with_name("AngelTune.pyw")))
App = module["App"]
parse = module["parse_quest_progress"]
progress = module["christmas_progress"]


def record(name, amount=0, state="STARTED"):
    ids = ",".join(f'"item{n}"' for n in range(amount))
    extra = f",ProgressIDs=({ids})" if amount else ""
    return f'(Name="{name}",State={state}{extra})'


def sample(hats, presents, deer, state="STARTED"):
    return "(Quests_3_TEST=(" + ",".join(
        record("Holiday2023." + name, count, state)
        for name, count in zip(("SnowHat", "Presents", "Reindeer"), (hats, presents, deer))
    ) + "))"


def info_view():
    # Real Tk variables on a headless Tcl interpreter, simulated display widgets.
    interp = tk.Tcl()
    app = object.__new__(App)
    app.tk = interp.tk
    app._w = "."
    app.create_scrollable_tab = MagicMock()
    app.section = MagicMock()
    app.bool_control = MagicMock()
    app.register_search = MagicMock()
    app._ui_font = MagicMock()
    app.advanced_game_labels = {}
    app.loaded_path = Path("Game.ini")
    app.event_overview = tk.StringVar(interp)
    app.event_groups = {}
    app.event_browser_choice = tk.StringVar(interp, value="Christmas")
    app.event_browser_summary = tk.StringVar(interp)
    app.halloween_completion_var = tk.StringVar(interp)
    var = tk.StringVar
    widgets = MagicMock()
    widgets.Progressbar.side_effect = lambda *a, **k: MagicMock(maximum=k.get("maximum"))
    with patch.object(tk, "StringVar", side_effect=lambda **kw: var(interp, **kw)), \
         patch.object(tk, "Text", side_effect=lambda *a, **k: MagicMock()), \
         patch.object(tk, "Listbox"), patch.dict(App._build_profile_tab.__globals__, {"ttk": widgets}):
        app._build_profile_tab()
        app._build_events_tab()
    return app


class Events(unittest.TestCase):
    def test_partial(self):
        rows, summary, pct = progress(parse(sample(3, 10, 4)))
        self.assertEqual(pct, 26)
        self.assertEqual([r[1] - r[4] for r in rows], [22, 22, 5])
        self.assertIn("49 left", summary)

    def test_complete_without_ids(self):
        rows, summary, pct = progress(parse(sample(0, 0, 0, "COMPLETED")))
        self.assertEqual(pct, 100)
        self.assertIn("3 / 3", summary)
        self.assertEqual([r[4] for r in rows], [25, 32, 9])

    def test_collected_before_turn_in(self):
        _, summary, pct = progress(parse(sample(25, 32, 9)))
        self.assertEqual(pct, 100)
        self.assertIn("0 / 3", summary)

    def test_missing_and_duplicate(self):
        text = '(Name="Holiday2023.Presents", State=IN_PROGRESS, ProgressIDs=("a","a","b"))'
        rows, _, pct = progress(parse(text))
        self.assertIsNone(rows[0][2])
        self.assertEqual(rows[1][3], 2)
        self.assertEqual(pct, 3)

    def test_extra_ids(self):
        self.assertIsNone(progress(parse(sample(30, 0, 0)))[2])

    def test_other_events(self):
        self.assertIsNone(progress(parse(record("Halloween2020.Treasure")))[2])
        self.assertIsNone(progress(parse(record("Holiday2030.Presents", 1)))[2])
        self.assertEqual(parse(None), [])
        self.assertEqual(parse('(Name="Holiday2023.Presents",State='), [])

    def test_reload_and_grouping(self):
        app = info_view()
        app.values = {"Lobby.QuestProgress": sample(1, 2, 3) + "," +
                      record("Halloween2020.Treasure", 0, "COMPLETED") + "," +
                      record("Summer2030.Beach", 1)}
        before = app.values.copy()
        app._refresh_info_views()
        self.assertEqual(app.values, before)
        self.assertEqual(len(app.event_groups["Christmas"]), 3)
        self.assertEqual(len(app.event_groups["Halloween"]), 1)
        self.assertEqual(len(app.event_groups["Summer"]), 1)
        self.assertEqual(app.christmas_widgets[1][0].get(), "2 / 32")
        self.assertIn("30 left", app.christmas_widgets[1][1].get())
        app.event_browser_choice.set("Halloween")
        app._refresh_event_browser_view()
        self.assertIn("1 / 1", app.event_browser_summary.get())
        app.values = {}
        app._refresh_info_views()
        self.assertNotIn("Summer", app.event_groups)
        self.assertTrue(all(w[0].get() == "—" for w in app.christmas_widgets))
        app.christmas_total_bar.grid_remove.assert_called()
        self.assertIn("No Holiday2023", app.christmas_summary.get())

    def test_lanterns_partial_and_reload(self):
        app = info_view()
        app.values = {"Lobby.QuestProgress": record("Halloween2020.JackOLantern", 44)}
        app._refresh_info_views()
        bar = app.quest_progress_bars["lanterns"]
        self.assertEqual(bar.maximum, 131)
        bar.configure.assert_called_with(value=44)
        self.assertIn("87 left", app.quest_progress_vars["lanterns"].get())
        self.assertIn("44 / 152", app.halloween_completion_var.get())
        app.values = {}
        app._refresh_info_views()
        bar.configure.assert_called_with(value=0)
        self.assertIn("No saved entry", app.quest_progress_vars["lanterns"].get())

    def test_all_halloween_collected(self):
        app = info_view()
        keys = ["Halloween2020.JackOLantern", "Halloween2019.Puppy", "Halloween2020.Bones",
                "Halloween2020.Character", "Halloween2020.Treasure"]
        app.values = {"Lobby.QuestProgress": ",".join(record(k, 0, "COMPLETED") for k in keys)}
        app._refresh_info_views()
        self.assertIn("152 / 152 (100%)", app.halloween_completion_var.get())
        app.quest_progress_bars["lanterns"].configure.assert_called_with(value=131)
        self.assertIn("5 / 5", app.quest_summary.get())

    def test_unique_lantern_ids(self):
        app = info_view()
        lanterns = record("Halloween2020.JackOLantern", 3).replace("item2", "item0")
        app.values = {"Lobby.QuestProgress": lanterns + "," + sample(3, 10, 4)}
        app._refresh_info_views()
        app.quest_progress_bars["lanterns"].configure.assert_called_with(value=2)
        self.assertIn("2 / 152", app.halloween_completion_var.get())
        self.assertIn("17 / 66", app.christmas_summary.get())
        self.assertTrue(App._search_prefix_match(None, {"label": "Halloween Jack-o'-lanterns"}, "kürbis"))

    def test_search(self):
        for query in ("weihnachten", "winter", "Holiday2023", "xmas"):
            self.assertTrue(App._search_prefix_match(None, {"label": "Christmas event progress"}, query))


if __name__ == "__main__":
    unittest.main()
