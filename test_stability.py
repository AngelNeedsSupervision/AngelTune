"""Disk and workflow regressions using temporary files and isolated editor state."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from test_events import App, info_view, module, sample, record

read = module["read_text_preserving"]
write = module["write_text_preserving"]
encode = module["config_bytes"]
game_key = "Graphics.FOV"
gus_key = "ResolutionSizeX"


class DiskTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.p = self.folder / "Game.ini"
        self.g = self.folder / "GameUserSettings.ini"
        self.p.write_bytes(encode("Graphics.FOV=80\r\nLobby.QuestProgress=()\r\n", "utf-16-le-bom"))
        self.g.write_bytes(b"ResolutionSizeX=1920\r\n")
        self.msg = MagicMock()
        self.msg.askyesno.return_value = False
        replacements = patch.dict(App.save_changes.__globals__,
                                  {"is_tower_running": lambda: False, "messagebox": self.msg})
        replacements.start()
        self.addCleanup(replacements.stop)
        a = self.app = MagicMock()
        for name in ("_check_save_targets", "_ensure_original_backup", "_original_backup_path",
                     "_legacy_original_backup_candidates", "_make_backup_for_path",
                     "_backup_dir_for_path", "_confirm_discard", "_restore_config_bytes"):
            setattr(a, name, getattr(App, name).__get__(a))
        a.loaded_path = self.p
        a.loaded_user_settings_path = self.g
        a.path.get.return_value = str(self.p)
        a.user_settings_path.get.return_value = str(self.g)
        a.original_text, a.encoding, a.newline = read(self.p)
        a.user_settings_original_text, a.user_settings_encoding, a.user_settings_newline = read(self.g)
        a.values = module["parse_key_values"](a.original_text)
        a.user_settings_values = module["parse_key_values"](a.user_settings_original_text)
        a._changed_editor_keys.return_value = ({game_key}, {gus_key})
        a.collect_changes.return_value = {game_key: "95"}
        a.collect_user_settings_changes.return_value = {gus_key: "2560"}
        a._collect_change_rows.return_value = ([], None)
        a.auto_cleanup_backups.get.return_value = False
        a.is_dirty = True
        a._external_change_detected = False

    def test_absent_numeric_fields_do_not_block_saving(self):
        a = self.app
        a.vars = {key: MagicMock() for key in ("Graphics.FOV", "Graphics.Gamma")}
        a.vars["Graphics.FOV"].get.return_value = "95"
        a.vars["Graphics.Gamma"].get.return_value = ""
        a.gus_vars = {key: MagicMock() for key in ("ResolutionSizeX", "ResolutionSizeY")}
        a.gus_vars["ResolutionSizeX"].get.return_value = "1920"
        a.gus_vars["ResolutionSizeY"].get.return_value = ""
        self.assertEqual(App.collect_changes(a)["Graphics.FOV"], "95.000000")
        self.assertNotIn("Graphics.Gamma", App.collect_changes(a))
        self.assertNotIn("ResolutionSizeY", App.collect_user_settings_changes(a))

    def test_ui_fixture_refuses_real_profile(self):
        with self.assertRaises(RuntimeError):
            module["check_packaged_ui"]()

    def test_external_progress_before_poll(self):
        fresh = self.app.original_text.replace("()", sample(5, 12, 2))
        self.p.write_bytes(encode(fresh, self.app.encoding))
        App.save_changes(self.app)
        self.assertEqual(read(self.p)[0], fresh)
        self.msg.showwarning.assert_called_once()
        self.app._set_clean_baseline.assert_not_called()
        self.assertEqual(self.g.read_bytes(), b"ResolutionSizeX=1920\r\n")

    def test_second_target_changed(self):
        before = self.p.read_bytes()
        self.g.write_bytes(b"ResolutionSizeX=800\n")
        App.save_changes(self.app)
        self.assertEqual(self.p.read_bytes(), before)
        self.assertEqual(self.g.read_bytes(), b"ResolutionSizeX=800\n")
        self.msg.showwarning.assert_called_once()

    def test_manual_path_not_loaded(self):
        self.app.path.get.return_value = str(self.folder / "Different.ini")
        App.save_changes(self.app)
        self.msg.showwarning.assert_called_once()
        self.assertEqual(read(self.p)[0], self.app.original_text)

    def test_save_twice(self):
        a = self.app
        for fov in ("95", "90"):
            a.collect_changes.return_value = {game_key: fov}
            App.save_changes(a)
            self.assertEqual(read(self.p)[0], f"Graphics.FOV={fov}\r\nLobby.QuestProgress=()\r\n")
            self.assertEqual(read(self.p)[0], a.original_text)
            self.assertEqual(self.g.read_bytes(), b"ResolutionSizeX=2560\r\n")
        self.msg.showerror.assert_not_called()
        self.assertEqual(len(list(self.folder.rglob("Game.ini.angeltune.auto.*.bak"))), 2)

    def test_unique_backups_even_at_same_time(self):
        clock = MagicMock()
        clock.now.return_value.strftime.return_value = "20261219_120000_000000"
        with patch.dict(App._make_backup_for_path.__globals__, {"datetime": clock}):
            files = [self.app._make_backup_for_path(self.p) for _ in range(10)]
        self.assertEqual(len(set(files)), 10)
        self.assertTrue(all(f.read_bytes() == self.p.read_bytes() for f in files))

    def test_restore_with_safety_copy(self):
        backup = self.app._make_backup_for_path(self.p)
        self.p.write_bytes(b"a different config")
        self.app._restore_config_bytes(backup, self.p)
        self.assertEqual(self.p.read_bytes(), backup.read_bytes())
        self.assertEqual(next(self.folder.rglob("*.before_restore.*.bak")).read_bytes(), b"a different config")

    def test_block_edit_during_staging(self):
        old = self.p.read_bytes()
        with patch("os.fsync", side_effect=lambda fd: self.p.write_bytes(b"fresh progress")):
            with self.assertRaises(OSError):
                module["atomic_config_write"](self.p, b"stale", expected=old)
        self.assertEqual(self.p.read_bytes(), b"fresh progress")
        self.assertFalse(list(self.folder.glob("*.tmp")))

    def test_replacement_failure(self):
        before = self.p.read_bytes()
        with patch("os.replace", side_effect=PermissionError("locked")):
            App.save_changes(self.app)
        self.msg.showerror.assert_called_once()
        self.assertEqual(self.p.read_bytes(), before)
        self.assertFalse(list(self.folder.glob("*.tmp")))
        self.app._set_clean_baseline.assert_not_called()

    def test_encoding_roundtrip(self):
        for enc in ("utf-16-le-bom", "utf-16-be-bom", "utf-16-le", "utf-16-be", "utf-8-sig", "utf-8", "cp1252"):
            for nl in ("\r\n", "\n"):
                original = f"[Tower]{nl}Test=Hüte{nl}"
                self.p.write_bytes(encode(original, enc))
                text, detected, sep = read(self.p)
                write(self.p, text.replace("Hüte", "Kürbis"), detected, sep, original=text)
                self.assertEqual(self.p.read_bytes(), encode(original.replace("Hüte", "Kürbis"), enc))

    def test_removed_or_unreadable_files(self):
        self.p.unlink()
        self.g.write_bytes(b"\xff\xfeX")
        App.load_file(self.app)
        App.load_user_settings(self.app)
        self.assertIsNone(self.app.loaded_path)
        self.assertIsNone(self.app.loaded_user_settings_path)
        self.assertEqual(self.app.values, {})
        self.assertEqual(self.app.user_settings_values, {})
        self.assertEqual(self.app.original_text, "")
        self.assertEqual(self.app.user_settings_original_text, "")
        self.app._refresh_info_views.assert_called_once()
        self.app._reset_gus_editor_for_disk_load.assert_called_once()

    def test_declined_reload_and_browse(self):
        self.assertFalse(App.load_files(self.app))
        self.app.load_file.assert_not_called()
        with patch.object(module["filedialog"], "askopenfilename", return_value=str(self.p)):
            App.browse(self.app)
            App.browse_user_settings(self.app)
        self.app.path.set.assert_not_called()
        self.app.user_settings_path.set.assert_not_called()
        self.app.load_files.assert_not_called()
        self.assertEqual(self.msg.askyesno.call_count, 3)

    def test_only_one_config_in_selected_folder(self):
        self.app.is_dirty = False
        new = self.folder / "different" / "Game.ini"
        with patch.object(module["filedialog"], "askopenfilename", return_value=str(new)):
            App.browse(self.app)
        self.app.user_settings_path.set.assert_called_once_with(str(new.with_name("GameUserSettings.ini")))
        self.app.load_files.assert_called_once_with(confirmed=True)

    def test_manual_event_refresh_keeps_editor(self):
        app = info_view()
        app.status = MagicMock()
        app.path = MagicMock()
        app.loaded_path = self.p
        app.path.get.return_value = str(self.p)
        app.is_dirty = True
        app.values = {game_key: "80"}
        app.original_text = read(self.p)[0]
        self.p.write_bytes(("Lobby.QuestProgress=" + sample(5, 12, 2)).encode())
        data = self.p.read_bytes()
        app._read_events_only()
        self.assertIn("19 / 66", app.event_overview.get())
        self.assertIn("Last read", app.event_stamp.get())
        self.assertEqual(app.values, {game_key: "80"})
        self.assertEqual(app.original_text, self.app.original_text)
        self.assertTrue(app.is_dirty)
        self.assertEqual(self.p.read_bytes(), data)


class EventDisplayTests(unittest.TestCase):
    def test_hide_and_restore(self):
        a = info_view()
        self.assertEqual(a.hidden_events, {"Details"})
        a._toggle_event_panel("Halloween")
        a._toggle_event_panel("Details")
        self.assertEqual(a.hidden_events, {"Halloween"})
        a._toggle_event_panel("Halloween")
        self.assertFalse(a.hidden_events)

    def test_checkmarks_only_after_turn_in(self):
        a = info_view()
        for state in ("STARTED", "COMPLETED"):
            a._refresh_events({"Lobby.QuestProgress": sample(25, 32, 9, state) + "," +
                               record("Halloween2020.JackOLantern", 131, state)})
            self.assertEqual("✓" in a.christmas_widgets[0][1].get(), state == "COMPLETED")
            self.assertEqual("✓" in a.quest_progress_vars["lanterns"].get(), state == "COMPLETED")
            for bar in [a.quest_progress_bars["lanterns"], a.christmas_total_bar]:
                bar.configure.assert_any_call(style="Complete.Horizontal.TProgressbar")
        a._refresh_events(None)
        self.assertNotIn("✓", a.quest_progress_vars["lanterns"].get())
        self.assertIn("Waiting", a.event_stamp.get())


if __name__ == "__main__":
    unittest.main()
