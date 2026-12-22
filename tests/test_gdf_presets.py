"""Presets und Permalink: Werte, Einrasten, Stufen je Aufgabe."""

import pytest

import gdf_constants as C
import gdf_presets as P


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_setzt_beide_regler_auf_gueltige_werte(name):
    preset = C.PRESETS[name]
    assert set(preset) == set(P.PRESET_KEYS)
    assert preset["aufgabe"] in C.AUFGABEN and preset["q"] in C.Q_STUFEN[preset["aufgabe"]]
    assert C.PRESET_HELP[name]


def test_presets_sind_verschieden_und_das_erste_ist_die_voreinstellung():
    werte = [(p["aufgabe"], p["q"]) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)
    assert werte[0] == (C.DEFAULT_AUFGABE, C.DEFAULT_Q[C.DEFAULT_AUFGABE])
    assert C.DEFAULT_Q[C.DEFAULT_AUFGABE] == P.SETTING_SPECS["q"].default


@pytest.mark.parametrize("aufgabe,q,erwartet", [("tiger", 0.85, 0.85), ("tiger", 0.86, 0.85), ("tiger", 0.1, 0.7), ("tiger", 1.0, 0.99),
                                                ("gang", 0.85, 0.9), ("gang", 0.8, 0.7), ("gang", 2.0, 1.0)])
def test_einrasten_auf_die_vorgerechneten_stufen(aufgabe, q, erwartet):
    assert P.einrasten(aufgabe, q) == erwartet


def test_jede_stufe_hat_eine_zeile_in_der_tabelle():
    import gdf_evaluation as E
    tab = E.lade_tabelle()
    for aufgabe in C.AUFGABEN:
        for q in C.Q_STUFEN[aufgabe]:
            assert E.fall(tab, aufgabe, q)["q"] == q
    assert len(tab["faelle"]) == sum(len(s) for s in C.Q_STUFEN.values())


@pytest.mark.parametrize("text,erlaubt", [("0,9", True), ("0.9", True), ("nan", False), ("inf", False), ("x", False)])
def test_sensorguete_aus_der_adresse(text, erlaubt):
    if erlaubt:
        assert P.SETTING_SPECS["q"].caster(text) == 0.9
    else:
        with pytest.raises(ValueError):
            P.SETTING_SPECS["q"].caster(text)
