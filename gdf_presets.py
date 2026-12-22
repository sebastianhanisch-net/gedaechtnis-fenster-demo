"""Permalink (Begrenzen, Einrasten) und Schnellstart. Ein Preset setzt Aufgabe und Sensorgüte, also beide Regler."""

import math
from dataclasses import dataclass
from typing import Callable

import streamlit as st

import gdf_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object


def _aus(werte):
    """Nur einer der erlaubten Werte; alles andere ist ungültig und wird ignoriert."""
    def cast(value):
        if value in werte:
            return value
        raise ValueError(value)
    return cast


def _zahl(value):
    x = float(str(value).replace(",", "."))
    if not math.isfinite(x):
        raise ValueError(value)
    return x


def einrasten(aufgabe: str, q) -> float:
    """Nächste vorgerechnete Sensorgüte der Aufgabe (bei Gleichstand die kleinere)."""
    stufen = C.Q_STUFEN[aufgabe]
    return min(stufen, key=lambda w: (round(abs(w - float(q)), 9), w))


SETTING_SPECS = {
    "aufgabe": SettingSpec("aufgabe", _aus(C.AUFGABEN), C.DEFAULT_AUFGABE),
    "q": SettingSpec("q", _zahl, C.DEFAULT_Q[C.DEFAULT_AUFGABE]),
}
PRESET_KEYS = {"aufgabe": "aufgabe", "q": "q"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default
    st.session_state["q"] = einrasten(st.session_state["aufgabe"], st.session_state["q"])


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, eingerastet; Unlesbares wird ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                st.session_state[state_key] = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
    aufgabe = st.session_state.get("aufgabe", C.DEFAULT_AUFGABE)
    if "q" not in st.session_state:
        st.session_state["q"] = C.DEFAULT_Q[aufgabe]
    st.session_state["q"] = einrasten(aufgabe, st.session_state["q"])
    st.session_state["permalink_loaded"] = True


def aufgabe_gewechselt():
    """Rückruf des Aufgabenreglers: die Stufen der Sensorgüte hängen an der Aufgabe, also die Voreinstellung der neuen Aufgabe setzen."""
    st.session_state["q"] = C.DEFAULT_Q[st.session_state["aufgabe"]]


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = f"{value:g}" if state_key == "q" else str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(sk, SETTING_SPECS[sk].default) == preset[k] for k, sk in PRESET_KEYS.items()):
            return name
    return None


def sidebar_presets():
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")
