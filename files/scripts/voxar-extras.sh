#!/usr/bin/env bash
# Voxar OS - paquets optionnels.
# Chaque paquet est tenté ; s'il n'existe pas pour cette version de Fedora
# ou cette architecture, on passe sans faire échouer le build.
set -uo pipefail

FEDORA=$(rpm -E %fedora)
ARCH=$(uname -m)
echo "Voxar extras : Fedora ${FEDORA} / ${ARCH}"

# Police Inter (la plus proche de la police système de macOS, libre)
dnf -y install --skip-unavailable rsms-inter-fonts || echo "Inter indisponible, on garde Noto Sans"

# Effet KWin "Glass" (flou + réfraction façon liquid glass), dépôt COPR
REPO_URL="https://copr.fedorainfracloud.org/coprs/ama1470/kwin-effects-glass/repo/fedora-${FEDORA}/ama1470-kwin-effects-glass-fedora-${FEDORA}.repo"
if curl -fsSL "$REPO_URL" -o /etc/yum.repos.d/voxar-glass.repo; then
    dnf -y install --skip-unavailable --skip-broken \
        --setopt=skip_if_unavailable=True kwin-effects-glass \
        || echo "kwin-effects-glass non installable ici"
    rm -f /etc/yum.repos.d/voxar-glass.repo
else
    echo "Pas de dépôt kwin-effects-glass pour Fedora ${FEDORA}, on garde le flou KWin standard"
fi

if rpm -q kwin-effects-glass >/dev/null 2>&1; then
    echo "kwin-effects-glass installé"
fi
exit 0
