import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtQuick.Layouts

ColumnLayout {
    id: tab
    spacing: 18
    readonly property string mode: backend.values.COLOUR_MODE
    readonly property var colours: backend.values.PALETTE

    Segmented {
        label: "Origen del color"
        options: [{ value: "spectrum", text: "Espectro" }, { value: "single", text: "Un color" },
                  { value: "palette", text: "Combinación" }, { value: "screen", text: "De la pantalla" }]
        value: tab.mode
        onPicked: v => backend.change("COLOUR_MODE", v)
    }

    // ---- espectro
    Note { visible: tab.mode === "spectrum"; text: "Cada animación usa sus propios tonos." }
    Cols {
        visible: tab.mode === "spectrum"
        Layout.fillWidth: true
        GlowSlider { key: "SATURATION" }
    }

    // ---- un color o combinación: los colores, uno por botón
    Flow {
        visible: tab.mode === "single" || tab.mode === "palette"
        Layout.fillWidth: true
        spacing: 10
        Repeater {
            model: tab.mode === "single" ? tab.colours.slice(0, 1) : tab.colours
            AbstractButton {
                id: chip
                required property string modelData
                required property int index
                width: 52
                height: 52
                focusPolicy: Qt.StrongFocus
                Accessible.name: tab.mode === "single" ? "Color" : "Color " + (index + 1)
                background: Rectangle {
                    radius: 14
                    color: chip.modelData
                    border.width: 1
                    border.color: "#26000000"
                    FocusRing { shown: chip.visualFocus; cornerRadius: 14 }
                }
                onClicked: {
                    picker.index = index
                    picker.selectedColor = modelData
                    picker.open()
                }
            }
        }
        Repeater {
            model: tab.mode === "palette" ? [
                { text: "+", name: "Añadir color", ok: tab.colours.length < 6 },
                { text: "−", name: "Quitar el último color", ok: tab.colours.length > 1 }] : []
            AbstractButton {
                id: more
                required property var modelData
                visible: modelData.ok
                width: 52
                height: 52
                focusPolicy: Qt.StrongFocus
                Accessible.name: modelData.name
                contentItem: Text {
                    text: more.modelData.text
                    color: Theme.ink
                    font.pixelSize: 22
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    radius: 14
                    color: "transparent"
                    border.width: 1
                    border.color: Theme.muted
                    FocusRing { shown: more.visualFocus; cornerRadius: 14 }
                }
                onClicked: modelData.text === "+" ? backend.addColour() : backend.removeColour()
            }
        }
    }

    GridLayout {
        visible: tab.mode === "palette"
        Layout.fillWidth: true
        columns: Math.max(1, Math.floor((width + 16) / (150 + 16)))
        columnSpacing: 16
        rowSpacing: 16
        uniformCellWidths: true
        Repeater {
            model: backend.palettes
            AbstractButton {
                id: swatch
                required property var modelData
                readonly property bool on: modelData.colours.join() === tab.colours.join()
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 30 + 6 + label.implicitHeight
                focusPolicy: Qt.StrongFocus
                Accessible.name: modelData.name
                Accessible.checked: on
                onClicked: backend.usePalette(modelData.name)
                contentItem: Item {
                    AccentBar {
                        id: bar
                        width: parent.width
                        height: 30
                        radius: 8
                        colours: swatch.modelData.colours
                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: -5
                            radius: 13
                            color: "transparent"
                            border.width: 2
                            border.color: swatch.on || swatch.visualFocus ? Theme.ink : "transparent"
                        }
                    }
                    Text {
                        id: label
                        y: 36
                        text: swatch.modelData.name
                        color: Theme.ink
                        font.pixelSize: 15
                        font.family: Theme.text
                    }
                }
                background: Item {}
            }
        }
    }

    // ---- de la pantalla
    Note {
        visible: tab.mode === "screen"
        text: "Toma los colores vivos de lo que estás viendo. Con «Ventana activa» sigue la que tienes al frente."
    }
    Segmented {
        visible: tab.mode === "screen"
        label: "Qué mirar"
        options: [{ value: 0, text: "Ventana activa" }].concat(
            backend.screens.map((s, i) => ({ value: i + 1, text: "Pantalla " + (i + 1) })))
        value: backend.values.SCREEN_SOURCE
        onPicked: v => backend.watch(v)
    }
    ColumnLayout {
        visible: tab.mode === "screen"
        Layout.maximumWidth: 260
        spacing: 6
        AccentBar {
            Layout.fillWidth: true
            height: 30
            radius: 8
            colours: backend.screenColours.length ? backend.screenColours : tab.colours.concat(tab.colours)
        }
        Text {
            text: backend.screenColours.length ? "Colores de ahora" : "Aún sin imagen: se usa tu combinación"
            color: Theme.ink
            font.pixelSize: 15
            font.family: Theme.text
        }
    }
    Cols {
        visible: tab.mode === "screen"
        Layout.fillWidth: true
        GlowSlider { key: "SCREEN_FLASH" }
    }

    ColorDialog {
        id: picker
        property int index: 0
        title: "Elige un color"
        onAccepted: backend.setColour(index, selectedColor.toString())
    }
}
