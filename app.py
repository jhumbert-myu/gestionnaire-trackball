"""Gestionnaire trackball : interface GTK4 / libadwaita."""

import os
import random
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

import reglage  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.join(HERE, "root-helper.sh")
APP_ID = "fr.jhumbert.GestionnaireTrackball"

PREREGLAGES = [("Précis", 60), ("Normal", 100), ("Rapide", 160)]
MAXIMUM = 300
RAYON = 14


class ZoneEssai(Gtk.DrawingArea):
    """Une cible à cliquer, qui se déplace à chaque réussite."""

    def __init__(self, dire):
        super().__init__(content_height=200, hexpand=True, cursor=Gdk.Cursor.new_from_name("crosshair"))
        self.add_css_class("card")
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self.dire = dire
        self.cible = (0.5, 0.5)  # position relative dans la zone
        self.touches = 0
        self.set_draw_func(self.dessiner)
        clic = Gtk.GestureClick(button=0)
        clic.connect("pressed", self.on_clic)
        self.add_controller(clic)
        molette = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES)
        molette.connect("scroll", self.on_molette)
        self.add_controller(molette)

    def centre(self):
        marge = RAYON + 8
        return (marge + self.cible[0] * (self.get_width() - 2 * marge),
                marge + self.cible[1] * (self.get_height() - 2 * marge))

    def dessiner(self, _zone, cr, _largeur, _hauteur):
        x, y = self.centre()
        couleur = Adw.StyleManager.get_default().get_accent_color_rgba()
        for rayon, alpha in ((RAYON, 0.3), (RAYON / 2, 1)):
            cr.set_source_rgba(couleur.red, couleur.green, couleur.blue, alpha)
            cr.arc(x, y, rayon, 0, 6.2832)
            cr.fill()

    def on_clic(self, geste, _n, x, y):
        bouton = geste.get_current_button()
        if bouton == Gdk.BUTTON_MIDDLE:
            self.dire("Clic du milieu reçu")
        elif bouton == Gdk.BUTTON_PRIMARY:
            cx, cy = self.centre()
            if (x - cx) ** 2 + (y - cy) ** 2 <= RAYON ** 2:
                self.touches += 1
                self.cible = (random.random(), random.random())
                self.queue_draw()
                self.dire(f"Cibles touchées : {self.touches}")
            else:
                self.dire(f"À côté ! Cibles touchées : {self.touches}")

    def on_molette(self, _controleur, _dx, dy):
        if dy:
            self.dire("Molette : vers le bas" if dy > 0 else "Molette : vers le haut")
        return True  # la page ne défile pas pendant l'essai


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Gestionnaire trackball")
        self.set_default_size(520, 800)
        self.occupe = False
        self.sync = False  # vrai pendant la mise à jour de l'affichage

        self.toasts = Adw.ToastOverlay()
        view = Adw.ToolbarView()
        view.add_top_bar(Adw.HeaderBar())
        page = Adw.PreferencesPage()

        # État
        groupe = Adw.PreferencesGroup()
        self.etat_row = Adw.ActionRow()
        self.etat_icone = Gtk.Image()
        self.etat_row.add_prefix(self.etat_icone)
        self.installer_btn = Gtk.Button(label="Installer", valign=Gtk.Align.CENTER)
        self.installer_btn.add_css_class("suggested-action")
        self.installer_btn.connect("clicked", lambda *_: self.root("installer"))
        self.etat_row.add_suffix(self.installer_btn)
        groupe.add(self.etat_row)
        page.add(groupe)

        # Vitesse
        self.vitesse_groupe = Adw.PreferencesGroup(
            title="Vitesse", description="100 % = ta vitesse de référence. L'effet est immédiat.")
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.valeur = Gtk.Label()
        self.valeur.add_css_class("title-1")
        self.valeur.add_css_class("numeric")
        boite.append(self.valeur)
        self.ajustement = Gtk.Adjustment(lower=15, upper=MAXIMUM, step_increment=5, page_increment=20)
        self.curseur = Gtk.Scale(adjustment=self.ajustement, draw_value=False, hexpand=True)
        self.curseur.update_property([Gtk.AccessibleProperty.LABEL], ["Vitesse du trackball en pourcentage"])
        self.curseur.add_mark(100, Gtk.PositionType.BOTTOM, "Référence")
        self.ajustement.connect("value-changed", self.on_curseur)
        boite.append(self.curseur)
        ligne = Gtk.Box(spacing=8, homogeneous=True)
        for nom, pourcent in PREREGLAGES:
            btn = Gtk.Button(label=f"{nom} · {pourcent} %")
            btn.connect("clicked", lambda _b, p=pourcent: self.ajustement.set_value(p))
            ligne.append(btn)
        boite.append(ligne)
        retour = Gtk.Button(label="Revenir à ma vitesse de référence")
        retour.connect("clicked", self.on_reference)
        boite.append(retour)
        self.vitesse_groupe.add(boite)
        page.add(self.vitesse_groupe)

        self.accel_groupe = Adw.PreferencesGroup()
        self.accel_row = Adw.SwitchRow(
            title="Accélération",
            subtitle="Plus le geste est rapide, plus le curseur va loin")
        self.accel_row.connect("notify::active", self.on_accel)
        self.accel_groupe.add(self.accel_row)
        page.add(self.accel_groupe)

        # Essai
        groupe = Adw.PreferencesGroup(
            title="Zone d'essai", description="Clique la cible. La molette et le clic du milieu s'essaient aussi ici.")
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.essai_label = Gtk.Label(label="Cibles touchées : 0", xalign=0)
        self.essai_label.add_css_class("dim-label")
        boite.append(ZoneEssai(self.essai_label.set_label))
        boite.append(self.essai_label)
        groupe.add(boite)
        page.add(groupe)

        # Désinstallation
        self.retrait_groupe = Adw.PreferencesGroup()
        row = Adw.ActionRow(title="Désinstaller le réglage",
                            subtitle="Le trackball suit à nouveau la vitesse des souris (mot de passe demandé)")
        btn = Gtk.Button(label="Désinstaller", valign=Gtk.Align.CENTER)
        btn.add_css_class("destructive-action")
        btn.connect("clicked", self.on_desinstaller)
        row.add_suffix(btn)
        self.retrait_groupe.add(row)
        page.add(self.retrait_groupe)

        view.set_content(page)
        self.toasts.set_child(view)
        self.set_content(self.toasts)

        reglage.settings.connect("changed", lambda *_: self.afficher_vitesse())
        # /dev/input change quand on branche ou débranche ; udev étiquette juste après.
        self.surveillance = Gio.File.new_for_path("/dev/input").monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.surveillance.connect("changed", lambda *_: GLib.timeout_add(500, self.afficher_etat))
        self.afficher_vitesse()
        self.afficher_etat()

    # --- affichage ---------------------------------------------------------

    def afficher_vitesse(self):
        accel = reglage.acceleration()
        pourcent = reglage.lire()
        self.sync = True
        self.ajustement.set_lower(reglage.minimum(accel))
        if abs(self.ajustement.get_value() - pourcent) >= 0.5:
            self.ajustement.set_value(pourcent)
        self.accel_row.set_active(accel)
        self.sync = False
        self.valeur.set_label(f"{pourcent:.0f} %")

    def afficher_etat(self):
        installe = reglage.regle_installee()
        branche, separe = reglage.etat()
        if not installe:
            etat = ("dialog-warning-symbolic", "warning", "Réglage non installé",
                    "Le trackball suit la vitesse des souris. Mot de passe demandé une fois.")
        elif not branche:
            etat = ("dialog-warning-symbolic", "warning", "Récepteur non branché",
                    "La vitesse choisie s'appliquera au branchement.")
        elif not separe:
            etat = ("dialog-warning-symbolic", "warning", "Réglage pas encore actif",
                    "Débranche puis rebranche le récepteur.")
        else:
            etat = ("emblem-ok-symbolic", "success", "Récepteur branché, réglage actif",
                    "Si le trackball ne répond pas, vérifie son interrupteur.")
        icone, css, titre, detail = etat
        self.etat_icone.set_from_icon_name(icone)
        self.etat_icone.set_css_classes([css])
        self.etat_row.set_title(titre)
        self.etat_row.set_subtitle(detail)
        self.installer_btn.set_visible(not installe)
        self.installer_btn.set_sensitive(not self.occupe)
        for groupe in (self.vitesse_groupe, self.accel_groupe, self.retrait_groupe):
            groupe.set_sensitive(installe and not self.occupe)
        return GLib.SOURCE_REMOVE

    # --- actions -----------------------------------------------------------

    def on_curseur(self, ajustement):
        if not self.sync:
            reglage.appliquer(round(ajustement.get_value()), reglage.acceleration())

    def on_accel(self, row, _prop):
        if not self.sync:
            reglage.appliquer(round(self.ajustement.get_value()), row.get_active())

    def on_reference(self, _btn):
        reglage.appliquer(100)

    def on_desinstaller(self, _btn):
        dialogue = Adw.AlertDialog(
            heading="Désinstaller le réglage ?",
            body="La règle système est retirée et la vitesse du trackball revient à celle d'avant l'appli. "
                 "Tu pourras le réinstaller d'ici.")
        dialogue.add_response("non", "Annuler")
        dialogue.add_response("oui", "Désinstaller")
        dialogue.set_response_appearance("oui", Adw.ResponseAppearance.DESTRUCTIVE)
        dialogue.connect("response", lambda _d, r: self.root("desinstaller") if r == "oui" else None)
        dialogue.present(self)

    def root(self, action):
        self.occupe = True
        self.afficher_etat()

        def travail():
            r = subprocess.run(["pkexec", HELPER, action], capture_output=True, text=True)
            GLib.idle_add(self.root_fini, action, r)

        threading.Thread(target=travail, daemon=True).start()

    def root_fini(self, action, r):
        self.occupe = False
        if r.returncode == 0:
            if action == "installer":
                reglage.appliquer(100)
            else:
                reglage.reinitialiser()
            message = "Réglage installé" if action == "installer" else "Réglage désinstallé"
        elif r.returncode in (126, 127):
            message = "Mot de passe annulé, rien n'a changé"
        else:
            message = "Échec : " + (r.stderr.strip() or f"code {r.returncode}")
        self.toasts.add_toast(Adw.Toast(title=message, timeout=4))
        self.afficher_etat()
        GLib.timeout_add(1500, self.afficher_etat)  # le temps que le récepteur revienne


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        (self.get_active_window() or Window(self)).present()


if __name__ == "__main__":
    GLib.set_prgname(APP_ID)
    sys.exit(App().run(sys.argv))
