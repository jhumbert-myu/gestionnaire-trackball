#!/bin/bash
# Installe le Gestionnaire trackball : règle udev (mot de passe, une seule fois) et lanceur GNOME.
set -eu
DIR="$(cd "$(dirname "$0")" && pwd)"
REGLE=71-trackball-port.rules
chmod +x "$DIR/gestionnaire-trackball" "$DIR/root-helper.sh" "$DIR/reglage.py"

if ! cmp -s "$DIR/$REGLE" "/etc/udev/rules.d/$REGLE"; then
  pkexec "$DIR/root-helper.sh" installer
  "$DIR/reglage.py" 100
fi

mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/fr.jhumbert.GestionnaireTrackball.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Gestionnaire trackball
GenericName=Vitesse du trackball
Comment=Régler la vitesse du trackball à part des autres souris
Exec=$DIR/gestionnaire-trackball
Icon=$DIR/icon.svg
Terminal=false
Categories=Settings;HardwareSettings;
Keywords=trackball;souris;vitesse;curseur;pointeur;mouse;
StartupWMClass=fr.jhumbert.GestionnaireTrackball
StartupNotify=true
FIN
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Installé : touche Windows, puis « trackball » ou « souris »."
