pragma Singleton
import QtQuick

// Colours, type and motion of the settings window. The only colour that is not
// neutral is the glow's own (backend.accent), on sliders and the selected tab.
QtObject {
    readonly property bool dark: Qt.styleHints.colorScheme === Qt.ColorScheme.Dark
    readonly property color bg: dark ? "#171922" : "#E9EBF0"
    readonly property color surface: dark ? "#222530" : "#FFFFFF"
    readonly property color ink: dark ? "#F2F3F8" : "#12141C"
    readonly property color muted: dark ? "#A7ACBD" : "#565B6C"
    readonly property color line: dark ? "#383C4B" : "#D3D7E0"
    readonly property color track: dark ? "#2B2F3C" : "#DADDE5"       // behind a segmented control
    readonly property color switchOff: dark ? "#565C70" : "#A9AFBF"
    readonly property color stage: "#0B0D14"                          // the monitors, always dark
    readonly property color onstage: "#E9ECF5"
    readonly property color dimstage: "#9BA1B5"
    readonly property color thumb: "#12141D"

    readonly property string display: pick(["Segoe UI Variable Display", "Segoe UI"])
    readonly property string text: pick(["Segoe UI Variable Text", "Segoe UI"])

    property bool animate: true       // off when Windows has animations off
    readonly property int quick: animate ? 180 : 0
    readonly property int page: animate ? 220 : 0

    function pick(names) {
        const have = Qt.fontFamilies()
        for (const name of names)
            if (have.indexOf(name) >= 0)
                return name
        return names[names.length - 1]
    }
}
