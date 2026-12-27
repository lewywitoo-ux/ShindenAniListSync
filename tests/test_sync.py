import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ShindenAniListSync as app


SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<myanimelist>
  <myinfo>
    <user_name>TesterPL</user_name>
  </myinfo>
  <anime>
    <series_animedb_id>16498</series_animedb_id>
    <series_title>Shingeki no Kyojin</series_title>
    <series_type>TV</series_type>
    <series_episodes>25</series_episodes>
    <my_watched_episodes>0</my_watched_episodes>
    <my_start_date>0000-00-00</my_start_date>
    <my_finish_date>0000-00-00</my_finish_date>
    <my_score>0</my_score>
    <my_status>Plan to Watch</my_status>
  </anime>
  <anime>
    <series_animedb_id>16498</series_animedb_id>
    <series_title>Shingeki no Kyojin</series_title>
    <series_type>TV</series_type>
    <series_episodes>25</series_episodes>
    <my_watched_episodes>25</my_watched_episodes>
    <my_start_date>2023-01-05</my_start_date>
    <my_finish_date>2023-02-01</my_finish_date>
    <my_score>9</my_score>
    <my_status>Completed</my_status>
  </anime>
  <anime>
    <series_animedb_id>0</series_animedb_id>
    <series_title>Mirai Nikki OVA</series_title>
    <series_type>OVA</series_type>
    <series_episodes>1</series_episodes>
    <my_watched_episodes>1</my_watched_episodes>
    <my_score>8</my_score>
    <my_status>2</my_status>
  </anime>
</myanimelist>
"""


class SyncTests(unittest.TestCase):
    def test_status_and_title_normalization(self):
        self.assertEqual(app.normalize_status("Watching"), "CURRENT")
        self.assertEqual(app.normalize_status("2"), "COMPLETED")
        self.assertEqual(app.normalize_status("on_hold"), "PAUSED")
        self.assertEqual(app.normalize_status("unknown"), "PLANNING")
        self.assertEqual(app.normalize_title("Mirai Nikki: Redial!"), "mirai nikki redial")

    def test_fuzzy_dates_and_air_labels(self):
        self.assertEqual(app.parse_fuzzy_date("2024-05-12"), {"year": 2024, "month": 5, "day": 12})
        self.assertIsNone(app.parse_fuzzy_date("0000-00-00"))
        self.assertEqual(app.fmt_date({"year": 2024, "month": 5, "day": 2}), "2024-05-02")
        self.assertEqual(app.fmt_air_date_pl({"year": 2010, "month": 12, "day": 9}), "2010, 9 gru")
        self.assertEqual(app.fmt_air_date_pl({}, 2011), "2011")

    def test_cross_platform_paths(self):
        with mock.patch.object(sys, "platform", "linux"), mock.patch.dict(
            os.environ,
            {"XDG_CONFIG_HOME": "/tmp/cfg", "XDG_STATE_HOME": "/tmp/state"},
            clear=False,
        ):
            self.assertEqual(app.get_config_path().as_posix(), "/tmp/cfg/ShindenAniListSync/settings.json")
            self.assertEqual(app.get_log_dir().as_posix(), "/tmp/state/ShindenAniListSync/logs")

        with mock.patch.object(sys, "platform", "darwin"):
            cfg = app.get_config_path().as_posix()
            log_dir = app.get_log_dir().as_posix()
            self.assertTrue(cfg.endswith("/Library/Application Support/ShindenAniListSync/settings.json"))
            self.assertTrue(log_dir.endswith("/Library/Logs/ShindenAniListSync"))

    def test_parse_merge_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            xml_path = Path(tmp) / "sample.xml"
            xml_path.write_text(SAMPLE_XML, encoding="utf-8")

            items, user = app.parse_xml_entries(str(xml_path))
            self.assertEqual(user, "TesterPL")
            self.assertEqual(len(items), 3)
            self.assertIsNone(items[2]["malId"])
            self.assertEqual(items[2]["status"], "COMPLETED")

            merged, dups = app.merge_items_by_mal(items)
            self.assertEqual(dups, 1)
            self.assertEqual(len(merged), 2)
            self.assertEqual(merged[0]["status"], "COMPLETED")
            self.assertEqual(merged[0]["progress"], 25)

            # Ignored items should be excluded from XML and JSON exports
            merged[0]["ignored"] = True
            with self.assertRaises(ValueError):
                app.write_export_file(merged, "xml_full", str(Path(tmp) / "empty.xml"), "TesterPL")

            merged[0]["ignored"] = False
            out_xml = Path(tmp) / "out_full.xml"
            written = app.write_export_file(merged, "xml_full", str(out_xml), "TesterPL")
            self.assertEqual(written, 1)  # entry without malId skipped in XML
            out_text = out_xml.read_text(encoding="utf-8")
            self.assertIn("<user_name>TesterPL</user_name>", out_text)
            self.assertIn("<my_status>Completed</my_status>", out_text)

            out_json = Path(tmp) / "out.json"
            written_json = app.write_export_file(merged, "json", str(out_json), "TesterPL")
            self.assertEqual(written_json, 2)
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["total"], 2)

    def test_match_scoring(self):
        src = {
            "malId": 10620,
            "xmlMalId": 10620,
            "xmlTitle": "Mirai Nikki",
            "seriesType": "TV",
            "episodes": 26,
            "year": 2011,
        }
        exact_mal = {"malId": 10620, "allTitles": ["The Future Diary"]}
        self.assertEqual(app.compute_match_score(src, exact_mal), 100)

        src_no_id = {
            "xmlTitle": "Mirai Nikki OVA",
            "seriesType": "OVA",
            "episodes": 1,
            "year": 2010,
        }
        good = {
            "malId": 8460,
            "allTitles": ["Mirai Nikki (OVA)"],
            "seriesType": "OVA",
            "episodes": 1,
            "year": 2010,
        }
        poor = {
            "malId": 99999,
            "allTitles": ["Naruto Shippuden"],
            "seriesType": "TV",
            "episodes": 500,
            "year": 2007,
        }
        self.assertGreater(app.compute_match_score(src_no_id, good), 90)
        self.assertLess(app.compute_match_score(src_no_id, poor), 35)

    def test_embedded_js_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        script = app.HTML.split("<script>", 1)[1].rsplit("</script>", 1)[0]
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as f:
            f.write(script)
            js_path = f.name
        try:
            proc = subprocess.run([node, "--check", js_path], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        finally:
            if os.path.exists(js_path):
                os.remove(js_path)


if __name__ == "__main__":
    unittest.main()
