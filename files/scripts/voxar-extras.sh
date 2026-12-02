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

# Style d'applications Darkly (fork moderne de Breeze, C++ natif : transparence,
# flou, coins arrondis, animations). Habille toutes les applis Qt/KDE.
DARKLY_URL="https://copr.fedorainfracloud.org/coprs/deltacopy/darkly/repo/fedora-${FEDORA}/deltacopy-darkly-fedora-${FEDORA}.repo"
if curl -fsSL "$DARKLY_URL" -o /etc/yum.repos.d/voxar-darkly.repo; then
    dnf -y install --skip-unavailable --setopt=skip_if_unavailable=True darkly \
        || echo "darkly non installable ici"
    rm -f /etc/yum.repos.d/voxar-darkly.repo
fi
if compgen -G "/usr/lib*/qt6/plugins/styles/darkly*.so" >/dev/null; then
    echo "Darkly installé"
else
    echo "Darkly indisponible : style Breeze conservé"
    sed -i 's/^widgetStyle=Darkly$/widgetStyle=Breeze/' /etc/xdg/kdeglobals \
        /usr/share/plasma/look-and-feel/org.voxar.desktop/contents/defaults
fi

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
    # Le paquet n'est pas lié à une version précise de KWin : on vérifie que le
    # plugin se charge bien avec le KWin de l'image (aucun symbole manquant).
    # Sinon on le retire, pour ne pas se retrouver sans aucun flou.
    PLUGIN=$(rpm -ql kwin-effects-glass | grep -E '/kwin/effects/plugins/glass\.so$' | head -n1)
    if [ -n "$PLUGIN" ] && ! ldd -r "$PLUGIN" 2>&1 | grep -q 'undefined symbol'; then
        echo "kwin-effects-glass installé et compatible : activation"
        # Le plugin remplace le flou standard (les deux ensemble = double flou)
        sed -i 's/^blurEnabled=true$/blurEnabled=false\nglassEnabled=true/' /etc/xdg/kwinrc
        cat >> /etc/xdg/kwinrc <<'EOF'

[Effect-blurplus]
# Verre liquide : flou + saturation, réfraction sur les bords du dock,
# des popups et des infobulles uniquement (pas sur les fenêtres = moins de GPU)
BlurStrength=6
DockBlurStrength=7
DecorationBlurStrength=6
NoiseStrength=0
DockNoiseStrength=0
Saturation=1.4
RefractionStrength=0.6
RefractionEdgeSize=16
RefractionRGBFringing=0.1
RefractionExcludeWindows=true
TopCornerRadius=12
EOF
    else
        echo "kwin-effects-glass incompatible avec ce KWin : retiré, flou standard conservé"
        dnf -y remove kwin-effects-glass || true
    fi
fi
exit 0
