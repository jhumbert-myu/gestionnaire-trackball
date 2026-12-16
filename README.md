# Gestionnaire trackball

Petite appli GTK4 / libadwaita pour régler la vitesse du trackball PORT Connect (récepteur « Compx 2.4G », USB 25a7:fa61) à part des autres souris.

## Lancer

- Touche Windows, puis « trackball » ou « souris » (après `./install.sh`).
- Terminal : `./gestionnaire-trackball`, ou `./reglage.py 80` pour fixer la vitesse à 80 %.

## Comment ça marche

GNOME applique la vitesse des souris à tous les pointeurs, sauf aux « pointing sticks », qui ont leur propre réglage (`org.gnome.desktop.peripherals.pointingstick`). La règle udev `71-trackball-port.rules` range ce seul trackball parmi eux. Ensuite, tout se règle sans root, et GNOME conserve la valeur.

- L'étiquette `ID_INPUT_TRACKBALL` est effacée, pas mise à 0 : mutter teste seulement si elle existe.
- libinput ignore `MOUSE_DPI` pour un pointing stick. 100 % vise donc le facteur 1000/3000, celui de `MOUSE_DPI=3000`. `/etc/udev/hwdb.d/99-trackball-port.hwdb` reste en place et ne resservirait qu'après désinstallation.
- La vitesse n'est pas `1 + speed` : `reglage.py` reprend la courbe de libinput 1.31 (`filter-trackpoint-flat.c`). Si une future version la change, les pourcentages seront à recaler.
- `scroll-method` vaut `none`, sinon le clic du milieu maintenu ferait défiler.
- Avec l'accélération, le pourcentage est approché (gain moyen de 2,4 compensé).
- Le pavé tactile a une entrée « souris » secondaire (event4) que GNOME range aussi avec les pointing sticks. Elle est muette en pratique : aucun effet constaté le 16/12/2026.

## Vérifié

Indépendance dans les deux sens, à la main, le 16/12/2026 avec `./test-independance.sh` (il remet les vitesses à la fin).

## Désinstaller

Le bouton « Désinstaller » de l'appli retire la règle et remet le réglage GNOME par défaut : le trackball retrouve son comportement d'avant l'appli. Pour retirer aussi le lanceur : `rm ~/.local/share/applications/fr.jhumbert.GestionnaireTrackball.desktop`.

## Fichiers

- `app.py` : l'interface.
- `reglage.py` : calcul et lecture de la vitesse, état du récepteur.
- `root-helper.sh` : seule partie root (pkexec), `installer` ou `desinstaller`.
- `install.sh` : pose la règle si besoin et crée le lanceur.
