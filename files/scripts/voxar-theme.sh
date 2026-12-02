#!/usr/bin/env bash
# Voxar OS - finition du thème "liquid glass" pendant la construction de l'image.
#
#  1. Complète le thème Plasma voxar-glass avec Breeze (pour tout ce qu'on ne redessine pas)
#  2. Installe l'écran de verrouillage façon macOS (grande horloge en haut, session en bas)
#  3. Choisit le moteur de décoration Aurorae disponible pour les feux tricolores
#  4. Met à jour le cache d'icônes
#
# Chaque étape vérifie ce qu'elle modifie : si quelque chose ne correspond pas
# à ce qui est attendu, on garde l'original de Plasma plutôt que de casser le système.
set -uo pipefail

log() { echo "Voxar thème : $*"; }

# ---------------------------------------------------------------------------
# 1. Thème Plasma
# ---------------------------------------------------------------------------
THEME=/usr/share/plasma/desktoptheme/voxar-glass
BREEZE=/usr/share/plasma/desktoptheme/default
if [ -d "$THEME" ] && [ -d "$BREEZE" ]; then
    OWN=$(cd "$THEME" && find . -type f -name '*.svg' | sed 's|^\./||')
    # Copie de Breeze sans écraser nos fichiers
    cp -rn "$BREEZE/." "$THEME/" 2>/dev/null || true
    # Nos .svg doivent gagner sur les .svgz de Breeze et sur ses variantes "translucent"
    for f in $OWN; do
        rm -f "$THEME/${f}z" "$THEME/translucent/$f" "$THEME/translucent/${f}z"
    done
    # Pas de palette imposée : le thème suit le schéma de couleurs VoxarDark
    rm -f "$THEME/colors"
    if [ -f "$THEME/widgets/panel-background.svg" ] && ls "$THEME"/widgets/background.svg* >/dev/null 2>&1; then
        log "thème Plasma voxar-glass prêt"
    else
        log "ATTENTION : thème voxar-glass incomplet, retour à Breeze"
        sed -i 's/^name=voxar-glass$/name=default/' /etc/xdg/plasmarc
    fi
else
    log "Breeze introuvable, thème Plasma par défaut conservé"
    sed -i 's/^name=voxar-glass$/name=default/' /etc/xdg/plasmarc
fi

# ---------------------------------------------------------------------------
# 2. Écran de verrouillage
#    On modifie le lockscreen installé (toujours compatible avec la version de
#    Plasma de l'image) en ne touchant qu'à l'apparence : l'authentification
#    reste celle de Plasma. Si un motif n'est pas trouvé, on ne change rien.
# ---------------------------------------------------------------------------
LS=/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen
UI="$LS/LockScreenUi.qml"
CLOCK=/usr/share/voxar/lockscreen/VoxarClock.qml
if [ -f "$UI" ] && [ -f "$CLOCK" ]; then
    TMP=$(mktemp)
    cp "$UI" "$TMP"
    ok=1
    # a. horloge Voxar à la place de l'horloge Breeze
    if grep -q '^        Clock {$' "$TMP"; then
        sed -i 's/^        Clock {$/        VoxarClock {/' "$TMP"
    else ok=0; log "lockscreen : horloge d'origine introuvable"; fi
    # b. horloge en haut de l'écran
    if grep -qF 'y: (mainBlock.userList.y + mainStack.y)/2 - height/2' "$TMP"; then
        sed -i 's|y: (mainBlock.userList.y + mainStack.y)/2 - height/2|y: Math.round(lockScreenRoot.height * 0.08)|' "$TMP"
    else ok=0; log "lockscreen : position de l'horloge introuvable"; fi
    # c. avatar + mot de passe descendus vers le bas
    if grep -qF 'height: lockScreenRoot.height + Kirigami.Units.gridUnit * 3' "$TMP"; then
        sed -i 's|^\( *\)height: lockScreenRoot.height + Kirigami.Units.gridUnit \* 3$|\1y: Math.round(lockScreenRoot.height * 0.17)\n\1height: lockScreenRoot.height + Kirigami.Units.gridUnit * 3|' "$TMP"
    else ok=0; log "lockscreen : zone de connexion introuvable"; fi

    if [ "$ok" = 1 ] && grep -q 'VoxarClock {' "$TMP" && grep -q 'lockScreenRoot.height \* 0.17' "$TMP"; then
        cp "$CLOCK" "$LS/VoxarClock.qml"
        cp "$UI" "$LS/LockScreenUi.qml.orig"
        cat "$TMP" > "$UI"
        log "écran de verrouillage Voxar installé"
    else
        log "écran de verrouillage : version de Plasma non reconnue, celui d'origine est conservé"
    fi
    rm -f "$TMP"
else
    log "lockscreen Plasma introuvable, rien à faire"
fi

# ---------------------------------------------------------------------------
# 3. Décoration de fenêtres (feux tricolores)
#    Aurorae v2 = moteur natif C++ (Plasma 6.6+), rapide. Sinon v1, sinon Breeze.
# ---------------------------------------------------------------------------
DEFAULTS=/usr/share/plasma/look-and-feel/org.voxar.desktop/contents/defaults
use_deco() {
    sed -i "s/^library=.*/library=$1/" /etc/xdg/kwinrc "$DEFAULTS"
    if [ "$1" = org.kde.breeze ]; then
        sed -i 's/^theme=__aurorae__svg__VoxarGlass$/theme=Breeze/' /etc/xdg/kwinrc "$DEFAULTS"
    fi
}
if compgen -G "/usr/lib*/qt6/plugins/org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so" >/dev/null; then
    log "décoration : Aurorae v2 (natif)"
elif compgen -G "/usr/lib*/qt6/plugins/org.kde.kdecoration*/org.kde.kwin.aurorae.so" >/dev/null; then
    use_deco org.kde.kwin.aurorae
    log "décoration : Aurorae v1"
else
    use_deco org.kde.breeze
    log "décoration : Aurorae absent, Breeze conservé"
fi

# ---------------------------------------------------------------------------
# 4. Cache d'icônes (utile aux applis GTK ; KDE a son propre cache)
# ---------------------------------------------------------------------------
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -f /usr/share/icons/Voxar || true
fi

exit 0
