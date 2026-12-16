#!/bin/bash
# Seule partie root du Gestionnaire trackball, lancée par pkexec.
# installer    : pose la règle udev qui sépare le trackball des souris
# desinstaller : retire cette règle
set -eu
REGLE=71-trackball-port.rules
DIR="$(cd "$(dirname "$0")" && pwd)"

case "${1:-}" in
  installer)    install -o root -g root -m 644 "$DIR/$REGLE" "/etc/udev/rules.d/$REGLE" ;;
  desinstaller) rm -f "/etc/udev/rules.d/$REGLE" ;;
  *) echo "Usage : $0 installer|desinstaller" >&2; exit 2 ;;
esac
udevadm control --reload

# Débranche et rebranche le seul récepteur du trackball, par logiciel, pour que GNOME relise ses étiquettes.
for d in /sys/bus/usb/devices/*; do
  [ "$(cat "$d/idVendor" 2>/dev/null):$(cat "$d/idProduct" 2>/dev/null)" = "25a7:fa61" ] || continue
  echo 0 > "$d/authorized"
  sleep 1
  echo 1 > "$d/authorized"
done
echo "OK : $1"
