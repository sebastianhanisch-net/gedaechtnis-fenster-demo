"""Texte: Lesestufen und „am Original prüfen“ bei der Literatur, keine Verweise auf Unveröffentlichtes, echte Umlaute, keine Literaturzahlen."""

import re
from pathlib import Path

import pytest

import gdf_texte as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
PY = [ROOT / "app.py", *sorted(ROOT.glob("gdf_*.py"))]
TEXTDATEIEN = [ROOT / "README.md", *PY, ROOT / "requirements.txt"]


@pytest.mark.parametrize("text", [T.LITERATUR, README], ids=["App", "README"])
def test_literatur_mit_lesestufe_und_vorbehalt(text):
    assert "am Original" in text
    # alle drei Arbeiten sind nur in der Kurzfassung gelesen; höhere Lesestufen und Aussagen, die dort nicht stehen, sind ausgeschlossen
    assert "nur Kurzfassung" in text and "nur Teile gelesen" not in text
    assert "beliebig schlecht" not in text and "hinreichende Bedingung" not in text
    for name in ("Kara", "Singh", "Hausknecht"):
        assert name in text
    for adresse in ("arxiv.org/abs/2010.07452", "arxiv.org/abs/1507.06527"):
        assert adresse in text


@pytest.mark.parametrize("text", [T.VERWANDT, README], ids=["App", "README"])
def test_verwandte_demos(text):
    for adresse in ("github.com/sebastian-hanisch/rnn-demo", "github.com/sebastian-hanisch/hmm-decode-demo",
                    "github.com/sebastianhanisch-net/verdeckter-zustand-demo"):
        assert adresse in text
    assert "gedaechtnisleiter" not in text                                # noch nicht veröffentlicht, deshalb kein Verweis


@pytest.mark.parametrize("datei", TEXTDATEIEN, ids=lambda p: p.name)
def test_keine_absoluten_pfade(datei):
    text = datei.read_text(encoding="utf-8")
    verboten = [r"C:\\", r"C:/", r"/c/Users"]
    for muster in verboten:
        assert not re.search(muster, text), muster


@pytest.mark.parametrize("datei", TEXTDATEIEN, ids=lambda p: p.name)
def test_echte_umlaute(datei):
    text = re.sub(r"https?://\S+", " ", datei.read_text(encoding="utf-8"))
    for wort in (r"\bfuer\b", r"\bueber\b", r"\bkoennen\b", r"\bwaehlt\b", r"\bzurueck\b", r"\bgehoert\b", r"Saatwert"):
        assert not re.search(wort, text, re.IGNORECASE), wort


def test_zufalls_seed_heisst_so():
    assert "Zufalls-Seed" in README
    assert "Saat" not in README


def test_geschwister_und_eigene_adressen():
    for repo in ("verdeckter-zustand-demo", "belief-demo", "belief-wertfunktion-demo", "punktbasiert-demo", "pomdp-lernen-demo",
                 "pomdp-verfahrenswahl-demo"):
        adresse = f"https://github.com/sebastianhanisch-net/{repo}"
        assert adresse in README and adresse in T.REIHE
    assert "https://sebastianhanisch-gedaechtnis-fenster-demo.streamlit.app/" in README
    assert "https://github.com/sebastianhanisch-net/gedaechtnis-fenster-demo" in README
    assert "Teil der Reihe „Teilbeobachtbare Entscheidungen“" in README and "Teil der Reihe „Teilbeobachtbare Entscheidungen“" in T.REIHE


def test_kern_wird_unveraendert_mitgeliefert():
    """Der gemeinsame Kern ist byte-gleich kopiert (Prüfsumme über die Zeilen, damit Zeilenenden keine Rolle spielen)."""
    import hashlib

    def summe(name):
        return hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    assert summe("rw_pomdp.py") == T.KERN_PRUEFSUMMEN["rw_pomdp.py"]
    assert summe("rw_rng.py") == T.KERN_PRUEFSUMMEN["rw_rng.py"]
