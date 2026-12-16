#!/usr/bin/python3
"""Réglage du trackball, sans root : org.gnome.desktop.peripherals.pointingstick.

Les vitesses sont en % de la vitesse de référence de Joseph (MOUSE_DPI=3000).
"""
import sys

from gi.repository import Gio

SCHEMA = "org.gnome.desktop.peripherals.pointingstick"

# Référence : avec MOUSE_DPI=3000, libinput multiplie les mouvements par 1000/3000
# (hors accélération). MOUSE_DPI est ignoré pour un pointing stick : on vise ce facteur.
FACTEUR_REFERENCE = 1000 / 3000

# Courbe de libinput 1.31 pour un pointing stick (filter-trackpoint-flat.c, speed_factor).
_HAUT, _BAS, _ECHELLE, _PUISSANCE = 435837.2, 0.04762636, 240.4549, 2.377168


def facteur(speed):
    u = ((speed + 1) / _ECHELLE) ** _PUISSANCE
    return _HAUT + (_BAS - _HAUT) / (1 + u)


def speed_pour(f):
    f = min(max(f, facteur(-1.0)), facteur(1.0))
    u = max(0.0, (f - _BAS) / (_HAUT - f))
    return min(max(_ECHELLE * u ** (1 / _PUISSANCE) - 1, -1.0), 1.0)


def lire_pourcent():
    return 100 * facteur(Gio.Settings.new(SCHEMA).get_double("speed")) / FACTEUR_REFERENCE


def appliquer_pourcent(pourcent):
    s = Gio.Settings.new(SCHEMA)
    s.set_double("speed", speed_pour(FACTEUR_REFERENCE * pourcent / 100))
    s.set_string("accel-profile", "flat")
    s.set_string("scroll-method", "none")  # sinon le clic du milieu ferait défiler
    Gio.Settings.sync()


def reinitialiser():
    s = Gio.Settings.new(SCHEMA)
    for cle in ("speed", "accel-profile", "scroll-method"):
        s.reset(cle)
    Gio.Settings.sync()


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "reset":
        reinitialiser()
    elif len(sys.argv) == 2:
        appliquer_pourcent(float(sys.argv[1].rstrip("%")))
    s = Gio.Settings.new(SCHEMA)
    print(f"Vitesse : {lire_pourcent():.0f} % de la référence "
          f"(speed {s.get_double('speed'):.3f}, profil {s.get_string('accel-profile')})")
