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
# 4. Noms d'applications façon macOS (dans le Launchpad, le dock, les menus)
#    On remplace seulement le nom principal de la section [Desktop Entry],
#    pas celui des actions (clic droit).
# ---------------------------------------------------------------------------
rename_app() {
    local file="/usr/share/applications/$1.desktop" name="$2"
    [ -f "$file" ] || { log "appli $1 absente, nom non modifié"; return; }
    awk -v name="$name" '
        /^\[/ { inmain = ($0 == "[Desktop Entry]") }
        inmain && /^Name(\[[^]]*\])?=/ { if (!done) { print "Name=" name; done = 1 } ; next }
        { print }
    ' "$file" > "$file.voxar" && mv "$file.voxar" "$file"
}
rename_app org.kde.dolphin              "Fichiers"
rename_app systemsettings               "Réglages"
rename_app org.kde.discover             "Logithèque"
rename_app org.kde.konsole              "Terminal"
rename_app org.kde.kwrite               "Éditeur de texte"
rename_app org.kde.plasma-systemmonitor "Moniteur d'activité"
rename_app org.kde.spectacle            "Capture d'écran"
rename_app org.kde.gwenview             "Visionneuse"
rename_app org.kde.okular               "Documents"
rename_app org.kde.ark                  "Archives"
rename_app org.kde.kcalc                "Calculette"
rename_app org.kde.kinfocenter          "Informations système"
rename_app org.kde.plasma.emojier       "Emojis"
rename_app org.kde.filelight            "Analyse du disque"
rename_app org.kde.partitionmanager     "Utilitaire de disque"
rename_app org.kde.plasma-welcome       "Bienvenue"
rename_app org.kde.khelpcenter          "Aide"
log "noms d'applications mis à jour"

# Outils techniques masqués du Launchpad (toujours lançables depuis le Terminal ou la recherche)
hide_app() {
    local file="/usr/share/applications/$1.desktop"
    [ -f "$file" ] || return
    awk '
        /^\[/ { if (inmain && !done) { print "NoDisplay=true"; done = 1 } ; inmain = ($0 == "[Desktop Entry]") }
        inmain && /^NoDisplay=/ { next }
        { print }
        END { if (inmain && !done) print "NoDisplay=true" }
    ' "$file" > "$file.voxar" && mv "$file.voxar" "$file"
}
for app in org.kde.drkonqi.coredump.gui org.kde.kdebugsettings org.kde.kmenuedit org.kde.kjournaldbrowser \
           org.kde.kcharselect org.kde.krfb org.kde.kwalletmanager org.kde.kdeconnect.sms org.kde.kfind \
           org.kde.kdeconnect.nonplasma org.freedesktop.IBus.Setup ibus-setup nvtop htop; do
    hide_app "$app"
done
log "outils techniques masqués du Launchpad"


# ---------------------------------------------------------------------------
# Couleurs VoxarDark inscrites dans la config système : sans ça, un nouveau
# compte a les applis en clair tant que le thème n'a pas été réappliqué.
# ---------------------------------------------------------------------------
SCHEME=/usr/share/color-schemes/VoxarDark.colors
if [ -f "$SCHEME" ] && ! grep -q '^\[Colors:Window\]' /etc/xdg/kdeglobals; then
    { echo; echo "# --- Couleurs VoxarDark (copiées depuis $SCHEME) ---"
      awk '/^\[(Colors:|ColorEffects:|WM\])/ { keep = 1 } /^\[General\]|^\[KDE\]/ { keep = 0 } keep' "$SCHEME"
    } >> /etc/xdg/kdeglobals
    log "couleurs VoxarDark appliquées par défaut"
fi

# ---------------------------------------------------------------------------
# 5. Cache d'icônes (utile aux applis GTK ; KDE a son propre cache)
# ---------------------------------------------------------------------------
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -f /usr/share/icons/Voxar || true
fi

exit 0
