#!/usr/bin/env python3
"""kalender – Schweizer Feiertage pro Kanton, Werktage und Fristen.

Grundlage: Verzeichnis «Gesetzliche Feiertage und Tage, die in der Schweiz wie gesetzliche Feiertage
behandelt werden» des Bundesamts für Justiz (Stand 1. Januar 2011), dazu der Bundesfeiertag (1. August).
Gezählt werden beide Kategorien des Verzeichnisses (a: gesetzlich anerkannt, b: wie gesetzliche Feiertage
behandelt); Tage, die nur in einzelnen Gemeinden oder nur halbtags gelten, werden als «teilweise» geführt.

Nur Standardbibliothek, Python >= 3.9. Liest nur Argumente, schreibt nichts, kein Netzwerk.
Exit-Codes: 0 = ok, 2 = ungültige Eingabe (Datum, Kanton), 3 = Aufruffehler.
"""
import argparse
import calendar
import json
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Dict, List, Optional, Tuple

QUELLE = "BJ, Gesetzliche Feiertage in der Schweiz, Stand 1.1.2011; Bundesfeiertag nach Art. 110 Abs. 3 BV"

KANTONE = (
    "ZH", "BE", "LU", "UR", "SZ", "OW", "NW", "GL", "ZG", "FR", "SO", "BS", "BL", "SH", "AR", "AI", "SG",
    "GR", "AG", "TG", "TI", "VD", "VS", "NE", "GE", "JU",
)


def ostersonntag(jahr: int) -> date:
    """Gregorianischer Ostersonntag (Algorithmus nach Meeus/Jones/Butcher)."""
    a = jahr % 19
    b, c = divmod(jahr, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    monat, tag = divmod(h + l_ - 7 * m + 114, 31)
    return date(jahr, monat, tag + 1)


def _nter_wochentag(jahr: int, monat: int, wochentag: int, n: int) -> date:
    """n-ter Wochentag (0 = Montag) im Monat."""
    erster = date(jahr, monat, 1)
    return erster + timedelta(days=(wochentag - erster.weekday()) % 7 + 7 * (n - 1))


# Datumsregeln: Name → Funktion(jahr) → Datum
def _fix(monat: int, tag: int) -> Callable[[int], date]:
    return lambda j: date(j, monat, tag)


def _ostern(offset: int) -> Callable[[int], date]:
    return lambda j: ostersonntag(j) + timedelta(days=offset)


def _naefelser_fahrt(j: int) -> date:
    # Erster Donnerstag im April; fällt er in die Karwoche (Gründonnerstag), eine Woche später.
    d = _nter_wochentag(j, 4, 3, 1)
    return d + timedelta(days=7) if d == ostersonntag(j) - timedelta(days=3) else d


def _jeune_genevois(j: int) -> date:
    # Donnerstag nach dem ersten Sonntag im September
    return _nter_wochentag(j, 9, 6, 1) + timedelta(days=4)


def _bettagsmontag(j: int) -> date:
    # Montag nach dem dritten Sonntag im September (Eidg. Dank-, Buss- und Bettag)
    return _nter_wochentag(j, 9, 6, 3) + timedelta(days=1)


REGELN: Dict[str, Tuple[str, Callable[[int], date]]] = {
    "neujahr": ("Neujahrstag", _fix(1, 1)),
    "berchtold": ("Berchtoldstag", _fix(1, 2)),
    "dreikoenig": ("Dreikönigstag", _fix(1, 6)),
    "republik_ne": ("Instauration de la République", _fix(3, 1)),
    "josef": ("Josefstag", _fix(3, 19)),
    "karfreitag": ("Karfreitag", _ostern(-2)),
    "ostermontag": ("Ostermontag", _ostern(1)),
    "naefels": ("Näfelser Fahrt", _naefelser_fahrt),
    "arbeit": ("Tag der Arbeit", _fix(5, 1)),
    "auffahrt": ("Auffahrt", _ostern(39)),
    "pfingstmontag": ("Pfingstmontag", _ostern(50)),
    "fronleichnam": ("Fronleichnam", _ostern(60)),
    "plebiszit_ju": ("Commémoration du plébiscite jurassien", _fix(6, 23)),
    "peter_paul": ("San Pietro e Paolo", _fix(6, 29)),
    "bundesfeier": ("Bundesfeiertag", _fix(8, 1)),
    "maria_himmelfahrt": ("Mariä Himmelfahrt", _fix(8, 15)),
    "jeune_genevois": ("Jeûne genevois", _jeune_genevois),
    "mauritius": ("Mauritiustag", _fix(9, 22)),
    "bruderklaus": ("Bruderklausenfest", _fix(9, 25)),
    "bettagsmontag": ("Lundi du Jeûne fédéral", _bettagsmontag),
    "allerheiligen": ("Allerheiligen", _fix(11, 1)),
    "maria_empfaengnis": ("Mariä Empfängnis", _fix(12, 8)),
    "weihnachten": ("Weihnachtstag", _fix(12, 25)),
    "stephan": ("Stephanstag", _fix(12, 26)),
    "restauration_ge": ("Restauration de la République", _fix(12, 31)),
}

# Sonderfälle: Name → Bedingung(jahr) → zählt der Tag?
def _stephan_nicht_mo_fr(j: int) -> bool:
    # UR, AR, AI: Stephanstag nicht gefeiert, wenn Weihnachten auf Montag oder Freitag fällt.
    return date(j, 12, 25).weekday() not in (0, 4)


def _nur_nach_sonntag(monat: int, tag: int) -> Callable[[int], bool]:
    # NE: 2. Januar bzw. 26. Dezember nur, wenn der 1. Januar bzw. 25. Dezember ein Sonntag ist.
    return lambda j: date(j, monat, tag).weekday() == 6


@dataclass(frozen=True)
class Eintrag:
    regel: str
    teilweise: str = ""  # Hinweis, wenn der Tag nur in Teilen des Kantons oder nur halbtags gilt
    bedingung: Optional[Callable[[int], bool]] = None


def _e(*regeln: str) -> List[Eintrag]:
    return [Eintrag(r) for r in regeln]


GEMEINSAM = ("neujahr", "auffahrt", "weihnachten", "bundesfeier")
FR_SEEBEZIRK = "nicht in einigen reformierten Gemeinden des Seebezirks (u.a. Murten, Kerzers)"

KANTONALE_FEIERTAGE: Dict[str, List[Eintrag]] = {
    "ZH": _e("berchtold", "karfreitag", "ostermontag", "arbeit", "pfingstmontag", "stephan"),
    "BE": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "stephan"),
    "LU": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam", "maria_himmelfahrt",
             "allerheiligen", "maria_empfaengnis", "stephan"),
    "UR": _e("dreikoenig", "josef", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam",
             "maria_himmelfahrt", "allerheiligen", "maria_empfaengnis")
    + [Eintrag("stephan", bedingung=_stephan_nicht_mo_fr)],
    "SZ": _e("dreikoenig", "josef", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam",
             "maria_himmelfahrt", "allerheiligen", "maria_empfaengnis", "stephan"),
    "OW": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam", "maria_himmelfahrt",
             "bruderklaus", "allerheiligen", "maria_empfaengnis", "stephan"),
    "NW": _e("berchtold", "josef", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam",
             "maria_himmelfahrt", "allerheiligen", "maria_empfaengnis", "stephan"),
    "GL": _e("berchtold", "karfreitag", "ostermontag", "naefels", "pfingstmontag", "allerheiligen", "stephan"),
    "ZG": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam", "maria_himmelfahrt",
             "allerheiligen", "maria_empfaengnis", "stephan"),
    "FR": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "stephan")
    + [Eintrag(r, FR_SEEBEZIRK) for r in ("fronleichnam", "maria_himmelfahrt", "allerheiligen", "maria_empfaengnis")],
    "SO": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "fronleichnam", "maria_himmelfahrt",
             "allerheiligen", "stephan")
    + [Eintrag("arbeit", "ab 12 Uhr"), Eintrag("josef", "nur in einzelnen Gemeinden")],
    "BS": _e("karfreitag", "ostermontag", "arbeit", "pfingstmontag", "stephan"),
    "BL": _e("karfreitag", "ostermontag", "arbeit", "pfingstmontag", "stephan"),
    "SH": _e("berchtold", "karfreitag", "ostermontag", "arbeit", "pfingstmontag", "stephan"),
    "AR": _e("karfreitag", "ostermontag", "pfingstmontag") + [Eintrag("stephan", bedingung=_stephan_nicht_mo_fr)],
    "AI": _e("karfreitag", "ostermontag", "pfingstmontag", "fronleichnam", "maria_himmelfahrt", "allerheiligen",
             "maria_empfaengnis")
    + [Eintrag("mauritius", "nur im inneren Landesteil"), Eintrag("stephan", bedingung=_stephan_nicht_mo_fr)],
    "SG": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "allerheiligen", "stephan"),
    "GR": _e("karfreitag", "ostermontag", "pfingstmontag", "stephan"),
    "AG": _e("berchtold", "karfreitag", "ostermontag", "arbeit", "pfingstmontag", "fronleichnam",
             "maria_himmelfahrt", "allerheiligen", "maria_empfaengnis", "stephan"),
    "TG": _e("berchtold", "karfreitag", "ostermontag", "arbeit", "pfingstmontag", "stephan"),
    "TI": _e("dreikoenig", "josef", "ostermontag", "arbeit", "pfingstmontag", "fronleichnam", "peter_paul",
             "maria_himmelfahrt", "allerheiligen", "maria_empfaengnis", "stephan"),
    "VD": _e("berchtold", "karfreitag", "ostermontag", "pfingstmontag", "bettagsmontag"),
    "VS": _e("berchtold", "josef", "ostermontag", "pfingstmontag", "fronleichnam", "maria_himmelfahrt",
             "allerheiligen", "maria_empfaengnis", "stephan"),
    "NE": _e("republik_ne", "karfreitag", "arbeit")
    + [Eintrag("berchtold", bedingung=_nur_nach_sonntag(1, 1)), Eintrag("stephan", bedingung=_nur_nach_sonntag(12, 25)),
       Eintrag("fronleichnam", "nur in Le Landeron")],
    "GE": _e("karfreitag", "ostermontag", "pfingstmontag", "jeune_genevois", "restauration_ge"),
    "JU": _e("berchtold", "karfreitag", "ostermontag", "arbeit", "pfingstmontag", "fronleichnam", "plebiszit_ju",
             "maria_himmelfahrt", "allerheiligen"),
}


@dataclass(frozen=True)
class Feiertag:
    datum: date
    name: str
    teilweise: str = ""

    def als_dict(self) -> dict:
        d = {"datum": self.datum.isoformat(), "wochentag": WOCHENTAGE[self.datum.weekday()], "name": self.name}
        if self.teilweise:
            d["teilweise"] = self.teilweise
        return d


WOCHENTAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")


def feiertage(kanton: str, jahr: int, mit_teilweisen: bool = True) -> List[Feiertag]:
    """Feiertage eines Kantons, nach Datum sortiert. Tage, die auf einen Sonntag fallen, sind enthalten."""
    eintraege = [Eintrag(r) for r in GEMEINSAM] + KANTONALE_FEIERTAGE[kanton]
    tage: Dict[date, Feiertag] = {}
    for e in eintraege:
        if e.bedingung and not e.bedingung(jahr):
            continue
        if e.teilweise and not mit_teilweisen:
            continue
        name, regel = REGELN[e.regel]
        d = regel(jahr)
        if d in tage:  # z.B. Auffahrt und 1. Mai am selben Tag
            alt = tage[d]
            # Gilt einer der beiden Tage im ganzen Kanton, gilt das Datum im ganzen Kanton.
            teil = alt.teilweise if (alt.teilweise and e.teilweise) else ""
            tage[d] = Feiertag(d, f"{alt.name} / {name}", teil)
        else:
            tage[d] = Feiertag(d, name, e.teilweise)
    return sorted(tage.values(), key=lambda f: f.datum)


class _Cache:
    def __init__(self, kanton: str, mit_teilweisen: bool):
        self.kanton, self.mit_teilweisen, self.jahre = kanton, mit_teilweisen, {}

    def ist_feiertag(self, d: date) -> bool:
        if d.year not in self.jahre:
            self.jahre[d.year] = {f.datum for f in feiertage(self.kanton, d.year, self.mit_teilweisen)}
        return d in self.jahre[d.year]


def ist_werktag(d: date, cache: _Cache, samstag_frei: bool = True) -> bool:
    if d.weekday() == 6 or (samstag_frei and d.weekday() == 5):
        return False
    return not cache.ist_feiertag(d)


def werktage_addieren(start: date, n: int, kanton: str, mit_teilweisen: bool = False) -> date:
    """n Werktage (Mo–Fr ohne Feiertage) nach start; n < 0 zählt rückwärts. start selbst zählt nicht."""
    cache = _Cache(kanton, mit_teilweisen)
    schritt = 1 if n >= 0 else -1
    d, rest = start, abs(n)
    while rest:
        d += timedelta(days=schritt)
        if ist_werktag(d, cache):
            rest -= 1
    return d


def werktage_zwischen(von: date, bis: date, kanton: str, mit_teilweisen: bool = False) -> int:
    """Anzahl Werktage von «von» bis und mit «bis» (beide Tage eingeschlossen)."""
    if bis < von:
        von, bis = bis, von
    cache = _Cache(kanton, mit_teilweisen)
    return sum(1 for i in range((bis - von).days + 1) if ist_werktag(von + timedelta(days=i), cache))


# Stillstand nach Art. 145 Abs. 1 ZPO und Art. 46 Abs. 1 BGG (Gerichtsferien), bis und mit Enddatum.
def stillstand_zpo(jahr: int) -> List[Tuple[date, date]]:
    ostern = ostersonntag(jahr)
    return [
        (date(jahr, 1, 1), date(jahr, 1, 2)),
        (ostern - timedelta(days=7), ostern + timedelta(days=7)),
        (date(jahr, 7, 15), date(jahr, 8, 15)),
        (date(jahr, 12, 18), date(jahr, 12, 31)),
    ]


def _im_stillstand(d: date) -> bool:
    return any(a <= d <= b for a, b in stillstand_zpo(d.year))


def monate_addieren(d: date, monate: int) -> date:
    m = d.month - 1 + monate
    jahr, monat = d.year + m // 12, m % 12 + 1
    return date(jahr, monat, min(d.day, calendar.monthrange(jahr, monat)[1]))


@dataclass
class Frist:
    ausloesung: date
    beginn: date
    rechnerisches_ende: date
    ende: date
    verschoben_wegen: List[str]
    stillstand: bool
    hinweis: str = ""

    def als_dict(self) -> dict:
        return {
            "ausloesung": self.ausloesung.isoformat(),
            "fristbeginn": self.beginn.isoformat(),
            "rechnerisches_ende": self.rechnerisches_ende.isoformat(),
            "ende": self.ende.isoformat(),
            "wochentag_ende": WOCHENTAGE[self.ende.weekday()],
            "verschoben_wegen": self.verschoben_wegen,
            "stillstand_zpo": self.stillstand,
            "hinweis": self.hinweis,
        }


def frist_berechnen(ausloesung: date, anzahl: int, einheit: str, kanton: str, stillstand: bool = False) -> Frist:
    """Frist nach dem Muster von Art. 142 ZPO / Art. 77 f. OR:
    Tage: Beginn am Folgetag der Auslösung; Wochen und Monate enden am entsprechenden Tag
    (fehlt er im Monat, am letzten Tag). Fällt das Ende auf Samstag, Sonntag oder einen Feiertag
    des Kantons, endet die Frist am nächsten Werktag. Mit stillstand werden die Gerichtsferien
    (Art. 145 ZPO) nicht mitgezählt; das gilt nur für Fristen in Tagen."""
    cache = _Cache(kanton, mit_teilweisen=False)
    beginn = ausloesung + timedelta(days=1)
    if einheit == "tage":
        if stillstand:
            d, rest = ausloesung, anzahl
            while rest:
                d += timedelta(days=1)
                if not _im_stillstand(d):
                    rest -= 1
            ende = d
        else:
            ende = ausloesung + timedelta(days=anzahl)
    elif einheit == "wochen":
        ende = ausloesung + timedelta(weeks=anzahl)
    else:
        ende = monate_addieren(ausloesung, anzahl)
    rechnerisch = ende
    gruende: List[str] = []
    while not ist_werktag(ende, cache) or (stillstand and _im_stillstand(ende)):
        if stillstand and _im_stillstand(ende):
            gruende.append(f"{ende.isoformat()} Gerichtsferien")
        elif ende.weekday() >= 5:
            gruende.append(f"{ende.isoformat()} {WOCHENTAGE[ende.weekday()]}")
        else:
            namen = [f.name for f in feiertage(kanton, ende.year, False) if f.datum == ende]
            gruende.append(f"{ende.isoformat()} {namen[0] if namen else 'Feiertag'}")
        ende += timedelta(days=1)
    hinweis = ""
    teilweise = [f for f in feiertage(kanton, ende.year) if f.datum == ende and f.teilweise]
    if teilweise:
        hinweis = (f"{ende.isoformat()} ist {teilweise[0].name} ({teilweise[0].teilweise}); "
                   "gilt der Tag am massgebenden Ort als Feiertag, endet die Frist am nächsten Werktag")
    return Frist(ausloesung, beginn, rechnerisch, ende, gruende, stillstand, hinweis)


# --- CLI -------------------------------------------------------------------------------------
class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def _datum(text: str) -> date:
    text = text.strip()
    try:
        if "-" in text:
            return date.fromisoformat(text)
        teile = [t for t in text.replace(" ", "").split(".") if t]
        if len(teile) == 3:
            tag, monat, jahr = (int(t) for t in teile)
            return date(jahr, monat, tag)
    except ValueError:
        pass
    raise ValueError(f"ungültiges Datum «{text}»; erwartet 2026-12-24 oder 24.12.2026")


def _kanton(text: str) -> str:
    k = text.strip().upper()
    if k not in KANTONE:
        raise ValueError(f"unbekannter Kanton «{text}»; erwartet ein Kürzel wie ZH, VD, TI")
    return k


def _datum_ch(d: date) -> str:
    return f"{WOCHENTAGE[d.weekday()][:2]} {d.day}.{d.month}.{d.year}"


def main(argv=None, out=None, err=None) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="kalender.py", description="Schweizer Feiertage, Werktage und Fristen")
    befehle = parser.add_subparsers(dest="befehl", required=True, parser_class=_Parser)

    p = befehle.add_parser("feiertage", help="Feiertage eines Kantons in einem Jahr")
    p.add_argument("kanton")
    p.add_argument("jahr", type=int)
    p.add_argument("--json", action="store_true")

    p = befehle.add_parser("ist-feiertag", help="ist DATUM im KANTON ein Feiertag oder Werktag?")
    p.add_argument("datum")
    p.add_argument("kanton")

    p = befehle.add_parser("werktage", help="N Werktage nach DATUM (negativ: davor)")
    p.add_argument("datum")
    p.add_argument("anzahl", type=int)
    p.add_argument("kanton")
    p.add_argument("--mit-teilweisen", action="store_true", help="auch nur teilweise geltende Feiertage als frei zählen")

    p = befehle.add_parser("zwischen", help="Werktage von DATUM bis und mit DATUM")
    p.add_argument("von")
    p.add_argument("bis")
    p.add_argument("kanton")
    p.add_argument("--mit-teilweisen", action="store_true")

    p = befehle.add_parser("frist", help="Fristende ab einem auslösenden Ereignis (z.B. Zustellung)")
    p.add_argument("datum", help="Tag des auslösenden Ereignisses")
    p.add_argument("anzahl", type=int)
    p.add_argument("einheit", type=str.lower, choices=("tage", "wochen", "monate"))
    p.add_argument("kanton", help="Kanton, dessen Feiertage am Ort der Handlung gelten")
    p.add_argument("--stillstand-zpo", action="store_true", help="Gerichtsferien nach Art. 145 ZPO / Art. 46 BGG berücksichtigen")
    p.add_argument("--json", action="store_true")

    try:
        args = parser.parse_args(argv)
        if args.befehl in ("feiertage", "ist-feiertag", "werktage", "zwischen", "frist"):
            args.kanton = _kanton(args.kanton)
    except UsageError as e:
        parser.print_usage(err)
        err.write(f"kalender: {e}\n")
        return 3
    except ValueError as e:
        err.write(f"kalender: {e}\n")
        return 2

    try:
        if args.befehl == "feiertage":
            if not 1900 <= args.jahr <= 2200:
                raise ValueError("Jahr ausserhalb 1900–2200")
            liste = feiertage(args.kanton, args.jahr)
            if args.json:
                out.write(json.dumps({"kanton": args.kanton, "jahr": args.jahr, "quelle": QUELLE,
                                      "feiertage": [f.als_dict() for f in liste]}, ensure_ascii=False, indent=2) + "\n")
            else:
                for f in liste:
                    extra = f"  (teilweise: {f.teilweise})" if f.teilweise else ""
                    sonntag = "  [Sonntag]" if f.datum.weekday() == 6 else ""
                    out.write(f"{_datum_ch(f.datum)}  {f.name}{extra}{sonntag}\n")
                out.write(f"Quelle: {QUELLE}\n")
            return 0

        if args.befehl == "ist-feiertag":
            d = _datum(args.datum)
            treffer = [f for f in feiertage(args.kanton, d.year) if f.datum == d]
            if treffer:
                f = treffer[0]
                extra = f" (teilweise: {f.teilweise})" if f.teilweise else ""
                out.write(f"{_datum_ch(d)} {args.kanton}: Feiertag – {f.name}{extra}\n")
            elif d.weekday() >= 5:
                out.write(f"{_datum_ch(d)} {args.kanton}: Wochenende\n")
            else:
                out.write(f"{_datum_ch(d)} {args.kanton}: Werktag\n")
            return 0

        if args.befehl == "werktage":
            d = _datum(args.datum)
            ziel = werktage_addieren(d, args.anzahl, args.kanton, args.mit_teilweisen)
            out.write(f"{_datum_ch(ziel)}  ({args.anzahl:+d} Werktage ab {_datum_ch(d)}, {args.kanton})\n")
            return 0

        if args.befehl == "zwischen":
            von, bis = _datum(args.von), _datum(args.bis)
            n = werktage_zwischen(von, bis, args.kanton, args.mit_teilweisen)
            out.write(f"{n} Werktage von {_datum_ch(min(von, bis))} bis und mit {_datum_ch(max(von, bis))} ({args.kanton})\n")
            return 0

        d = _datum(args.datum)
        if args.anzahl < 1:
            raise ValueError("Anzahl muss mindestens 1 sein")
        if args.stillstand_zpo and args.einheit != "tage":
            raise ValueError("--stillstand-zpo gilt nur für Fristen in Tagen")
        f = frist_berechnen(d, args.anzahl, args.einheit, args.kanton, args.stillstand_zpo)
        if args.json:
            out.write(json.dumps(f.als_dict(), ensure_ascii=False, indent=2) + "\n")
        else:
            out.write(f"Auslösung:        {_datum_ch(f.ausloesung)}\n")
            out.write(f"Fristbeginn:      {_datum_ch(f.beginn)}\n")
            out.write(f"Rechnerisch:      {_datum_ch(f.rechnerisches_ende)}\n")
            for g in f.verschoben_wegen:
                out.write(f"  verschoben:     {g}\n")
            out.write(f"Fristende:        {_datum_ch(f.ende)}  ({args.kanton}{', mit Gerichtsferien' if f.stillstand else ''})\n")
            if f.hinweis:
                out.write(f"HINWEIS  {f.hinweis}\n")
        return 0
    except ValueError as e:
        err.write(f"kalender: {e}\n")
        return 2


if __name__ == "__main__":
    for _strom in (sys.stdout, sys.stderr):
        if hasattr(_strom, "reconfigure"):
            _strom.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
