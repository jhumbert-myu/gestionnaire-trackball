#!/bin/bash
# Test guidé : les souris et le trackball se règlent-ils vraiment à part ?
# Remet les valeurs de départ à la fin, même après Ctrl+C. Résultat dans test-independance.log.
set -u
SOURIS=org.gnome.desktop.peripherals.mouse
TRACKBALL=org.gnome.desktop.peripherals.pointingstick
DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/test-independance.log"
s0=$(gsettings get $SOURIS speed)
t0=$(gsettings get $TRACKBALL speed)

remettre() {
  gsettings set $SOURIS speed "$s0"
  gsettings set $TRACKBALL speed "$t0"
  echo "Valeurs remises : souris $(gsettings get $SOURIS speed), trackball $(gsettings get $TRACKBALL speed)" | tee -a "$LOG"
}
trap remettre EXIT
trap 'exit 130' INT TERM

question() {
  local r
  while true; do
    read -rp "   $1 (o/n) " r || exit 1
    case "$r" in [oO]*) r=oui; break ;; [nN]*) r=non; break ;; esac
  done
  echo "$1 -> $r (attendu : $2)" >> "$LOG"
  [ "$r" = "$2" ] || echec=1
}

echec=0
echo "=== $(date '+%F %T') ; départ : souris $s0, trackball $t0" >> "$LOG"

echo; echo "1/4  Souris réglées TRÈS LENTES."
gsettings set $SOURIS speed -- -0.8
question "La Razer ou l'autre souris est-elle devenue très lente ?" oui
question "Le trackball a-t-il changé de vitesse ?" non

echo; echo "2/4  Souris réglées RAPIDES."
gsettings set $SOURIS speed 0.9
question "La Razer ou l'autre souris est-elle devenue rapide ?" oui
question "Le trackball a-t-il changé de vitesse ?" non
gsettings set $SOURIS speed "$s0"

echo; echo "3/4  Souris remises comme avant. Trackball réglé TRÈS LENT."
"$DIR/reglage.py" 30 >/dev/null
question "Le trackball est-il devenu très lent ?" oui
question "Une souris ou le pavé tactile a-t-il changé de vitesse ?" non

echo; echo "4/4  Trackball réglé TRÈS RAPIDE."
"$DIR/reglage.py" 300 >/dev/null
question "Le trackball est-il devenu très rapide ?" oui
question "Une souris ou le pavé tactile a-t-il changé de vitesse ?" non

echo
if [ $echec = 0 ]; then m="RÉUSSI : indépendance vérifiée dans les deux sens."
else m="ÉCHEC : au moins une réponse inattendue, voir $LOG"; fi
echo "$m" | tee -a "$LOG"
