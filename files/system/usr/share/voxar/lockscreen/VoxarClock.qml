/*
    Voxar OS - horloge de l'écran de verrouillage, façon macOS :
    la date en petit au-dessus, l'heure en très grand en dessous.

    Copiée à la construction de l'image dans le dossier du lockscreen de Plasma
    par files/scripts/voxar-theme.sh, qui remplace l'horloge d'origine.
    N'utilise que QtQuick + Kirigami pour rester compatible d'une version
    de Plasma à l'autre.
*/

import QtQuick
import org.kde.kirigami as Kirigami

Column {
    id: clockRoot

    property date now: new Date()

    // Lisible sur n'importe quel fond d'écran (l'ombre est ajoutée par LockScreenUi)
    readonly property color textColor: "white"

    spacing: -Math.round(Kirigami.Units.gridUnit * 0.6)

    // Mise à jour calée sur le changement de minute : un seul réveil par minute,
    // pas de minuterie à la seconde.
    function refresh() {
        now = new Date();
        tick.interval = Math.max(1000, (60 - now.getSeconds()) * 1000 - now.getMilliseconds() + 20);
        tick.restart();
    }

    function capitalize(s) {
        return s.length > 0 ? s.charAt(0).toUpperCase() + s.slice(1) : s;
    }

    Timer {
        id: tick
        repeat: false
        onTriggered: clockRoot.refresh()
    }

    Component.onCompleted: refresh()
    onVisibleChanged: if (visible) refresh()

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: clockRoot.capitalize(clockRoot.now.toLocaleDateString(Qt.locale(), "dddd d MMMM"))
        textFormat: Text.PlainText
        color: clockRoot.textColor
        opacity: 0.9
        font.family: Kirigami.Theme.defaultFont.family
        font.pointSize: Math.round(Kirigami.Theme.defaultFont.pointSize * 2.1)
        font.weight: Font.DemiBold
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: clockRoot.now.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
        textFormat: Text.PlainText
        color: clockRoot.textColor
        opacity: 0.88
        font.family: Kirigami.Theme.defaultFont.family
        font.pointSize: Math.round(Kirigami.Theme.defaultFont.pointSize * 10)
        font.weight: Font.Bold
        font.letterSpacing: -Math.round(Kirigami.Theme.defaultFont.pointSize * 0.4)
    }
}
