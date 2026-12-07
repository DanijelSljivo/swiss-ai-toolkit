import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPRACHE = "it"
PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / f"swiss-copy-{SPRACHE}"
SCRIPT = SKILL / "scripts" / "ch_lint.py"
ANDERE = PLUGIN.parent / f"swiss-copy-{'it' if SPRACHE == 'fr' else 'fr'}" / "skills"

_spec = importlib.util.spec_from_file_location(f"ch_lint_{SPRACHE}", SCRIPT)
cl = importlib.util.module_from_spec(_spec)
sys.modules[f"ch_lint_{SPRACHE}"] = cl
_spec.loader.exec_module(cl)
LEX = cl.load_lexikon(cl.DEFAULT_LEXIKON)
LINTER = cl.Linter(LEX, SPRACHE)


def lauf(*argv, stdin=""):
    out, err = io.StringIO(), io.StringIO()
    code = cl.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def funde(text, hints=True):
    return [(f.schwere, f.gefunden, f.ersatz) for f in LINTER.lint(text, hints=hints)]


class GemeinsamTests(unittest.TestCase):
    def test_sprache_aus_ordner(self):
        self.assertEqual(cl.sprache_aus_ordner(), SPRACHE)

    def test_lexikon_ok(self):
        code, out, _ = lauf("--check-lexikon")
        self.assertEqual(code, 0)
        self.assertIn(f"({SPRACHE})", out)

    def test_script_identisch(self):
        andere = ANDERE / ANDERE.parent.name / "scripts" / "ch_lint.py"
        if andere.exists():
            self.assertEqual(SCRIPT.read_bytes(), andere.read_bytes(), "ch_lint.py muss in fr und it identisch sein")

    def test_euro_und_anfuehrungszeichen(self):
        f = funde("Prezzo: 20 € “test”")
        self.assertIn("€", [x[1] for x in f])
        self.assertIn("“", [x[1] for x in f])

    def test_ohne_hints_nur_fehler(self):
        self.assertTrue(all(s == cl.FEHLER for s, _, _ in funde("20 € “x”", hints=False)))

    def test_lexikon_fehler(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "lex.csv"
            p.write_text("formen,ch,stufe,kontext,hinweis\nab,cd,3,,\n", encoding="utf-8")
            self.assertEqual(lauf("--check-lexikon", "--lexikon", str(p))[0], 3)
            p.write_text("formen,ch,stufe,kontext,hinweis\nab-cd|ab cd,x,1,,\n", encoding="utf-8")
            self.assertEqual(lauf("--check-lexikon", "--lexikon", str(p))[0], 3)
            p.write_text("formen,ch\nab,x\n", encoding="utf-8")
            self.assertEqual(lauf("--check-lexikon", "--lexikon", str(p))[0], 3)

    def test_marker(self):
        self.assertEqual(LINTER.lint(f"20 € <!-- {SPRACHE}-ch-ignore -->", hints=True), [])
        self.assertEqual(LINTER.lint(f"<!-- {SPRACHE}-ch-ignore-file -->\n20 €", hints=True), [])

    def test_html_tags_maskiert(self):
        self.assertEqual(LINTER.lint('<a title="20 €">ok</a>', hints=True, html=True), [])

    def test_aufruf(self):
        self.assertEqual(lauf()[0], 3)
        self.assertEqual(lauf("--gibtsnicht")[0], 3)
        self.assertEqual(lauf("/gibt/es/nicht.md")[0], 3)

    def test_subprocess_utf8(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--hints", "-"], input="Prezzo 20 €\n".encode("utf-8"),
                           capture_output=True)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("€", r.stdout.decode("utf-8"))


class ItalienischTests(unittest.TestCase):
    def test_begriffe(self):
        f = funde("Inviare la patente di guida, il codice fiscale e la partita IVA.")
        self.assertEqual([x[2] for x in f], ["licenza di condurre", "numero AVS (Personen) / numero IDI (Unternehmen)",
                                             "numero IVA (CHE-… IVA)"])
        self.assertTrue(all(x[0] == cl.FEHLER for x in f))

    def test_firmen(self):
        self.assertEqual([x[2] for x in funde("Rossi S.r.l., Bianchi Srl, Verdi S.p.A., Neri SpA")],
                         ["Sagl", "Sagl", "SA", "SA"])

    def test_spa_wellness_kein_treffer(self):
        self.assertEqual(funde("Hotel con centro spa e piscina."), [])

    def test_hinweise(self):
        f = funde("Parcheggio gratuito, offerta speciale.")
        self.assertEqual([(x[0], x[2]) for x in f], [(cl.HINWEIS, "posteggio"), (cl.HINWEIS, "azione")])

    def test_mehrwort_vor_einzelwort(self):
        self.assertEqual([x[2] for x in funde("parcheggio multipiano")], ["autosilo"])

    def test_keine_teiltreffer(self):
        self.assertEqual(funde("La licenza di condurre e il permesso di dimora sono pronti."), [])

    def test_exit_codes(self):
        self.assertEqual(lauf("-", stdin="patente di guida")[0], 2)
        self.assertEqual(lauf("--hints", "-", stdin="parcheggio")[0], 1)
        self.assertEqual(lauf("-", stdin="Cordiali saluti")[0], 0)


if __name__ == "__main__":
    unittest.main()
