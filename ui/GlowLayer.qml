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
    property real thickness: look.thickness
    property real surgeThickness: look.surgeThickness
    property real falloff: look.falloff
    property real peak: look.peak
    property real whiteHot: look.whiteHot
    property real beatFloor: look.beatFloor
    property real beatDecay: look.beatDecay
    property real stereo: look.stereo

    // what changes every frame, always from the common clock
    property real time: glowState.time
    property real travel: glowState.travel
    property real sweep: glowState.sweep
    property real siren: glowState.siren
    property real music: glowState.music
    property vector4d bandsL: glowState.bandsL
    property vector4d bandsR: glowState.bandsR
    property vector4d p0: glowState.p0
    property vector4d p1: glowState.p1
    property vector4d p2: glowState.p2
    property vector4d p3: glowState.p3
    property vector4d p4: glowState.p4
    property vector4d p5: glowState.p5
    property vector4d p6: glowState.p6
    property vector4d p7: glowState.p7
    property real glowOpacity: glowState.glowOpacity   // not `opacity`: Item already has one

    blending: true
    fragmentShader: Qt.resolvedUrl("../shaders/glow_" + mode + ".frag.qsb")
}
