/*
    Voxar OS - Launchpad
    Toutes les applications en plein écran sur fond flouté, recherche instantanée,
    animations d'ouverture/fermeture. S'appuie sur les modèles du lanceur de Plasma
    (les mêmes que le "Tableau de bord d'applications") pour rester fiable.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC3
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: launchpad

    preferredRepresentation: fullRepresentation
    Plasmoid.icon: "voxar-launchpad"
    toolTipMainText: i18n("Applications")
    toolTipSubText: ""

    property var appsModel: null
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical

    // ---------------------------------------------------------------- bouton du dock
    fullRepresentation: Item {
        id: button

        Layout.minimumWidth: launchpad.vertical ? Kirigami.Units.iconSizes.small : height
        Layout.maximumWidth: launchpad.vertical ? -1 : height
        Layout.minimumHeight: launchpad.vertical ? width : Kirigami.Units.iconSizes.small
        Layout.maximumHeight: launchpad.vertical ? width : -1

        Kirigami.Icon {
            anchors.fill: parent
            source: Plasmoid.icon
            active: mouse.containsMouse
            scale: mouse.pressed ? 0.88 : 1
            Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }
        }

        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            onClicked: launchpad.toggleDash()
        }

        Component.onCompleted: dash.visualParent = button
    }

    function toggleDash() {
        if (dash.visible) {
            closeDash();
        } else {
            dash.toggle();
        }
    }

    function closeDash() {
        if (dash.visible && !closeAnim.running) {
            closeAnim.start();
        }
    }

    function findAllApps() {
        for (let i = 0; i < rootModel.count; ++i) {
            const m = rootModel.modelForRow(i);
            if (m && m.description === "KICKER_ALL_MODEL") {
                launchpad.appsModel = m;
                return;
            }
        }
    }

    // ---------------------------------------------------------------- modèles
    Kicker.RootModel {
        id: rootModel
        autoPopulate: false
        appNameFormat: 0          // nom seul ("Fichiers", pas "Dolphin — Gestionnaire...")
        flat: true
        sorted: true
        showSeparators: false
        showRootSeparator: false
        appletInterface: launchpad
        showAllApps: true
        showAllAppsCategorized: false
        showTopLevelItems: false
        showRecentApps: false
        showRecentDocs: false
        showRecentFolders: false
        onRefreshed: launchpad.findAllApps()
        Component.onCompleted: refresh()
    }

    Kicker.RunnerModel {
        id: runnerModel
        appletInterface: launchpad
        mergeResults: true
        runners: ["krunner_services", "krunner_systemsettings", "calculator", "unitconverter"]
    }

    // ---------------------------------------------------------------- fenêtre plein écran
    Kicker.DashboardWindow {
        id: dash

        readonly property bool searching: search.text.length > 0
        readonly property int iconSize: Math.round(Math.min(width / 14, height / 9, Kirigami.Units.iconSizes.enormous))
        readonly property int cellW: Math.round(iconSize * 1.9)
        readonly property int cellH: Math.round(iconSize * 1.55 + Kirigami.Units.gridUnit * 1.6)

        backgroundColor: "transparent"
        keyEventProxy: search

        onKeyEscapePressed: {
            if (searching) {
                search.text = "";
            } else {
                launchpad.closeDash();
            }
        }

        onActiveChanged: {
            if (!active && visible && !closeAnim.running) {
                dash.toggle();
            }
        }

        onVisibleChanged: {
            if (visible) {
                search.text = "";
                grid.currentIndex = -1;
                grid.positionViewAtBeginning();
                search.forceActiveFocus();
                openAnim.restart();
            }
        }

        mainItem: MouseArea {
            id: root
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: launchpad.closeDash()     // clic dans le vide = fermer

            Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
            Kirigami.Theme.inherit: false

            // voile sombre : le flou est fait par KWin derrière la fenêtre
            Rectangle {
                anchors.fill: parent
                color: "#08060f"
                opacity: content.opacity * 0.55
            }

            Item {
                id: content
                anchors.fill: parent
                opacity: 0
                transformOrigin: Item.Center

                PlasmaExtras.SearchField {
                    id: search
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: Math.round(parent.height * 0.07)
                    width: Kirigami.Units.gridUnit * 18
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.15
                    placeholderText: i18n("Rechercher")
                    color: "white"
                    placeholderTextColor: Qt.rgba(1, 1, 1, 0.5)
                    focus: true
                    onTextChanged: {
                        runnerModel.query = text;
                        grid.currentIndex = text.length > 0 ? 0 : -1;
                    }
                    Keys.onDownPressed: { grid.forceActiveFocus(); if (grid.currentIndex < 0) grid.currentIndex = 0; }
                    Keys.onReturnPressed: grid.launch(Math.max(0, grid.currentIndex))
                    Keys.onEnterPressed: grid.launch(Math.max(0, grid.currentIndex))
                }

                GridView {
                    id: grid

                    readonly property int columns: Math.max(3, Math.min(7, Math.floor((root.width * 0.86) / dash.cellW)))

                    anchors {
                        top: search.bottom
                        topMargin: Kirigami.Units.gridUnit * 2.5
                        bottom: parent.bottom
                        bottomMargin: Kirigami.Units.gridUnit * 3
                        horizontalCenter: parent.horizontalCenter
                    }
                    width: columns * dash.cellW
                    cellWidth: dash.cellW
                    cellHeight: dash.cellH
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    keyNavigationEnabled: true
                    highlightFollowsCurrentItem: true
                    highlightMoveDuration: 120
                    cacheBuffer: dash.cellH * 2
                    reuseItems: true
                    currentIndex: -1

                    model: dash.searching ? (runnerModel.count > 0 ? runnerModel.modelForRow(0) : null) : launchpad.appsModel

                    function launch(i) {
                        if (!model || i < 0 || i >= count) {
                            return;
                        }
                        model.trigger(i, "", null);
                        launchpad.closeDash();
                    }

                    Keys.onReturnPressed: launch(currentIndex)
                    Keys.onEnterPressed: launch(currentIndex)
                    Keys.onUpPressed: event => {
                        if (currentIndex < columns) {
                            search.forceActiveFocus();
                        } else {
                            event.accepted = false;
                        }
                    }

                    highlight: Rectangle {
                        radius: Kirigami.Units.cornerRadius * 3
                        color: Qt.rgba(1, 1, 1, 0.12)
                        border.color: Qt.rgba(1, 1, 1, 0.18)
                        visible: grid.currentIndex >= 0
                    }

                    // apparition des résultats en douceur
                    add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 160 } }

                    delegate: Item {
                        id: cell
                        required property int index
                        required property var model

                        width: dash.cellW
                        height: dash.cellH

                        Kirigami.Icon {
                            id: icon
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: Math.round(dash.iconSize * 0.18)
                            width: dash.iconSize
                            height: dash.iconSize
                            source: cell.model.decoration
                            animated: false
                            scale: cellMouse.pressed ? 0.9 : (cellMouse.containsMouse ? 1.08 : 1)
                            Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                        }

                        PC3.Label {
                            anchors {
                                top: icon.bottom
                                topMargin: Kirigami.Units.smallSpacing * 2
                                left: parent.left
                                right: parent.right
                                leftMargin: Kirigami.Units.smallSpacing
                                rightMargin: Kirigami.Units.smallSpacing
                            }
                            text: cell.model.display
                            horizontalAlignment: Text.AlignHCenter
                            elide: Text.ElideRight
                            maximumLineCount: 2
                            wrapMode: Text.Wrap
                            textFormat: Text.PlainText
                            color: "white"
                            font.weight: Font.Medium
                        }

                        MouseArea {
                            id: cellMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: grid.launch(cell.index)
                        }
                    }

                    QQC2.ScrollBar.vertical: PC3.ScrollBar {}
                }

                PC3.Label {
                    anchors.centerIn: grid
                    visible: dash.searching && !runnerModel.querying && grid.count === 0
                    text: i18n("Aucun résultat")
                    color: "white"
                    opacity: 0.6
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.4
                }
            }
        }
    }

    // ---------------------------------------------------------------- animations
    ParallelAnimation {
        id: openAnim
        NumberAnimation { target: content; property: "opacity"; from: 0; to: 1; duration: 220; easing.type: Easing.OutCubic }
        NumberAnimation { target: content; property: "scale"; from: 1.06; to: 1; duration: 260; easing.type: Easing.OutCubic }
    }

    SequentialAnimation {
        id: closeAnim
        ParallelAnimation {
            NumberAnimation { target: content; property: "opacity"; to: 0; duration: 160; easing.type: Easing.InCubic }
            NumberAnimation { target: content; property: "scale"; to: 1.06; duration: 160; easing.type: Easing.InCubic }
        }
        ScriptAction { script: dash.toggle() }
    }
}
