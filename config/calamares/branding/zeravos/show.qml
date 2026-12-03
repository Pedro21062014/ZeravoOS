import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation {
    id: presentation

    function onActivate() {
        slideTimer.restart();
    }

    function onLeave() {
        slideTimer.stop();
    }

    Timer {
        id: slideTimer
        interval: 6500
        running: true
        repeat: true
        onTriggered: presentation.nextSlide()
    }

    // Slide 1: Hero Welcome
    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#12141c"

            Image {
                anchors.fill: parent
                source: "zeravos-cupertino.jpg"
                fillMode: Image.PreserveAspectCrop
                opacity: 0.34
            }

            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#cc12141c" }
                    GradientStop { position: 0.5; color: "#8812141c" }
                    GradientStop { position: 1.0; color: "#ee12141c" }
                }
            }

            Column {
                anchors.centerIn: parent
                width: parent.width * 0.78
                spacing: 16

                Image {
                    source: "zeravos-logo.png"
                    width: 108
                    height: 108
                    fillMode: Image.PreserveAspectFit
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "ZeravoOS 24.04 LTS"
                    color: "#ffffff"
                    font.pixelSize: 30
                    font.bold: true
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "macOS Cupertino Edition — Elegância, Fluidez e Produtividade"
                    color: "#38bdf8"
                    font.pixelSize: 15
                    font.bold: true
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "Construído sobre a base sólida do Ubuntu 24.04 LTS com GNOME 46, Dock flutuante animada, efeitos Magic Lamp e visual refinado de ponta a ponta."
                    color: "#d1d5db"
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }

    // Slide 2: Layouts & 3D Effects
    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#141724"

            Image {
                anchors.fill: parent
                source: "zeravos-brand.jpg"
                fillMode: Image.PreserveAspectCrop
                opacity: 0.25
            }

            Column {
                anchors.centerIn: parent
                width: parent.width * 0.78
                spacing: 18

                Rectangle {
                    width: 190
                    height: 30
                    radius: 15
                    color: "#220a84ff"
                    border.color: "#0a84ff"
                    border.width: 1
                    anchors.horizontalCenter: parent.horizontalCenter

                    Text {
                        anchors.centerIn: parent
                        text: "PERSONALIZAÇÃO TOTAL"
                        color: "#60a5fa"
                        font.pixelSize: 11
                        font.bold: true
                    }
                }

                Text {
                    text: "3 Layouts em um Clique + Efeitos 3D"
                    color: "#ffffff"
                    font.pixelSize: 26
                    font.bold: true
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "Alterne instantaneamente entre macOS Cupertino, Windows 11 e ZeravoOS Classic no aplicativo Appearance. Ative o Cubo 3D de Workspaces e Janelas Gelatina quando quiser."
                    color: "#d1d5db"
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }

    // Slide 3: Apps & Updaters
    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#121820"

            Column {
                anchors.centerIn: parent
                width: parent.width * 0.78
                spacing: 18

                Rectangle {
                    width: 210
                    height: 30
                    radius: 15
                    color: "#2234d399"
                    border.color: "#10b981"
                    border.width: 1
                    anchors.horizontalCenter: parent.horizontalCenter

                    Text {
                        anchors.centerIn: parent
                        text: "SISTEMA SEMPRE ATUALIZADO"
                        color: "#34d399"
                        font.pixelSize: 11
                        font.bold: true
                    }
                }

                Text {
                    text: "Atualizações de Apps e do Sistema"
                    color: "#ffffff"
                    font.pixelSize: 26
                    font.bold: true
                    anchors.horizontalCenter: parent.horizontalCenter
                }

                Text {
                    text: "Mantenha seus programas em dia com o Atualizador de Aplicativos e receba novidades oficiais da distro com o Atualizador do Sistema ZeravoOS — tudo em um clique."
                    color: "#d1d5db"
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                    width: parent.width
                }
            }
        }
    }
}
