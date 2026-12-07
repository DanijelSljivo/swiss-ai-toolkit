import csv
import importlib.util
import io
import json
import shlex
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / "swiss-copy-core"
SCRIPT = SKILL / "scripts" / "de_ch_lint.py"
LEXIKON = SKILL / "references" / "lexikon.csv"

_spec = importlib.util.spec_from_file_location("de_ch_lint", SCRIPT)
lint = importlib.util.module_from_spec(_spec)
sys.modules["de_ch_lint"] = lint
_spec.loader.exec_module(lint)

TEST_LEXIKON = (
    "formen,ch,stufe,kontext,hinweis\n"
    "Sahne|Sahnen,Rahm,1,Küche,\n"
    "parken|parkt|parkte|geparkt,parkieren,1,Verkehr,Parkplatz bleibt korrekt\n"
    "Fahrrad|Fahrrads|Fahrräder|Fahrrädern,Velo,2,Verkehr,\n"
)


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        # Als Cleanup statt tearDown: Cleanups laufen in umgekehrter Reihenfolge, ein im Test
        # registriertes os.chdir zurück läuft also vor dem Löschen (Windows sperrt das aktuelle Verzeichnis).
        self.addCleanup(self._tmp.cleanup)

    def schreibe(self, name, inhalt):
        pfad = self.tmp / name
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(inhalt, encoding="utf-8")
        return pfad

    def lexikon_datei(self, inhalt=TEST_LEXIKON):
        return self.schreibe("lexikon.csv", inhalt)


KOPF = "formen,ch,stufe,kontext,hinweis\n"


class LexikonTests(TempDirTestCase):
    def test_laedt_alle_formen_klein_geschrieben(self):
        lex = lint.load_lexikon(self.lexikon_datei())
        self.assertEqual(len(lex), 10)
        self.assertEqual(lex["geparkt"].ch, "parkieren")
        self.assertEqual(lex["sahne"].stufe, 1)
        self.assertEqual(lex["fahrrad"].stufe, 2)

    def test_fehlende_spalten(self):
        pfad = self.lexikon_datei("formen,ch,stufe\nSahne,Rahm,1\n")
        with self.assertRaisesRegex(lint.LexikonError, "Spalten fehlen: kontext, hinweis"):
            lint.load_lexikon(pfad)

    def test_doppelte_form(self):
        pfad = self.lexikon_datei(TEST_LEXIKON + "sahne,Nidel,2,Küche,\n")
        with self.assertRaisesRegex(lint.LexikonError, "doppelt"):
            lint.load_lexikon(pfad)

    def test_ungueltige_stufe(self):
        pfad = self.lexikon_datei(KOPF + "Sahne,Rahm,3,Küche,\n")
        with self.assertRaisesRegex(lint.LexikonError, "'stufe' muss 1 oder 2 sein"):
            lint.load_lexikon(pfad)

    def test_form_muss_einzelnes_wort_sein(self):
        pfad = self.lexikon_datei(KOPF + "Guten Tag,Grüezi,2,Alltag,\n")
        with self.assertRaisesRegex(lint.LexikonError, "kein einzelnes Wort"):
            lint.load_lexikon(pfad)

    def test_leeres_ch(self):
        pfad = self.lexikon_datei(KOPF + "Sahne,,1,Küche,\n")
        with self.assertRaisesRegex(lint.LexikonError, "'ch' ist leer"):
            lint.load_lexikon(pfad)

    def test_fehlende_datei(self):
        with self.assertRaisesRegex(lint.LexikonError, "nicht lesbar"):
            lint.load_lexikon(self.tmp / "fehlt.csv")

    def test_nicht_utf8_lexikon_ist_lexikonfehler(self):
        pfad = self.tmp / "latin1.csv"
        pfad.write_bytes((KOPF + "Sahne,Rahm,1,K\xfcche,\n").encode("latin-1"))
        with self.assertRaises(lint.LexikonError):
            lint.load_lexikon(pfad)

    def test_nul_byte_im_lexikon_ist_lexikonfehler(self):
        pfad = self.lexikon_datei(KOPF + "Sah\x00ne,Rahm,1,Küche,\n")
        with self.assertRaises(lint.LexikonError):
            lint.load_lexikon(pfad)

    def test_bom_lexikon_wird_geladen(self):
        pfad = self.lexikon_datei("\ufeff" + TEST_LEXIKON)
        self.assertEqual(len(lint.load_lexikon(pfad)), 10)

    def test_form_mit_eszett_wird_abgelehnt(self):
        pfad = self.lexikon_datei(KOPF + "Straße,Strasse,1,Alltag,\n")
        with self.assertRaisesRegex(lint.LexikonError, "Form 'Straße' enthält ß"):
            lint.load_lexikon(pfad)


class LintTextTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.lex = lint.load_lexikon(self.lexikon_datei())

    def test_eszett_ist_fehler(self):
        funde = lint.lint_text("Die Straße ist gross.", self.lex)
        self.assertEqual(len(funde), 1)
        f = funde[0]
        self.assertEqual(
            (f.zeile, f.spalte, f.schwere, f.gefunden, f.ersatz),
            (1, 5, "FEHLER", "Straße", "Strasse"),
        )

    def test_grosses_eszett(self):
        funde = lint.lint_text("STRAẞE", self.lex)
        self.assertEqual(funde[0].ersatz, "STRASSE")

    def test_stufe1_alle_formen_und_grossschreibung(self):
        funde = lint.lint_text("Er parkte.\nSahne dazu.\nGEPARKT", self.lex)
        self.assertEqual(
            [(f.zeile, f.gefunden, f.ersatz) for f in funde],
            [(1, "parkte", "parkieren"), (2, "Sahne", "Rahm"), (3, "GEPARKT", "parkieren")],
        )
        self.assertTrue(all(f.schwere == "FEHLER" for f in funde))

    def test_keine_treffer_in_wortteilen(self):
        self.assertEqual(lint.lint_text("Sahnetorte und Parkplatz", self.lex), [])

    def test_stufe2_nur_mit_hints(self):
        text = "Mit dem Fahrrad."
        self.assertEqual(lint.lint_text(text, self.lex), [])
        funde = lint.lint_text(text, self.lex, hints=True)
        self.assertEqual([(f.schwere, f.ersatz) for f in funde], [("HINWEIS", "Velo")])

    def test_zeile_ignorieren(self):
        text = "Hotel Weißes Rössl <!-- de-ch-ignore -->\nDie Straße"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [2])

    def test_zeile_mit_erwaehnung_dateiname_wird_geprueft(self):
        text = "Datei .de-ch-ignore anlegen, ohne Sahne nicht"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [1])

    def test_zeile_mit_ignore_file_text_nach_zeile_5_wird_geprueft(self):
        text = "a\nb\nc\nd\ne\nMarker de-ch-ignore-file mit Sahne"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [6])

    def test_zeile_marker_ohne_leerschlag_ueberspringt(self):
        text = "Sahne <!--de-ch-ignore-->\nSahne"
        funde = lint.lint_text(text, self.lex)
        self.assertEqual([f.zeile for f in funde], [2])

    def test_zeile_marker_als_kommentar_ueberspringt(self):
        text = "Sahne <!-- de-ch-ignore -->\nSahne"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [2])

    def test_datei_ignorieren(self):
        text = "<!-- de-ch-ignore-file -->\nDie Straße"
        self.assertEqual(lint.lint_text(text, self.lex), [])

    def test_datei_marker_nur_in_ersten_fuenf_zeilen(self):
        text = "a\nb\nc\nd\ne\nde-ch-ignore-file\nDie Straße"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [7])

    def test_nfd_umlaute_werden_gefunden(self):
        nfd = unicodedata.normalize("NFD", "Tüte")
        self.assertNotEqual(nfd, "Tüte")
        pfad = self.lexikon_datei(KOPF + f"{nfd},Sack,1,Alltag,\n")
        lex = lint.load_lexikon(pfad)
        for text in (f"Eine {nfd} bitte.", "Eine Tüte bitte."):
            funde = lint.lint_text(text, lex)
            self.assertEqual([(f.spalte, f.ersatz) for f in funde], [(6, "Sack")], text)

    def test_bezeichner_mit_ziffer_oder_unterstrich_nicht_geflaggt(self):
        self.assertEqual(lint.lint_text("Sahne_x Sahne2 2sahne x_parken bild_Sahne.png", self.lex), [])

    def test_bindestrich_kompositum_wird_geflaggt(self):
        funde = lint.lint_text("Sahne-Torte", self.lex)
        self.assertEqual([(f.spalte, f.gefunden) for f in funde], [(1, "Sahne")])

    def test_eszett_in_bezeichner_bleibt_fehler(self):
        for text in ("Straße_x", "Straße2", "x_Straße"):
            funde = lint.lint_text(text, self.lex)
            self.assertEqual([f.schwere for f in funde], ["FEHLER"], text)

    def test_html_tags_werden_maskiert(self):
        self.assertEqual(lint.lint_text('<div class="parken">Text</div>', self.lex, html=True), [])
        funde = lint.lint_text("<p>parken</p>", self.lex, html=True)
        self.assertEqual([(f.zeile, f.spalte, f.gefunden) for f in funde], [(1, 4, "parken")])

    def test_html_mehrzeiliger_tag_haelt_zeilen_stabil(self):
        text = '<a\n  title="parken"\n>Sahne</a>\nparken'
        funde = lint.lint_text(text, self.lex, html=True)
        self.assertEqual([(f.zeile, f.spalte) for f in funde], [(3, 2), (4, 1)])

    def test_html_ignore_kommentar_wirkt_weiter(self):
        text = "<p>Sahne</p> <!-- de-ch-ignore -->\n<p>Sahne</p>"
        funde = lint.lint_text(text, self.lex, html=True)
        self.assertEqual([f.zeile for f in funde], [2])

    def test_ohne_html_flag_keine_maskierung(self):
        self.assertEqual(len(lint.lint_text('<div class="parken">', self.lex)), 1)

    def test_eszett_ersatz_gross_und_gemischt(self):
        for text, soll in (("STRAßE", "STRASSE"), ("Straẞe", "Strasse"), ("Straße", "Strasse"), ("STRAẞE", "STRASSE")):
            self.assertEqual(lint.lint_text(text, self.lex)[0].ersatz, soll, text)

    def test_unescaptes_kleiner_zeichen_verschluckt_keinen_text(self):
        text = "<p>Kinder < 12 Jahre.\nDie Straße</p>"
        funde = lint.lint_text(text, self.lex, html=True)
        self.assertEqual([(f.zeile, f.gefunden) for f in funde], [(2, "Straße")])

    def test_crlf_zeilen_und_spalten(self):
        funde = lint.lint_text("Die Straße\r\nMit Sahne\r\n", self.lex)
        self.assertEqual([(f.zeile, f.spalte) for f in funde], [(1, 5), (2, 5)])
        funde = lint.lint_text("<p\r\n class=x>Sahne</p>\r\n", self.lex, html=True)
        self.assertEqual([(f.zeile, f.spalte) for f in funde], [(2, 10)])

    def test_unicode_zeilentrenner_trennen_nicht(self):
        funde = lint.lint_text("Sahne\u2028Sahne", self.lex)
        self.assertEqual([(f.zeile, f.spalte) for f in funde], [(1, 1), (1, 7)])

    def test_datei_marker_in_zeile_fuenf_gilt(self):
        text = "a\nb\nc\nd\nde-ch-ignore-file\nDie Straße"
        self.assertEqual(lint.lint_text(text, self.lex), [])

    def test_fund_format(self):
        f = lint.Fund(3, 7, "FEHLER", "Sahne", "Rahm", "Küche")
        self.assertEqual(f.format("brief.md"), "brief.md:3:7  FEHLER  Sahne → Rahm (Küche)")
        f2 = lint.Fund(1, 1, "HINWEIS", "„", "«…»")
        self.assertEqual(f2.format("x"), "x:1:1  HINWEIS  „ → «…»")


class FormatTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.lex = lint.load_lexikon(self.lexikon_datei())

    def hinweise(self, text):
        return [(f.gefunden, f.schwere) for f in lint.lint_text(text, self.lex, hints=True)]

    def test_betrag_mit_dezimalkomma(self):
        self.assertEqual(self.hinweise("Total 1.250,50 CHF"), [("1.250,50 CHF", "HINWEIS")])
        self.assertEqual(self.hinweise("Preis: Fr. 50,–"), [("Fr. 50,–", "HINWEIS")])
        self.assertEqual(self.hinweise("CHF 1'250.50"), [])

    def test_betrag_ersatz_zeigt_regel_statt_festem_betrag(self):
        funde = lint.lint_text("Total 1.250,50 CHF", self.lex, hints=True)
        self.assertEqual(
            funde[0].ersatz,
            "Schweizer Format: Apostroph als Tausendertrenner, Punkt als Dezimaltrenner (z.B. CHF 1'250.50)",
        )

    def test_betrag_mit_drei_dezimalstellen_ist_kein_treffer(self):
        self.assertEqual(self.hinweise("CHF 12,505"), [])

    def test_euro_zeichen(self):
        self.assertEqual(self.hinweise("Kostet 20 €"), [("€", "HINWEIS")])

    def test_euro_ersatz_aendert_waehrung_nicht_still(self):
        funde = lint.lint_text("Kostet 20 €", self.lex, hints=True)
        self.assertEqual(funde[0].ersatz, "CHF bzw. EUR")

    def test_deutsche_anfuehrungszeichen(self):
        self.assertEqual(self.hinweise("Er sagte „Hallo“."), [("„", "HINWEIS")])

    def test_formate_ohne_hints_still(self):
        self.assertEqual(lint.lint_text("1.250,50 CHF und 20 € „x“", self.lex), [])


class ExitCodeTests(unittest.TestCase):
    def test_codes(self):
        F = lint.Fund
        self.assertEqual(lint.exit_code([]), 0)
        self.assertEqual(lint.exit_code([F(1, 1, "HINWEIS", "a", "b")]), 1)
        self.assertEqual(lint.exit_code([F(1, 1, "HINWEIS", "a", "b"), F(1, 2, "FEHLER", "c", "d")]), 2)


class CliTests(TempDirTestCase):
    def run_main(self, argv, stdin_text=""):
        out, err = io.StringIO(), io.StringIO()
        code = lint.main(argv, stdin=io.StringIO(stdin_text), out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def test_datei_mit_fehler(self):
        lex = self.lexikon_datei()
        datei = self.schreibe("brief.md", "Mit Sahne.\n")
        code, out, _ = self.run_main(["--lexikon", str(lex), str(datei)])
        self.assertEqual(code, 2)
        self.assertEqual(out.strip(), f"{datei}:1:5  FEHLER  Sahne → Rahm (Küche)")

    def test_stdin_mit_hints(self):
        lex = self.lexikon_datei()
        code, out, _ = self.run_main(["--lexikon", str(lex), "--hints", "-"], "Mit dem Fahrrad.")
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "stdin:1:9  HINWEIS  Fahrrad → Velo (Verkehr)")

    def test_sauberer_text(self):
        lex = self.lexikon_datei()
        datei = self.schreibe("ok.md", "Mit Rahm parkieren.\n")
        code, out, _ = self.run_main(["--lexikon", str(lex), str(datei)])
        self.assertEqual((code, out), (0, ""))

    def test_check_lexikon(self):
        code, out, _ = self.run_main(["--lexikon", str(self.lexikon_datei()), "--check-lexikon"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Lexikon ok: 10 Formen")

    def test_defektes_lexikon(self):
        lex = self.lexikon_datei("formen,ch\n")
        code, _, err = self.run_main(["--lexikon", str(lex), "--check-lexikon"])
        self.assertEqual(code, 3)
        self.assertIn("Spalten fehlen", err)

    def test_ohne_dateien(self):
        code, _, _ = self.run_main(["--lexikon", str(self.lexikon_datei())])
        self.assertEqual(code, 3)

    def test_unlesbare_datei(self):
        code, _, err = self.run_main(["--lexikon", str(self.lexikon_datei()), str(self.tmp / "fehlt.md")])
        self.assertEqual(code, 3)
        self.assertIn("fehlt.md", err)


    def test_unbekanntes_flag_ergibt_exit_3(self):
        code, _, err = self.run_main(["--gibtsnicht"])
        self.assertEqual(code, 3)
        self.assertIn("--gibtsnicht", err)

    def test_unbekanntes_flag_im_hook_modus_blockiert_nie(self):
        code, _, err = self.run_main(["--hook", "--gibtsnicht"])
        self.assertEqual(code, 0)
        self.assertIn("de_ch_lint: Warnung, Prüfung übersprungen (", err)

    def test_optionen_zwischen_dateien(self):
        lex = self.lexikon_datei()
        a = self.schreibe("a.md", "Mit Sahne.\n")
        b = self.schreibe("b.md", "Mit dem Fahrrad.\n")
        code, out, _ = self.run_main(["--lexikon", str(lex), str(a), "--hints", str(b)])
        self.assertEqual(code, 2)
        self.assertIn(f"{a}:1:5  FEHLER", out)
        self.assertIn(f"{b}:1:9  HINWEIS", out)

    def test_hook_stdin_nicht_utf8_blockiert_nie(self):
        env = dict(os.environ, LC_ALL="en_US.UTF-8", PYTHONUTF8="0")
        env.pop("PYTHONIOENCODING", None)
        res = subprocess.run(
            [sys.executable, str(SCRIPT), "--hook"],
            input=b'{"tool_input":{"file_path":"/x\xff.md"}}', env=env, capture_output=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_nicht_utf8_lexikon_cli_exit_3(self):
        pfad = self.tmp / "latin1.csv"
        pfad.write_bytes((KOPF + "Sahne,Rahm,1,K\xfcche,\n").encode("latin-1"))
        code, _, _ = self.run_main(["--lexikon", str(pfad), "--check-lexikon"])
        self.assertEqual(code, 3)

    def test_abkuerzung_ist_kein_flag(self):
        code, _, _ = self.run_main(["--lexikon", str(self.lexikon_datei()), "--hin", "-"], "x")
        self.assertEqual(code, 3)

    def test_datei_mit_bom(self):
        datei = self.tmp / "bom.md"
        datei.write_bytes("\ufeffSahne".encode("utf-8"))
        code, out, _ = self.run_main(["--lexikon", str(self.lexikon_datei()), str(datei)])
        self.assertEqual((code, out.strip()), (2, f"{datei}:1:1  FEHLER  Sahne → Rahm (Küche)"))

    def test_html_datei_wird_maskiert(self):
        lex = self.lexikon_datei()
        datei = self.schreibe("seite.html", '<div class="parken">Text</div>\n<p>parken</p>\n')
        code, out, _ = self.run_main(["--lexikon", str(lex), str(datei)])
        self.assertEqual(code, 2)
        self.assertEqual(out.strip(), f"{datei}:2:4  FEHLER  parken → parkieren (Verkehr)")

    def test_stdin_ist_nie_html(self):
        lex = self.lexikon_datei()
        code, _, _ = self.run_main(["--lexikon", str(lex), "-"], '<div class="parken">')
        self.assertEqual(code, 2)


class HookTests(TempDirTestCase):
    def hook(self, daten, lexikon=None):
        err = io.StringIO()
        lexikon = lexikon or self.lexikon_datei()
        roh = daten if isinstance(daten, str) else json.dumps(daten)
        code = lint.run_hook(roh, lexikon, err)
        return code, err.getvalue()

    def event(self, pfad, tool="Write"):
        return {
            "hook_event_name": "PostToolUse",
            "tool_name": tool,
            "cwd": str(self.tmp),
            "tool_input": {"file_path": str(pfad)},
        }

    def test_fehler_ergibt_exit_2(self):
        datei = self.schreibe("text.md", "Die Straße und Sahne.\nMit dem Fahrrad.\n")
        code, err = self.hook(self.event(datei))
        self.assertEqual(code, 2)
        self.assertIn("Straße → Strasse", err)
        self.assertIn("Sahne → Rahm", err)
        self.assertNotIn("Fahrrad", err)

    def test_hook_kopf_md_nennt_marker(self):
        datei = self.schreibe("k.md", "Die Straße")
        _, err = self.hook(self.event(datei))
        self.assertIn("<!-- de-ch-ignore -->", err)

    def test_hook_kopf_html_nennt_marker(self):
        datei = self.schreibe("k.html", "<p>Die Straße</p>")
        _, err = self.hook(self.event(datei))
        self.assertIn("<!-- de-ch-ignore -->", err)

    def test_hook_kopf_txt_eml_ohne_marker(self):
        for name in ("k.txt", "k.eml"):
            datei = self.schreibe(name, "Die Straße")
            _, err = self.hook(self.event(datei))
            self.assertNotIn("de-ch-ignore", err)
            self.assertIn("kein Marker", err)

    def test_edit_event(self):
        datei = self.schreibe("text.txt", "Sahne")
        code, _ = self.hook(self.event(datei, tool="Edit"))
        self.assertEqual(code, 2)

    def test_relativer_pfad_mit_cwd(self):
        self.schreibe("sub/a.txt", "Sahne")
        code, _ = self.hook(self.event("sub/a.txt"))
        self.assertEqual(code, 2)

    def test_nicht_textdatei_wird_uebersprungen(self):
        datei = self.schreibe("code.py", "x = 'Straße'")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_marker_in_uebergeordnetem_ordner(self):
        self.schreibe(".de-ch-ignore", "")
        datei = self.schreibe("de/text.md", "Die Straße")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_sauberer_text(self):
        datei = self.schreibe("ok.md", "Die Strasse")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_defektes_lexikon_blockiert_nie(self):
        lex = self.lexikon_datei("kaputt\n")
        datei = self.schreibe("text.md", "Die Straße")
        code, err = self.hook(self.event(datei), lexikon=lex)
        self.assertEqual(code, 0)
        self.assertIn("Warnung", err)

    def test_kaputtes_json_blockiert_nie(self):
        code, err = self.hook("{kein json")
        self.assertEqual(code, 0)
        self.assertIn("Warnung", err)

    def test_grosse_datei(self):
        datei = self.schreibe("gross.md", "a" * (lint.MAX_HOOK_BYTES + 1))
        code, err = self.hook(self.event(datei))
        self.assertEqual(code, 0)
        self.assertIn("grösser als 1 MB", err)

    def test_multiedit_event(self):
        datei = self.schreibe("text.md", "Sahne")
        ev = self.event(datei, tool="MultiEdit")
        ev["tool_input"]["edits"] = [{"old_string": "a", "new_string": "b"}]
        self.assertEqual(self.hook(ev)[0], 2)

    def test_grossgeschriebene_endung(self):
        datei = self.schreibe("TEXT.MD", "Sahne")
        self.assertEqual(self.hook(self.event(datei))[0], 2)

    def test_marker_im_eigenen_ordner(self):
        self.schreibe("de/.de-ch-ignore", "")
        datei = self.schreibe("de/text.md", "Sahne")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_marker_wird_nach_aufloesen_von_punktpunkt_gesucht(self):
        self.schreibe("a/b/.de-ch-ignore", "")
        datei = self.schreibe("a/c/x.md", "Sahne")
        # a/b gehört nicht zu a/c, auch wenn der Pfad lexikalisch darüber läuft
        code, _ = self.hook(self.event(self.tmp / "a" / "b" / ".." / "c" / "x.md"))
        self.assertEqual(code, 2)
        self.schreibe("a/.de-ch-ignore", "")
        self.assertEqual(self.hook(self.event(self.tmp / "a" / "b" / ".." / "c" / "x.md")), (0, ""))

    def test_relativer_pfad_ohne_cwd_gilt_ab_prozess_cwd(self):
        self.schreibe("sub/a.txt", "Sahne")
        alt = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, alt)
        code, _ = self.hook({"tool_input": {"file_path": "sub/a.txt"}})
        self.assertEqual(code, 2)

    def test_html_attribute_werden_im_hook_ignoriert(self):
        datei = self.schreibe("seite.html", '<div class="parken">Text</div>')
        self.assertEqual(self.hook(self.event(datei)), (0, ""))
        datei2 = self.schreibe("seite2.html", "<p>parken</p>")
        code, err = self.hook(self.event(datei2))
        self.assertEqual(code, 2)
        self.assertIn(":1:4  FEHLER  parken", err)

    def test_fehlender_file_path(self):
        self.assertEqual(self.hook({"tool_input": {}}), (0, ""))

    def test_cli_hook_modus(self):
        datei = self.schreibe("text.md", "Sahne")
        out, err = io.StringIO(), io.StringIO()
        code = lint.main(
            ["--hook", "--lexikon", str(self.lexikon_datei())],
            stdin=io.StringIO(json.dumps(self.event(datei))), out=out, err=err,
        )
        self.assertEqual(code, 2)
        self.assertIn("Sahne → Rahm", err.getvalue())


class HooksJsonTests(unittest.TestCase):
    def test_hook_befehl_verweist_auf_existierendes_script(self):
        plugin = Path(__file__).resolve().parent.parent
        daten = json.loads((plugin / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        befehle = [
            h["command"]
            for gruppe in daten["hooks"]["PostToolUse"]
            for h in gruppe["hooks"]
        ]
        self.assertTrue(befehle)
        for befehl in befehle:
            befehl = befehl.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin))
            pfade = [t for t in shlex.split(befehl) if t.endswith(".py")]
            self.assertEqual(len(pfade), 1, befehl)
            self.assertTrue(Path(pfade[0]).is_file(), pfade[0])


class EchtesLexikonTests(unittest.TestCase):
    def test_gueltig_und_mindestens_150_eintraege(self):
        lex = lint.load_lexikon(LEXIKON)
        with open(LEXIKON, encoding="utf-8", newline="") as f:
            zeilen = sum(1 for _ in csv.DictReader(f))
        self.assertGreaterEqual(zeilen, 150)
        self.assertEqual(lex["sahne"].ch, "Rahm")
        self.assertEqual(lex["parken"].ch, "parkieren")
        self.assertEqual(lex["grillen"].ch, "grillieren")

    def test_ersatz_ist_nie_selbst_eine_form(self):
        lex = lint.load_lexikon(LEXIKON)
        for eintrag in lex.values():
            self.assertNotIn(eintrag.ch.lower(), lex, f"Ersatz '{eintrag.ch}' ist selbst als Form erfasst")


if __name__ == "__main__":
    unittest.main()
