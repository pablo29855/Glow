import QtQuick
import QtQuick.Layouts

Cols {
    ColumnLayout {
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.alignment: Qt.AlignTop
        spacing: 0
        Heading { text: "Cuándo se enciende" }
        SettingRow {
            title: "Mientras el agente trabaja"
            hint: "Desde que envías un mensaje hasta que Claude responde"
            Switch2 { on: backend.values.AGENT; Accessible.name: "Mientras el agente trabaja"; onFlipped: w => backend.change("AGENT", w) }
        }
        SettingRow {
            title: "Con la música"
            hint: "Solo el audio que sale del PC, nunca el micrófono"
            Switch2 { on: backend.values.MUSIC; Accessible.name: "Con la música"; onFlipped: w => backend.change("MUSIC", w) }
        }
    }
    ColumnLayout {
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.alignment: Qt.AlignTop
        spacing: 0
        Heading { text: "Aplicación" }
        SettingRow {
            title: "Iniciar con Windows"
            hint: "El borde arranca al iniciar sesión"
            Switch2 { on: backend.autostart; Accessible.name: "Iniciar con Windows"; onFlipped: w => backend.setAutostart(w) }
        }
        SettingRow {
            title: "Ocultar en capturas"
            hint: "El borde no sale en grabaciones ni capturas"
            Switch2 { on: backend.values.HIDE_FROM_CAPTURE; Accessible.name: "Ocultar en capturas"; onFlipped: w => backend.change("HIDE_FROM_CAPTURE", w) }
        }
        SettingRow {
            title: "Tema"
            hint: "Solo de esta ventana"
            Segmented {
                label: "Tema"
                options: [{ value: "system", text: "Sistema" }, { value: "light", text: "Claro" }, { value: "dark", text: "Oscuro" }]
                value: backend.values.THEME
                onPicked: v => backend.change("THEME", v)
            }
        }
        SettingRow {
            title: "Valores de fábrica"
            hint: "Vuelve al estilo Siri. Tus estilos se conservan"
            Btn { quiet: true; text: "Restablecer"; onClicked: backend.reset() }
        }
    }
}
