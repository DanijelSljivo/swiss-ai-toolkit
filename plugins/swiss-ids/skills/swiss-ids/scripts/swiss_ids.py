#!/usr/bin/env python3
"""swiss_ids – prüft Schweizer Nummern: UID/MWST-Nummer, AHV-Nummer, IBAN, PLZ und Kantone.

Nur Standardbibliothek, Python >= 3.9. Liest nur die Argumente oder stdin, schreibt nichts, kein Netzwerk.
Exit-Codes: 0 = alles gültig, 1 = nur Hinweise, 2 = mindestens ein Fehler, 3 = Aufruffehler.
"""
import argparse
import io
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

FEHLER = "FEHLER"
HINWEIS = "HINWEIS"
TYPEN = ("uid", "ahv", "iban", "plz", "kanton")

# --- UID ---------------------------------------------------------------------------------------
# Unternehmens-Identifikationsnummer (UIDG, SR 431.03): CHE oder ADM, 8 Ziffern, 1 Prüfziffer (Modulo 11).
UID_GEWICHTE = (5, 4, 3, 2, 7, 6, 5, 4)
UID_ZUSAETZE = {"MWST": "MWST", "TVA": "TVA", "IVA": "IVA", "VAT": "VAT"}
UID_RE = re.compile(r"^(CHE|ADM)[-\s.]*((?:\d[\s.]*){9})(?:\s*(MWST|TVA|IVA|VAT))?$")


def uid_pruefziffer(ziffern: str) -> Optional[int]:
    """Prüfziffer zu 8 Ziffern; None, wenn sich 10 ergibt (solche Nummern werden nicht vergeben)."""
    summe = sum(int(z) * g for z, g in zip(ziffern, UID_GEWICHTE))
    p = 11 - summe % 11
    if p == 11:
        return 0
    return None if p == 10 else p


def uid_druckform(praefix: str, ziffern: str) -> str:
    return f"{praefix}-{ziffern[0:3]}.{ziffern[3:6]}.{ziffern[6:9]}"


# --- AHV ---------------------------------------------------------------------------------------
# AHV-Nummer (AHVN13, Art. 50c AHVG): 756, 9 Ziffern, Prüfziffer nach EAN-13.
AHV_ALT_RE = re.compile(r"^\d{3}\.\d{2}\.\d{3}\.\d{3}$")


def ean13_pruefziffer(zwoelf: str) -> int:
    summe = sum(int(z) * (3 if i % 2 else 1) for i, z in enumerate(zwoelf))
    return (10 - summe % 10) % 10


def ahv_druckform(ziffern: str) -> str:
    return f"{ziffern[0:3]}.{ziffern[3:7]}.{ziffern[7:11]}.{ziffern[11:13]}"


# --- IBAN --------------------------------------------------------------------------------------
IBAN_LAENGEN = {
    "AD": 24, "AT": 20, "BE": 16, "BG": 22, "CH": 21, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "EE": 20,
    "ES": 24, "FI": 18, "FR": 27, "GB": 22, "GI": 23, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IS": 26,
    "IT": 27, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MC": 27, "MT": 31, "NL": 18, "NO": 15, "PL": 28,
    "PT": 25, "RO": 24, "SE": 24, "SI": 19, "SK": 24, "SM": 27, "VA": 22,
}
IBAN_RE = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$")
IBAN_CH_LI_RE = re.compile(r"^(CH|LI)[0-9]{7}[A-Z0-9]{12}$")


def _mod97(text: str) -> int:
    rest = 0
    for c in text:
        for z in str(int(c, 36)):
            rest = (rest * 10 + int(z)) % 97
    return rest


def iban_pruefsumme_ok(iban: str) -> bool:
    return _mod97(iban[4:] + iban[:4]) == 1


def iban_druckform(iban: str) -> str:
    return " ".join(iban[i:i + 4] for i in range(0, len(iban), 4))


# --- Kantone -----------------------------------------------------------------------------------
KANTONE: Dict[str, Tuple[str, str, str]] = {
    "ZH": ("Zürich", "Zurich", "Zurigo"),
    "BE": ("Bern", "Berne", "Berna"),
    "LU": ("Luzern", "Lucerne", "Lucerna"),
    "UR": ("Uri", "Uri", "Uri"),
    "SZ": ("Schwyz", "Schwytz", "Svitto"),
    "OW": ("Obwalden", "Obwald", "Obvaldo"),
    "NW": ("Nidwalden", "Nidwald", "Nidvaldo"),
    "GL": ("Glarus", "Glaris", "Glarona"),
    "ZG": ("Zug", "Zoug", "Zugo"),
    "FR": ("Freiburg", "Fribourg", "Friburgo"),
    "SO": ("Solothurn", "Soleure", "Soletta"),
    "BS": ("Basel-Stadt", "Bâle-Ville", "Basilea Città"),
    "BL": ("Basel-Landschaft", "Bâle-Campagne", "Basilea Campagna"),
    "SH": ("Schaffhausen", "Schaffhouse", "Sciaffusa"),
    "AR": ("Appenzell Ausserrhoden", "Appenzell Rhodes-Extérieures", "Appenzello Esterno"),
    "AI": ("Appenzell Innerrhoden", "Appenzell Rhodes-Intérieures", "Appenzello Interno"),
    "SG": ("St. Gallen", "Saint-Gall", "San Gallo"),
    "GR": ("Graubünden", "Grisons", "Grigioni"),
    "AG": ("Aargau", "Argovie", "Argovia"),
    "TG": ("Thurgau", "Thurgovie", "Turgovia"),
    "TI": ("Tessin", "Tessin", "Ticino"),
    "VD": ("Waadt", "Vaud", "Vaud"),
    "VS": ("Wallis", "Valais", "Vallese"),
    "NE": ("Neuenburg", "Neuchâtel", "Neuchâtel"),
    "GE": ("Genf", "Genève", "Ginevra"),
    "JU": ("Jura", "Jura", "Giura"),
}
KANTON_ALIASE = {
    "geneva": "GE", "basel city": "BS", "basel-city": "BS", "basel country": "BL", "basel-country": "BL",
    "basel-land": "BL", "baselland": "BL", "baselstadt": "BS", "st gallen": "SG", "sankt gallen": "SG",
    "st-gall": "SG", "appenzell outer rhodes": "AR", "appenzell inner rhodes": "AI", "grigioni": "GR",
    "graubuenden": "GR", "zuerich": "ZH", "neuchatel": "NE", "geneve": "GE", "bale-ville": "BS",
    "bale-campagne": "BL",
}


def _ohne_akzente(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def kanton_suchen(text: str) -> Optional[str]:
    t = " ".join(text.strip().split())
    if t.upper() in KANTONE:
        return t.upper()
    schluessel = _ohne_akzente(t).lower()
    for code, namen in KANTONE.items():
        for n in namen:
            if _ohne_akzente(n).lower() == schluessel:
                return code
    return KANTON_ALIASE.get(schluessel)


# --- Ergebnis ----------------------------------------------------------------------------------
@dataclass
class Ergebnis:
    eingabe: str
    typ: str
    normalform: str = ""
    funde: List[Dict[str, str]] = field(default_factory=list)
    details: Dict[str, str] = field(default_factory=dict)

    def fehler(self, meldung: str) -> "Ergebnis":
        self.funde.append({"schwere": FEHLER, "meldung": meldung})
        return self

    def hinweis(self, meldung: str) -> "Ergebnis":
        self.funde.append({"schwere": HINWEIS, "meldung": meldung})
        return self

    @property
    def gueltig(self) -> bool:
        return not any(f["schwere"] == FEHLER for f in self.funde)

    def zeilen(self) -> List[str]:
        status = "gültig" if self.gueltig else "ungültig"
        kopf = f"{self.eingabe}  {self.typ.upper()}  {status}"
        if self.normalform:
            kopf += f"  → {self.normalform}"
        aus = [kopf]
        for k, v in self.details.items():
            aus.append(f"    {k}: {v}")
        for f in self.funde:
            aus.append(f"    {f['schwere']}  {f['meldung']}")
        return aus

    def als_dict(self) -> dict:
        d = asdict(self)
        d["gueltig"] = self.gueltig
        return d


def pruefe_uid(eingabe: str) -> Ergebnis:
    e = Ergebnis(eingabe, "uid")
    text = " ".join(eingabe.upper().split())
    m = UID_RE.match(text)
    if not m:
        if re.fullmatch(r"\d{3}\s?\d{3}", text):
            return e.fehler("alte 6-stellige MWST-Nummer; seit 2014 gilt die UID (CHE-xxx.xxx.xxx MWST)")
        return e.fehler("Format CHE-123.456.789 erwartet (CHE oder ADM, 9 Ziffern)")
    praefix, rest, zusatz = m.group(1), re.sub(r"\D", "", m.group(2)), m.group(3)
    erwartet = uid_pruefziffer(rest[:8])
    if erwartet is None:
        e.fehler("ungültige Nummer: zu diesen 8 Ziffern gibt es keine Prüfziffer (Modulo 11 ergibt 10)")
    elif int(rest[8]) != erwartet:
        e.fehler(f"Prüfziffer falsch (erwartet {erwartet}, steht {rest[8]})")
    e.normalform = uid_druckform(praefix, rest) + (f" {zusatz}" if zusatz else "")
    if praefix == "ADM":
        e.hinweis("ADM: UID einer Verwaltungseinheit, nicht eines Unternehmens")
    if zusatz == "VAT":
        e.hinweis("Zusatz VAT ist nur in englischen Texten üblich; im UID-Register steht MWST, TVA oder IVA")
    if zusatz:
        e.details["MWST"] = "Nummer mit MWST-Zusatz; ob sie im MWST-Register aktiv ist, zeigt nur uid.admin.ch"
    if e.gueltig and text != e.normalform:
        e.hinweis(f"Schreibweise: {e.normalform}")
    return e


def pruefe_ahv(eingabe: str) -> Ergebnis:
    e = Ergebnis(eingabe, "ahv")
    text = eingabe.strip()
    if AHV_ALT_RE.match(text):
        return e.fehler("alte 11-stellige AHV-Nummer; seit 2008 gilt die 13-stellige Nummer 756.xxxx.xxxx.xx")
    if re.search(r"[^\d.\s]", text):
        return e.fehler("nur Ziffern, Punkte und Leerzeichen erlaubt")
    ziffern = re.sub(r"\D", "", text)
    if len(ziffern) != 13:
        return e.fehler(f"13 Ziffern erwartet, gefunden {len(ziffern)}")
    if not ziffern.startswith("756"):
        e.fehler("muss mit 756 beginnen (Ländercode Schweiz)")
    erwartet = ean13_pruefziffer(ziffern[:12])
    if int(ziffern[12]) != erwartet:
        e.fehler(f"Prüfziffer falsch (erwartet {erwartet}, steht {ziffern[12]})")
    e.normalform = ahv_druckform(ziffern)
    if e.gueltig and text != e.normalform:
        e.hinweis(f"Schreibweise: {e.normalform}")
    return e


def pruefe_iban(eingabe: str) -> Ergebnis:
    e = Ergebnis(eingabe, "iban")
    iban = re.sub(r"\s", "", eingabe).upper()
    if not IBAN_RE.match(iban):
        return e.fehler("Format: 2 Buchstaben Land, 2 Prüfziffern, 11–30 Zeichen Konto")
    land = iban[:2]
    soll = IBAN_LAENGEN.get(land)
    if soll and len(iban) != soll:
        e.fehler(f"falsche Länge für {land}: {len(iban)} statt {soll} Zeichen")
    if not iban_pruefsumme_ok(iban):
        e.fehler("Prüfziffern falsch (Modulo 97)")
    elif not 2 <= int(iban[2:4]) <= 98:
        e.fehler("Prüfziffern müssen 02–98 sein")
    e.normalform = iban_druckform(iban)
    if land in ("CH", "LI"):
        if not IBAN_CH_LI_RE.match(iban):
            e.fehler("Aufbau CH/LI: 5 Ziffern Bankenclearing (IID), dann 12 Zeichen Konto")
        else:
            iid = int(iban[4:9])
            e.details["IID"] = iban[4:9]
            if 30000 <= iid <= 31999:
                e.details["Art"] = "QR-IBAN (nur mit QR-Referenz verwendbar)"
            else:
                e.details["Art"] = "IBAN"
        e.details["Land"] = "Liechtenstein" if land == "LI" else "Schweiz"
    elif not soll:
        e.hinweis(f"Länge für {land} nicht hinterlegt; geprüft wurden nur Format und Modulo 97")
    return e


def pruefe_plz(eingabe: str) -> Ergebnis:
    e = Ergebnis(eingabe, "plz")
    text = eingabe.strip().upper()
    m = re.fullmatch(r"(?:(CH|LI|FL)\s*-\s*)?(\d{4})", text)
    if not m:
        return e.fehler("vierstellige Postleitzahl erwartet, z.B. 8000")
    praefix, plz = m.group(1), m.group(2)
    if plz[0] == "0":
        e.fehler("Schweizer Postleitzahlen beginnen nicht mit 0")
    e.normalform = plz
    if praefix:
        e.hinweis(f"Länderpräfix {praefix}- gehört nicht in Schweizer Adressen; nur {plz}")
    if 9485 <= int(plz) <= 9498:
        e.details["Land"] = "Liechtenstein (PLZ 9485–9498)"
    e.details["Prüfung"] = "nur Format; ob die PLZ vergeben ist, prüft das Script nicht"
    return e


def pruefe_kanton(eingabe: str) -> Ergebnis:
    e = Ergebnis(eingabe, "kanton")
    code = kanton_suchen(eingabe)
    if not code:
        if eingabe.strip().upper() in ("FL", "LI", "LIECHTENSTEIN"):
            return e.fehler("Liechtenstein ist kein Kanton (eigenes Land, Code LI)")
        return e.fehler("unbekannter Kanton; erwartet Kürzel (z.B. ZH) oder Name auf Deutsch, Französisch oder Italienisch")
    de, fr, it = KANTONE[code]
    e.normalform = code
    e.details["Name"] = f"{de} / {fr} / {it}"
    return e


PRUEFER = {"uid": pruefe_uid, "ahv": pruefe_ahv, "iban": pruefe_iban, "plz": pruefe_plz, "kanton": pruefe_kanton}


def erkenne_typ(wert: str) -> Optional[str]:
    t = wert.strip().upper()
    kompakt = re.sub(r"[\s.\-]", "", t)
    if re.match(r"^(CHE|ADM)\d", kompakt):
        return "uid"
    if re.fullmatch(r"\d{13}", kompakt) or AHV_ALT_RE.match(t):
        return "ahv"
    if re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", kompakt):
        return "iban"
    if re.fullmatch(r"(?:(CH|LI|FL)\s*-\s*)?\d{4}", t):
        return "plz"
    if kanton_suchen(wert) or t in ("FL", "LI", "LIECHTENSTEIN"):
        return "kanton"
    return None


def pruefe(wert: str, typ: Optional[str] = None) -> Ergebnis:
    typ = typ or erkenne_typ(wert)
    if typ is None:
        return Ergebnis(wert, "?").fehler("Typ nicht erkannt; mit --typ angeben (uid, ahv, iban, plz, kanton)")
    return PRUEFER[typ](wert)


def exit_code(ergebnisse: List[Ergebnis]) -> int:
    alle = [f for e in ergebnisse for f in e.funde]
    if any(f["schwere"] == FEHLER for f in alle):
        return 2
    return 1 if alle else 0


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def main(argv=None, stdin=None, out=None, err=None) -> int:
    stdin = stdin if stdin is not None else sys.stdin
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="swiss_ids.py", description="Schweizer Nummern prüfen")
    befehle = parser.add_subparsers(dest="befehl", required=True, parser_class=_Parser)
    p = befehle.add_parser("pruefen", help="Werte prüfen; Typ wird erkannt oder mit --typ gesetzt")
    p.add_argument("werte", nargs="+", metavar="WERT", help="Wert(e); '-' liest einen Wert pro Zeile von stdin")
    p.add_argument("--typ", type=str.lower, choices=TYPEN)
    p.add_argument("--json", action="store_true", help="Ergebnis als JSON")
    p = befehle.add_parser("pruefziffer", help="richtige Prüfziffer zu einer UID oder AHV-Nummer berechnen")
    p.add_argument("typ", type=str.lower, choices=("uid", "ahv"))
    p.add_argument("basis", help="UID: 8 Ziffern; AHV: 12 Ziffern (756…); Trennzeichen erlaubt")
    p = befehle.add_parser("kantone", help="alle Kantone mit Kürzel und Namen")
    p.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except UsageError as e:
        parser.print_usage(err)
        err.write(f"swiss_ids: {e}\n")
        return 3

    if args.befehl == "kantone":
        if args.json:
            daten = [{"code": c, "de": n[0], "fr": n[1], "it": n[2]} for c, n in KANTONE.items()]
            out.write(json.dumps(daten, ensure_ascii=False, indent=2) + "\n")
        else:
            for c, (de, fr, it) in KANTONE.items():
                out.write(f"{c}  {de} / {fr} / {it}\n")
        return 0

    if args.befehl == "pruefziffer":
        ziffern = re.sub(r"[^\d]", "", args.basis.upper().replace("CHE", "").replace("ADM", ""))
        if args.typ == "uid":
            if len(ziffern) not in (8, 9):
                err.write("swiss_ids: UID-Basis braucht 8 Ziffern\n")
                return 3
            p = uid_pruefziffer(ziffern[:8])
            if p is None:
                out.write(f"{ziffern[:8]}: keine gültige UID möglich (Modulo 11 ergibt 10)\n")
                return 2
            out.write(uid_druckform("CHE", ziffern[:8] + str(p)) + "\n")
            return 0
        if len(ziffern) not in (12, 13) or not ziffern.startswith("756"):
            err.write("swiss_ids: AHV-Basis braucht 12 Ziffern, beginnend mit 756\n")
            return 3
        out.write(ahv_druckform(ziffern[:12] + str(ean13_pruefziffer(ziffern[:12]))) + "\n")
        return 0

    werte: List[str] = []
    for w in args.werte:
        if w == "-":
            werte.extend(z.strip() for z in stdin.read().splitlines() if z.strip())
        else:
            werte.append(w)
    if not werte:
        err.write("swiss_ids: keine Werte\n")
        return 3
    ergebnisse = [pruefe(w, args.typ) for w in werte]
    if args.json:
        out.write(json.dumps([e.als_dict() for e in ergebnisse], ensure_ascii=False, indent=2) + "\n")
    else:
        for e in ergebnisse:
            out.write("\n".join(e.zeilen()) + "\n")
    return exit_code(ergebnisse)


if __name__ == "__main__":
    for _strom in (sys.stdout, sys.stderr):
        if hasattr(_strom, "reconfigure"):
            _strom.reconfigure(encoding="utf-8", errors="replace")
    _eingabe = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace") if sys.stdin else io.StringIO("")
    sys.exit(main(stdin=_eingabe))
