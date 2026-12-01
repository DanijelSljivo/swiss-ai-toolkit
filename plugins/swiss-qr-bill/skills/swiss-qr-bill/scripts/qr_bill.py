#!/usr/bin/env python3
"""qr_bill – erstellt und prüft Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4.

Nur Standardbibliothek, Python >= 3.9. Das SVG zeichnet optional die Bibliothek qrbill.
Exit-Codes: 0 = gültig, 1 = nur Hinweise, 2 = mindestens ein Fehler, 3 = Aufruf-, JSON- oder Dateifehler.
"""
import argparse
import io
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

FEHLER = "FEHLER"
PFLICHTFELD = "Pflichtfeld fehlt"
LEERER_EINTRAG = "leerer Eintrag"
HINWEIS = "HINWEIS"

QRR_TABELLE = (0, 9, 4, 6, 8, 2, 7, 1, 3, 5)  # IG24 Anhang B, Modulo 10 rekursiv
IBAN_RE = re.compile(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{1,30}")
IBAN_CH_LI_RE = re.compile(r"(CH|LI)[0-9]{7}[A-Z0-9]{12}")
SCOR_RE = re.compile(r"RF[0-9]{2}[A-Z0-9]{1,21}")
QRR_RE = re.compile(r"[0-9]{27}")


def _mod97(text: str) -> int:
    """Rest modulo 97 nach ISO 7064; Buchstaben A=10 … Z=35. Erwartet nur A–Z und 0–9."""
    return int("".join(str(int(c, 36)) for c in text)) % 97


def normalisiere_iban(text: str) -> str:
    """Entfernt Leerraum und schreibt gross: 'ch44 3199 …' → 'CH443199…'."""
    return re.sub(r"\s+", "", text).upper()


def _pruefziffern_ok(text: str) -> bool:
    """Prüfziffern (Stellen 3–4) müssen 02–98 sein; 00, 01 und 99 sind nach ISO 13616/11649 nicht vergeben."""
    return text[2:4].isdigit() and 2 <= int(text[2:4]) <= 98


def iban_pruefsumme_ok(iban: str) -> bool:
    """ISO 13616: erste vier Zeichen ans Ende, Modulo 97 muss 1 ergeben."""
    return bool(IBAN_RE.fullmatch(iban)) and _pruefziffern_ok(iban) and _mod97(iban[4:] + iban[:4]) == 1


def ist_qr_iban(iban: str) -> bool:
    """QR-IBAN: IID (Stellen 5–9) im Bereich 30000–31999 (IG24 §2.8)."""
    iid = iban[4:9]
    return len(iban) == 21 and bool(re.fullmatch(r"[0-9]{5}", iid)) and 30000 <= int(iid) <= 31999


def qrr_pruefziffer(ziffern: str) -> str:
    """Prüfziffer Modulo 10 rekursiv über die 26 Ziffern (IG24 Anhang B)."""
    uebertrag = 0
    for ziffer in ziffern:
        uebertrag = QRR_TABELLE[(uebertrag + int(ziffer)) % 10]
    return str((10 - uebertrag) % 10)


def qrr_gueltig(ref: str) -> bool:
    """27 Ziffern, nicht nur Nullen, letzte Ziffer = Prüfziffer."""
    return bool(QRR_RE.fullmatch(ref)) and ref != "0" * 27 and qrr_pruefziffer(ref[:26]) == ref[26]


def scor_gueltig(ref: str) -> bool:
    """ISO 11649: RF + 2 Prüfziffern + 1–21 Zeichen A–Z/0–9, Modulo 97 = 1."""
    return bool(SCOR_RE.fullmatch(ref)) and _pruefziffern_ok(ref) and _mod97(ref[4:] + ref[:4]) == 1


def qrr_erzeugen(nummer: str) -> str:
    """Alle Ziffern aus `nummer`, links mit Nullen auf 26 Stellen, plus Prüfziffer."""
    ziffern = re.sub(r"[^0-9]", "", nummer)
    if not ziffern:
        raise ValueError("enthält keine Ziffer")
    if len(ziffern) > 26:
        raise ValueError(f"{len(ziffern)} Ziffern, höchstens 26 erlaubt")
    basis = ziffern.zfill(26)
    if basis == "0" * 26:
        raise ValueError("nur Nullen sind nicht erlaubt")
    return basis + qrr_pruefziffer(basis)


def scor_erzeugen(text: str) -> str:
    """Alle Buchstaben und Ziffern aus `text`, gross, max. 21 Zeichen, mit RF + Prüfziffern davor."""
    kern = re.sub(r"[^A-Za-z0-9]", "", text).upper()
    if not kern:
        raise ValueError("enthält keine Buchstaben oder Ziffern A–Z/0–9")
    if re.match(r"RF[0-9]{2}", kern):
        if scor_gueltig(kern):
            return kern  # ist schon eine vollständige Creditor-Referenz: nicht noch einmal voranstellen
        raise ValueError("sieht aus wie eine Creditor-Referenz, Prüfziffern falsch "
                         "(RF-Präfix entfernen, falls die Basis eine Rechnungsnummer ist)")
    if len(kern) > 21:
        raise ValueError(f"{len(kern)} Zeichen, höchstens 21 erlaubt")
    return f"RF{98 - _mod97(kern + 'RF00'):02d}{kern}"


def entfernte_buchstaben(text: str) -> str:
    """Buchstaben und Ziffern ausserhalb A–Z/0–9 (z.B. ü, é), die scor_erzeugen weglässt."""
    return "".join(sorted({c for c in text if c.isalnum() and not (c.isascii())}))


def vierergruppen(text: str) -> str:
    """Druckform für IBAN und SCOR: Gruppen zu 4 Zeichen."""
    return " ".join(text[i:i + 4] for i in range(0, len(text), 4))


def druckform_qrr(ref: str) -> str:
    """Druckform QRR: 2 Ziffern, dann Gruppen zu 5 (IG24 §2.12.1)."""
    return " ".join([ref[:2]] + [ref[i:i + 5] for i in range(2, len(ref), 5)])


def druckform_referenz(typ: str, ref: str) -> str:
    if typ == "QRR" and QRR_RE.fullmatch(ref):
        return druckform_qrr(ref)
    if typ == "SCOR":
        return vierergruppen(ref)
    return ref


class EingabeFehler(Exception):
    """Datei oder JSON unbrauchbar (Exit 3)."""


@dataclass(frozen=True)
class Fund:
    feld: str
    schwere: str
    meldung: str
    korrektur: str = ""

    def format(self) -> str:
        extra = f" ({self.korrektur})" if self.korrektur else ""
        return f"{self.feld}  {self.schwere}  {self.meldung}{extra}"


@dataclass
class Adresse:
    name: str = ""
    strasse: str = ""
    hausnummer: str = ""
    plz: str = ""
    ort: str = ""
    land: str = ""


@dataclass
class Rechnung:
    iban: str = ""
    glaeubiger: Adresse = field(default_factory=Adresse)
    betrag: str = ""
    waehrung: str = ""
    schuldner: Optional[Adresse] = None
    referenztyp: str = ""
    referenz: str = ""
    mitteilung: str = ""
    rechnungsinfo: str = ""
    alternativverfahren: List[str] = field(default_factory=list)
    sprache: str = "de"


ADRESSFELDER = ("name", "strasse", "hausnummer", "plz", "ort", "land")
ADRESS_MAX = {"name": 70, "strasse": 70, "hausnummer": 16, "plz": 16, "ort": 35}
BEKANNTE_FELDER = (
    "glaeubiger", "betrag", "waehrung", "schuldner", "referenz",
    "mitteilung", "rechnungsinfo", "alternativverfahren", "sprache",
)
SPRACHEN = ("de", "fr", "it", "en")
WAEHRUNGEN = ("CHF", "EUR")
REFERENZTYPEN = ("QRR", "SCOR", "NON")
NICHT_ZAHLEN = frozenset({
    "NICHT ZUR ZAHLUNG VERWENDEN",
    "NE PAS UTILISER POUR LE PAIEMENT",
    "NON UTILIZZARE PER IL PAGAMENTO",
    "DO NOT USE FOR PAYMENT",
    "BETG DUVRAR PER IL PAJAMENT",
})
BETRAG_RE = re.compile(r"(0|[1-9][0-9]{0,8})\.[0-9]{2}")
# ohne Bindestrich nur vor genau 4 Ziffern (sonst wäre die britische PLZ «CH1 1AA» ein Fehler)
PLZ_PRAEFIX_RE = re.compile(r"(?:(?:CH|LI|FL)\s*(?=[0-9]{4}$)|(?:CH|LI|FL|D|DE|A|AT|F|FR|I|IT)\s*-\s*)", re.IGNORECASE)
HAUSNUMMER_IN_STRASSE_RE = re.compile(r"[0-9][A-Za-z]?$")
POSTFACH_RE = re.compile(r"(Postfach|Case postale|Casella postale|P\.?\s?O\.?\s?Box)\b", re.IGNORECASE)
# ISO 3166-1 Alpha-2, 249 offizielle Codes (ohne XK und andere benutzerdefinierte Codes)
LAENDER = frozenset("""
AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ
CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR
GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO
JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR
MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO
RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV
TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
""".split())


def lade_json(text: str) -> dict:
    try:
        daten = json.loads(text)
    except json.JSONDecodeError as e:
        raise EingabeFehler(f"kein gültiges JSON: {e}") from e
    except RecursionError as e:
        raise EingabeFehler("JSON zu tief verschachtelt") from e
    except ValueError as e:  # z.B. Zahl mit zu vielen Ziffern
        raise EingabeFehler(f"JSON nicht lesbar: {e}") from e
    if not isinstance(daten, dict):
        raise EingabeFehler("JSON muss ein Objekt sein, also mit { beginnen")
    return daten


def _text(wert, feld: str, funde: List[Fund]) -> str:
    """Textwert: fehlt = leer; NFC-normalisiert, ohne Leerraum am Rand. Zahl usw. = Fehler."""
    if wert is None:
        return ""
    if not isinstance(wert, str):
        funde.append(Fund(feld, FEHLER, "muss Text sein", "Wert in Anführungszeichen schreiben"))
        return ""
    try:
        wert.encode("utf-8")
    except UnicodeEncodeError:
        funde.append(Fund(feld, FEHLER, "enthält ein ungültiges Zeichen (einzelnes Surrogat, z.B. \\ud800)",
                          "Zeichen entfernen oder durch ein gültiges ersetzen"))
        return ""
    return unicodedata.normalize("NFC", wert).strip()


def _objekt(wert, feld: str, funde: List[Fund]) -> dict:
    if wert is None:
        return {}
    if not isinstance(wert, dict):
        funde.append(Fund(feld, FEHLER, "muss ein Objekt sein", "{ … }"))
        return {}
    return wert


def _unbekannte(daten: dict, bekannt, praefix: str, funde: List[Fund]) -> None:
    for schluessel in daten:
        if schluessel not in bekannt:
            funde.append(Fund(f"{praefix}{schluessel}", HINWEIS, "unbekanntes Feld, wird ignoriert"))


def _adresse(daten: dict, praefix: str, funde: List[Fund], extra=()) -> Adresse:
    _unbekannte(daten, ADRESSFELDER + tuple(extra), praefix + ".", funde)
    return Adresse(**{f: _text(daten.get(f), f"{praefix}.{f}", funde) for f in ADRESSFELDER})


def _auto_referenz(typ: str, basis: str, funde: List[Fund]) -> str:
    erzeuger = {"QRR": qrr_erzeugen, "SCOR": scor_erzeugen}.get(typ)
    if erzeuger is None:
        funde.append(Fund("referenz.wert", FEHLER, "«auto» nur bei Typ QRR oder SCOR", "Wert leer lassen"))
        return ""
    try:
        referenz = erzeuger(basis)
        entfernt = entfernte_buchstaben(basis) if typ == "SCOR" else ""
        if entfernt:
            funde.append(Fund("referenz.basis", HINWEIS, f"Zeichen entfernt, die in einer Creditor-Referenz nicht vorkommen: {entfernt}",
                              "nur A–Z und 0–9 sind erlaubt"))
        return referenz
    except ValueError as e:
        funde.append(Fund("referenz.basis", FEHLER, f"keine Referenz erzeugbar: {e}"))
        return ""


def aus_json(daten: dict) -> Tuple[Rechnung, List[Fund]]:
    """Rechnungs-JSON → Rechnung. Liefert Funde zu Struktur und unbekannten Feldern."""
    funde: List[Fund] = []
    _unbekannte(daten, BEKANNTE_FELDER, "", funde)
    r = Rechnung()
    if daten.get("glaeubiger") is None:
        funde.append(Fund("glaeubiger", FEHLER, PFLICHTFELD, "Objekt mit iban, name, plz, ort, land"))
    g = _objekt(daten.get("glaeubiger"), "glaeubiger", funde)
    r.iban = normalisiere_iban(_text(g.get("iban"), "glaeubiger.iban", funde))
    r.glaeubiger = _adresse(g, "glaeubiger", funde, extra=("iban",))
    r.betrag = _text(daten.get("betrag"), "betrag", funde)
    r.waehrung = _text(daten.get("waehrung"), "waehrung", funde)
    s = _objekt(daten.get("schuldner"), "schuldner", funde)
    r.schuldner = _adresse(s, "schuldner", funde) if s else None
    if r.schuldner is not None and not any(getattr(r.schuldner, f) for f in ADRESSFELDER):
        r.schuldner = None  # Objekt ohne Inhalt = Schuldner offen
        funde.append(Fund("schuldner", HINWEIS, "Schuldner offen: der Zahler trägt Name und Adresse selbst ein"))
    ref = _objekt(daten.get("referenz"), "referenz", funde)
    _unbekannte(ref, ("typ", "wert", "basis"), "referenz.", funde)
    r.referenztyp = _text(ref.get("typ"), "referenz.typ", funde).upper()
    wert = re.sub(r"\s+", "", _text(ref.get("wert"), "referenz.wert", funde))
    if wert == "auto":
        wert = _auto_referenz(r.referenztyp, _text(ref.get("basis"), "referenz.basis", funde), funde)
    r.referenz = wert
    r.mitteilung = _text(daten.get("mitteilung"), "mitteilung", funde)
    r.rechnungsinfo = _text(daten.get("rechnungsinfo"), "rechnungsinfo", funde)
    alt = daten.get("alternativverfahren")
    if isinstance(alt, list):
        r.alternativverfahren = [_text(a, f"alternativverfahren[{i}]", funde) for i, a in enumerate(alt, 1)]
    elif alt is not None:
        funde.append(Fund("alternativverfahren", FEHLER, "muss eine Liste sein", '["eBill/B/…"]'))
    r.sprache = _text(daten.get("sprache"), "sprache", funde) or "de"
    return r, funde


def _laenge(text: str) -> int:
    """Zeichen nach NFC-Normalisierung (IG-Längen 70, 140, 100 …)."""
    return len(unicodedata.normalize("NFC", text))


def _zeichen_erlaubt(c: str) -> bool:
    """IG24 §4.1.1: U+0020–U+007E, U+00A0–U+017F, U+0218–U+021B, U+20AC."""
    o = ord(c)
    return 0x20 <= o <= 0x7E or 0xA0 <= o <= 0x17F or 0x218 <= o <= 0x21B or o == 0x20AC


def _zeichen_name(c: str) -> str:
    return f"U+{ord(c):04X}" + (f" «{c}»" if c.isprintable() else "")


def _pruefe_zeichen(feld: str, text: str, funde: List[Fund]) -> None:
    for c in text:
        if not _zeichen_erlaubt(c):
            funde.append(Fund(feld, FEHLER, f"unerlaubtes Zeichen {_zeichen_name(c)}",
                              "nur lateinische Zeichen gemäss IG 4.1.1, keine Zeilenumbrüche"))
            break
    if "\u00a0" in text:
        funde.append(Fund(feld, HINWEIS, "geschütztes Leerzeichen (U+00A0)", "normales Leerzeichen verwenden"))
    if "\u00ad" in text:
        funde.append(Fund(feld, HINWEIS, "weicher Trennstrich (U+00AD)", "entfernen"))


def _pruefe_adresse(a: Adresse, praefix: str, funde: List[Fund]) -> None:
    for f in ("name", "plz", "ort", "land"):
        if not getattr(a, f):
            funde.append(Fund(f"{praefix}.{f}", FEHLER, PFLICHTFELD))
    for f, maximum in ADRESS_MAX.items():
        wert = getattr(a, f)
        if _laenge(wert) > maximum:
            funde.append(Fund(f"{praefix}.{f}", FEHLER, f"{_laenge(wert)} Zeichen, höchstens {maximum}"))
        _pruefe_zeichen(f"{praefix}.{f}", wert, funde)
    if a.land and a.land not in LAENDER:
        korrektur = a.land.upper() if a.land.upper() in LAENDER else "zwei Grossbuchstaben, z.B. CH"
        funde.append(Fund(f"{praefix}.land", FEHLER, f"«{a.land}» ist kein Ländercode nach ISO 3166-1", korrektur))
    praefix_treffer = PLZ_PRAEFIX_RE.match(a.plz)
    if praefix_treffer:
        funde.append(Fund(f"{praefix}.plz", FEHLER, "PLZ ohne Länderpräfix", a.plz[praefix_treffer.end():]))
    if not a.hausnummer and HAUSNUMMER_IN_STRASSE_RE.search(a.strasse) and not POSTFACH_RE.match(a.strasse):
        funde.append(Fund(f"{praefix}.strasse", HINWEIS, "Hausnummer steht im Feld strasse",
                          "Nummer ins Feld hausnummer verschieben"))


def _pruefe_iban(iban: str, funde: List[Fund]) -> bool:
    feld = "glaeubiger.iban"
    if not iban:
        funde.append(Fund(feld, FEHLER, PFLICHTFELD))
    elif iban != iban.upper():
        funde.append(Fund(feld, FEHLER, "IBAN in Grossbuchstaben schreiben", iban.upper()))
    elif len(iban) != 21:
        funde.append(Fund(feld, FEHLER, f"{len(iban)} Zeichen, verlangt sind 21"))
    elif iban[:2] not in ("CH", "LI"):
        funde.append(Fund(feld, FEHLER, "nur Konten in der Schweiz (CH) oder in Liechtenstein (LI)"))
    elif not IBAN_CH_LI_RE.fullmatch(iban):
        funde.append(Fund(feld, FEHLER, "Aufbau ungültig: nach CH/LI folgen 2 Prüfziffern, 5 Ziffern Bankenclearing "
                                        "und 12 Zeichen A–Z/0–9 für die Kontonummer"))
    elif not _pruefziffern_ok(iban):
        funde.append(Fund(feld, FEHLER, "Prüfziffern 00, 01 und 99 sind nicht erlaubt (erlaubt: 02–98)"))
    elif not iban_pruefsumme_ok(iban):
        funde.append(Fund(feld, FEHLER, "Prüfsumme falsch (Modulo 97)", "IBAN auf Tippfehler prüfen"))
    else:
        return True
    return False


def _pruefe_referenz(r: Rechnung, qr_iban: Optional[bool], funde: List[Fund]) -> None:
    typ, ref = r.referenztyp, r.referenz
    if typ not in REFERENZTYPEN:
        funde.append(Fund("referenz.typ", FEHLER, "muss QRR, SCOR oder NON sein"))
        return
    if qr_iban is True and typ != "QRR":
        funde.append(Fund("referenz.typ", FEHLER, "QR-IBAN verlangt Referenztyp QRR",
                          "typ QRR, wert «auto» mit basis"))
    if qr_iban is False and typ == "QRR":
        funde.append(Fund("referenz.typ", FEHLER, "QRR nur mit QR-IBAN", "SCOR oder NON verwenden"))
    if typ == "QRR":
        if not ref:
            funde.append(Fund("referenz.wert", FEHLER, "QR-Referenz fehlt", "wert angeben oder «auto» mit basis"))
        elif ref == "0" * 27:
            funde.append(Fund("referenz.wert", FEHLER, "QR-Referenz darf nicht nur aus Nullen bestehen"))
        elif not QRR_RE.fullmatch(ref):
            funde.append(Fund("referenz.wert", FEHLER, f"QR-Referenz braucht 27 Ziffern, hat {len(ref)} Zeichen"))
        elif not qrr_gueltig(ref):
            funde.append(Fund("referenz.wert", FEHLER, "Prüfziffer der QR-Referenz falsch",
                              "Tippfehler suchen oder mit «auto» neu erzeugen"))
    elif typ == "SCOR":
        if not ref:
            funde.append(Fund("referenz.wert", FEHLER, "Creditor-Referenz fehlt", "wert angeben oder «auto» mit basis"))
        elif not scor_gueltig(ref):
            funde.append(Fund("referenz.wert", FEHLER,
                              "Creditor-Referenz ungültig (RF + 2 Prüfziffern 02–98 + bis 21 Zeichen A–Z, 0–9)",
                              "Tippfehler suchen oder mit «auto» neu erzeugen"))
    elif ref:
        funde.append(Fund("referenz.wert", FEHLER, "bei NON muss die Referenz leer sein"))


def _pruefe_betrag(r: Rechnung, funde: List[Fund]) -> None:
    if not r.betrag:
        funde.append(Fund("betrag", HINWEIS, "Betrag offen: der Zahler trägt ihn selbst ein"))
    elif not BETRAG_RE.fullmatch(r.betrag):
        funde.append(Fund("betrag", FEHLER, "Format ungültig",
                          "Punkt und zwei Dezimalstellen, ohne Tausendertrenner, 0.01 bis 999999999.99, z.B. 1250.50"))
    elif r.betrag == "0.00" and r.mitteilung not in NICHT_ZAHLEN:
        funde.append(Fund("betrag", FEHLER, "0.00 nur mit Mitteilung «NICHT ZUR ZAHLUNG VERWENDEN»",
                          "Betrag angeben oder leer lassen"))


def _pruefe_texte(r: Rechnung, funde: List[Fund]) -> None:
    _pruefe_zeichen("mitteilung", r.mitteilung, funde)
    _pruefe_zeichen("rechnungsinfo", r.rechnungsinfo, funde)
    gesamt = _laenge(r.mitteilung) + _laenge(r.rechnungsinfo)
    if gesamt > 140:
        funde.append(Fund("mitteilung", FEHLER, f"Mitteilung und Rechnungsinfo zusammen {gesamt} Zeichen, höchstens 140",
                          f"{gesamt - 140} Zeichen kürzen"))
    if r.rechnungsinfo and not r.rechnungsinfo.startswith("//"):
        funde.append(Fund("rechnungsinfo", FEHLER, "muss mit // beginnen", "z.B. //S1/10/R-2026-0042"))
    if len(r.alternativverfahren) > 2:
        funde.append(Fund("alternativverfahren", FEHLER, f"{len(r.alternativverfahren)} Einträge, höchstens 2"))
    for i, eintrag in enumerate(r.alternativverfahren, 1):
        feld = f"alternativverfahren[{i}]"
        if not eintrag:
            funde.append(Fund(feld, FEHLER, LEERER_EINTRAG, "entfernen"))
        elif _laenge(eintrag) > 100:
            funde.append(Fund(feld, FEHLER, f"{_laenge(eintrag)} Zeichen, höchstens 100"))
        _pruefe_zeichen(feld, eintrag, funde)


def pruefe_felder(r: Rechnung) -> List[Fund]:
    """Alle Feldregeln nach IG24 ausser der Gesamtlänge des Datensatzes."""
    funde: List[Fund] = []
    iban_ok = _pruefe_iban(r.iban, funde)
    qr_iban = ist_qr_iban(r.iban) if iban_ok else None
    _pruefe_adresse(r.glaeubiger, "glaeubiger", funde)
    if r.schuldner is not None:
        _pruefe_adresse(r.schuldner, "schuldner", funde)
    _pruefe_betrag(r, funde)
    if r.waehrung not in WAEHRUNGEN:
        funde.append(Fund("waehrung", FEHLER, "muss CHF oder EUR sein"))
    elif r.waehrung == "EUR" and (qr_iban or r.referenztyp == "QRR"):
        funde.append(Fund("waehrung", FEHLER, "QR-IBAN und QR-Referenz nur in CHF (IG 2.4)",
                          "CHF verwenden oder normale IBAN mit SCOR bzw. NON"))
    elif r.waehrung == "EUR" and (r.schuldner is not None or r.mitteilung):
        funde.append(Fund("waehrung", HINWEIS,
                          "EUR: Schuldner und Mitteilung werden ab IG 2.4 nicht garantiert weitergeleitet"))
    _pruefe_referenz(r, qr_iban, funde)
    _pruefe_texte(r, funde)
    if r.sprache not in SPRACHEN:
        funde.append(Fund("sprache", FEHLER, "muss de, fr, it oder en sein"))
    return funde


def exit_code(funde: List[Fund]) -> int:
    if any(f.schwere == FEHLER for f in funde):
        return 2
    return 1 if funde else 0


MAX_DATENSATZ_BYTES = 997  # IG24 §6, inkl. Zeilenumbrüche, als UTF-8-Bytes gezählt
LEER_7 = [""] * 7


def _adresszeilen(a: Optional[Adresse]) -> List[str]:
    if a is None:
        return list(LEER_7)
    return ["S", a.name, a.strasse, a.hausnummer, a.plz, a.ort, a.land]


def datensatz(r: Rechnung) -> str:
    """Swiss-QR-Code-Datensatz nach IG24 Tabelle 8: LF als Trenner, kein Umbruch am Ende."""
    zeilen = ["SPC", "0200", "1", r.iban]
    zeilen += _adresszeilen(r.glaeubiger)
    zeilen += LEER_7  # endgültiger Zahlungsempfänger, reserviert
    zeilen += [r.betrag, r.waehrung]
    zeilen += _adresszeilen(r.schuldner)
    zeilen += [r.referenztyp, r.referenz, r.mitteilung, "EPD"]
    if r.rechnungsinfo or r.alternativverfahren:
        zeilen += [r.rechnungsinfo] + list(r.alternativverfahren)
    return "\n".join(zeilen)


def pruefe_laenge(text: str) -> List[Fund]:
    n = len(text.encode("utf-8"))
    if n > MAX_DATENSATZ_BYTES:
        return [Fund("datensatz", FEHLER, f"{n} Bytes, höchstens {MAX_DATENSATZ_BYTES}",
                     f"{n - MAX_DATENSATZ_BYTES} Bytes kürzen, z.B. in Mitteilung oder Adressen")]
    return []


def pruefe(r: Rechnung) -> List[Fund]:
    """Alle Regeln inklusive Gesamtlänge des erzeugten Datensatzes."""
    return pruefe_felder(r) + pruefe_laenge(datensatz(r))


FESTE_ZEILEN = ((1, "SPC"), (2, "0200"), (3, "1"), (31, "EPD"))


def _trenne_zeilen(text: str, funde: List[Fund]) -> Tuple[Optional[List[str]], str]:
    """LF oder CR+LF, durchgehend gleich. Nur CR oder gemischt = Fehler."""
    if "\r\n" in text:
        rest = text.replace("\r\n", "")
        if "\r" in rest or "\n" in rest:
            funde.append(Fund("datensatz", FEHLER, "Zeilenumbrüche gemischt", "durchgehend LF oder CR+LF"))
            return None, ""
        return text.split("\r\n"), "\r\n"
    if "\r" in text:
        funde.append(Fund("datensatz", FEHLER, "nur CR als Zeilenumbruch ist nicht erlaubt", "LF oder CR+LF"))
        return None, ""
    return text.split("\n"), "\n"


def _lies_adresse(zeilen: List[str], praefix: str, nr: int, funde: List[Fund]) -> Optional[Adresse]:
    """7 Zeilen ab Adresstyp; nr = Zeilennummer des Adresstyps (für Meldungen)."""
    if zeilen[0] == "K":
        funde.append(Fund(f"zeile {nr}", FEHLER, f"{praefix}: Adresstyp K (kombiniert) ist seit IG 2.3 nicht mehr erlaubt",
                          "strukturierte Adresse, Typ S"))
        return None
    if zeilen[0] != "S":
        funde.append(Fund(f"zeile {nr}", FEHLER, f"{praefix}: Adresstyp «{zeilen[0]}» ungültig", "S"))
        return None
    return Adresse(*zeilen[1:7])


def lies_datensatz(text: str) -> Tuple[Optional[Rechnung], List[Fund]]:
    """QR-Datensatz → Rechnung plus Funde. Bei Strukturfehlern ist die Rechnung None."""
    funde: List[Fund] = []
    zeilen, trenner = _trenne_zeilen(text, funde)
    if zeilen is None:
        return None, funde
    while len(zeilen) > 31 and zeilen[-1] == "":
        zeilen.pop()  # leere Zeilen nach EPD werden akzeptiert
    if len(zeilen) < 31:
        funde.append(Fund("datensatz", FEHLER, f"{len(zeilen)} Zeilen, mindestens 31 verlangt", "fehlende Zeilen ergänzen"))
        return None, funde
    if len(zeilen) > 34:
        funde.append(Fund("datensatz", FEHLER, f"{len(zeilen)} Zeilen, höchstens 34 erlaubt"))
        return None, funde
    for nr, soll in FESTE_ZEILEN:
        if zeilen[nr - 1] != soll:
            funde.append(Fund(f"zeile {nr}", FEHLER, f"«{zeilen[nr - 1]}» statt «{soll}»"))
    if funde:
        return None, funde
    glaeubiger = _lies_adresse(zeilen[4:11], "Gläubiger", 5, funde)
    if any(zeilen[11:18]):
        funde.append(Fund("zeile 12", FEHLER, "endgültiger Zahlungsempfänger (Zeilen 12–18) muss leer sein"))
    schuldner = _lies_adresse(zeilen[20:27], "Schuldner", 21, funde) if any(zeilen[20:27]) else None
    if funde:
        return None, funde
    r = Rechnung(
        iban=zeilen[3], glaeubiger=glaeubiger, betrag=zeilen[18], waehrung=zeilen[19], schuldner=schuldner,
        referenztyp=zeilen[27], referenz=zeilen[28], mitteilung=zeilen[29],
        rechnungsinfo=zeilen[31] if len(zeilen) > 31 else "", alternativverfahren=zeilen[32:],
    )
    rand = [Fund(f"zeile {nr}", HINWEIS, "Leerzeichen am Rand", "entfernen, IG 4.1.3")
            for nr, z in enumerate(zeilen, 1) if z != z.strip(" ")]
    return r, pruefe_felder(r) + rand + pruefe_laenge(trenner.join(zeilen))


def _adresse_json(a: Adresse) -> Dict[str, str]:
    return {f: getattr(a, f) for f in ADRESSFELDER}


def als_json(r: Rechnung) -> dict:
    """Rechnung → Rechnungs-JSON (ohne sprache, die nicht im Datensatz steht)."""
    daten = {"glaeubiger": {"iban": r.iban, **_adresse_json(r.glaeubiger)}, "betrag": r.betrag, "waehrung": r.waehrung}
    if r.schuldner is not None:
        daten["schuldner"] = _adresse_json(r.schuldner)
    daten["referenz"] = {"typ": r.referenztyp, "wert": r.referenz}
    daten["mitteilung"] = r.mitteilung
    daten["rechnungsinfo"] = r.rechnungsinfo
    daten["alternativverfahren"] = list(r.alternativverfahren)
    return daten


def als_tabelle(r: Rechnung) -> List[str]:
    zeilen = [("glaeubiger.iban", vierergruppen(r.iban))]
    zeilen += [(f"glaeubiger.{f}", getattr(r.glaeubiger, f)) for f in ADRESSFELDER]
    zeilen += [("betrag", r.betrag or "(offen)"), ("waehrung", r.waehrung)]
    if r.schuldner is None:
        zeilen.append(("schuldner", "(offen)"))
    else:
        zeilen += [(f"schuldner.{f}", getattr(r.schuldner, f)) for f in ADRESSFELDER]
    zeilen += [("referenz.typ", r.referenztyp), ("referenz.wert", druckform_referenz(r.referenztyp, r.referenz))]
    zeilen += [("mitteilung", r.mitteilung), ("rechnungsinfo", r.rechnungsinfo)]
    zeilen += [(f"alternativverfahren[{i}]", a) for i, a in enumerate(r.alternativverfahren, 1)]
    return [f"{feld:<24}{wert}".rstrip() for feld, wert in zeilen]


SVG_HINWEIS = "SVG braucht qrbill (pip install qrbill, Python ≥ 3.10)"


class SvgNichtVerfuegbar(Exception):
    """qrbill ist nicht installiert oder nicht importierbar."""


def _qrbill_adresse(a: Adresse) -> Dict[str, str]:
    """Nur strukturierte Felder (Typ S), nie line1/line2; leere Felder weglassen."""
    werte = {"name": a.name, "street": a.strasse, "house_num": a.hausnummer,
             "pcode": a.plz, "city": a.ort, "country": a.land}
    return {k: v for k, v in werte.items() if v}


def qrbill_argumente(r: Rechnung) -> dict:
    """Argumente für qrbill.QRBill aus einer bereits geprüften Rechnung."""
    return {
        "account": r.iban,
        "creditor": _qrbill_adresse(r.glaeubiger),
        "amount": r.betrag or None,
        "currency": r.waehrung,
        "debtor": _qrbill_adresse(r.schuldner) if r.schuldner is not None else None,
        "reference_number": r.referenz or None,
        "additional_information": r.mitteilung,
        "billing_information": r.rechnungsinfo,
        "alt_procs": list(r.alternativverfahren),
        "language": r.sprache,
    }


def erzeuge_svg(r: Rechnung) -> str:
    """Zahlteil mit Empfangsschein als SVG-Text. ValueError von qrbill wird weitergereicht."""
    try:
        from qrbill import QRBill
    except Exception as e:  # fehlt oder ist defekt (ImportError, SyntaxError …): wie «nicht installiert»
        raise SvgNichtVerfuegbar(SVG_HINWEIS) from e
    puffer = io.StringIO()
    QRBill(**qrbill_argumente(r)).as_svg(puffer)
    return puffer.getvalue()


class UsageError(Exception):
    """Aufruffehler (statt argparse-Exit 2, das mit «Fehler in den Daten» kollidiert)."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def _lies_datei(name: str, stdin) -> str:
    try:
        if name == "-":
            return stdin.read()
        return Path(name).read_bytes().decode("utf-8-sig")  # Bytes: CR/LF bleiben unverändert
    except (OSError, UnicodeDecodeError) as e:
        raise EingabeFehler(f"{name}: {e}") from e


def _pruefe_json(daten: dict) -> Tuple[Rechnung, List[Fund]]:
    """aus_json plus alle Regeln; «Pflichtfeld fehlt» und «leerer Eintrag» entfallen, wenn das Feld schon als Fehler gemeldet ist (kein Doppelfund)."""
    r, funde = aus_json(daten)
    bereits_gemeldet = {f.feld for f in funde if f.schwere == FEHLER}
    regeln = [f for f in pruefe(r) if not (f.feld in bereits_gemeldet and f.meldung in (PFLICHTFELD, LEERER_EINTRAG))]
    return r, funde + regeln


def _lade_rechnung(name: str, stdin) -> Tuple[Rechnung, List[Fund]]:
    return _pruefe_json(lade_json(_lies_datei(name, stdin)))


def _schreibe_funde(funde: List[Fund], strom) -> None:
    for f in funde:
        strom.write(f.format() + "\n")


def _schreibe_referenz(r: Rechnung, out) -> None:
    if r.referenztyp in ("QRR", "SCOR") and r.referenz:
        out.write(f"Referenz: {druckform_referenz(r.referenztyp, r.referenz)}\n")


def _cmd_pruefen(args, stdin, out) -> int:
    r, funde = _lade_rechnung(args.datei, stdin)
    _schreibe_funde(funde, out)
    code = exit_code(funde)
    if code < 2:
        out.write("Gültig.\n" if code == 0 else "Gültig, mit Hinweisen.\n")
        _schreibe_referenz(r, out)
    return code


def _cmd_erstellen(args, out, err) -> int:
    pfad = Path(args.datei)
    if pfad.suffix.lower() != ".json":
        err.write("qr_bill: Eingabe muss eine .json-Datei sein\n")
        return 3
    r, funde = _lade_rechnung(args.datei, None)
    _schreibe_funde(funde, out)
    code = exit_code(funde)
    if code == 2:
        out.write("Nichts geschrieben: zuerst die Fehler beheben.\n")
        return 2
    svg: Optional[str] = None
    try:
        svg = erzeuge_svg(r)
    except SvgNichtVerfuegbar:
        pass
    except Exception as e:  # qrbill kann auch TypeError, KeyError usw. werfen
        grund = str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"
        out.write(Fund("svg", FEHLER, f"qrbill lehnt die Daten ab: {grund}").format() + "\n")
        out.write("Nichts geschrieben.\n")
        return 2
    ziele = {pfad.with_suffix(".txt"): datensatz(r).encode("utf-8")}
    svg_pfad = pfad.with_suffix(".svg")
    if svg is not None:
        ziele[svg_pfad] = svg.encode("utf-8")
    vorhanden = [p.name for p in ziele if p.exists()]
    if vorhanden and not args.ueberschreiben:
        err.write(f"qr_bill: {', '.join(vorhanden)} existiert bereits; mit --ueberschreiben ersetzen\n")
        return 3
    veraltet = svg is None and svg_pfad.exists()
    if veraltet and not args.ueberschreiben:
        err.write(f"qr_bill: veraltetes SVG vorhanden: löschen oder --ueberschreiben ({svg_pfad.name})\n")
        return 3
    vorher: Dict[Path, Optional[bytes]] = {}
    try:
        for p in ziele:
            vorher[p] = p.read_bytes() if p.exists() else None
        for p, inhalt in ziele.items():
            p.write_bytes(inhalt)
        if veraltet:
            svg_pfad.unlink()
    except OSError as e:
        for p, alt in vorher.items():  # alles zurücknehmen: keine halbe Ausgabe
            try:
                if alt is None:
                    p.unlink()
                else:
                    p.write_bytes(alt)
            except OSError:
                pass
        err.write(f"qr_bill: {e}\n")
        return 3
    for p in ziele:
        out.write(f"Geschrieben: {p}\n")
    if veraltet:
        out.write(f"Hinweis: veraltetes SVG {svg_pfad.name} entfernt\n")
    if svg is None:
        out.write(f"Hinweis: {SVG_HINWEIS}\n")
    _schreibe_referenz(r, out)
    return code


def _cmd_lesen(args, stdin, out, err) -> int:
    r, funde = lies_datensatz(_lies_datei(args.datei, stdin))
    if args.json:
        if r is not None:
            out.write(json.dumps(als_json(r), ensure_ascii=False, indent=2) + "\n")
        _schreibe_funde(funde, err)  # stdout bleibt reines JSON
    else:
        if r is not None:
            for zeile in als_tabelle(r):
                out.write(zeile + "\n")
        _schreibe_funde(funde, out)
    code = exit_code(funde)
    if code < 2 and not args.json:  # --json: stdout nur JSON, stderr nur Funde
        out.write("Gültig.\n" if code == 0 else "Gültig, mit Hinweisen.\n")
    return code


def _pruefe_fertige_referenz(typ: str, eingabe: str, out) -> Optional[int]:
    """Ist die Eingabe schon eine vollständige Referenz (QRR: 27 Ziffern, SCOR: RF + Prüfziffern + Rest), wird sie
    geprüft statt erzeugt. Liefert den Exit-Code oder None, wenn erzeugt werden soll."""
    kompakt = re.sub(r"\s+", "", eingabe)
    if typ == "QRR":
        if not QRR_RE.fullmatch(kompakt):
            return None
        ref, richtig = kompakt, (kompakt[:26] + qrr_pruefziffer(kompakt[:26]))
        gueltig = qrr_gueltig(ref)
    else:
        ref = kompakt.upper()
        if not SCOR_RE.fullmatch(ref):
            return None
        gueltig = scor_gueltig(ref)
        try:
            richtig = scor_erzeugen(ref[4:])
        except ValueError:
            richtig = ref
    druck = druckform_referenz(typ, ref)
    if gueltig:
        out.write(f"{ref}  {druck}  gültig\n")
        return 0
    meldung = "nur aus Nullen" if ref == "0" * 27 else "Prüfziffer falsch"
    out.write(Fund(eingabe, FEHLER, meldung, f"Druckform {druck}; mit richtiger Prüfziffer {druckform_referenz(typ, richtig)}").format() + "\n")
    return 2


def _cmd_referenz(args, out) -> int:
    typ, erzeuger = ("QRR", qrr_erzeugen) if args.typ == "qrr" else ("SCOR", scor_erzeugen)
    code = 0
    for eingabe in args.werte:
        geprueft = _pruefe_fertige_referenz(typ, eingabe, out)
        if geprueft is not None:
            code = max(code, geprueft)
            continue
        try:
            ref = erzeuger(eingabe)
        except ValueError as e:
            out.write(Fund(eingabe, FEHLER, str(e)).format() + "\n")
            code = 2
            continue
        out.write(f"{ref}  {druckform_referenz(typ, ref)}\n")
        entfernt = entfernte_buchstaben(eingabe) if typ == "SCOR" else ""
        if entfernt:
            out.write(Fund(eingabe, HINWEIS, f"Zeichen entfernt, die in einer Creditor-Referenz nicht vorkommen: {entfernt}").format() + "\n")
            code = max(code, 1)
    return code


def main(argv=None, stdin=None, out=None, err=None) -> int:
    stdin = stdin or sys.stdin
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="qr_bill", description="Erstellt und prüft Schweizer QR-Rechnungen (SIX IG QR-bill 2.4).",
                     allow_abbrev=False)
    befehle = parser.add_subparsers(dest="befehl", required=True, metavar="BEFEHL")
    p = befehle.add_parser("pruefen", help="Rechnungs-JSON prüfen")
    p.add_argument("datei", help="Rechnungs-JSON oder '-' für stdin")
    p = befehle.add_parser("erstellen", help="prüfen und DATEI.txt (+ DATEI.svg) neben die JSON schreiben")
    p.add_argument("datei")
    p.add_argument("--ueberschreiben", action="store_true", help="bestehende Ausgabedateien ersetzen")
    p = befehle.add_parser("lesen", help="QR-Datensatz zerlegen und prüfen")
    p.add_argument("datei", help="Datei mit dem QR-Text oder '-' für stdin")
    p.add_argument("--json", action="store_true", help="als Rechnungs-JSON ausgeben")
    p = befehle.add_parser("referenz", help="QR-Referenz (qrr) oder Creditor-Referenz (scor) erzeugen")
    p.add_argument("typ", type=str.lower, choices=("qrr", "scor"))
    p.add_argument("werte", nargs="+", metavar="WERT")
    try:
        args = parser.parse_args(argv)
    except UsageError as e:
        parser.print_usage(err)
        err.write(f"qr_bill: {e}\n")
        return 3
    try:
        if args.befehl == "pruefen":
            return _cmd_pruefen(args, stdin, out)
        if args.befehl == "erstellen":
            return _cmd_erstellen(args, out, err)
        if args.befehl == "lesen":
            return _cmd_lesen(args, stdin, out, err)
        return _cmd_referenz(args, out)
    except EingabeFehler as e:
        err.write(f"qr_bill: {e}\n")
        return 3
    except Exception as e:  # letzte Instanz: nie ein Traceback
        err.write(f"qr_bill: interner Fehler ({type(e).__name__}: {e})\n")
        return 3


if __name__ == "__main__":
    for _strom in (sys.stdout, sys.stderr):
        if hasattr(_strom, "reconfigure"):
            _strom.reconfigure(encoding="utf-8", errors="replace")
    if sys.stdin is None:
        _eingabe = io.StringIO("")
    else:
        # newline="": CR und LF unverändert lesen, damit «nur CR» erkannt wird
        _eingabe = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig", newline="")
    sys.exit(main(stdin=_eingabe))
