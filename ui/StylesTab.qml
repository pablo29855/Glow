import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ColumnLayout {
    id: tab
    property string filter: "todos"
    signal filterPicked(string value)
    spacing: 18

    readonly property var shown: backend.styles.filter(s => filter === "todos" || s.group === filter)
    readonly property bool mine: backend.styles.some(s => s.mine && s.name === backend.picked)

    function freeName() {
        let n = 1
        while (backend.styles.some(s => s.name === "Mi estilo " + n))
            n++
        return "Mi estilo " + n
    }

    Item {
        id: head
        Layout.fillWidth: true
        readonly property bool wide: width >= filters.implicitWidth + actions.implicitWidth + 24
        implicitHeight: wide ? Math.max(filters.implicitHeight, actions.implicitHeight)
                             : filters.implicitHeight + 12 + actions.implicitHeight
        Segmented {
            id: filters
            label: "Filtrar"
            options: [{ value: "todos", text: "Todos" }, { value: "calma", text: "Para trabajar" },
                      { value: "musica", text: "Para música" }, { value: "escena", text: "Escenas" },
                      { value: "mios", text: "Míos" }]
            value: tab.filter
            onPicked: v => tab.filterPicked(v)
        }
        Row {
            id: actions
            spacing: 12
            x: head.wide ? head.width - width : 0
            y: head.wide ? (head.height - height) / 2 : filters.height + 12
            Btn {
                quiet: true
                visible: tab.mine
                text: "Eliminar «" + backend.picked + "»"
                onClicked: confirmDelete.open()
            }
            Btn {
                text: "Guardar como estilo"
                onClicked: {
                    nameField.text = tab.freeName()
                    saveDialog.open()
                }
            }
        }
    }

    Note {
        visible: tab.shown.length === 0
        text: "Aún no has guardado estilos. Ajusta el borde a tu gusto y pulsa «Guardar como estilo»."
    }

    TileGrid {
        Repeater {
            model: tab.shown
            Tile {
                required property var modelData
                width: parent ? parent.cell : 168
                title: modelData.name
                hint: modelData.hint
                look: modelData.look
                modes: modelData.modes
                chosen: backend.picked === modelData.name
                onClicked: backend.pickStyle(modelData.name)
            }
        }
    }

    Popup {
        id: saveDialog
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        focus: true
        padding: 24
        width: 420
        property bool replacing: false
        readonly property string problem: backend.checkName(nameField.text)
        onOpened: { replacing = false; nameField.forceActiveFocus(); nameField.selectAll() }
        background: Rectangle { color: Theme.surface; radius: 12; border.color: Theme.line }
        function accept() {
            if (problem !== "")
                return
            if (!replacing && backend.isMine(nameField.text)) {
                replacing = true
                return
            }
            backend.saveStyle(nameField.text)
            tab.filterPicked("mios")
            close()
        }
        contentItem: ColumnLayout {
            spacing: 12
            Heading { text: saveDialog.replacing ? "¿Reemplazar «" + nameField.text.trim() + "»?" : "Guardar como estilo" }
            TextField {
                id: nameField
                Layout.fillWidth: true
                visible: !saveDialog.replacing
                maximumLength: 40
                color: Theme.ink
                font.pixelSize: 15
                selectByMouse: true
                Accessible.name: "Nombre del estilo"
                background: Rectangle {
                    implicitHeight: 40
                    radius: 8
                    color: Theme.bg
                    border.width: nameField.activeFocus ? 2 : 1
                    border.color: nameField.activeFocus ? Theme.ink : Theme.line
                }
                onAccepted: saveDialog.accept()
            }
            Note {
                text: saveDialog.replacing ? "Ya tienes un estilo con ese nombre. Se guardará el aspecto actual en su lugar."
                                           : (saveDialog.problem || "Máximo 40 caracteres y 30 estilos.")
                color: saveDialog.problem && !saveDialog.replacing && nameField.text !== "" ? "#D23B3B" : Theme.muted
            }
            Row {
                Layout.alignment: Qt.AlignRight
                spacing: 12
                Btn { quiet: true; text: "Cancelar"; onClicked: saveDialog.close() }
                Btn {
                    text: saveDialog.replacing ? "Reemplazar" : "Guardar"
                    enabled: saveDialog.problem === ""
                    onClicked: saveDialog.accept()
                }
            }
        }
    }

    Popup {
        id: confirmDelete
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        focus: true
        padding: 24
        width: 420
        property string name: backend.picked
        background: Rectangle { color: Theme.surface; radius: 12; border.color: Theme.line }
        contentItem: ColumnLayout {
            spacing: 12
            Heading { text: "¿Eliminar «" + confirmDelete.name + "»?" }
            Note { text: "El estilo se borra de tu lista. El borde no cambia." }
            Row {
                Layout.alignment: Qt.AlignRight
                spacing: 12
                Btn { quiet: true; text: "Cancelar"; onClicked: confirmDelete.close() }
                Btn {
                    text: "Eliminar"
                    onClicked: { backend.deleteStyle(confirmDelete.name); confirmDelete.close() }
                }
            }
        }
    }
}
