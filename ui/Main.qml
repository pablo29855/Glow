import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtCore

// The settings window. Everything above the tabs stays put; only the tab scrolls.
ApplicationWindow {
    id: main
    title: "GLOW"
    width: 1240
    height: 860
    minimumWidth: 720
    minimumHeight: 600
    color: Theme.bg
    font.family: Theme.text
    font.pixelSize: 15

    property string tab: "estilos"
    property string filter: "todos"
    property bool fine: false
    readonly property var tabs: [["estilos", "Estilos"], ["animacion", "Animación"], ["color", "Color"],
                                 ["musica", "Música"], ["borde", "Borde"], ["sistema", "Sistema"]]
    readonly property bool roomy: width >= 980

    onTabChanged: if (backend.side !== 2) backend.setSide(2)   // leaving Música ends the side test
    Component.onCompleted: Theme.animate = backend.animate
    onClosing: if (backend.live) backend.setLive(false)   // the live preview lasts while the window is open

    Settings {
        category: "window"
        property alias x: main.x
        property alias y: main.y
        property alias width: main.width
        property alias height: main.height
    }

    Component {
        id: switches
        Row {
            spacing: 24
            Segmented {
                label: "Simular en la vista previa"
                options: [{ value: 0, text: "Agente" }, { value: 1, text: "Música" }]
                value: backend.sim ? 1 : 0
                onPicked: v => backend.setSim(v === 1)
            }
            Row {
                spacing: 10
                height: 44
                Text { text: "Ver en mis pantallas"; color: Theme.ink; font.pixelSize: 15; font.family: Theme.text; anchors.verticalCenter: parent.verticalCenter }
                Switch2 {
                    anchors.verticalCenter: parent.verticalCenter
                    on: backend.live
                    Accessible.name: "Ver en mis pantallas"
                    onFlipped: w => backend.setLive(w)
                }
            }
            Row {
                spacing: 10
                height: 44
                Text { text: "Efecto"; color: Theme.ink; font.pixelSize: 15; font.family: Theme.text; anchors.verticalCenter: parent.verticalCenter }
                Switch2 {
                    anchors.verticalCenter: parent.verticalCenter
                    on: backend.values.ENABLED
                    Accessible.name: "Efecto"
                    onFlipped: w => backend.change("ENABLED", w)
                }
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ---- título, estado y los dos interruptores principales
        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            Layout.topMargin: 8
            Layout.bottomMargin: 16
            spacing: 8
            RowLayout {
                spacing: 24
                Text {
                    text: "GLOW"
                    color: Theme.ink
                    font.family: Theme.display
                    font.pixelSize: 28
                    font.weight: Font.DemiBold
                }
                Text {
                    Layout.fillWidth: true
                    text: backend.status
                    color: Theme.muted
                    font.pixelSize: 15
                    font.family: Theme.text
                    elide: Text.ElideRight
                    Accessible.role: Accessible.StatusBar
                }
                Loader { active: main.roomy; visible: active; sourceComponent: switches }
            }
            Loader { active: !main.roomy; visible: active; sourceComponent: switches }
        }

        // ---- tus pantallas, siempre oscuras
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: stage.implicitHeight + 18
            color: Theme.stage
            Accessible.name: "Vista previa de tus pantallas"
            Column {
                id: stage
                x: 24
                width: parent.width - 48
                spacing: 0
                DeskView {
                    width: parent.width
                    // a low window keeps room for the tab below
                    height: Math.max(120, Math.min(0.26 * main.width, 286, main.height - 470))
                }
                StereoField {
                    width: parent.width
                }
            }
        }

        // ---- pestañas
        Row {
            id: tabBar
            Layout.fillWidth: true
            Layout.leftMargin: 16
            Layout.topMargin: 10
            spacing: 2
            Accessible.role: Accessible.PageTabList
            Repeater {
                id: tabButtons
                model: main.tabs
                AbstractButton {
                    id: tabButton
                    required property var modelData
                    required property int index
                    readonly property bool on: main.tab === modelData[0]
                    text: modelData[1]
                    focusPolicy: Qt.StrongFocus
                    implicitHeight: 44
                    implicitWidth: label.implicitWidth + 30
                    Accessible.role: Accessible.PageTab
                    Accessible.checked: on
                    onClicked: main.tab = modelData[0]
                    function go(step) {
                        const next = (index + step + main.tabs.length) % main.tabs.length
                        main.tab = main.tabs[next][0]
                        tabButtons.itemAt(next).forceActiveFocus(Qt.TabFocusReason)
                    }
                    Keys.onLeftPressed: go(-1)
                    Keys.onRightPressed: go(1)
                    contentItem: Text {
                        id: label
                        text: tabButton.text
                        color: tabButton.on ? Theme.ink : Theme.muted
                        font.pixelSize: 16
                        font.weight: tabButton.on ? Font.DemiBold : Font.Normal
                        font.family: Theme.text
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Item {
                        AccentBar {
                            visible: tabButton.on
                            x: 15
                            width: parent.width - 30
                            y: parent.height - 7
                            height: 3
                            radius: 2
                        }
                        FocusRing { shown: tabButton.visualFocus; cornerRadius: 6; anchors.margins: -2 }
                    }
                }
            }
        }

        // ---- la pestaña elegida
        ScrollView {
            id: scroller
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            contentHeight: page.height + 16 + 28
            clip: true

            Loader {
                id: page
                objectName: "page"
                property real slide: 0
                x: 24
                y: 16 + slide
                width: scroller.availableWidth - 48
                sourceComponent: ({ estilos: stylesTab, animacion: animationTab, color: colourTab,
                                    musica: musicTab, borde: edgeTab, sistema: systemTab })[main.tab]
                onLoaded: if (Theme.page > 0) arrive.restart()
                ParallelAnimation {
                    id: arrive
                    NumberAnimation { target: page; property: "opacity"; from: 0; to: 1; duration: Theme.page; easing.type: Easing.OutCubic }
                    NumberAnimation { target: page; property: "slide"; from: 8; to: 0; duration: Theme.page; easing.type: Easing.OutCubic }
                }
            }
        }
    }

    Component {
        id: stylesTab
        StylesTab { filter: main.filter; onFilterPicked: v => main.filter = v }
    }
    Component { id: animationTab; AnimationTab {} }
    Component { id: colourTab; ColourTab {} }
    Component {
        id: musicTab
        MusicTab { fine: main.fine; onFineToggled: main.fine = !main.fine }
    }
    Component { id: edgeTab; EdgeTab {} }
    Component { id: systemTab; SystemTab {} }
}
