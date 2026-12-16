import QtQuick
import QtQuick.Layouts

ColumnLayout {
    spacing: 18
    Cols {
        Layout.fillWidth: true
        Repeater {
            model: ["PEAK_ALPHA", "THICKNESS", "FALLOFF", "FADE_SECONDS"]
            GlowSlider { required property string modelData; key: modelData }
        }
    }
    Cols {
        Layout.fillWidth: true
        SettingRow {
            title: "Pantallas"
            hint: "Dónde aparece el borde"
            Segmented {
                label: "Pantallas"
                options: [{ value: "all", text: "Todas" }, { value: "primary", text: "Principal" }]
                value: backend.values.MONITORS
                onPicked: v => backend.change("MONITORS", v)
            }
        }
        SettingRow {
            title: "Fluidez"
            hint: "Automática sigue la frecuencia de cada pantalla"
            Segmented {
                label: "Fluidez"
                options: [{ value: "auto", text: "Automática" }, { value: "60", text: "60" }, { value: "30", text: "30" }]
                value: backend.values.REFRESH
                onPicked: v => backend.change("REFRESH", v)
            }
        }
    }
}
