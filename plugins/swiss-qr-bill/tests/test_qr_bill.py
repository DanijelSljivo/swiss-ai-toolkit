import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / "swiss-qr-bill"
SCRIPT = SKILL / "scripts" / "qr_bill.py"

_spec = importlib.util.spec_from_file_location("qr_bill", SCRIPT)
qr = importlib.util.module_from_spec(_spec)
sys.modules["qr_bill"] = qr
_spec.loader.exec_module(qr)

QR_IBAN = "CH4431999123000889012"
QR_IBAN_2 = "CH6431961000004421557"
IBAN = "CH5204835012345671000"
IBAN_2 = "CH5800791123000889012"


class IbanTests(unittest.TestCase):
    def test_normalisiert_leerzeichen_und_kleinbuchstaben(self):
        self.assertEqual(qr.normalisiere_iban(" ch44 3199 9123 0008 8901 2 "), QR_IBAN)

    def test_gueltige_ibans(self):
        for iban in (QR_IBAN, QR_IBAN_2, IBAN, IBAN_2):
            with self.subTest(iban=iban):
                self.assertTrue(qr.iban_pruefsumme_ok(iban))

    def test_falsche_pruefsumme(self):
        self.assertFalse(qr.iban_pruefsumme_ok("CH4431999123000889013"))

    def test_unerlaubte_zeichen(self):
        self.assertFalse(qr.iban_pruefsumme_ok("CH44-3199912300088901"))

    def test_qr_iban_erkennung(self):
        self.assertTrue(qr.ist_qr_iban(QR_IBAN))
        self.assertTrue(qr.ist_qr_iban(QR_IBAN_2))
        self.assertFalse(qr.ist_qr_iban(IBAN))
        self.assertFalse(qr.ist_qr_iban(IBAN_2))

    def test_qr_iban_grenzen(self):
        for iid, erwartet in (("29999", False), ("30000", True), ("31999", True), ("32000", False)):
            with self.subTest(iid=iid):
                self.assertEqual(qr.ist_qr_iban("CH00" + iid + "0" * 12), erwartet)


class QrrTests(unittest.TestCase):
    def test_pruefziffer_ig_anhang_b(self):
        self.assertEqual(qr.qrr_pruefziffer("21000000000313947143000901"), "7")

    def test_pruefziffer_ig_beispiel_1(self):
        self.assertEqual(qr.qrr_pruefziffer("00000820779122585742128669"), "4")

    def test_gueltig(self):
        self.assertTrue(qr.qrr_gueltig("210000000003139471430009017"))
        self.assertTrue(qr.qrr_gueltig("000008207791225857421286694"))

    def test_falsche_pruefziffer(self):
        self.assertFalse(qr.qrr_gueltig("210000000003139471430009018"))

    def test_falsche_laenge(self):
        self.assertFalse(qr.qrr_gueltig("21000000000313947143000901"))

    def test_nur_nullen(self):
        self.assertFalse(qr.qrr_gueltig("0" * 27))

    def test_erzeugen_aus_rechnungsnummer(self):
        self.assertEqual(qr.qrr_erzeugen("R-2026-0042"), "000000000000000000202600427")

    def test_erzeugen_ig_beispiel(self):
        self.assertEqual(qr.qrr_erzeugen("21 00000 00003 13947 14300 0901"), "210000000003139471430009017")

    def test_erzeugen_ohne_ziffer(self):
        with self.assertRaisesRegex(ValueError, "keine Ziffer"):
            qr.qrr_erzeugen("ABC")

    def test_erzeugen_zu_viele_ziffern(self):
        with self.assertRaisesRegex(ValueError, "27 Ziffern, höchstens 26"):
            qr.qrr_erzeugen("1" * 27)

    def test_erzeugen_nur_nullen(self):
        with self.assertRaisesRegex(ValueError, "nur Nullen"):
            qr.qrr_erzeugen("R-0000")

    def test_druckform(self):
        self.assertEqual(qr.druckform_qrr("210000000003139471430009017"), "21 00000 00003 13947 14300 09017")


class ScorTests(unittest.TestCase):
    def test_gueltig(self):
        self.assertTrue(qr.scor_gueltig("RF18539007547034"))

    def test_falsche_pruefziffern(self):
        self.assertFalse(qr.scor_gueltig("RF19539007547034"))

    def test_kleinbuchstaben_und_leerzeichen_ungueltig(self):
        self.assertFalse(qr.scor_gueltig("rf18539007547034"))
        self.assertFalse(qr.scor_gueltig("RF18 5390 0754 7034"))

    def test_laenge(self):
        self.assertFalse(qr.scor_gueltig("RF18"))
        self.assertFalse(qr.scor_gueltig("RF00" + "A" * 22))

    def test_erzeugen(self):
        self.assertEqual(qr.scor_erzeugen("539007547034"), "RF18539007547034")

    def test_erzeugen_aus_rechnungsnummer(self):
        ref = qr.scor_erzeugen("r-2026-0042")
        self.assertEqual(ref, "RF15R20260042")
        self.assertTrue(qr.scor_gueltig(ref))

    def test_erzeugen_leer(self):
        with self.assertRaisesRegex(ValueError, "keine Buchstaben oder Ziffern A–Z/0–9"):
            qr.scor_erzeugen("--")

    def test_erzeugen_zu_lang(self):
        with self.assertRaisesRegex(ValueError, "22 Zeichen, höchstens 21"):
            qr.scor_erzeugen("A" * 22)

    def test_druckform(self):
        self.assertEqual(qr.druckform_referenz("SCOR", "RF18539007547034"), "RF18 5390 0754 7034")
        self.assertEqual(qr.druckform_referenz("NON", ""), "")


def beispiel(**aenderungen):
    """Gültige Rechnungs-JSON: QR-IBAN, QRR (auto), CHF. Schlüsselwörter ersetzen Felder der obersten Ebene."""
    daten = {
        "glaeubiger": {"iban": "CH44 3199 9123 0008 8901 2", "name": "Muster GmbH", "strasse": "Seestrasse",
                       "hausnummer": "12", "plz": "8000", "ort": "Zürich", "land": "CH"},
        "betrag": "1250.50",
        "waehrung": "CHF",
        "schuldner": {"name": "Anna Beispiel", "strasse": "Dorfweg", "hausnummer": "3",
                      "plz": "9000", "ort": "St. Gallen", "land": "CH"},
        "referenz": {"typ": "QRR", "wert": "auto", "basis": "R-2026-0042"},
        "mitteilung": "Rechnung R-2026-0042",
        "rechnungsinfo": "",
        "alternativverfahren": [],
        "sprache": "de",
    }
    daten.update(aenderungen)
    return daten


def scor_beispiel(**aenderungen):
    """Gültige Rechnungs-JSON: normale IBAN, SCOR, CHF."""
    daten = beispiel(referenz={"typ": "SCOR", "wert": "RF18539007547034"})
    daten["glaeubiger"] = dict(daten["glaeubiger"], iban=IBAN)
    daten.update(aenderungen)
    return daten


def mit_glaeubiger(daten, **felder):
    daten["glaeubiger"] = dict(daten["glaeubiger"], **felder)
    return daten


def alle_funde(daten):
    r, funde = qr.aus_json(daten)
    return funde + qr.pruefe_felder(r)


class FundTestCase(unittest.TestCase):
    def assertFund(self, funde, feld, schwere, text=""):
        treffer = [f for f in funde if f.feld == feld and f.schwere == schwere and text in f.meldung + f.korrektur]
        self.assertTrue(treffer, f"kein {schwere} für {feld} mit «{text}» in {funde}")

    def assertKeineFunde(self, funde):
        self.assertEqual(funde, [])


class LadenTests(FundTestCase):
    def test_kein_json(self):
        with self.assertRaisesRegex(qr.EingabeFehler, "kein gültiges JSON"):
            qr.lade_json("{nicht json")

    def test_json_liste(self):
        with self.assertRaisesRegex(qr.EingabeFehler, "Objekt"):
            qr.lade_json("[]")

    def test_normalisiert_iban_und_erzeugt_qrr(self):
        r, funde = qr.aus_json(beispiel())
        self.assertKeineFunde(funde)
        self.assertEqual(r.iban, QR_IBAN)
        self.assertEqual(r.referenz, "000000000000000000202600427")
        self.assertEqual(r.schuldner.ort, "St. Gallen")

    def test_erzeugt_scor(self):
        r, _ = qr.aus_json(scor_beispiel(referenz={"typ": "SCOR", "wert": "auto", "basis": "R-2026-0042"}))
        self.assertEqual(r.referenz, "RF15R20260042")

    def test_referenz_in_druckform_wird_zusammengezogen(self):
        r, _ = qr.aus_json(beispiel(referenz={"typ": "QRR", "wert": "21 00000 00003 13947 14300 09017"}))
        self.assertEqual(r.referenz, "210000000003139471430009017")

    def test_nfc_und_leerraum(self):
        r, _ = qr.aus_json(mit_glaeubiger(beispiel(), name="  Müller AG "))
        self.assertEqual(r.glaeubiger.name, "Müller AG")

    def test_unbekannte_felder_sind_hinweise(self):
        daten = mit_glaeubiger(beispiel(farbe="blau"), telefon="071 000 00 00")
        _, funde = qr.aus_json(daten)
        self.assertFund(funde, "farbe", qr.HINWEIS, "unbekanntes Feld")
        self.assertFund(funde, "glaeubiger.telefon", qr.HINWEIS)

    def test_betrag_als_zahl_ist_fehler(self):
        _, funde = qr.aus_json(beispiel(betrag=1250.5))
        self.assertFund(funde, "betrag", qr.FEHLER, "muss Text sein")

    def test_schuldner_fehlt_oder_leer(self):
        daten = beispiel()
        del daten["schuldner"]
        self.assertIsNone(qr.aus_json(daten)[0].schuldner)
        self.assertIsNone(qr.aus_json(beispiel(schuldner={}))[0].schuldner)

    def test_glaeubiger_fehlt(self):
        daten = beispiel()
        del daten["glaeubiger"]
        self.assertFund(qr.aus_json(daten)[1], "glaeubiger", qr.FEHLER, "Pflichtfeld fehlt")

    def test_auto_ohne_ziffer(self):
        _, funde = qr.aus_json(beispiel(referenz={"typ": "QRR", "wert": "auto", "basis": "ABC"}))
        self.assertFund(funde, "referenz.basis", qr.FEHLER, "keine Ziffer")

    def test_auto_bei_non(self):
        _, funde = qr.aus_json(scor_beispiel(referenz={"typ": "NON", "wert": "auto"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "«auto» nur bei Typ QRR oder SCOR")

    def test_alternativverfahren_keine_liste(self):
        _, funde = qr.aus_json(beispiel(alternativverfahren="eBill"))
        self.assertFund(funde, "alternativverfahren", qr.FEHLER, "Liste")

    def test_sprache_standard_de(self):
        daten = beispiel()
        del daten["sprache"]
        self.assertEqual(qr.aus_json(daten)[0].sprache, "de")


class IbanRegelTests(FundTestCase):
    def test_gueltige_beispiele(self):
        self.assertKeineFunde(alle_funde(beispiel()))
        self.assertKeineFunde(alle_funde(scor_beispiel()))
        self.assertKeineFunde(alle_funde(scor_beispiel(referenz={"typ": "NON", "wert": ""})))

    def test_iban_fehlt(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="")), "glaeubiger.iban", qr.FEHLER, "Pflichtfeld")

    def test_iban_laenge(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="CH44319991230008890")),
                        "glaeubiger.iban", qr.FEHLER, "19 Zeichen")

    def test_iban_land(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="DE" + "0" * 19)),
                        "glaeubiger.iban", qr.FEHLER, "CH")

    def test_iban_pruefsumme(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="CH4431999123000889013")),
                        "glaeubiger.iban", qr.FEHLER, "Prüfsumme")

    def test_qr_iban_mit_scor(self):
        funde = alle_funde(beispiel(referenz={"typ": "SCOR", "wert": "RF18539007547034"}))
        self.assertFund(funde, "referenz.typ", qr.FEHLER, "QR-IBAN verlangt Referenztyp QRR")

    def test_qr_iban_mit_eur(self):
        self.assertFund(alle_funde(beispiel(waehrung="EUR")), "waehrung", qr.FEHLER, "nur in CHF")

    def test_normale_iban_mit_qrr(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "QRR", "wert": "210000000003139471430009017"}))
        self.assertFund(funde, "referenz.typ", qr.FEHLER, "QRR nur mit QR-IBAN")


class ReferenzRegelTests(FundTestCase):
    def test_qrr_nur_nullen(self):
        funde = alle_funde(beispiel(referenz={"typ": "QRR", "wert": "0" * 27}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "nur aus Nullen")

    def test_qrr_pruefziffer(self):
        funde = alle_funde(beispiel(referenz={"typ": "QRR", "wert": "210000000003139471430009018"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "Prüfziffer")

    def test_qrr_laenge(self):
        funde = alle_funde(beispiel(referenz={"typ": "QRR", "wert": "21000000000313947143000901"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "27 Ziffern")

    def test_qrr_fehlt(self):
        self.assertFund(alle_funde(beispiel(referenz={"typ": "QRR"})), "referenz.wert", qr.FEHLER, "fehlt")

    def test_scor_ungueltig(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "SCOR", "wert": "RF19539007547034"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "Creditor-Referenz ungültig")

    def test_non_mit_wert(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "NON", "wert": "RF18539007547034"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "leer")

    def test_unbekannter_typ(self):
        self.assertFund(alle_funde(scor_beispiel(referenz={"typ": "ESR"})), "referenz.typ", qr.FEHLER)


class AdressRegelTests(FundTestCase):
    def test_plz_mit_laenderpraefix(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), plz="CH-8000"))
        self.assertFund(funde, "glaeubiger.plz", qr.FEHLER, "Länderpräfix")
        self.assertIn("(8000)", [f.format() for f in funde if f.feld == "glaeubiger.plz"][0])

    def test_lettische_plz_bleibt_erlaubt(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(scor_beispiel(), plz="LV-1050", land="LV")))

    def test_pflichtfelder(self):
        funde = alle_funde(beispiel(schuldner={"name": "Anna Beispiel", "plz": "", "land": "CH"}))
        self.assertFund(funde, "schuldner.plz", qr.FEHLER, "Pflichtfeld")
        self.assertFund(funde, "schuldner.ort", qr.FEHLER, "Pflichtfeld")

    def test_laengen(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), ort="O" * 36, name="N" * 71, hausnummer="1" * 17))
        self.assertFund(funde, "glaeubiger.ort", qr.FEHLER, "36 Zeichen, höchstens 35")
        self.assertFund(funde, "glaeubiger.name", qr.FEHLER, "höchstens 70")
        self.assertFund(funde, "glaeubiger.hausnummer", qr.FEHLER, "höchstens 16")

    def test_laengen_genau_an_der_grenze(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), ort="O" * 35, name="N" * 70)))

    def test_laenge_zaehlt_nach_nfc(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), name="ü" * 70)))

    def test_land_klein_geschrieben(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), land="ch"))
        self.assertFund(funde, "glaeubiger.land", qr.FEHLER, "CH")

    def test_land_unbekannt(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), land="XK")), "glaeubiger.land", qr.FEHLER, "ISO 3166-1")

    def test_hausnummer_in_strasse_ist_hinweis(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), strasse="Seestrasse 12a", hausnummer=""))
        self.assertEqual(funde, [qr.Fund("glaeubiger.strasse", qr.HINWEIS, "Hausnummer steht im Feld strasse",
                                         "Nummer ins Feld hausnummer verschieben")])


class BetragRegelTests(FundTestCase):
    def test_gueltige_betraege(self):
        for betrag in ("0.01", "1.00", "1250.50", "999999999.99"):
            with self.subTest(betrag=betrag):
                self.assertKeineFunde(alle_funde(beispiel(betrag=betrag)))

    def test_ungueltige_betraege(self):
        for betrag in ("1'250.50", "1250.5", "1250", "01.00", "1250,50", "1000000000.00", "-5.00"):
            with self.subTest(betrag=betrag):
                self.assertFund(alle_funde(beispiel(betrag=betrag)), "betrag", qr.FEHLER, "Format")

    def test_betrag_offen_ist_hinweis(self):
        self.assertEqual(qr.exit_code(alle_funde(beispiel(betrag=""))), 1)

    def test_null_ohne_hinweistext(self):
        self.assertFund(alle_funde(beispiel(betrag="0.00")), "betrag", qr.FEHLER, "NICHT ZUR ZAHLUNG")

    def test_null_mit_hinweistext(self):
        for text in qr.NICHT_ZAHLEN:
            with self.subTest(text=text):
                self.assertKeineFunde(alle_funde(beispiel(betrag="0.00", mitteilung=text)))

    def test_waehrung(self):
        self.assertFund(alle_funde(scor_beispiel(waehrung="USD")), "waehrung", qr.FEHLER, "CHF oder EUR")

    def test_eur_mit_schuldner_ist_hinweis(self):
        funde = alle_funde(scor_beispiel(waehrung="EUR"))
        self.assertFund(funde, "waehrung", qr.HINWEIS, "nicht garantiert")
        self.assertEqual(qr.exit_code(funde), 1)

    def test_eur_ohne_schuldner_und_mitteilung(self):
        daten = scor_beispiel(waehrung="EUR", mitteilung="")
        del daten["schuldner"]
        self.assertKeineFunde(alle_funde(daten))


class TextRegelTests(FundTestCase):
    def test_unerlaubtes_zeichen(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), name="Muster \U0001F600 GmbH"))
        self.assertFund(funde, "glaeubiger.name", qr.FEHLER, "U+1F600")

    def test_zeilenumbruch_im_feld(self):
        self.assertFund(alle_funde(beispiel(mitteilung="Zeile\nzwei")), "mitteilung", qr.FEHLER, "U+000A")

    def test_erweiterte_zeichen_erlaubt(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), name="Ștefan Țara € Œuvre")))

    def test_geschuetztes_leerzeichen_und_weicher_trennstrich(self):
        funde = alle_funde(beispiel(mitteilung="Rechnung\u00a0R-2026-0042 Ver\u00adtrag"))
        self.assertFund(funde, "mitteilung", qr.HINWEIS, "U+00A0")
        self.assertFund(funde, "mitteilung", qr.HINWEIS, "U+00AD")
        self.assertEqual(qr.exit_code(funde), 1)

    def test_mitteilung_und_rechnungsinfo_141(self):
        funde = alle_funde(beispiel(mitteilung="M" * 100, rechnungsinfo="//" + "S" * 39))
        self.assertFund(funde, "mitteilung", qr.FEHLER, "141 Zeichen, höchstens 140")

    def test_mitteilung_und_rechnungsinfo_140(self):
        self.assertKeineFunde(alle_funde(beispiel(mitteilung="M" * 100, rechnungsinfo="//" + "S" * 38)))

    def test_rechnungsinfo_ohne_doppelstrich(self):
        self.assertFund(alle_funde(beispiel(rechnungsinfo="S1/10/42")), "rechnungsinfo", qr.FEHLER, "//")

    def test_alternativverfahren(self):
        self.assertKeineFunde(alle_funde(beispiel(alternativverfahren=["eBill/B/a@example.com", "X" * 100])))
        self.assertFund(alle_funde(beispiel(alternativverfahren=["A", "B", "C"])),
                        "alternativverfahren", qr.FEHLER, "3 Einträge")
        self.assertFund(alle_funde(beispiel(alternativverfahren=["X" * 101])),
                        "alternativverfahren[1]", qr.FEHLER, "101 Zeichen")
        self.assertFund(alle_funde(beispiel(alternativverfahren=[""])),
                        "alternativverfahren[1]", qr.FEHLER, "leer")

    def test_sprache(self):
        self.assertFund(alle_funde(beispiel(sprache="rm")), "sprache", qr.FEHLER)


class ExitCodeTests(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(qr.exit_code([]), 0)
        self.assertEqual(qr.exit_code([qr.Fund("betrag", qr.HINWEIS, "x")]), 1)
        self.assertEqual(qr.exit_code([qr.Fund("betrag", qr.HINWEIS, "x"), qr.Fund("waehrung", qr.FEHLER, "y")]), 2)

    def test_format(self):
        self.assertEqual(qr.Fund("glaeubiger.plz", qr.FEHLER, "PLZ ohne Länderpräfix", "8000").format(),
                         "glaeubiger.plz  FEHLER  PLZ ohne Länderpräfix (8000)")
        self.assertEqual(qr.Fund("betrag", qr.HINWEIS, "Betrag offen").format(), "betrag  HINWEIS  Betrag offen")


IG_BEISPIEL_1_JSON = {
    "glaeubiger": {"iban": "CH64 3196 1000 0044 2155 7", "name": "Max Muster & Söhne", "strasse": "Musterstrasse",
                   "hausnummer": "123", "plz": "8000", "ort": "Seldwyla", "land": "CH"},
    "betrag": "50.00",
    "waehrung": "CHF",
    "schuldner": {"name": "Simon Muster", "strasse": "Musterstrasse", "hausnummer": "1",
                  "plz": "8000", "ort": "Seldwyla", "land": "CH"},
    "referenz": {"typ": "QRR", "wert": "000008207791225857421286694"},
    "mitteilung": "Payment of travel",
}

# IG24 Anhang A, Beispiel 1 (S. 51), mit LF getrennt
IG_BEISPIEL_1 = (
    "SPC\n0200\n1\nCH6431961000004421557\n"
    "S\nMax Muster & Söhne\nMusterstrasse\n123\n8000\nSeldwyla\nCH\n"
    "\n\n\n\n\n\n\n"
    "50.00\nCHF\n"
    "S\nSimon Muster\nMusterstrasse\n1\n8000\nSeldwyla\nCH\n"
    "QRR\n000008207791225857421286694\nPayment of travel\nEPD"
)


class DatensatzTests(unittest.TestCase):
    def test_ig_beispiel_1_byte_fuer_byte(self):
        r, funde = qr.aus_json(IG_BEISPIEL_1_JSON)
        self.assertEqual(funde + qr.pruefe(r), [])
        self.assertEqual(qr.datensatz(r).encode("utf-8"), IG_BEISPIEL_1.encode("utf-8"))

    def test_31_zeilen_ohne_umbruch_am_ende(self):
        text = qr.datensatz(qr.aus_json(beispiel())[0])
        self.assertEqual(len(text.split("\n")), 31)
        self.assertFalse(text.endswith("\n"))
        self.assertNotIn("\r", text)

    def test_ohne_schuldner_sieben_leere_zeilen(self):
        daten = beispiel()
        del daten["schuldner"]
        zeilen = qr.datensatz(qr.aus_json(daten)[0]).split("\n")
        self.assertEqual(zeilen[20:27], [""] * 7)
        self.assertEqual(zeilen[27], "QRR")

    def test_betrag_offen_leere_zeile(self):
        zeilen = qr.datensatz(qr.aus_json(beispiel(betrag=""))[0]).split("\n")
        self.assertEqual(zeilen[18:20], ["", "CHF"])

    def test_rechnungsinfo_als_zeile_32(self):
        zeilen = qr.datensatz(qr.aus_json(beispiel(rechnungsinfo="//S1/10/R-2026-0042"))[0]).split("\n")
        self.assertEqual(len(zeilen), 32)
        self.assertEqual(zeilen[30:], ["EPD", "//S1/10/R-2026-0042"])

    def test_alternativverfahren_mit_leerer_rechnungsinfo(self):
        r = qr.aus_json(beispiel(alternativverfahren=["eBill/B/anna@example.com"]))[0]
        self.assertEqual(qr.datensatz(r).split("\n")[30:], ["EPD", "", "eBill/B/anna@example.com"])

    def test_datensatz_ueber_997_bytes(self):
        lang = {"name": "Ö" * 70, "strasse": "Ö" * 70, "hausnummer": "1", "plz": "8000", "ort": "Ö" * 35, "land": "CH"}
        daten = beispiel(schuldner=lang, mitteilung="€" * 140)
        daten["glaeubiger"] = dict(lang, iban=QR_IBAN)
        r = qr.aus_json(daten)[0]
        self.assertEqual(qr.pruefe_felder(r), [])
        laenge = len(qr.datensatz(r).encode("utf-8"))
        self.assertGreater(laenge, 997)
        self.assertIn(qr.Fund("datensatz", qr.FEHLER, f"{laenge} Bytes, höchstens 997",
                              f"{laenge - 997} Bytes kürzen, z.B. in Mitteilung oder Adressen"), qr.pruefe(r))

    def test_grenze_997_bytes(self):
        self.assertEqual(qr.pruefe_laenge("x" * 997), [])
        self.assertEqual(len(qr.pruefe_laenge("x" * 998)), 1)
        self.assertEqual(len(qr.pruefe_laenge("ö" * 499)), 1)  # 998 Bytes, aber nur 499 Zeichen


class LesenTests(FundTestCase):
    def test_ig_beispiel_1(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1)
        self.assertEqual(funde, [])
        self.assertEqual(r.iban, QR_IBAN_2)
        self.assertEqual(r.glaeubiger.name, "Max Muster & Söhne")
        self.assertEqual(r.schuldner.name, "Simon Muster")
        self.assertEqual((r.betrag, r.waehrung, r.referenztyp), ("50.00", "CHF", "QRR"))

    def test_crlf(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("\n", "\r\n"))
        self.assertEqual(funde, [])
        self.assertEqual(r.mitteilung, "Payment of travel")

    def test_leere_zeilen_nach_epd(self):
        for anhang in ("\n", "\n\n\n", "\n\n\n\n"):
            with self.subTest(anhang=repr(anhang)):
                r, funde = qr.lies_datensatz(IG_BEISPIEL_1 + anhang)
                self.assertEqual(funde, [])
                self.assertEqual(r.rechnungsinfo, "")

    def test_nur_cr(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("\n", "\r"))
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "nur CR")

    def test_gemischte_umbrueche(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("\n", "\r\n", 3))
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "gemischt")

    def test_fehlende_zeile(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        del zeilen[29]
        r, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "30 Zeilen, mindestens 31")

    def test_zu_viele_zeilen(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1 + "\n//S1\nA\nB\nC")
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "35 Zeilen")

    def test_falscher_kopf(self):
        for alt, neu, zeile in (("SPC", "SPX", "zeile 1"), ("0200", "0100", "zeile 2"), ("\n1\n", "\n2\n", "zeile 3"),
                                ("EPD", "END", "zeile 31")):
            with self.subTest(zeile=zeile):
                r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace(alt, neu, 1))
                self.assertIsNone(r)
                self.assertFund(funde, zeile, qr.FEHLER, "statt")

    def test_adresstyp_k(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[4:11] = ["K", "Max Muster & Söhne", "Musterstrasse 123", "8000 Seldwyla", "", "", "CH"]
        r, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertIsNone(r)
        self.assertFund(funde, "zeile 5", qr.FEHLER, "Adresstyp K")

    def test_schuldner_adresstyp_k(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[20] = "K"
        r, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertIsNone(r)
        self.assertFund(funde, "zeile 21", qr.FEHLER, "Schuldner: Adresstyp K")

    def test_endgueltiger_zahlungsempfaenger_muss_leer_sein(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[11] = "S"
        self.assertFund(qr.lies_datensatz("\n".join(zeilen))[1], "zeile 12", qr.FEHLER, "muss leer sein")

    def test_feldregeln_gelten_auch_beim_lesen(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("50.00", "50.5"))
        self.assertIsNotNone(r)
        self.assertFund(funde, "betrag", qr.FEHLER, "Format")

    def test_qr_iban_mit_scor_beim_lesen(self):
        text = IG_BEISPIEL_1.replace("QRR\n000008207791225857421286694", "SCOR\nRF18539007547034")
        self.assertFund(qr.lies_datensatz(text)[1], "referenz.typ", qr.FEHLER, "QRR")

    def test_laenge_zaehlt_crlf(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[5] = zeilen[6] = zeilen[22] = "Ö" * 70  # Name und Strasse Gläubiger, Strasse Schuldner
        zeilen[29] = "€" * 140
        mit_lf = "\n".join(zeilen)
        self.assertEqual(len(mit_lf.encode("utf-8")), 986)
        self.assertEqual(qr.lies_datensatz(mit_lf)[1], [])
        funde = qr.lies_datensatz(mit_lf.replace("\n", "\r\n"))[1]
        self.assertFund(funde, "datensatz", qr.FEHLER, "1016 Bytes, höchstens 997")


class RundlaufTests(unittest.TestCase):
    def pruefe_rundlauf(self, daten):
        r = qr.aus_json(daten)[0]
        gelesen = qr.lies_datensatz(qr.datensatz(r))[0]
        self.assertEqual(gelesen, r)
        self.assertEqual(qr.als_json(gelesen), qr.als_json(r))
        self.assertEqual(qr.aus_json(qr.als_json(gelesen))[0], r)

    def test_qrr_mit_schuldner(self):
        self.pruefe_rundlauf(beispiel())

    def test_scor_ohne_schuldner_ohne_betrag(self):
        daten = scor_beispiel(betrag="")
        del daten["schuldner"]
        self.pruefe_rundlauf(daten)

    def test_mit_rechnungsinfo_und_alternativverfahren(self):
        self.pruefe_rundlauf(beispiel(rechnungsinfo="//S1/10/R-2026-0042",
                                      alternativverfahren=["eBill/B/anna@example.com", "X/1"]))

    def test_nur_alternativverfahren(self):
        self.pruefe_rundlauf(beispiel(alternativverfahren=["eBill/B/anna@example.com"]))

    def test_als_json_ohne_schuldner(self):
        daten = scor_beispiel()
        del daten["schuldner"]
        self.assertNotIn("schuldner", qr.als_json(qr.aus_json(daten)[0]))

    def test_tabelle(self):
        tabelle = qr.als_tabelle(qr.lies_datensatz(IG_BEISPIEL_1)[0])
        self.assertIn("glaeubiger.iban         CH64 3196 1000 0044 2155 7", tabelle)
        self.assertIn("referenz.wert           00 00082 07791 22585 74212 86694", tabelle)
        self.assertIn("betrag                  50.00", tabelle)


def fake_qrbill(fehler=None):
    """Ersatzmodul für qrbill: zeichnet Aufrufe auf, wirft optional ValueError wie qrbill."""
    modul = types.ModuleType("qrbill")
    aufrufe = []

    class QRBill:
        def __init__(self, **kwargs):
            if fehler:
                raise ValueError(fehler)
            aufrufe.append(kwargs)

        def as_svg(self, datei, full_page=False):
            datei.write("<svg>Zahlteil</svg>")

    modul.QRBill = QRBill
    return modul, aufrufe


class CliTestCase(unittest.TestCase):
    """Temp-Ordner; qrbill gilt standardmässig als nicht installiert."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.ohne_qrbill()

    def ohne_qrbill(self):
        patcher = mock.patch.dict(sys.modules, {"qrbill": None})
        patcher.start()
        self.addCleanup(patcher.stop)

    def mit_fake_qrbill(self, fehler=None):
        modul, aufrufe = fake_qrbill(fehler)
        patcher = mock.patch.dict(sys.modules, {"qrbill": modul})
        patcher.start()
        self.addCleanup(patcher.stop)
        return aufrufe

    def json_datei(self, daten, name="rechnung.json"):
        pfad = self.tmp / name
        pfad.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
        return pfad

    def starte(self, *argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        code = qr.main([str(a) for a in argv], stdin=io.StringIO(stdin), out=out, err=err)
        return code, out.getvalue(), err.getvalue()


class CliPruefenTests(CliTestCase):
    def test_gueltig(self):
        code, out, _ = self.starte("pruefen", self.json_datei(beispiel()))
        self.assertEqual(code, 0)
        self.assertEqual(out, "Gültig.\nReferenz: 00 00000 00000 00000 02026 00427\n")

    def test_nur_hinweise(self):
        code, out, _ = self.starte("pruefen", self.json_datei(beispiel(betrag="")))
        self.assertEqual(code, 1)
        self.assertIn("betrag  HINWEIS  Betrag offen", out)
        self.assertIn("Gültig, mit Hinweisen.", out)

    def test_fehler(self):
        code, out, _ = self.starte("pruefen", self.json_datei(mit_glaeubiger(beispiel(), plz="CH-8000")))
        self.assertEqual(code, 2)
        self.assertIn("glaeubiger.plz  FEHLER  PLZ ohne Länderpräfix (8000)\n", out)
        self.assertNotIn("Gültig", out)

    def test_stdin(self):
        code, out, _ = self.starte("pruefen", "-", stdin=json.dumps(scor_beispiel()))
        self.assertEqual(code, 0)
        self.assertIn("Referenz: RF18 5390 0754 7034", out)

    def test_kein_json(self):
        pfad = self.tmp / "kaputt.json"
        pfad.write_text("{", encoding="utf-8")
        code, _, err = self.starte("pruefen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("kein gültiges JSON", err)

    def test_datei_fehlt(self):
        code, _, err = self.starte("pruefen", self.tmp / "fehlt.json")
        self.assertEqual(code, 3)
        self.assertIn("fehlt.json", err)

    def test_aufruffehler(self):
        for argv in ((), ("bezahlen",), ("referenz", "esr", "1"), ("referenz", "qrr"), ("lesen", "a", "--xml")):
            with self.subTest(argv=argv):
                self.assertEqual(self.starte(*argv)[0], 3)


class CliErstellenTests(CliTestCase):
    def test_ohne_qrbill_nur_txt(self):
        pfad = self.json_datei(beispiel())
        code, out, _ = self.starte("erstellen", pfad)
        self.assertEqual(code, 0)
        txt = self.tmp / "rechnung.txt"
        self.assertEqual(txt.read_bytes(), qr.datensatz(qr.aus_json(beispiel())[0]).encode("utf-8"))
        self.assertFalse((self.tmp / "rechnung.svg").exists())
        self.assertIn(f"Geschrieben: {txt}", out)
        self.assertIn("Hinweis: SVG braucht qrbill (pip install qrbill, Python ≥ 3.10)", out)

    def test_hinweise_ergeben_exit_1_und_dateien(self):
        code, _, _ = self.starte("erstellen", self.json_datei(beispiel(betrag="")))
        self.assertEqual(code, 1)
        self.assertTrue((self.tmp / "rechnung.txt").exists())

    def test_fehler_schreibt_nichts(self):
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel(waehrung="EUR")))
        self.assertEqual(code, 2)
        self.assertIn("Nichts geschrieben", out)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["rechnung.json"])

    def test_bestehende_datei_ohne_ueberschreiben(self):
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.txt").write_text("alt", encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("--ueberschreiben", err)
        self.assertEqual((self.tmp / "rechnung.txt").read_text(encoding="utf-8"), "alt")

    def test_bestehende_datei_mit_ueberschreiben(self):
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.txt").write_text("alt", encoding="utf-8")
        code, _, _ = self.starte("erstellen", pfad, "--ueberschreiben")
        self.assertEqual(code, 0)
        self.assertTrue((self.tmp / "rechnung.txt").read_text(encoding="utf-8").startswith("SPC\n0200\n1\n"))

    def test_eingabe_muss_json_sein(self):
        pfad = self.tmp / "rechnung.txt"
        pfad.write_text(json.dumps(beispiel()), encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn(".json", err)

    def test_mit_qrbill_svg(self):
        aufrufe = self.mit_fake_qrbill()
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel()))
        self.assertEqual(code, 0)
        self.assertEqual((self.tmp / "rechnung.svg").read_text(encoding="utf-8"), "<svg>Zahlteil</svg>")
        self.assertNotIn("SVG braucht qrbill", out)
        argumente = aufrufe[0]
        self.assertEqual(argumente["account"], QR_IBAN)
        self.assertEqual(argumente["reference_number"], "000000000000000000202600427")
        self.assertEqual(argumente["amount"], "1250.50")
        self.assertEqual(argumente["language"], "de")
        for adresse in (argumente["creditor"], argumente["debtor"]):
            self.assertLessEqual(set(adresse), {"name", "street", "house_num", "pcode", "city", "country"})

    def test_qrbill_lehnt_ab(self):
        self.mit_fake_qrbill(fehler="The country code 'XY' is not valid")
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel()))
        self.assertEqual(code, 2)
        self.assertIn("svg  FEHLER  qrbill lehnt die Daten ab: The country code 'XY' is not valid", out)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["rechnung.json"])

    def test_bestehendes_svg_ohne_ueberschreiben(self):
        self.mit_fake_qrbill()
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.svg").write_text("alt", encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("rechnung.svg", err)
        self.assertFalse((self.tmp / "rechnung.txt").exists())

    def test_qrbill_argumente_offene_felder(self):
        daten = scor_beispiel(betrag="", referenz={"typ": "NON", "wert": ""}, sprache="fr")
        del daten["schuldner"]
        daten = mit_glaeubiger(daten, strasse="", hausnummer="")
        argumente = qr.qrbill_argumente(qr.aus_json(daten)[0])
        self.assertIsNone(argumente["amount"])
        self.assertIsNone(argumente["debtor"])
        self.assertIsNone(argumente["reference_number"])
        self.assertEqual(argumente["language"], "fr")
        self.assertEqual(argumente["creditor"], {"name": "Muster GmbH", "pcode": "8000", "city": "Zürich", "country": "CH"})


class CliLesenTests(CliTestCase):
    def txt_datei(self, inhalt, name="qr.txt"):
        pfad = self.tmp / name
        pfad.write_bytes(inhalt.encode("utf-8"))
        return pfad

    def test_tabelle(self):
        code, out, _ = self.starte("lesen", self.txt_datei(IG_BEISPIEL_1))
        self.assertEqual(code, 0)
        self.assertIn("glaeubiger.name         Max Muster & Söhne\n", out)
        self.assertIn("mitteilung              Payment of travel\n", out)

    def test_datei_mit_crlf_bleibt_crlf(self):
        code, _, _ = self.starte("lesen", self.txt_datei(IG_BEISPIEL_1.replace("\n", "\r\n")))
        self.assertEqual(code, 0)

    def test_datei_nur_cr(self):
        code, out, _ = self.starte("lesen", self.txt_datei(IG_BEISPIEL_1.replace("\n", "\r")))
        self.assertEqual(code, 2)
        self.assertIn("nur CR", out)

    def test_stdin(self):
        code, out, _ = self.starte("lesen", "-", stdin=IG_BEISPIEL_1)
        self.assertEqual(code, 0)
        self.assertIn("referenz.typ            QRR", out)

    def test_json(self):
        code, out, err = self.starte("lesen", "--json", self.txt_datei(IG_BEISPIEL_1))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), qr.als_json(qr.lies_datensatz(IG_BEISPIEL_1)[0]))
        self.assertEqual(err, "")

    def test_json_funde_auf_stderr(self):
        code, out, err = self.starte("lesen", "--json", self.txt_datei(IG_BEISPIEL_1.replace("50.00", "")))
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["betrag"], "")
        self.assertIn("betrag  HINWEIS  Betrag offen", err)

    def test_adresstyp_k(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[4] = "K"
        code, out, _ = self.starte("lesen", self.txt_datei("\n".join(zeilen)))
        self.assertEqual(code, 2)
        self.assertIn("zeile 5  FEHLER  Gläubiger: Adresstyp K", out)

    def test_kein_utf8(self):
        pfad = self.tmp / "latin1.txt"
        pfad.write_bytes(IG_BEISPIEL_1.encode("latin-1"))
        self.assertEqual(self.starte("lesen", pfad)[0], 3)

    def test_datei_fehlt(self):
        self.assertEqual(self.starte("lesen", self.tmp / "fehlt.txt")[0], 3)

    def test_rundlauf_erstellen_lesen(self):
        for daten in (beispiel(), scor_beispiel(rechnungsinfo="//S1/10/R-2026-0042",
                                                alternativverfahren=["eBill/B/anna@example.com"])):
            with self.subTest(typ=daten["referenz"]["typ"]):
                pfad = self.json_datei(daten)
                self.assertEqual(self.starte("erstellen", pfad, "--ueberschreiben")[0], 0)
                code, out, _ = self.starte("lesen", "--json", self.tmp / "rechnung.txt")
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(out), qr.als_json(qr.aus_json(daten)[0]))


class CliReferenzTests(CliTestCase):
    def test_qrr_mehrere(self):
        code, out, _ = self.starte("referenz", "qrr", "R-2026-0042", "21 00000 00003 13947 14300 0901")
        self.assertEqual(code, 0)
        self.assertEqual(out, "000000000000000000202600427  00 00000 00000 00000 02026 00427\n"
                              "210000000003139471430009017  21 00000 00003 13947 14300 09017\n")

    def test_scor(self):
        code, out, _ = self.starte("referenz", "scor", "539007547034")
        self.assertEqual((code, out), (0, "RF18539007547034  RF18 5390 0754 7034\n"))

    def test_ungueltige_eingabe(self):
        code, out, _ = self.starte("referenz", "qrr", "ABC", "42")
        self.assertEqual(code, 2)
        self.assertIn("ABC  FEHLER  enthält keine Ziffer", out)
        self.assertIn("000000000000000000000000420", out)


class CliReferenzPruefenTests(CliTestCase):
    def test_qrr_gueltig(self):
        code, out, _ = self.starte("referenz", "qrr", "21 00000 00003 13947 14300 09017")
        self.assertEqual((code, out), (0, "210000000003139471430009017  21 00000 00003 13947 14300 09017  gültig\n"))

    def test_qrr_pruefziffer_falsch(self):
        code, out, _ = self.starte("referenz", "qrr", "210000000003139471430009018")
        self.assertEqual(code, 2)
        self.assertIn("FEHLER  Prüfziffer falsch", out)
        self.assertIn("21 00000 00003 13947 14300 09018", out)
        self.assertIn("21 00000 00003 13947 14300 09017", out)

    def test_scor_gueltig_und_falsch(self):
        code, out, _ = self.starte("referenz", "scor", "rf18 5390 0754 7034")
        self.assertEqual((code, out), (0, "RF18539007547034  RF18 5390 0754 7034  gültig\n"))
        code, out, _ = self.starte("referenz", "scor", "RF19539007547034")
        self.assertEqual(code, 2)
        self.assertIn("Prüfziffer falsch", out)
        self.assertIn("RF18 5390 0754 7034", out)

    def test_scor_rechnungsnummer_mit_rf_ist_fehler(self):
        code, out, _ = self.starte("referenz", "scor", "RF2026-0042")
        self.assertEqual(code, 2)
        self.assertIn("RF-Präfix entfernen", out)


class CliLesenUrteilTests(CliTestCase):
    def test_urteil_wie_pruefen(self):
        pfad = self.tmp / "qr.txt"
        pfad.write_bytes(IG_BEISPIEL_1.encode("utf-8"))
        code, out, _ = self.starte("lesen", pfad)
        self.assertEqual(code, 0)
        self.assertTrue(out.endswith("Gültig.\n"))
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[18] = ""
        pfad.write_bytes("\n".join(zeilen).encode("utf-8"))
        code, out, _ = self.starte("lesen", pfad)
        self.assertEqual(code, 1)
        self.assertTrue(out.endswith("Gültig, mit Hinweisen.\n"))

    def test_json_modus_haelt_stdout_rein(self):
        pfad = self.tmp / "qr.txt"
        pfad.write_bytes(IG_BEISPIEL_1.encode("utf-8"))
        code, out, err = self.starte("lesen", pfad, "--json")
        self.assertEqual(code, 0)
        json.loads(out)
        self.assertNotIn("Gültig", out.split("}")[-1])
        self.assertEqual(err, "")


class ScriptTests(unittest.TestCase):
    """Echter Prozess: prüft __main__, UTF-8-Ausgabe und das Lesen von stdin ohne Zeilenumbruch-Umwandlung."""

    def starte(self, *argv, eingabe=b""):
        env = dict(os.environ, PYTHONIOENCODING="ascii")
        return subprocess.run([sys.executable, str(SCRIPT), *argv], input=eingabe, capture_output=True, env=env)

    def test_referenz(self):
        ergebnis = self.starte("referenz", "scor", "539007547034")
        self.assertEqual(ergebnis.returncode, 0)
        # Windows schreibt im Textmodus \r\n; verglichen wird der Inhalt, nicht das Zeilenende der Plattform.
        ausgabe = ergebnis.stdout.decode("utf-8").replace("\r\n", "\n")
        self.assertEqual(ausgabe, "RF18539007547034  RF18 5390 0754 7034\n")

    def test_stdin_crlf_und_cr(self):
        crlf = IG_BEISPIEL_1.replace("\n", "\r\n").encode("utf-8")
        self.assertEqual(self.starte("lesen", "-", eingabe=crlf).returncode, 0)
        cr = IG_BEISPIEL_1.replace("\n", "\r").encode("utf-8")
        ergebnis = self.starte("lesen", "-", eingabe=cr)
        self.assertEqual(ergebnis.returncode, 2)
        self.assertIn("nur CR", ergebnis.stdout.decode("utf-8"))

    def test_umlaute_in_der_ausgabe(self):
        ergebnis = self.starte("lesen", "-", eingabe=IG_BEISPIEL_1.encode("utf-8"))
        self.assertIn("Max Muster & Söhne", ergebnis.stdout.decode("utf-8"))

    def test_ohne_argumente(self):
        self.assertEqual(self.starte().returncode, 3)


LI_IBAN = "LI21088100002324013AA"
LI_QR_IBAN = "LI10300000002324013AA"


class ReviewRegelTests(FundTestCase):
    def test_surrogat_ist_fehler_ohne_absturz(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), name="Muster \ud800"))
        self.assertFund(funde, "glaeubiger.name", qr.FEHLER, "Surrogat")
        r, _ = qr.aus_json(mit_glaeubiger(beispiel(), name="Muster \ud800"))
        qr.pruefe(r)

    def test_pruefziffern_00_01_99_bei_iban(self):
        for iban in ("CH0077835337406812415", "CH0131999123000889012", "CH9931999123000889012"):
            with self.subTest(iban=iban):
                self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban=iban)), "glaeubiger.iban", qr.FEHLER, "02")
        self.assertFalse(qr.iban_pruefsumme_ok("CH0077835337406812415"))

    def test_pruefziffern_00_01_99_bei_scor(self):
        self.assertFalse(qr.scor_gueltig("RF9936"))
        funde = alle_funde(scor_beispiel(referenz={"typ": "SCOR", "wert": "RF9936"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "Creditor-Referenz ungültig")

    def test_iban_struktur(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), iban="CH363A000123456789012"))
        self.assertFund(funde, "glaeubiger.iban", qr.FEHLER, "Aufbau")

    def test_liechtenstein_ibans(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(scor_beispiel(), iban=LI_IBAN)))
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), iban=LI_QR_IBAN)))

    def test_iban_kleingeschrieben_beim_lesen(self):
        r, _ = qr.lies_datensatz(IG_BEISPIEL_1)
        r.iban = r.iban.lower()
        self.assertFund(qr.pruefe_felder(r), "glaeubiger.iban", qr.FEHLER, "IBAN in Grossbuchstaben")

    def test_scor_mit_rf_praefix_wird_nicht_doppelt_praefixiert(self):
        self.assertEqual(qr.scor_erzeugen("RF18 5390 0754 7034"), "RF18539007547034")
        with self.assertRaisesRegex(ValueError, "sieht aus wie eine Creditor-Referenz, Prüfziffern falsch"):
            qr.scor_erzeugen("RF19539007547034")

    def test_scor_entfernte_buchstaben_hinweis(self):
        _, funde = qr.aus_json(scor_beispiel(referenz={"typ": "SCOR", "wert": "auto", "basis": "Müller-42"}))
        self.assertFund(funde, "referenz.basis", qr.HINWEIS, "ü")

    def test_typ_klein_geschrieben(self):
        r, funde = qr.aus_json(beispiel(referenz={"typ": "qrr", "wert": "auto", "basis": "R-2026-0042"}))
        self.assertEqual(funde, [])
        self.assertEqual((r.referenztyp, r.referenz), ("QRR", "000000000000000000202600427"))

    def test_hausnummer_hinweis_nicht_bei_postfach(self):
        for strasse in ("Postfach 1234", "Case postale 12", "Casella postale 5", "P.O. Box 77", "PO Box 9"):
            with self.subTest(strasse=strasse):
                self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), strasse=strasse, hausnummer="")))

    def test_plz_praefix_ohne_bindestrich(self):
        for plz in ("CH8000", "CH 8000", "LI9490", "FL-9490"):
            with self.subTest(plz=plz):
                self.assertFund(alle_funde(mit_glaeubiger(beispiel(), plz=plz)), "glaeubiger.plz", qr.FEHLER, "Länderpräfix")

    def test_schuldner_ganz_leer_ist_offen(self):
        leer = {"name": "", "strasse": "", "hausnummer": "", "plz": "", "ort": "", "land": ""}
        r, funde = qr.aus_json(beispiel(schuldner=leer))
        self.assertIsNone(r.schuldner)
        self.assertFund(funde, "schuldner", qr.HINWEIS, "Schuldner offen")
        self.assertEqual(qr.exit_code(alle_funde(beispiel(schuldner=leer))), 1)

    def test_nicht_text_iban_nur_ein_fund(self):
        daten = mit_glaeubiger(beispiel(), iban=12345)
        funde = [f for f in qr._pruefe_json(daten)[1] if f.feld == "glaeubiger.iban"]
        self.assertEqual(len(funde), 1)

    def test_plz_und_strasse_zu_lang(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), plz="1" * 17, strasse="S" * 71))
        self.assertFund(funde, "glaeubiger.plz", qr.FEHLER, "höchstens 16")
        self.assertFund(funde, "glaeubiger.strasse", qr.FEHLER, "höchstens 70")

    def test_eur_mit_qrr_und_normaler_iban_ein_waehrungsfund(self):
        funde = alle_funde(scor_beispiel(waehrung="EUR", referenz={"typ": "QRR", "wert": "210000000003139471430009017"}))
        self.assertEqual(len([f for f in funde if f.feld == "waehrung"]), 1)

    def test_scor_klein_oder_mit_leerzeichen_in_json(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "SCOR", "wert": "rf18 5390 0754 7034"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "Creditor-Referenz ungültig")
        self.assertKeineFunde(alle_funde(scor_beispiel(referenz={"typ": "SCOR", "wert": "RF18 5390 0754 7034"})))

    def test_betrag_mit_zeilenumbruch_am_ende(self):
        r, _ = qr.aus_json(beispiel())
        r.betrag = "12.50\n"
        self.assertFund(qr.pruefe_felder(r), "betrag", qr.FEHLER, "Format")
        self.assertFalse(qr.qrr_gueltig("210000000003139471430009017\n"))

    def test_lesen_nur_s_im_schuldnerblock(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[20:27] = ["S", "", "", "", "", "", ""]
        _, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertFund(funde, "schuldner.name", qr.FEHLER, "Pflichtfeld")

    def test_lesen_leerzeichen_am_rand(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[29] = "Payment of travel "
        _, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertFund(funde, "zeile 30", qr.HINWEIS, "Leerzeichen am Rand")


class Review2Tests(FundTestCase):
    def test_britische_plz_ch1_ist_gueltig(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(scor_beispiel(), plz="CH1 1AA", land="GB")))

    def test_plz_praefix_nur_vor_vier_ziffern(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), plz="CH8000")), "glaeubiger.plz", qr.FEHLER, "8000")
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), plz="CH 8000")), "glaeubiger.plz", qr.FEHLER, "8000")
        self.assertKeineFunde(alle_funde(mit_glaeubiger(scor_beispiel(), plz="LV-1050", land="LV")))

    def test_rf_basis_mit_falschen_pruefziffern_ist_fehler(self):
        for basis in ("RF2026-0042", "RF19539007547034"):
            with self.subTest(basis=basis):
                _, funde = qr.aus_json(scor_beispiel(referenz={"typ": "SCOR", "wert": "auto", "basis": basis}))
                self.assertFund(funde, "referenz.basis", qr.FEHLER, "RF-Präfix entfernen")

    def test_rf_basis_mit_gueltiger_scor_bleibt(self):
        r, funde = qr.aus_json(scor_beispiel(referenz={"typ": "SCOR", "wert": "auto", "basis": "RF18 5390 0754 7034"}))
        self.assertEqual((funde, r.referenz), ([], "RF18539007547034"))

    def test_alternativverfahren_surrogat_nur_ein_fund(self):
        _, funde = qr._pruefe_json(beispiel(alternativverfahren=["\ud800"]))
        self.assertEqual([f.feld for f in funde if f.feld == "alternativverfahren[1]"], ["alternativverfahren[1]"])


class Review2CliTests(CliTestCase):
    def test_defektes_qrbill_gilt_als_fehlend(self):
        modul = types.ModuleType("qrbill")

        def __getattr__(name):
            raise SyntaxError("kaputte Installation")

        modul.__getattr__ = __getattr__
        patcher = mock.patch.dict(sys.modules, {"qrbill": modul})
        patcher.start()
        self.addCleanup(patcher.stop)
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel()))
        self.assertEqual(code, 0)
        self.assertTrue((self.tmp / "rechnung.txt").exists())
        self.assertIn("SVG braucht qrbill", out)


class ReviewCliTests(CliTestCase):
    def test_tief_verschachteltes_json_exit_3(self):
        pfad = self.tmp / "tief.json"
        pfad.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
        code, _, err = self.starte("pruefen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("qr_bill:", err)

    def test_surrogat_exit_2(self):
        pfad = self.tmp / "s.json"
        pfad.write_text(json.dumps(mit_glaeubiger(beispiel(), name="Muster \ud800")), encoding="ascii")
        code, out, _ = self.starte("pruefen", pfad)
        self.assertEqual(code, 2)
        self.assertEqual(out.count("glaeubiger.name  FEHLER"), 1)

    def test_letzte_instanz_fuer_unerwartete_fehler(self):
        with mock.patch.object(qr, "_cmd_pruefen", side_effect=RuntimeError("kaputt")):
            code, _, err = self.starte("pruefen", self.json_datei(beispiel()))
        self.assertEqual(code, 3)
        self.assertEqual(err, "qr_bill: interner Fehler (RuntimeError: kaputt)\n")

    def test_qrbill_wirft_anderen_fehler(self):
        modul = types.ModuleType("qrbill")

        class QRBill:
            def __init__(self, **kwargs):
                raise TypeError("falscher Typ")

        modul.QRBill = QRBill
        patcher = mock.patch.dict(sys.modules, {"qrbill": modul})
        patcher.start()
        self.addCleanup(patcher.stop)
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel()))
        self.assertEqual(code, 2)
        self.assertIn("svg  FEHLER", out)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["rechnung.json"])

    def test_veraltetes_svg_ohne_ueberschreiben(self):
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.svg").write_text("alt", encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("veraltetes SVG vorhanden: löschen oder --ueberschreiben", err)
        self.assertFalse((self.tmp / "rechnung.txt").exists())
        self.assertTrue((self.tmp / "rechnung.svg").exists())

    def test_veraltetes_svg_mit_ueberschreiben_wird_entfernt(self):
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.svg").write_text("alt", encoding="utf-8")
        code, out, _ = self.starte("erstellen", pfad, "--ueberschreiben")
        self.assertEqual(code, 0)
        self.assertFalse((self.tmp / "rechnung.svg").exists())
        self.assertTrue((self.tmp / "rechnung.txt").exists())
        self.assertIn("veraltetes SVG rechnung.svg entfernt", out)

    def test_svg_schreibfehler_entfernt_neue_txt(self):
        self.mit_fake_qrbill()
        pfad = self.json_datei(beispiel())
        original = Path.write_bytes

        def schreibe(self_, daten):
            if self_.suffix == ".svg":
                raise OSError("Platte voll")
            return original(self_, daten)

        with mock.patch.object(Path, "write_bytes", schreibe):
            code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("Platte voll", err)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["rechnung.json"])

    def test_referenz_typ_gross_geschrieben(self):
        code, out, _ = self.starte("referenz", "QRR", "42")
        self.assertEqual(code, 0)
        self.assertIn("000000000000000000000000420", out)

    def test_referenz_scor_hinweis_bei_entfernten_buchstaben(self):
        code, out, _ = self.starte("referenz", "scor", "Müller-42")
        self.assertEqual(code, 1)
        self.assertIn("HINWEIS", out)
        self.assertIn("ü", out)
        self.assertIn("RF", out)


@unittest.skipUnless(importlib.util.find_spec("qrbill"), "qrbill nicht installiert")
class EchtesQrbillTests(unittest.TestCase):
    def test_svg_und_datensatz_wie_qrbill(self):
        from qrbill import QRBill
        for daten in (beispiel(), scor_beispiel(rechnungsinfo="//S1/10/R-2026-0042")):
            with self.subTest(typ=daten["referenz"]["typ"]):
                r = qr.aus_json(daten)[0]
                self.assertIn("<svg", qr.erzeuge_svg(r))
                qrbill_text = QRBill(**qr.qrbill_argumente(r)).qr_data()
                self.assertEqual(qrbill_text.replace("\r\n", "\n"), qr.datensatz(r))
