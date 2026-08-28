import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    id: root
    width: 900
    height: 600
    visible: true
    title: "AGV Robot HMI Server Console"
    color: "#18191c" // 차분한 프리미엄 다크 배경색

    // --- 스타일 테마 정의 ---
    readonly property color colorCardBg: "#22242a"
    readonly property color colorCardBorder: "#2e323d"
    readonly property color colorPrimary: "#00adb5"   // 메인 강조색 (청록)
    readonly property color colorAccent: "#ff5722"    // 포인트색 (주황)
    readonly property color colorTextMain: "#ffffff"
    readonly property color colorTextSub: "#8a8f9d"
    readonly property string fontMain: "Malgun Gothic"

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 20

        // =========================================================
        // 1. 상단 헤더 영역
        // =========================================================
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                width: 4
                height: 28
                color: colorPrimary
                radius: 2
            }

            Text {
                text: "ROBOT HMI CONTROL CENTER"
                color: colorTextMain
                font.family: fontMain
                font.pixelSize: 22
                font.bold: true
                font.letterSpacing: 1.5
            }

            Item { Layout.fillWidth: true } // 우측 여백 확보

            // 서버 실행 상태 표시 바
            Rectangle {
                implicitWidth: statusText.implicitWidth + 24
                implicitHeight: 32
                color: "#122a2d"
                border.color: colorPrimary
                border.width: 1
                radius: 16

                RowLayout {
                    anchors.centerIn: parent
                    spacing: 8

                    Rectangle {
                        width: 8; height: 8
                        radius: 4
                        color: colorPrimary
                    }
                    Text {
                        id: statusText
                        text: "TCP 9999 | WS 8765 ACTIVE"
                        color: colorPrimary
                        font.family: fontMain
                        font.pixelSize: 11
                        font.bold: true
                    }
                }
            }
        }

        // =========================================================
        // 2. 메인 대시보드 카드 레이아웃
        // =========================================================
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 20

            // ---------------------------------------------------------
            // [좌측 영역] 센서 데이터 & 모니터링 (40% 너비)
            // ---------------------------------------------------------
            ColumnLayout {
                Layout.preferredWidth: parent.width * 0.4
                Layout.fillHeight: true
                spacing: 20

                // 카드 1: 연결 상태 카드
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 100
                    color: colorCardBg
                    border.color: colorCardBorder
                    border.width: 1
                    radius: 12

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 8

                        Text {
                            text: "ROBOT CONNECTION STATUS"
                            color: colorTextSub
                            font.family: fontMain
                            font.pixelSize: 11
                            font.bold: true
                        }

                        RowLayout {
                            spacing: 12

                            // 상태 램프 (연결 상태에 따른 초록/빨강 애니메이션)
                            Rectangle {
                                width: 14; height: 14
                                radius: 7
                                color: PyServer.robotStatus.includes("연결됨") ? "#4caf50" : "#f44336"

                                SequentialAnimation on opacity {
                                    loops: Animation.Infinite
                                    running: true
                                    PropertyAnimation { to: 0.3; duration: 800 }
                                    PropertyAnimation { to: 1.0; duration: 800 }
                                }
                            }

                            Text {
                                text: PyServer.robotStatus
                                color: colorTextMain
                                font.family: fontMain
                                font.pixelSize: 16
                                font.bold: true
                            }
                        }
                    }
                }

                // 카드 2: 바퀴 회전수 (RPM) 게이지 카드
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: colorCardBg
                    border.color: colorCardBorder
                    border.width: 1
                    radius: 12

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 20
                        spacing: 15

                        Text {
                            text: "WHEEL SPEED (RPM)"
                            color: colorTextSub
                            font.family: fontMain
                            font.pixelSize: 11
                            font.bold: true
                        }

                        Item { Layout.fillHeight: true }

                        // 실시간 수치 데이터 표시
                        ColumnLayout {
                            Layout.alignment: Qt.AlignHCenter
                            spacing: 0

                            Text {
                                text: PyServer.robotRpm.toFixed(0)
                                color: colorPrimary
                                font.family: fontMain
                                font.pixelSize: 52
                                font.bold: true
                                Layout.alignment: Qt.AlignHCenter

                                Behavior on text {
                                    SequentialAnimation {
                                        PropertyAnimation { target: parent; property: "scale"; to: 1.15; duration: 80 }
                                        PropertyAnimation { target: parent; property: "scale"; to: 1.0; duration: 80 }
                                    }
                                }
                            }

                            Text {
                                text: "REVOLUTIONS PER MINUTE"
                                color: colorTextSub
                                font.family: fontMain
                                font.pixelSize: 10
                                Layout.alignment: Qt.AlignHCenter
                            }
                        }

                        // 가속도 프로그레스 바 (0 ~ 250 RPM 기준)
                        Rectangle {
                            Layout.fillWidth: true
                            height: 8
                            color: "#16171b"
                            radius: 4

                            Rectangle {
                                height: parent.height
                                width: Math.min(parent.width, (PyServer.robotRpm / 250.0) * parent.width)
                                color: colorPrimary
                                radius: 4

                                Behavior on width {
                                    NumberAnimation { duration: 250; easing.type: Easing.OutQuad }
                                }
                            }
                        }

                        Item { Layout.fillHeight: true }
                    }
                }
            }

            // ---------------------------------------------------------
            // [우측 영역] 웹 실시간 제어 명령 로그 (60% 너비)
            // ---------------------------------------------------------
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: colorCardBg
                border.color: colorCardBorder
                border.width: 1
                radius: 12

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 15

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "WEB COMMAND MONITOR"
                            color: colorTextSub
                            font.family: fontMain
                            font.pixelSize: 11
                            font.bold: true
                        }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: "LIVE RELAY"
                            color: colorAccent
                            font.family: fontMain
                            font.pixelSize: 10
                            font.bold: true
                        }
                    }

                    // 최근 수신된 명령 대형 카드
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 80
                        color: "#2a2d35"
                        radius: 8

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 16
                            spacing: 15

                            Text {
                                text: "📥"
                                font.pixelSize: 24
                            }

                            ColumnLayout {
                                spacing: 4
                                Text {
                                    text: "LATEST WEB COMMAND"
                                    color: colorTextSub
                                    font.family: fontMain
                                    font.pixelSize: 10
                                }
                                Text {
                                    text: PyServer.latestWebCmd
                                    color: colorAccent
                                    font.family: fontMain
                                    font.pixelSize: 18
                                    font.bold: true
                                }
                            }
                        }
                    }

                    // 명령 수신 이력 리스트 (실시간 쌓임)
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        color: "#191a1e"
                        radius: 8
                        clip: true

                        ListView {
                            id: cmdListView
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 8
                            model: ListModel { id: cmdModel }

                            delegate: Rectangle {
                                width: cmdListView.width
                                height: 36
                                color: "#22242b"
                                radius: 4

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 12
                                    anchors.rightMargin: 12

                                    Text {
                                        text: model.timestamp
                                        color: colorTextSub
                                        font.family: fontMain
                                        font.pixelSize: 11
                                    }
                                    Text {
                                        text: model.command
                                        color: colorTextMain
                                        font.family: fontMain
                                        font.pixelSize: 12
                                        font.bold: true
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        text: "RELAYED TO ROBOT"
                                        color: "#4caf50"
                                        font.family: fontMain
                                        font.pixelSize: 9
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // --- 웹에서 새 명령이 수신될 때 리스트에 이력 자동 추가 ---
    Connections {
        target: PyServer
        function onWebCmdChanged() {
            var timeStr = Qt.formatDateTime(new Date(), "hh:mm:ss");
            cmdModel.insert(0, {
                "timestamp": timeStr,
                "command": PyServer.latestWebCmd
            });
            if (cmdModel.count > 15) {
                cmdModel.remove(15);
            }
        }
    }
}