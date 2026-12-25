import QtQuick

Text {
    color: Theme.studio ? Theme.t1 : Theme.t3
    font.family: Theme.fontUi
    font.pixelSize: Theme.fsEyebrow
    font.letterSpacing: Theme.studio ? 0 : 0.08 * Theme.fsEyebrow
    font.weight: Theme.studio ? Font.DemiBold : Font.Normal
}
