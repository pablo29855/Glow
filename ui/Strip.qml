import QtQuick

// One strip window of the edge glow: every animation that is on, stacked with
// normal blending. Only the active layers exist.
Item {
    id: strip
    property vector4d view
    property vector4d monitor
    property vector4d desk
    property real monitorIndex: 0
    property real monitorCount: 1
    property real monitorPan: 0.5
    property real bars: 12
    property QtObject clock: glowClock   // this display's

    Repeater {
        model: glowState.modes
        GlowLayer {
            width: strip.width
            height: strip.height
            mode: modelData
            view: strip.view
            monitor: strip.monitor
            desk: strip.desk
            monitorIndex: strip.monitorIndex
            monitorCount: strip.monitorCount
            monitorPan: strip.monitorPan
            bars: strip.bars
            clock: strip.clock
        }
    }
}
