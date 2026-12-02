import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation {
    id: presentation

    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#1c1c1e"

            Column {
                anchors.centerIn: parent
                spacing: 16

                Image {
                    source: "zeravos-logo.png"
                    width: 120
                    height: 120
                    fillMode: Image.PreserveAspectFit
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "ZeravoOS 24.04 LTS — macOS Cupertino Edition"
                    color: "#f5f5f7"
                    font.pixelSize: 22
                    font.bold: true
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "Instalando o sistema base Ubuntu 24.04 LTS com interface Cupertino, Dock flutuante, Spotlight e aplicativos."
                    color: "#aeaeb2"
                    font.pixelSize: 14
                    anchors.horizontalCenter: parent.horizontalCenter
                }
            }
        }
    }
}
