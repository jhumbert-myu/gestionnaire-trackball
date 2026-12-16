#!/usr/bin/python3
"""Réglage du trackball, sans root : org.gnome.desktop.peripherals.pointingstick.

Les vitesses sont en % de la vitesse de référence de Joseph (MOUSE_DPI=3000).
Usage : reglage.py [POURCENT | reset]
"""
import glob
import os
import sys

from gi.repository import Gio

SCHEMA = "org.gnome.desktop.peripherals.pointingstick"
NOM = "Compx 2.4G Receiver Mouse"
REGLE = "/etc/udev/rules.d/71-trackball-port.rules"

# Référence : avec MOUSE_DPI=3000, libinput multiplie les mouvements par 1000/3000
# (hors accélération). MOUSE_DPI est ignoré pour un pointing stick : on vise ce facteur.
FACTEUR_REFERENCE = 1000 / 3000

# Avec l'accélération, libinput ajoute un gain d'environ 2,4 sur un geste moyen
# (filter-trackpoint.c à 0,3 unité/ms). On le compense pour que 100 % reste comparable.
GAIN_ACCELERATION = 2.4

# Courbe de libinput 1.31 pour un pointing stick (speed_factor).
_HAUT, _BAS, _ECHELLE, _PUISSANCE = 435837.2, 0.04762636, 240.4549, 2.377168

settings = Gio.Settings.new(SCHEMA)


def facteur(speed):
    u = ((speed + 1) / _ECHELLE) ** _PUISSANCE
    return _HAUT + (_BAS - _HAUT) / (1 + u)


def speed_pour(f):
    f = min(max(f, facteur(-1.0)), facteur(1.0))
    u = max(0.0, (f - _BAS) / (_HAUT - f))
    return min(max(_ECHELLE * u ** (1 / _PUISSANCE) - 1, -1.0), 1.0)


def acceleration():
    return settings.get_string("accel-profile") != "flat"


def _base(accel):
    return FACTEUR_REFERENCE / (GAIN_ACCELERATION if accel else 1)


def minimum(accel):
    """Plus petite vitesse possible, en %, arrondie aux 5 % supérieurs."""
    return 5 * -(-100 * facteur(-1.0) / _base(accel) // 5)


def lire():
    return 100 * facteur(settings.get_double("speed")) / _base(acceleration())


def appliquer(pourcent, accel=False):
    settings.set_string("accel-profile", "adaptive" if accel else "flat")
    settings.set_string("scroll-method", "none")  # sinon le clic du milieu ferait défiler
    settings.set_double("speed", speed_pour(_base(accel) * pourcent / 100))


def reinitialiser():
    for cle in ("speed", "accel-profile", "scroll-method"):
        settings.reset(cle)


def regle_installee():
    return os.path.exists(REGLE)


def etat():
    """(récepteur branché, étiquette pointing stick active)"""
    for dossier in glob.glob("/sys/class/input/event*"):
        try:
            with open(f"{dossier}/device/name") as f:
                if f.read().strip() != NOM:
                    continue
            with open(f"{dossier}/dev") as f:
                numero = f.read().strip()
            with open(f"/run/udev/data/c{numero}") as f:
                return True, "E:ID_INPUT_POINTINGSTICK=1" in f.read().splitlines()
        except OSError:
            continue
    return False, False


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "reset":
        reinitialiser()
    elif len(sys.argv) == 2:
        appliquer(float(sys.argv[1].rstrip("%")), acceleration())
    Gio.Settings.sync()
    branche, separe = etat()
    print(f"Vitesse : {lire():.0f} % de la référence, accélération {'oui' if acceleration() else 'non'}")
    print(f"Récepteur {'branché' if branche else 'absent'}, "
          f"réglage séparé {'actif' if separe else 'inactif'}")
