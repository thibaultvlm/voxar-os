#!/usr/bin/env bash
# Voxar OS - branding du système
set -oue pipefail

sed -i \
  -e 's/^NAME=.*/NAME="Voxar OS"/' \
  -e 's/^PRETTY_NAME=.*/PRETTY_NAME="Voxar OS 0.1"/' \
  -e 's/^VARIANT=.*/VARIANT="Voxar"/' \
  -e 's/^VARIANT_ID=.*/VARIANT_ID=voxar/' \
  /usr/lib/os-release

echo "voxar" > /etc/hostname
