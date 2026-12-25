import QtQuick

// Same start/skip contract as the original palette intros. Reveal the actual
// page behind the curtain, keeping the native window controls available.
Rectangle {
    id: intro
    color: Theme.studioSurface
    property bool running: false
    property bool dismissing: false
    property real ms: 0
    property int frames: 0
    property real worstFrameMs: 0
    signal finished()

    function start() {
        if (running || dismissing) return
        forceActiveFocus()
        running = true
    }
    function dismiss() {
        if (dismissing) return
        dismissing = true
        running = false
        finished()
    }

    opacity: Math.max(0, 1 - ms / 280)
    FrameAnimation {
        running: intro.running
        onTriggered: {
            ++intro.frames
            const elapsed = frameTime * 1000
            if (intro.frames > 2) intro.worstFrameMs = Math.max(intro.worstFrameMs, elapsed)
            intro.ms += elapsed
            if (intro.ms >= 280) {
                intro.running = false
                intro.finished()
            }
        }
    }
    Keys.onPressed: event => { event.accepted = true; dismiss() }
    TapHandler { onTapped: intro.dismiss() }
}
