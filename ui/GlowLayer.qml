import QtQuick

// One animation of the edge glow, drawn by shaders/glow_<mode>.frag.qsb.
// Every property below is a shader uniform with the same name: a misspelt name is
// not an error, the uniform just reads 0. Several animations = several stacked layers.
ShaderEffect {
    property int mode: 0
    // geometry, fixed per window and in PHYSICAL pixels
    property vector4d view: Qt.vector4d(0, 0, 1920, 1080)     // x, y, width, height inside the monitor
    property vector4d monitor: Qt.vector4d(0, 0, 1920, 1080)  // x, y, width, height on the desktop
    property vector4d desk: Qt.vector4d(0, 0, 1920, 1080)     // box holding every monitor
    property real monitorIndex: 0
    property real monitorCount: 1
    property real monitorPan: 0.5      // 0 = leftmost monitor, 1 = rightmost
    property real bars: 12             // equaliser bars per monitor

    // settings; a thumbnail passes its own
    property var look: glowState
    property real paletteCount: look.paletteCount
    property color c0: look.c0
    property color c1: look.c1
    property color c2: look.c2
    property color c3: look.c3
    property color c4: look.c4
    property color c5: look.c5
    property real spectrum: look.spectrum
    property real saturation: look.saturation
    property real depthScale: 1        // previews draw the glow deeper so it reads at their size
    property real thickness: look.thickness * depthScale
    property real surgeThickness: look.surgeThickness * depthScale
    property real falloff: look.falloff
    property real peak: look.peak
    property real whiteHot: look.whiteHot
    property real beatFloor: look.beatFloor
    property real beatDecay: look.beatDecay
    property real stereo: look.stereo

    // what changes every frame: a Clock.qml, the one of this layer's display
    property QtObject clock: glowClock
    property real time: clock.time
    property real travel: clock.travel
    property real sweep: clock.sweep
    property real siren: clock.siren
    property real music: clock.music
    property vector4d bandsL: clock.bandsL
    property vector4d bandsR: clock.bandsR
    property vector4d p0: clock.p0
    property vector4d p1: clock.p1
    property vector4d p2: clock.p2
    property vector4d p3: clock.p3
    property vector4d p4: clock.p4
    property vector4d p5: clock.p5
    property vector4d p6: clock.p6
    property vector4d p7: clock.p7
    property real glowOpacity: clock.glowOpacity   // not `opacity`: Item already has one

    blending: true
    fragmentShader: Qt.resolvedUrl("../shaders/glow_" + mode + ".frag.qsb")
}
