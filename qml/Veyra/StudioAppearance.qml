import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Basic as Basic
import QtQuick.Layouts

ColumnLayout {
    id: look
    required property var player
    Layout.fillWidth: true
    spacing: 2

    component PaintRow: VRow {
        id: paint
        required property string key
        required property var swatches
        required property string fallback
        property var presets: []
        function choose(value) {
            if (value.startsWith("#")) apply(value)
            else look.player.setPreference(key, value)
        }
        readonly property string hex: Theme.validHex(look.player.preferences[key])
                                      ? look.player.preferences[key] : fallback
        function apply(value) {
            if (Theme.validHex(value)) look.player.setPreference(key, value.toLowerCase())
        }
        Row {
            spacing: 5
            Repeater {
                model: paint.swatches
                delegate: AbstractButton {
                    id: swatch
                    required property string modelData
                    required property int index
                    readonly property string choice: paint.presets[index] || modelData
                    readonly property bool selected: paint.presets[index]
                        ? Theme.accentName === choice
                        : modelData.toLowerCase() === paint.hex.toLowerCase()
                    objectName: paint.presets[index] ? "set-accent-" + choice : "studio-" + paint.key + "-" + modelData
                    width: 19; height: 23
                    Accessible.name: paint.label + " " + choice
                    hoverEnabled: true
                    background: Rectangle {
                        anchors.centerIn: parent
                        width: 18; height: 18; radius: 4
                        color: swatch.modelData
                        border.width: swatch.selected ? 2 : 1
                        border.color: swatch.visualFocus || swatch.hovered || swatch.selected
                                      ? Theme.t1 : Theme.stroke2
                    }
                    onClicked: paint.choose(choice)
                }
            }
            Basic.TextField {
                id: field
                objectName: "studio-hex-" + paint.key
                Accessible.name: paint.label + " HEX"
                width: 78; height: 23
                font.family: Theme.fontUi; font.pixelSize: 12
                padding: 3
                selectByMouse: true
                horizontalAlignment: Text.AlignHCenter
                color: Theme.t1
                maximumLength: 7
                text: paint.hex
                onActiveFocusChanged: {
                    if (activeFocus) selectAll()
                    else {
                        if (text.toLowerCase() !== paint.hex.toLowerCase()) paint.apply(text)
                        text = Qt.binding(() => paint.hex)
                    }
                }
                onAccepted: focus = false
                Keys.onEscapePressed: event => {
                    text = paint.hex
                    focus = false
                    event.accepted = true
                }
                background: Rectangle {
                    radius: 3; color: Theme.tint(.04)
                    border.color: field.activeFocus ? (Theme.validHex(field.text) ? Theme.accent : Theme.err) : Theme.stroke2
                }
            }
            StudioButton {
                width: 22; height: 23
                glyph: "reset"; hint: "Restore " + paint.label.toLowerCase()
                onClicked: look.player.setPreference(paint.key, paint.key === "studioAccent" ? "mint" : paint.fallback)
            }
        }
    }

    PaintRow {
        label: "Panel background"
        key: Theme.panelKey
        fallback: Theme.panelDefault
        swatches: Theme.light ? ["#f5f6f8","#e4e6e9","#e8eff8","#e5f0eb","#f2ebfa","#f5eee5"]
                              : [Theme.panelDefault,"#101113","#182638","#192c28","#2b2235","#322721"]
    }
    PaintRow {
        label: "Preview background"
        key: "studioPreview"
        fallback: "#08090a"
        swatches: ["#08090a","#000000","#202226","#333e4d","#777777","#ffffff"]
    }
    PaintRow {
        label: "Accent color"
        key: "studioAccent"
        fallback: String(Theme.accent)
        presets: ["mint", "orange", "white"]
        swatches: [Theme.light ? "#087968" : "#68d4ba",
                   Theme.light ? "#e56717" : Theme.dusk ? "#f287a7" : "#ff8a3d",
                   Theme.light ? "#1a1e28" : Theme.dusk ? "#fff6fb" : "#f3f3f5",
                   "#65acff", "#b495ff", "#ff8caf", "#ffb766", "#adda72"]
    }
}
