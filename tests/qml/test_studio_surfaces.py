"""Offscreen Studio surface checks. Uses only local QML, fonts and synthetic state."""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile

from test_studio_workspace import ROOT, English, fake_player
from PySide6.QtCore import QCoreApplication, QEvent, QUrl, Qt, QPoint
from PySide6.QtGui import QFontDatabase, QFont, QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtTest import QTest


def fixture():
    player_qml = fake_player(True)
    for name, value in {
        "xbox": """QtObject {
            signal started()
            property var state: ({signedIn:false, hosts:[], devices:[], lastLabel:""})
            function load() {}
            function unload() {}
        }""",
        "moonlight": """QtObject {
            signal started()
            property var hosts: []
            property var apps: []
            property var state: ({hosts:[], apps:[], lastLabel:""})
            function load() {}
            function unload() {}
        }""",
        "updates": """QtObject {
            property string latestVersion: ""
            property bool checking: false
            property QtObject portable: QtObject {
                signal installationReady()
                property bool available: false
                property bool downloading: false
                property bool installing: false
                property bool restarting: false
                property bool ready: false
                property string targetVersion: "2.2.6"
                property string sizeText: ""
                property real progress: 0
                property string errorText: ""
                property string releaseNotes: ""
            }
        }""",
        "gameSubUpdates": """QtObject {
            signal updateOffered()
            property bool busy: false
            property bool available: false
            property var database: ({notes:"",version:"",url:""})
        }""",
        "exportQueueModel": """ListModel {
            property int selectedId: -1
        }""",
    }.items():
        player_qml, n = re.subn(rf"property var {name}: .*", f"property QtObject {name}: {value}", player_qml)
        assert n == 1, name
    return player_qml.replace("signal snapshotChanged()", "signal snapshotChanged()\nsignal captureChanged()")


def shell_fixture():
    source = fixture().replace("signal captureChanged()", """signal captureChanged()
    signal playlistRequested()
    signal compareChanged()
    signal notice(string text, bool isError)
    signal warningNotice(string text)
    signal overlayRestartSuggested(string kind)
    signal startupFullscreenRequested()
    signal navigate(string page)
    signal mediaOpenRequested()
    signal subtitlesChanged()
    signal gameSubHudLoadFailed(string message)""")
    source = source.replace("signal updateOffered()", "signal updateOffered()\nfunction automaticCheck() {}")
    source = source.replace('property string latestVersion:', '''signal updateAvailable(string version)
        function startAutomaticCheck() {}
        property string latestVersion:''')
    source = re.sub(r"function screenAvailableAt\(\).*", "function screenAvailableAt(){return Qt.rect(0,0,1600,960)}", source)
    source = re.sub(r"property var playlist: .*", """property QtObject playlist: ListModel {
        signal error(string text)
        property int currentIndex: -1
        property int sortMode: 0
        property bool autoAdvance: true
        property int repeatMode: 0
        property bool busy: false
        property string status: ""
    }""", source)
    return re.sub(r"property var perfDiagnostics: .*", """property QtObject perfDiagnostics: QtObject {
        signal marked(int number)
        signal finished(bool ok)
        property string state: "idle"
        property bool analyzerAvailable: false
        property string message: ""
        property string headline: ""
        property string outputRoot: ""
        property string zipPath: ""
        property int durationSeconds: 0
        property int elapsedSeconds: 0
        property int marks: 0
        property var findings: []
    }""", source)


def items(parent):
    for item in parent.childItems():
        yield item
        yield from items(item)


def find(window, name):
    return next(i for i in items(window.contentItem()) if i.objectName() == name)


def click(window, item):
    assert item.isVisible()
    pos = item.mapToScene(item.boundingRect().center()).toPoint()
    QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, pos)
    QTest.qWait(60)


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=Path)
    parser.add_argument("--original", action="store_true")
    args = parser.parse_args()
    app = QGuiApplication([sys.argv[0]] + ([] if args.original else ["--studio-ui"]))
    app.setQuitOnLastWindowClosed(False)
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for file in ["segoeui.ttf", "seguisb.ttf", "consola.ttf", "msyh.ttc"]:
        if (fonts / file).is_file():
            QFontDatabase.addApplicationFont(str(fonts / file))
    QFont.insertSubstitution("Noto Sans SC", "Segoe UI")
    translator = English()
    engine = QQmlEngine()
    engine.setUiLanguage("en")
    engine.addImportPath(str(ROOT / "qml"))
    engine.setOutputWarningsToStandardError(False)
    warnings = []
    engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))
    components = []

    def obj(source):
        component = QQmlComponent(engine)
        component.setData(source.encode(), QUrl.fromLocalFile(str(ROOT / "qml/Veyra/StudioHarness.qml")))
        assert component.isReady(), component.errorString()
        components.append(component)
        result = component.create()
        assert result, component.errorString()
        return result

    def translate():
        # Load fonts and components before installing the Python translator.
        app.installTranslator(translator)
        engine.retranslate()
        QTest.qWait(100)

    def shot(window, key):
        if args.shots:
            name = "Original" if args.original else "Studio"
            QTest.mouseMove(window, QPoint(2, 2))
            QTest.qWait(150)
            assert window.grabWindow().save(str(args.shots / f"{name}-surface-{key}.png"))

    def close(window):
        window.close()
        window.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app.removeTranslator(translator)
        assert not warnings, warnings[:5]

    player = obj(fixture())
    engine.rootContext().setContextProperty("veyra", player)
    engine.rootContext().setContextProperty("vySoftwareUi", True)
    player.setProperty("ps5Control",dict(enabled=True))
    player.setProperty("lastSource",dict(kind="capture",summary="AVerMedia GC553G2"))
    player.setProperty("recentFiles",[dict(label="Sample clip.mp4",path="Test.mp4",exists=True)])
    player.setProperty("ps5",dict(host="",profile=""))
    player.setProperty("presets",[dict(name="Quality Optimized",index=0,nodeMode=False,contents=31,note="NR 0.85"),
                                  dict(name="Quality · No NR",index=1,nodeMode=False,contents=31,note="Video SR")])

    def page_window(kind, page_id, extra):
        win = obj("""import QtQuick
import Veyra 1.0
import "."
Window {
    id: pageHost
    color: Theme.studioSurface; visible: true; width: 1170; height: 735
    property string shownPage: "PAGE"
    property string leavingPage: ""
    property bool fullscreen: false
    property bool maximized: false
    readonly property real inset: Theme.studio && shownPage !== "min" ? 34 : 0
    VBackdrop { anchors.fill: parent }
    Item {
        id: homeArea; anchors.fill: parent
        COMPONENT { objectName: "probe"; home: homeArea; pageId: "PAGE"; EXTRA }
    }
    StudioTitleBar { visible: pageHost.inset > 0; width: parent.width; player: veyra; currentPage: "PAGE" }
}""".replace("COMPONENT", kind).replace("PAGE", page_id).replace("EXTRA", extra))
        translate()
        return win, find(win, "probe")

    win, page = page_window("SettingsPage", "set", "topChromeInset: pageHost.inset")
    sections = [s["id"] for s in page.property("sections").toVariant()]
    expected = set("look window play record sub gamesub audio perf compat ps5 xbox keys comp about sponsor".split())
    if (ROOT / "src/ui/bridge/OnlineStream.cpp").exists():  # 2.2.7+
        expected.add("online")
    assert set(sections) == expected and len(sections) == len(expected), sections
    nav = find(win, "settings-navigation")
    body = find(win, "settings-content")
    for w, h in [(1170, 735), (760, 510)]:
        win.resize(w, h)
        QTest.qWait(80)
        assert page.property("iconRail") == (w < 840 and not args.original)
        for key in sections:
            assert page.setProperty("section", key)
            QTest.qWait(55)
            entry = find(win, "settings-nav-" + key)
            assert entry.property("selected") and body.property("contentHeight") > 0
            assert abs(body.property("contentY") - body.property("originY")) < 1
            if not args.original:
                assert 0 <= entry.mapToItem(nav, entry.boundingRect().center()).y() <= nav.height(), key
            if key in ("look", "record", "keys") and w > 700:
                shot(win, "settings-" + key)
    if args.original:
        nav.setProperty("contentY", max(0, nav.property("contentHeight") - nav.height()))
        QTest.qWait(80)
    click(win, find(win, "settings-nav-about"))
    assert page.property("section") == "about"
    close(win)
    print(f"PASS Settings navigation and content for {len(sections)} sections at two widths")

    win, page = page_window("HomePage", "home", "y: pageHost.inset; height: homeArea.height - y")
    shot(win, "home")
    for width in [1170, 650, 420]:
        win.resize(width, 670)
        QTest.qWait(100)
        cards = [i for i in items(win.contentItem()) if i.objectName().startswith("home-source-")]
        assert len(cards) == 6
        for card in cards:
            bounds = card.mapRectToScene(card.boundingRect())
            assert bounds.width() > 0 and bounds.left() >= -1 and bounds.right() <= width + 1
    close(win)
    win, page = page_window("MinimalPage", "min", "")
    close(win)
    win, page = page_window("ExportPage", "exp", "topChromeInset: pageHost.inset")
    assert find(win, "export-queue-card").isVisible()
    shot(win, "export")
    win.resize(720, 420)
    QTest.qWait(100)
    for tab in range(3):
        page.setProperty("compactTab", tab)
        QTest.qWait(60)
        assert find(win, "export-queue-card").isVisible() == (tab == 0)
        assert find(win, "export-settings-card").isVisible() == (tab == 2)
    close(win)
    print("PASS Home, Cinema and Export")

    win = obj("""import QtQuick
import Veyra 1.0
import "."
Window {
    color: Theme.studioSurface; visible: true; width: 1120; height: 740
    DialogHost { objectName: "dialogs" }
}""")
    host = find(win, "dialogs")
    for key in ["capture", "manage", "save", "ps5", "ps5-stop", "ps5-pin", "moonlight", "xbox",
                "network", "screen", "screen-viewing", "subtitle", "audio", "translation", "autotune", "update"]:
        if key == "ps5-pin":
            player.setProperty("ps5LoginPrompt", {"requestId": "synthetic-prompt"})
        host.setProperty("dialog", key)
        QTest.qWait(70)
        translate()
        layer = next((i for i in items(win.contentItem()) if i.property("key") == key and i.isVisible()), None)
        assert layer is not None, (key, warnings[:3])
        assert layer.property("shown"), key
        for width, height in [(1120, 740), (520, 410)]:
            win.resize(width, height)
            QTest.qWait(80)
            assert 0 < layer.width() <= width and 0 < layer.height() <= height, key
            if width > 700:
                shot(win, key)
        host.setProperty("dialog", "")
        player.setProperty("ps5LoginPrompt", {})
        app.removeTranslator(translator)
        assert not warnings, (key, warnings[:5])
    close(win)
    print("PASS 16 source, preset, processing and update dialogs")

    owner = obj("""import QtQuick
import Veyra 1.0
Window { visible:true; width:1080; height:720; color: Theme.studioSurface
    property bool fullscreen:false
    property bool maximized:false
    property bool fullLocked:false
}""")
    engine.rootContext().setContextProperty("studioOwner",owner)
    win = obj("""import QtQuick
import Veyra 1.0
import "."
PlaylistWindow {owner:studioOwner;hasRecentFiles:false;playlist:ListModel {
    signal error(string text)
    property bool busy: false
    property bool autoAdvance: true
    property int sortMode: 0
    ListElement { entryName:"Studio test clip"; entryPath:"Sample.mp4"; entrySize:"12 MB"; entryModified:""; entryNetwork:false; entryCurrent:true; entryState:"paused"; entryGroup:""; entrySubtitle:"" }
} }""")
    win.show()
    QTest.qWait(180)
    translate()
    assert win.isVisible()
    shot(win, "playlist")
    click(win, find(win, "playlist-select-0"))
    assert win.property("selectedPath") == "Sample.mp4"
    close(win)
    win = obj("""import QtQuick
import Veyra 1.0
import "."
ControllerPanelWindow { owner:studioOwner; bridge:veyra; opened:true; initialized:true }""")
    win.show()
    QTest.qWait(180)
    translate()
    assert win.isVisible()
    shot(win, "controller")
    for step in ["method", "bindings", "feel", "connect"]:
        win.setProperty("page", step)
        QTest.qWait(75)
        assert find(win, "controller-panel-body").isVisible()
    close(win)
    win = obj("""import QtQuick
import Veyra 1.0
import "."
FullscreenBar { owner:studioOwner; shown:true }""")
    player.setProperty("currentPresetName", "Custom")
    full_name = "GTA 6 Quality Optimized - No NR"
    player.setProperty("presets", [{"name": full_name, "nodeMode": False, "index": 4}])
    player.setProperty("studioState", {"active": 0, "a": full_name, "reference": {"name": full_name}})
    win.show()
    QTest.qWait(180)
    translate()
    assert win.isVisible()
    for timeline in [True, False]:
        player.setProperty("timelineSeekable", timeline)
        win.setProperty("cinema", timeline)
        QTest.qWait(80)
        assert win.property("barHeight") == ((64 if timeline else 48) if args.original else (56 if timeline else 38))
        label = find(win, "cine-preset-label")
        assert label.property("text") == ("Custom" if args.original else full_name)
        if not timeline and not args.original:
            assert not label.property("truncated")
            shot(win, "fullscreen-preset")
        if not args.original:
            slider = find(win, "cine-volume")
            pos = slider.mapToScene(slider.boundingRect().center()).toPoint()
            QTest.wheelEvent(win, pos, QPoint(0, 120))
            QTest.qWait(40)
            assert round(player.property("volume"), 2) == (.25 if timeline else .26)
    close(win)
    win = obj("""import QtQuick
import Veyra 1.0
import "."
RecordingIndicator { owner:studioOwner; elapsed: "00:02:35"; paused:false }""")
    win.show()
    QTest.qWait(180)
    translate()
    assert win.isVisible()
    shot(win, "recording")
    win.setProperty("paused", True)
    QTest.qWait(60)
    assert find(win, "recording-indicator-time").isVisible()
    close(win)
    close(owner)
    print("PASS Playlist, controller pages, transport and recording indicator")

    win = obj("""import QtQuick
import Veyra 1.0
import "."
import "overlay" as GameSub
Window { visible:true; width:920; height:600; color:Theme.studioSurface
    GameSub.Hud { anchors.fill:parent; hudState: ({active:true, caption:{visible:true,source:"npc", original:"Sample", translation:"Studio subtitle"}}) }
    TopDock {currentPage:"min"; width:parent.width; opened:true}
    UpdateBanner { anchors.centerIn:parent; shown:true; version:"2.2.6" }
}""")
    translate()
    shot(win, "hud")
    close(win)
    print("PASS HUD, update banner and retractable navigation")

    win = obj("""import QtQuick
import Veyra 1.0
import "."
Window {
    visible: true; width: 920; height: 710; color: Theme.studioSurface
    property int completions: 0
    property bool showing: !!activePopup?.visible
    property var activePopup: null
    PerfDiagnosticsDialog { id: perf }
    PlaybackRateDialog { id: rate }
    CaptureGuideDialog { id: guide }
    CaptureLegacyPicker { id: formats }
    OnboardingGuide { id: tour; targetFor: key => null }
    StudioIntro { id: intro; anchors.fill: parent; visible: false; onFinished: { ++completions; visible = false } }
    function startIntro() { intro.visible = true; intro.start() }
    function choose(name) {
        activePopup = ({ perf, rate, guide, formats, tour })[name]
        if (activePopup === tour) tour.start()
        else activePopup.open()
    }
    function dismiss() { activePopup.close() }
}""")
    translate()
    if not args.original:
        win.startIntro()
        QTest.qWait(50)
        QTest.keyClick(win, Qt.Key_Escape)
        QTest.qWait(340)
        assert win.property("completions") == 1
    for name in ("guide", "formats", "perf", "rate", "tour"):
        win.choose(name)
        QTest.qWait(190)
        assert win.property("showing"), name
        if name == "tour":
            shot(win, "tour")
        win.dismiss()
        QTest.qWait(160)
    close(win)
    print("PASS help, format picker, diagnostics, playback speed and onboarding")

    # Main owns a QtCore.Settings instance for side backgrounds. Isolate its INI.
    with tempfile.TemporaryDirectory(prefix="studio-shell-") as directory:
        shell = obj(shell_fixture())
        engine.rootContext().setContextProperty("veyra", shell)
        shell.setProperty("dataDirectory", directory)
        shell.setProperty("ps5Control", {"enabled": False})
        shell.setProperty("ps5", {"host": "", "profile": ""})
        win = obj('import QtQuick\nimport "."\nMain {}')
        win.resize(1120, 735)
        QTest.qWait(300)
        for route in ("home", "set", "pro", "exp", "node", "min", "home"):
            win.goPage(route)
            QTest.qWait(300)
            assert win.property("shownPage") == route
            assert win.property("studioChrome") == (not args.original and route != "min")
            if route == "pro" and not args.original:
                translate()
                shell.setProperty("currentPresetName", "Custom")
                shell.setProperty("applying", True)
                shell.setProperty("running", True)
                shell.property("updates").updateAvailable.emit("2.2.7")
                QTest.qWait(250)
                banner = find(win, "update-dismiss").parentItem()
                assert banner.isVisible() and banner.y() >= win.property("topChromeInset")
                video = find(win, "videoHost")
                assert banner.x() >= video.x() and banner.x() + banner.width() <= video.x() + video.width()
                assert find(win, "studio-applying").isVisible()
                assert find(win, "studio-preset-0").property("selected")
                shot(win, "feedback")
                shell.setProperty("backendWarning", "Backend warning")
                shell.notice.emit("Preset applied", False)
                QTest.qWait(250)
                warning = find(win, "backend-warning-text").parentItem().parentItem()
                toast = find(win, "notice-message").parentItem()
                assert warning.isVisible() and warning.y() >= banner.y() + banner.height()
                assert toast.isVisible() and toast.y() >= warning.y() + warning.height()
                shell.setProperty("backendWarning", "")
                shell.setProperty("applying", False)
                banner.dismiss()
                assert not find(win, "studio-applying").isVisible()
                app.removeTranslator(translator)
            if route == "set":
                translate()
                assert find(win, "set-side-background-brightness").isVisible()
                if not args.original:
                    click(win, find(win, "set-accent-orange"))
                    assert shell.property("preferences").toVariant()["studioAccent"] == "orange"
                    click(win, find(win, "set-accent-mint"))
                shot(win, "settings")
                app.removeTranslator(translator)
            assert not warnings, (route, warnings[:4])
        win.hide()
        win.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert not warnings, warnings[:4]
    print("PASS Main.qml routing across all six pages with isolated synthetic services")


if __name__ == "__main__":
    run()
