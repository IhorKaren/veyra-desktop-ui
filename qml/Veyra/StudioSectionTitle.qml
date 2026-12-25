import QtQuick
import QtQuick.Layouts

RowLayout {
    required property string label
    required property string glyph
    id: section
    visible: Theme.studio
    Layout.fillWidth: true
    Layout.minimumWidth: 0
    Layout.preferredHeight: Theme.sectionHeight
    spacing: 6
    VIcon { name: section.glyph; size: 14; color: Theme.accent }
    Text {
        Layout.fillWidth: true
        text: section.label
        color: Theme.t1
        font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
        elide: Text.ElideRight
    }
}
