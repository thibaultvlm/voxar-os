#!/usr/bin/env bash
# Voxar OS - branding du système
set -oue pipefail

# Nom affiché du système (paramètres, fastfetch, écran de démarrage…)
# On garde ID=fedora pour que les outils Fedora continuent de fonctionner.
sed -i \
  -e 's/^NAME=.*/NAME="Voxar OS"/' \
  -e 's/^PRETTY_NAME=.*/PRETTY_NAME="Voxar OS 0.1"/' \
  -e 's/^VARIANT=.*/VARIANT="Voxar"/' \
  -e 's/^VARIANT_ID=.*/VARIANT_ID=voxar/' \
  /usr/lib/os-release

# Nom de la machine par défaut pour les nouvelles installations
echo "voxar" > /etc/hostname