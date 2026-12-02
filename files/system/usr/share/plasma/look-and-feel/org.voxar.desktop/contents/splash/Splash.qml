/*
    Voxar OS - écran de démarrage de session, façon macOS :
    fond noir, logo blanc, fine barre de progression.
*/

import QtQuick

Rectangle {
    id: root
    color: "#000000"

    // Étape transmise par ksplash (1 à ~6 au fil du démarrage de Plasma)
    property int stage

    onStageChanged: {
        if (stage >= 1 && content.opacity === 0) {
            fadeIn.start();
        }
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: 0

        Image {
            id: logo
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -height * 0.35
            source: "images/voxar.svg"
            asynchronous: true
            readonly property int size: Math.round(Math.min(root.width, root.height) * 0.09)
            sourceSize.width: size
            sourceSize.height: size
            width: size
            height: size
        }

        Rectangle {
            id: track
            anchors.top: logo.bottom
            anchors.topMargin: logo.height * 0.9
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.round(logo.width * 1.9)
            height: 5
            radius: height / 2
            color: "#3a3a40"

            Rectangle {
                height: parent.height
                radius: parent.radius
                color: "#f2f2f5"
                width: parent.width * Math.min(1, Math.max(0.06, root.stage / 6))
                Behavior on width {
                    NumberAnimation { duration: 450; easing.type: Easing.OutCubic }
                }
            }
        }
    }

    OpacityAnimator {
        id: fadeIn
        target: content
        from: 0
        to: 1
        duration: 400
        easing.type: Easing.OutQuad
    }
}
