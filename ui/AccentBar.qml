import QtQuick

// A horizontal blend through `colours` (the glow's own by default).
Rectangle {
    id: bar
    property var colours: backend.accent
    gradient: Gradient { id: blend; orientation: Gradient.Horizontal }

    Component { id: stop; GradientStop {} }

    function rebuild() {
        const old = blend.stops
        const made = []
        const n = colours.length
        for (let i = 0; i < n; i++)
            made.push(stop.createObject(blend, { position: n > 1 ? i / (n - 1) : 0, color: colours[i] }))
        blend.stops = made
        for (let k = 0; k < old.length; k++)
            old[k].destroy()
    }
    onColoursChanged: rebuild()
    Component.onCompleted: rebuild()
}
