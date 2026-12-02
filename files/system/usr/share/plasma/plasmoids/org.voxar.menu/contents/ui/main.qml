/*
    Voxar OS - menu Voxar (logo de la barre du haut), façon menu Pomme.
    À propos, Réglages, Logithèque, Moniteur, puis Veille / Redémarrer / Éteindre /
    Verrouiller / Fermer la session, avec une confirmation intégrée au menu.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC3
import org.kde.plasma.private.sessions as Sessions
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root

    Plasmoid.icon: "voxar-menu"
    toolTipMainText: "Voxar OS"
    toolTipSubText: ""
    preferredRepresentation: compactRepresentation

    // action en attente de confirmation ("" = menu normal)
    property string pending: ""

    onExpandedChanged: if (!expanded) pending = ""

    Sessions.SessionManagement { id: session }

    P5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: source => disconnectSource(source)
        function run(cmd) {
            connectSource(cmd);
        }
    }

    function launch(cmd) {
        root.expanded = false;
        exec.run(cmd);
    }

    function confirm(action) {
        root.pending = action;
    }

    function doPending() {
        const a = root.pending;
        root.pending = "";
        root.expanded = false;
        // 0 = sans la boîte de dialogue de Plasma : la confirmation a eu lieu dans ce menu
        if (a === "shutdown") session.requestShutdown(0);
        else if (a === "reboot") session.requestReboot(0);
        else if (a === "logout") session.requestLogout(0);
    }

    compactRepresentation: MouseArea {
        id: compact
        hoverEnabled: true
        Layout.minimumWidth: height
        Layout.maximumWidth: height
        onClicked: root.expanded = !root.expanded

        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: Kirigami.Units.cornerRadius
            color: Qt.rgba(1, 1, 1, root.expanded ? 0.18 : (compact.containsMouse ? 0.10 : 0))
            Behavior on color { ColorAnimation { duration: 120 } }
        }

        Kirigami.Icon {
            anchors.centerIn: parent
            width: Math.round(parent.height * 0.62)
            height: width
            source: Plasmoid.icon
        }
    }

    fullRepresentation: Item {
        Layout.preferredWidth: Kirigami.Units.gridUnit * 15
        Layout.preferredHeight: stack.implicitHeight
        Layout.minimumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumHeight: Layout.preferredHeight

        Item {
            id: stack
            anchors.fill: parent
            implicitHeight: root.pending === "" ? menu.implicitHeight : ask.implicitHeight

            // ------------------------------------------------ menu
            ColumnLayout {
                id: menu
                anchors { left: parent.left; right: parent.right; top: parent.top }
                spacing: 1
                opacity: root.pending === "" ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 140 } }

                MenuRow { text: "À propos de Voxar OS"; onActivated: root.launch("kinfocenter") }
                Sep {}
                MenuRow { text: "Réglages Système…"; onActivated: root.launch("systemsettings") }
                MenuRow { text: "Logithèque…"; onActivated: root.launch("plasma-discover") }
                MenuRow { text: "Moniteur d'activité"; onActivated: root.launch("plasma-systemmonitor") }
                Sep {}
                MenuRow { text: "Suspendre l'activité"; visible: session.canSuspend; onActivated: { root.expanded = false; session.suspend(); } }
                MenuRow { text: "Redémarrer…"; visible: session.canReboot; onActivated: root.confirm("reboot") }
                MenuRow { text: "Éteindre…"; visible: session.canShutdown; onActivated: root.confirm("shutdown") }
                Sep {}
                MenuRow { text: "Verrouiller l'écran"; shortcut: "Meta L"; visible: session.canLock; onActivated: { root.expanded = false; session.lock(); } }
                MenuRow { text: "Fermer la session…"; visible: session.canLogout; onActivated: root.confirm("logout") }
            }

            // ------------------------------------------------ confirmation
            ColumnLayout {
                id: ask
                anchors { left: parent.left; right: parent.right; top: parent.top }
                spacing: Kirigami.Units.largeSpacing
                opacity: root.pending === "" ? 0 : 1
                visible: opacity > 0
                scale: root.pending === "" ? 0.96 : 1
                Behavior on opacity { NumberAnimation { duration: 160 } }
                Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

                Item { Layout.preferredHeight: Kirigami.Units.smallSpacing }

                Kirigami.Icon {
                    Layout.alignment: Qt.AlignHCenter
                    implicitWidth: Kirigami.Units.iconSizes.large
                    implicitHeight: implicitWidth
                    source: root.pending === "reboot" ? "system-reboot"
                          : root.pending === "logout" ? "system-log-out" : "system-shutdown"
                }

                PC3.Label {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    font.weight: Font.DemiBold
                    text: root.pending === "reboot" ? "Redémarrer maintenant ?"
                        : root.pending === "logout" ? "Fermer la session maintenant ?"
                        : "Éteindre maintenant ?"
                }

                PC3.Label {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    opacity: 0.7
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    text: "Les applications ouvertes seront fermées."
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: Kirigami.Units.smallSpacing
                    Layout.rightMargin: Kirigami.Units.smallSpacing
                    Layout.bottomMargin: Kirigami.Units.smallSpacing
                    spacing: Kirigami.Units.smallSpacing

                    PillButton { Layout.fillWidth: true; text: "Annuler"; onActivated: root.pending = "" }
                    PillButton {
                        Layout.fillWidth: true
                        primary: true
                        text: root.pending === "reboot" ? "Redémarrer" : root.pending === "logout" ? "Fermer" : "Éteindre"
                        onActivated: root.doPending()
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- composants
    component MenuRow: MouseArea {
        id: row
        property string text
        property string shortcut: ""
        signal activated()

        Layout.fillWidth: true
        implicitHeight: Math.round(Kirigami.Units.gridUnit * 1.45)
        hoverEnabled: true
        onClicked: activated()

        Rectangle {
            anchors.fill: parent
            radius: Kirigami.Units.cornerRadius + 1
            color: Kirigami.Theme.highlightColor
            opacity: row.containsMouse ? (row.pressed ? 0.75 : 1) : 0
            Behavior on opacity { NumberAnimation { duration: 90 } }
        }

        PC3.Label {
            anchors { left: parent.left; leftMargin: Kirigami.Units.largeSpacing; verticalCenter: parent.verticalCenter }
            text: row.text
            color: row.containsMouse ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
        }

        PC3.Label {
            anchors { right: parent.right; rightMargin: Kirigami.Units.largeSpacing; verticalCenter: parent.verticalCenter }
            text: row.shortcut
            visible: text !== ""
            opacity: 0.55
            color: row.containsMouse ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
        }
    }

    component Sep: Rectangle {
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.largeSpacing
        Layout.rightMargin: Kirigami.Units.largeSpacing
        Layout.topMargin: 3
        Layout.bottomMargin: 3
        implicitHeight: 1
        color: Qt.rgba(1, 1, 1, 0.10)
    }

    component PillButton: MouseArea {
        id: pill
        property string text
        property bool primary: false
        signal activated()

        implicitHeight: Math.round(Kirigami.Units.gridUnit * 1.7)
        hoverEnabled: true
        onClicked: activated()

        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: pill.primary ? Kirigami.Theme.highlightColor : Qt.rgba(1, 1, 1, 0.12)
            opacity: pill.pressed ? 0.75 : (pill.containsMouse ? 1 : 0.9)
            scale: pill.pressed ? 0.97 : 1
            Behavior on scale { NumberAnimation { duration: 90 } }
        }

        PC3.Label {
            anchors.centerIn: parent
            text: pill.text
            font.weight: Font.DemiBold
            color: pill.primary ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
        }
    }
}
