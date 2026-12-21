import QtQuick
import QtQuick.Effects

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: bg

    readonly property color bg: config.bg
    readonly property color fg: config.fg
    readonly property color muted: config.muted
    readonly property color accent: config.accent
    readonly property color red: config.red
    readonly property color yellow: config.yellow

    readonly property real u: height / 1080
    readonly property string mono: "JetBrainsMono Nerd Font"

    property date now: new Date()
    property bool failed: false
    property int session: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0

    function login() {
        if (user.text.length === 0) {
            user.forceActiveFocus()
            return
        }
        sddm.login(user.text, password.text, session)
    }

    FontLoader { id: manrope; source: "fonts/Manrope.ttf" }
    FontLoader { id: lucide; source: "fonts/lucide.ttf" }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.now = new Date()
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.failed = true
            password.text = ""
            password.forceActiveFocus()
        }
    }

    // ===== Фон =====
    Image {
        anchors.fill: parent
        source: config.background
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: 0.5
    }

    // ===== Часы =====
    Text {
        id: clock
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -150 * root.u
        text: Qt.formatTime(root.now, "HH:mm")
        color: root.fg
        font.family: manrope.name
        font.pixelSize: 200 * root.u
        font.variableAxes: { "wght": 800 }
        layer.enabled: true
        layer.effect: MultiEffect {
            autoPaddingEnabled: true
            shadowEnabled: true
            shadowColor: root.accent
            shadowOpacity: 0.55
            shadowBlur: 1.0
            blurMax: 48
        }
    }

    // ===== Дата =====
    Text {
        id: date
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -30 * root.u
        text: {
            var s = root.now.toLocaleDateString(Qt.locale("ru_RU"), "dddd, d MMMM")
            return s.charAt(0).toUpperCase() + s.slice(1)
        }
        color: root.accent
        font.family: manrope.name
        font.pixelSize: 27 * root.u
        font.variableAxes: { "wght": 600 }
        layer.enabled: true
        layer.effect: MultiEffect {
            autoPaddingEnabled: true
            shadowEnabled: true
            shadowColor: root.accent
            shadowOpacity: 0.45
            shadowBlur: 0.6
            blurMax: 32
        }
    }

    // ===== Пароль =====
    Rectangle {
        id: pill
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: 70 * root.u
        width: 320 * root.u
        height: 52 * root.u
        radius: height / 2
        color: Qt.rgba(root.bg.r, root.bg.g, root.bg.b, 0.5)
        border.width: 2
        border.color: root.failed ? root.red : keyboard.capsLock ? root.yellow : root.accent

        TextInput {
            id: password
            anchors.fill: parent
            anchors.leftMargin: 24 * root.u
            anchors.rightMargin: 24 * root.u
            horizontalAlignment: TextInput.AlignHCenter
            verticalAlignment: TextInput.AlignVCenter
            clip: true
            focus: true
            echoMode: TextInput.Password
            passwordCharacter: "●"
            color: root.fg
            font.family: manrope.name
            font.pixelSize: 13 * root.u
            font.letterSpacing: 4 * root.u
            KeyNavigation.tab: user
            onTextEdited: root.failed = false
            onAccepted: root.login()
        }
        Text {
            anchors.centerIn: parent
            visible: password.text.length === 0
            text: root.failed ? "Неверный пароль" : "Введите пароль"
            color: root.failed ? root.red : root.muted
            font.family: manrope.name
            font.pixelSize: 15 * root.u
            font.variableAxes: { "wght": 500 }
        }
    }

    // ===== Кто входит =====
    TextInput {
        id: user
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: pill.bottom
        anchors.topMargin: 16 * root.u
        width: pill.width
        horizontalAlignment: TextInput.AlignHCenter
        text: userModel.lastUser
        color: activeFocus ? root.fg : root.muted
        font.family: root.mono
        font.pixelSize: 13 * root.u
        KeyNavigation.tab: password
        onAccepted: password.forceActiveFocus()

        Text {
            anchors.centerIn: parent
            visible: user.text.length === 0
            text: "логин"
            color: root.muted
            font: user.font
        }
    }

    // ===== Раскладка =====
    Text {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.rightMargin: 30 * root.u
        anchors.topMargin: 26 * root.u
        text: {
            var l = keyboard.layouts[keyboard.currentLayout]
            return l ? l.shortName.toUpperCase() : ""
        }
        color: root.muted
        font.family: root.mono
        font.pixelSize: 16 * root.u
    }

    // ===== Сессия (Hyprland и т.п.) — щелчок переключает =====
    Repeater {
        id: sessions
        model: sessionModel
        Item {
            property string name: model.name
        }
    }
    Row {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.leftMargin: 30 * root.u
        anchors.bottomMargin: 26 * root.u
        spacing: 9 * root.u

        Text {
            text: "\ue11d"
            color: sessionArea.containsMouse ? root.accent : root.muted
            font.family: lucide.name
            font.pixelSize: 17 * root.u
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: sessions.count > root.session && sessions.itemAt(root.session) ? sessions.itemAt(root.session).name : ""
            color: sessionArea.containsMouse ? root.fg : root.muted
            font.family: root.mono
            font.pixelSize: 14 * root.u
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    MouseArea {
        id: sessionArea
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        width: 320 * root.u
        height: 64 * root.u
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: if (sessionModel.rowCount() > 0) root.session = (root.session + 1) % sessionModel.rowCount()
    }

    // ===== Питание =====
    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 24 * root.u
        anchors.bottomMargin: 18 * root.u
        spacing: 4 * root.u

        Repeater {
            model: [
                { glyph: "\ue11e", can: sddm.canSuspend, run: function() { sddm.suspend() } },
                { glyph: "\ue149", can: sddm.canReboot, run: function() { sddm.reboot() } },
                { glyph: "\ue140", can: sddm.canPowerOff, run: function() { sddm.powerOff() } }
            ]
            Item {
                width: 38 * root.u
                height: 38 * root.u
                visible: modelData.can
                Text {
                    anchors.centerIn: parent
                    text: modelData.glyph
                    color: area.containsMouse ? root.accent : root.muted
                    font.family: lucide.name
                    font.pixelSize: 19 * root.u
                }
                MouseArea {
                    id: area
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: modelData.run()
                }
            }
        }
    }

    Component.onCompleted: (user.text.length === 0 ? user : password).forceActiveFocus()
}
