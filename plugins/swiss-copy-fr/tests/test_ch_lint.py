import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPRACHE = "fr"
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
        f = funde("Prix : 20 € “test”")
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
        r = subprocess.run([sys.executable, str(SCRIPT), "--hints", "-"], input="Prix 20 €\n".encode("utf-8"),
                           capture_output=True)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("€", r.stdout.decode("utf-8"))


class FranzoesischTests(unittest.TestCase):
    def test_zahlen(self):
        f = funde("soixante-dix, soixante et onze, quatre-vingt-dix-neuf, quatre vingt dix")
        self.assertEqual([x[2] for x in f], ["septante", "septante et un", "nonante-neuf", "nonante"])
        self.assertTrue(all(x[0] == cl.FEHLER for x in f))

    def test_huitante_nur_hinweis(self):
        self.assertEqual(funde("quatre-vingts"), [(cl.HINWEIS, "quatre-vingts", "huitante")])
        self.assertEqual(funde("quatre-vingts", hints=False), [])

    def test_keine_teiltreffer(self):
        self.assertEqual(funde("Nous avons septante-deux invités et une carte grisée."), [])

    def test_begriffe(self):
        f = funde("Envoyez la Carte Grise et votre RIB, merci.")
        self.assertEqual([x[1] for x in f], ["Carte Grise", "RIB"])

    def test_abkuerzung_gross(self):
        self.assertEqual(funde("le rib de bœuf"), [])

    def test_apostroph_typografisch(self):
        self.assertEqual(funde("Je vous prie d’agréer")[0][1], "Je vous prie d’agréer")

    def test_formate(self):
        gefunden = [x[1] for x in funde("le 2ème lot, la 1ère fois, à 14h30, CHF 1.250,50")]
        self.assertEqual(gefunden, ["2ème", "1ère", "14h30", "CHF 1.250,50"])

    def test_exit_codes(self):
        self.assertEqual(lauf("-", stdin="soixante-dix")[0], 2)
        self.assertEqual(lauf("--hints", "-", stdin="quatre-vingts")[0], 1)
        self.assertEqual(lauf("-", stdin="quatre-vingts")[0], 0)
        self.assertEqual(lauf("-", stdin="Avec nos meilleures salutations, septante francs.")[0], 0)


if __name__ == "__main__":
    unittest.main()
