import QtQuick

// What changes every frame, for the windows of one display. FrameClock sets `t` once
// per frame of that display (one call from Python); every layer reads these properties,
// never Python. Order: time travel sweep siren music glowOpacity, bandsL, bandsR, p0..p7.
QtObject {
    property var t: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                     0.5, 99, 0, 0, 0.5, 99, 0, 0, 0.5, 99, 0, 0, 0.5, 99, 0, 0,
                     0.5, 99, 0, 0, 0.5, 99, 0, 0, 0.5, 99, 0, 0, 0.5, 99, 0, 0]
    readonly property real time: t[0]
    readonly property real travel: t[1]
    readonly property real sweep: t[2]
    readonly property real siren: t[3]
    readonly property real music: t[4]
    readonly property real glowOpacity: t[5]
    readonly property vector4d bandsL: Qt.vector4d(t[6], t[7], t[8], t[9])
    readonly property vector4d bandsR: Qt.vector4d(t[10], t[11], t[12], t[13])
    readonly property vector4d p0: Qt.vector4d(t[14], t[15], t[16], t[17])
    readonly property vector4d p1: Qt.vector4d(t[18], t[19], t[20], t[21])
    readonly property vector4d p2: Qt.vector4d(t[22], t[23], t[24], t[25])
    readonly property vector4d p3: Qt.vector4d(t[26], t[27], t[28], t[29])
    readonly property vector4d p4: Qt.vector4d(t[30], t[31], t[32], t[33])
    readonly property vector4d p5: Qt.vector4d(t[34], t[35], t[36], t[37])
    readonly property vector4d p6: Qt.vector4d(t[38], t[39], t[40], t[41])
    readonly property vector4d p7: Qt.vector4d(t[42], t[43], t[44], t[45])
}
