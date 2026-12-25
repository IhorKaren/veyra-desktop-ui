import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: status
    required property var player
    property bool compact: false
    implicitWidth: compact ? 232 : 0
    implicitHeight: 28
    signal diagnostics()
    color: compact ? "transparent" : Theme.studioSurface
    Rectangle { visible: !status.compact; width: parent.width; height: 1; color: Theme.stroke2 }

    component Meter: Item {
        id: meter
        required property string label
        required property string glyph
        required property real ratio
        required property string hint
        property bool rate: false
        readonly property color tone: ratio < 0 ? Theme.t3
            : rate ? (ratio >= .98 ? Theme.ok : ratio >= .9 ? Theme.warn : Theme.err)
            : ratio < .7 ? Theme.ok : ratio < 1 ? Theme.warn : Theme.err
        implicitWidth: status.compact ? 72 : 82
        implicitHeight: 26
        VIcon { name: meter.glyph; size: 13; y: 5; color: meter.tone }
        Text {
            x: 17; y: 2; width: parent.width - x
            text: meter.label
            font.family: Theme.fontUi; font.pixelSize: 11
            color: meter.tone
            elide: Text.ElideRight
        }
        Rectangle {
            y: 22; width: parent.width; height: 2; color: Theme.stroke2
            Rectangle {
                height: parent.height
                width: parent.width * Math.max(0, Math.min(1, meter.ratio))
                color: meter.tone
            }
        }
        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: status.diagnostics() }
        Accessible.role: Accessible.Button
        Accessible.name: label + " " + hint
        Accessible.onPressAction: status.diagnostics()
        ToolTip.visible: hover.hovered
        ToolTip.delay: 450
        ToolTip.text: hint
    }
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: status.compact ? 0 : 12; anchors.rightMargin: status.compact ? 0 : 8
        spacing: status.compact ? 8 : 14
        Rectangle {
            visible: !status.compact
            width: 7; height: 7; radius: 4
            color: status.player.failed ? Theme.err : status.player.captureRecovering ? Theme.warn
                : status.player.running ? Theme.ok : Theme.t3
        }
        Text {
            visible: !status.compact
            Layout.maximumWidth: Math.min(240, status.width * .25)
            Layout.minimumWidth: 0
            text: status.player.statusText || (status.player.hasSource ? status.player.sourceName : "No source")
            textFormat: Text.PlainText
            elide: Text.ElideRight; color: Theme.t2
            font.family: Theme.fontUi; font.pixelSize: 11
        }
        Meter {
            objectName: "studio-fps"
            glyph: "activity"; rate: true
            label: (status.player.submitFpsKnown ? status.player.submitFps.toFixed(1) : "—") + " FPS"
            ratio: status.player.submitFpsKnown ? status.player.outputRateRatio : -1
            hint: "Submitted FPS · bar shows actual output / effective target"
        }
        Meter {
            objectName: "studio-time"
            glyph: "clock"
            label: (status.player.chainTotalMsKnown ? status.player.chainTotalMs.toFixed(1) : "—") + " ms"
            ratio: status.player.chainTotalMsKnown && status.player.stageBudgetMs > 0
                ? status.player.chainTotalMs / status.player.stageBudgetMs : -1
            hint: "Processing time / source frame budget"
        }
        Meter {
            objectName: "studio-gpu"
            glyph: "cpu"
            label: "GPU " + (status.player.gpuUtilizationKnown ? Math.round(status.player.gpuUtilization) + "%" : "—")
            ratio: status.player.gpuUtilizationKnown ? status.player.gpuUtilization / 100 : -1
            hint: "GPU utilization · " + (status.player.gpuMonitorName || "All GPUs")
        }
        Text {
            visible: !status.compact
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            text: (status.player.outputSummary || status.player.sourceSummary || "")
            textFormat: Text.PlainText
            horizontalAlignment: Text.AlignRight
            elide: Text.ElideRight; color: Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 11
        }
        StudioButton {
            visible: !status.compact
            objectName: "studio-diagnostics"
            glyph: "gauge"; hint: "Performance diagnostics"
            onClicked: status.diagnostics()
        }
    }
}
