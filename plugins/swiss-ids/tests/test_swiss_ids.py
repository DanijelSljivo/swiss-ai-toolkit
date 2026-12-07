import importlib.util
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPT = PLUGIN / "skills" / "swiss-ids" / "scripts" / "swiss_ids.py"

_spec = importlib.util.spec_from_file_location("swiss_ids", SCRIPT)
ids = importlib.util.module_from_spec(_spec)
sys.modules["swiss_ids"] = ids
_spec.loader.exec_module(ids)


def lauf(*argv, stdin=""):
    out, err = io.StringIO(), io.StringIO()
    code = ids.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


class UidTests(unittest.TestCase):
    def test_pruefziffer(self):
        self.assertEqual(ids.uid_pruefziffer("12345678"), 8)

    def test_pruefziffer_11_wird_0(self):
        # Summe ≡ 0 (mod 11) → 11 → 0
        self.assertEqual(ids.uid_pruefziffer("00000000"), 0)

    def test_pruefziffer_10_ist_ungueltig(self):
        # 1·5 + 0 … + 1·4 = 9 → 11 − 9 = 2; gesucht ist eine Basis mit Summe ≡ 1 (mod 11)
        basis = next(f"{n:08d}" for n in range(10**8) if sum(int(z) * g for z, g in zip(f"{n:08d}", ids.UID_GEWICHTE)) % 11 == 1)
        self.assertIsNone(ids.uid_pruefziffer(basis))
        e = ids.pruefe_uid(f"CHE{basis}0")
        self.assertFalse(e.gueltig)
        self.assertIn("keine Prüfziffer", e.funde[0]["meldung"])

    def test_gueltig_in_verschiedenen_schreibweisen(self):
        for text in ("CHE-123.456.788", "CHE123456788", "che 123 456 788", "CHE-123.456.788 MWST", "CHE-123.456.788 TVA"):
            with self.subTest(text=text):
                self.assertTrue(ids.pruefe_uid(text).gueltig)

    def test_normalform_mit_zusatz(self):
        self.assertEqual(ids.pruefe_uid("che123456788 iva").normalform, "CHE-123.456.788 IVA")

    def test_schreibweise_als_hinweis(self):
        e = ids.pruefe_uid("CHE123456788")
        self.assertTrue(e.gueltig)
        self.assertEqual(e.funde[0]["schwere"], ids.HINWEIS)

    def test_falsche_pruefziffer(self):
        e = ids.pruefe_uid("CHE-123.456.789")
        self.assertFalse(e.gueltig)
        self.assertIn("erwartet 8", e.funde[0]["meldung"])

    def test_alte_mwst_nummer(self):
        self.assertIn("seit 2014", ids.pruefe_uid("123 456").funde[0]["meldung"])

    def test_adm_hinweis(self):
        e = ids.pruefe_uid("ADM-123.456.788")
        self.assertTrue(e.gueltig)
        self.assertIn("Verwaltungseinheit", e.funde[0]["meldung"])

    def test_falsches_format(self):
        self.assertFalse(ids.pruefe_uid("CHE-123.456").gueltig)


class AhvTests(unittest.TestCase):
    def test_gueltig(self):
        e = ids.pruefe_ahv("756.9217.0769.85")
        self.assertTrue(e.gueltig)
        self.assertEqual(e.funde, [])

    def test_ohne_punkte_hinweis(self):
        e = ids.pruefe_ahv("7569217076985")
        self.assertTrue(e.gueltig)
        self.assertEqual(e.normalform, "756.9217.0769.85")

    def test_pruefziffer_falsch(self):
        e = ids.pruefe_ahv("756.9217.0769.84")
        self.assertFalse(e.gueltig)
        self.assertIn("erwartet 5", e.funde[0]["meldung"])

    def test_falscher_laendercode(self):
        zwoelf = "757921707698"
        e = ids.pruefe_ahv(zwoelf + str(ids.ean13_pruefziffer(zwoelf)))
        self.assertFalse(e.gueltig)
        self.assertIn("756", e.funde[0]["meldung"])

    def test_alte_nummer(self):
        self.assertIn("seit 2008", ids.pruefe_ahv("123.45.678.901").funde[0]["meldung"])

    def test_falsche_laenge_und_zeichen(self):
        self.assertIn("13 Ziffern", ids.pruefe_ahv("756.9217.0769").funde[0]["meldung"])
        self.assertIn("nur Ziffern", ids.pruefe_ahv("756.9217.0769.8A").funde[0]["meldung"])


class IbanTests(unittest.TestCase):
    def test_qr_iban(self):
        e = ids.pruefe_iban("CH44 3199 9123 0008 8901 2")
        self.assertTrue(e.gueltig)
        self.assertIn("QR-IBAN", e.details["Art"])

    def test_normale_iban(self):
        e = ids.pruefe_iban("ch5204835012345671000")
        self.assertTrue(e.gueltig)
        self.assertEqual(e.normalform, "CH52 0483 5012 3456 7100 0")
        self.assertEqual(e.details["Art"], "IBAN")

    def test_liechtenstein(self):
        iban = "LI21088100002324013AA"
        self.assertTrue(ids.iban_pruefsumme_ok(iban))
        self.assertEqual(ids.pruefe_iban(iban).details["Land"], "Liechtenstein")

    def test_ausland(self):
        self.assertTrue(ids.pruefe_iban("DE89 3704 0044 0532 0130 00").gueltig)

    def test_falsche_pruefsumme(self):
        self.assertFalse(ids.pruefe_iban("CH4431999123000889013").gueltig)

    def test_falsche_laenge(self):
        e = ids.pruefe_iban("DE8937040044053201300")
        self.assertTrue(any("Länge" in f["meldung"] for f in e.funde))

    def test_unbekanntes_land_hinweis(self):
        # Gültige Prüfsumme, Land ohne hinterlegte Länge
        basis = "XK00" + "1212012345678906"
        pruef = 98 - ids._mod97(basis[4:] + "XK00")
        e = ids.pruefe_iban(f"XK{pruef:02d}" + basis[4:])
        self.assertTrue(e.gueltig)
        self.assertEqual(e.funde[0]["schwere"], ids.HINWEIS)


class PlzKantonTests(unittest.TestCase):
    def test_plz(self):
        self.assertEqual(ids.pruefe_plz("8000").funde, [])

    def test_plz_praefix_hinweis(self):
        e = ids.pruefe_plz("CH-8000")
        self.assertTrue(e.gueltig)
        self.assertEqual(e.normalform, "8000")
        self.assertEqual(e.funde[0]["schwere"], ids.HINWEIS)

    def test_plz_liechtenstein(self):
        self.assertIn("Liechtenstein", ids.pruefe_plz("9490").details["Land"])

    def test_plz_fehler(self):
        self.assertFalse(ids.pruefe_plz("0800").gueltig)
        self.assertFalse(ids.pruefe_plz("80000").gueltig)

    def test_kanton_namen(self):
        for text, code in (("zh", "ZH"), ("Genève", "GE"), ("geneve", "GE"), ("Ginevra", "GE"), ("Genf", "GE"),
                           ("Basilea Città", "BS"), ("Appenzell Innerrhoden", "AI"), ("St. Gallen", "SG"), ("Tessin", "TI")):
            with self.subTest(text=text):
                self.assertEqual(ids.kanton_suchen(text), code)

    def test_26_kantone(self):
        self.assertEqual(len(ids.KANTONE), 26)

    def test_liechtenstein_kein_kanton(self):
        self.assertIn("kein Kanton", ids.pruefe_kanton("Liechtenstein").funde[0]["meldung"])


class ErkennungTests(unittest.TestCase):
    def test_typen(self):
        faelle = {
            "CHE-123.456.788": "uid", "756.9217.0769.85": "ahv", "123.45.678.901": "ahv",
            "CH44 3199 9123 0008 8901 2": "iban", "8000": "plz", "CH-8000": "plz", "VD": "kanton", "xyz": None,
        }
        for wert, typ in faelle.items():
            with self.subTest(wert=wert):
                self.assertEqual(ids.erkenne_typ(wert), typ)


class CliTests(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(lauf("pruefen", "CHE-123.456.788")[0], 0)
        self.assertEqual(lauf("pruefen", "CH-8000")[0], 1)
        self.assertEqual(lauf("pruefen", "CHE-123.456.789")[0], 2)
        self.assertEqual(lauf("pruefen")[0], 3)
        self.assertEqual(lauf("unbekannt")[0], 3)

    def test_stdin_und_json(self):
        code, out, _ = lauf("pruefen", "--json", "-", stdin="CHE-123.456.788\n\n8000\n")
        self.assertEqual(code, 0)
        daten = json.loads(out)
        self.assertEqual([d["typ"] for d in daten], ["uid", "plz"])
        self.assertTrue(all(d["gueltig"] for d in daten))

    def test_typ_erzwingen(self):
        code, out, _ = lauf("pruefen", "--typ", "kanton", "8000")
        self.assertEqual(code, 2)

    def test_pruefziffer_befehl(self):
        self.assertEqual(lauf("pruefziffer", "uid", "12345678")[1], "CHE-123.456.788\n")
        self.assertEqual(lauf("pruefziffer", "ahv", "756.9217.0769.8")[1], "756.9217.0769.85\n")
        self.assertEqual(lauf("pruefziffer", "ahv", "123")[0], 3)

    def test_kantone_befehl(self):
        code, out, _ = lauf("kantone", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)), 26)

    def test_echter_prozess_utf8(self):
        res = subprocess.run([sys.executable, str(SCRIPT), "pruefen", "Genève"], capture_output=True)
        self.assertEqual(res.returncode, 0)
        self.assertIn("Genf / Genève / Ginevra", res.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
