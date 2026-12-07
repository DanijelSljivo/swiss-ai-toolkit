import importlib.util
import io
import json
import os
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPT = PLUGIN / "skills" / "swiss-kalender" / "scripts" / "kalender.py"

_spec = importlib.util.spec_from_file_location("kalender", SCRIPT)
k = importlib.util.module_from_spec(_spec)
sys.modules["kalender"] = k
_spec.loader.exec_module(k)


def lauf(*argv):
    out, err = io.StringIO(), io.StringIO()
    code = k.main(list(argv), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def daten(kanton, jahr, mit_teilweisen=True):
    return {f.datum: f for f in k.feiertage(kanton, jahr, mit_teilweisen)}


class OsternTests(unittest.TestCase):
    def test_bekannte_jahre(self):
        for jahr, erwartet in [(2024, date(2024, 3, 31)), (2025, date(2025, 4, 20)), (2026, date(2026, 4, 5)),
                               (2027, date(2027, 3, 28)), (2038, date(2038, 4, 25)), (2285, date(2285, 3, 22))]:
            self.assertEqual(k.ostersonntag(jahr), erwartet, jahr)


class FeiertageTests(unittest.TestCase):
    def test_ueberall(self):
        for kt in k.KANTONE:
            d = daten(kt, 2026)
            for tag in (date(2026, 1, 1), date(2026, 5, 14), date(2026, 8, 1), date(2026, 12, 25)):
                self.assertIn(tag, d, (kt, tag))

    def test_alle_kantone_vorhanden(self):
        self.assertEqual(len(k.KANTONE), 26)
        self.assertEqual(set(k.KANTONE), set(k.KANTONALE_FEIERTAGE))

    def test_zh_2026(self):
        d = daten("ZH", 2026)
        for tag in (date(2026, 1, 2), date(2026, 4, 3), date(2026, 4, 6), date(2026, 5, 1),
                    date(2026, 5, 25), date(2026, 12, 26)):
            self.assertIn(tag, d)
        self.assertNotIn(date(2026, 6, 4), d)  # Fronleichnam nicht in ZH

    def test_naefelser_fahrt(self):
        self.assertIn(date(2026, 4, 9), daten("GL", 2026))  # 2.4.2026 ist Gründonnerstag
        self.assertIn(date(2027, 4, 1), daten("GL", 2027))

    def test_jeune_genevois_und_lundi_du_jeune(self):
        self.assertEqual(daten("GE", 2026)[date(2026, 9, 10)].name, "Jeûne genevois")
        self.assertIn(date(2026, 9, 21), daten("VD", 2026))
        self.assertIn(date(2026, 12, 31), daten("GE", 2026))

    def test_ti_ohne_karfreitag(self):
        d = daten("TI", 2026)
        self.assertNotIn(date(2026, 4, 3), d)
        self.assertIn(date(2026, 6, 29), d)

    def test_stephanstag_ur_montag(self):
        # 25.12.2028 ist ein Montag: kein Stephanstag in UR, wohl aber in SZ
        self.assertNotIn(date(2028, 12, 26), daten("UR", 2028))
        self.assertIn(date(2028, 12, 26), daten("SZ", 2028))
        # 25.12.2026 ist ein Freitag: ebenfalls kein Stephanstag in UR
        self.assertNotIn(date(2026, 12, 26), daten("UR", 2026))
        self.assertIn(date(2027, 12, 26), daten("UR", 2027))  # Samstag

    def test_ne_nur_nach_sonntag(self):
        self.assertIn(date(2022, 12, 26), daten("NE", 2022))   # 25.12.2022 Sonntag
        self.assertNotIn(date(2026, 12, 26), daten("NE", 2026))
        self.assertIn(date(2023, 1, 2), daten("NE", 2023))     # 1.1.2023 Sonntag

    def test_teilweise(self):
        self.assertEqual(daten("SO", 2026)[date(2026, 5, 1)].teilweise, "ab 12 Uhr")
        self.assertNotIn(date(2026, 5, 1), daten("SO", 2026, mit_teilweisen=False))

    def test_zusammenfallen(self):
        # 2008: Auffahrt am 1. Mai
        f = daten("ZH", 2008)[date(2008, 5, 1)]
        self.assertIn("Auffahrt", f.name)
        self.assertIn("Tag der Arbeit", f.name)
        self.assertEqual(f.teilweise, "")


class WerktageTests(unittest.TestCase):
    def test_ueber_weihnachten(self):
        self.assertEqual(k.werktage_addieren(date(2026, 12, 23), 3, "ZH"), date(2026, 12, 29))

    def test_rueckwaerts(self):
        self.assertEqual(k.werktage_addieren(date(2026, 4, 7), -1, "ZH"), date(2026, 4, 2))

    def test_zwischen(self):
        self.assertEqual(k.werktage_zwischen(date(2026, 12, 1), date(2026, 12, 31), "VD"), 22)
        self.assertEqual(k.werktage_zwischen(date(2026, 12, 31), date(2026, 12, 1), "VD"), 22)


class FristTests(unittest.TestCase):
    def test_tage_auf_sonntag(self):
        f = k.frist_berechnen(date(2026, 12, 10), 10, "tage", "ZH")
        self.assertEqual(f.rechnerisches_ende, date(2026, 12, 20))
        self.assertEqual(f.ende, date(2026, 12, 21))
        self.assertEqual(f.beginn, date(2026, 12, 11))

    def test_stillstand(self):
        f = k.frist_berechnen(date(2026, 12, 10), 10, "tage", "ZH", stillstand=True)
        self.assertEqual(f.ende, date(2027, 1, 5))

    def test_monat_ende_kuerzer(self):
        self.assertEqual(k.frist_berechnen(date(2027, 1, 31), 1, "monate", "VD").ende, date(2027, 3, 1))
        self.assertEqual(k.monate_addieren(date(2028, 1, 31), 1), date(2028, 2, 29))

    def test_feiertag_im_kanton(self):
        # 30 Tage ab 2.12.2026 → Fr 1.1.2027 → Mo 4.1.2027 in ZH (Berchtoldstag ist Samstag)
        f = k.frist_berechnen(date(2026, 12, 2), 30, "tage", "ZH")
        self.assertEqual(f.ende, date(2027, 1, 4))
        self.assertTrue(any("Neujahrstag" in g for g in f.verschoben_wegen))

    def test_hinweis_teilweise(self):
        # 1.5.2026 (Freitag) ist in SO nur ab 12 Uhr frei: Fristende bleibt, mit Hinweis
        f = k.frist_berechnen(date(2026, 4, 1), 30, "tage", "SO")
        self.assertEqual(f.ende, date(2026, 5, 1))
        self.assertIn("ab 12 Uhr", f.hinweis)


class CliTests(unittest.TestCase):
    def test_feiertage_json(self):
        code, out, _ = lauf("feiertage", "gl", "2026", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["kanton"], "GL")
        self.assertIn("2026-04-09", [f["datum"] for f in data["feiertage"]])

    def test_ist_feiertag(self):
        self.assertIn("Feiertag", lauf("ist-feiertag", "21.9.2026", "VD")[1])
        self.assertIn("Werktag", lauf("ist-feiertag", "2026-09-21", "ZH")[1])
        self.assertIn("Wochenende", lauf("ist-feiertag", "2026-09-19", "ZH")[1])

    def test_frist_cli(self):
        code, out, _ = lauf("frist", "10.12.2026", "10", "Tage", "ZH", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["ende"], "2026-12-21")

    def test_fehler(self):
        self.assertEqual(lauf("feiertage", "XX", "2026")[0], 2)
        self.assertEqual(lauf("ist-feiertag", "31.2.2026", "ZH")[0], 2)
        self.assertEqual(lauf("frist", "1.1.2026", "1", "monate", "ZH", "--stillstand-zpo")[0], 2)
        self.assertEqual(lauf("frist", "1.1.2026", "1", "jahre", "ZH")[0], 3)
        self.assertEqual(lauf()[0], 3)

    def test_subprocess_utf8(self):
        env = dict(os.environ, PYTHONIOENCODING="ascii")
        r = subprocess.run([sys.executable, str(SCRIPT), "feiertage", "GE", "2026"],
                           capture_output=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Jeûne genevois", r.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
