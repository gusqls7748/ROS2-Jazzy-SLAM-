import sys
import asyncio
import json
import threading
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Signal, Slot
import websockets

# --- [Qt UI & 중앙 데이터 관리] ---
class ServerMainWindow(QWidget):
    # Qt Signal: (센서 종류/명령, 값)
    data_received_signal = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.initUI()
        self.web_clients = set()
        self.data_received_signal.connect(self.update_ui)

    def initUI(self):
        self.setWindowTitle("PC HMI Server (Nav2 & Robot Control)")
        self.resize(450, 300)
        
        layout = QVBoxLayout()
        self.lbl_status = QLabel("상태: 서버 대기 중...", self)
        self.lbl_rpm = QLabel("바퀴 회전수 (RPM): 0", self)
        self.lbl_web_cmd = QLabel("웹에서 온 최근 명령: 없음", self)
        
        font = self.lbl_rpm.font()
        font.setPointSize(12)
        self.lbl_status.setFont(font)
        self.lbl_rpm.setFont(font)
        self.lbl_web_cmd.setFont(font)

        layout.addWidget(self.lbl_status)
        layout.addWidget(self.lbl_rpm)
        layout.addWidget(self.lbl_web_cmd)
        self.setLayout(layout)

    @Slot(str, str)
    def update_ui(self, data_type, value):
        if data_type == "status":
            self.lbl_status.setText(f"상태: {value}")
        elif data_type == "rpm":
            self.lbl_rpm.setText(f"바퀴 회전수 (RPM): {value}")
        elif data_type == "web_cmd":
            self.lbl_web_cmd.setText(f"웹에서 온 최근 명령: {value}")


# --- [비동기 네트워크 서버 (TCP & WebSocket)] ---
class NetworkServer:
    def __init__(self, ui_app):
        self.ui = ui_app
        self.raspi_writer = None  # 라즈베리파이로 명령을 보낼 TCP 소켓 저장용

    # ① 라즈베리파이 통신 (TCP Socket)
    async def handle_raspi(self, reader, writer):
        self.raspi_writer = writer
        addr = writer.get_extra_info('peername')
        self.ui.data_received_signal.emit("status", f"라즈베리파이 연결됨 ({addr[0]})")
        
        try:
            while True:
                # 개행 문자('\n') 기준으로 패킷을 잘라 읽음
                line = await reader.readline()
                if not line:
                    break
                
                message = line.decode('utf-8').strip()
                if not message:
                    continue

                try:
                    parsed = json.loads(message)
                    if "rpm" in parsed:
                        rpm_val = str(parsed["rpm"])
                        # 1. Qt UI 화면 갱신
                        self.ui.data_received_signal.emit("rpm", rpm_val)
                        # 2. 웹 브라우저들로 실시간 브로드캐스트
                        websockets.broadcast(self.ui.web_clients, json.dumps({"rpm": rpm_val}))
                except json.JSONDecodeError:
                    pass

        except (asyncio.IncompleteReadError, ConnectionResetError, OSError) as e:
            print(f"[경고] 라즈베리파이 통신 강제 종료/끊김: {e}")
        except Exception as e:
            print(f"[에러] 라즈베리파이 예외 발생: {e}")
        finally:
            self.raspi_writer = None
            self.ui.data_received_signal.emit("status", "라즈베리파이 연결 끊김")
            
            # 소켓 안전 닫기 (Windows WinError 64 방지 예외 처리)
            try:
                writer.close()
                await writer.wait_closed()
            except (ConnectionResetError, OSError):
                pass  # 이미 끊긴 소켓 정리 시 발생하는 윈도우 OS 에러 무시
            
            print("[시스템] 라즈베리파이 연결 정리 완료 (서버 계속 대기 중)")

    # ② 웹 브라우저 통신 (WebSocket)
    async def handle_web(self, websocket):
        self.ui.web_clients.add(websocket)
        print(f"[WebSocket] 웹 클라이언트 접속: {websocket.remote_address}")
        try:
            async for message in websocket:
                try:
                    parsed = json.loads(message)
                    cmd = parsed.get('cmd')
                    target = parsed.get('target')
                    cmd_str = f"{cmd} -> {target}"
                    
                    # Qt UI 갱신
                    self.ui.data_received_signal.emit("web_cmd", cmd_str)
                    
                    # 웹에서 받은 명령을 라즈베리파이로 역전송
                    if self.raspi_writer is not None:
                        cmd_packet = json.dumps({"cmd": cmd, "target": target}) + "\n"
                        self.raspi_writer.write(cmd_packet.encode('utf-8'))
                        await self.raspi_writer.drain()
                        print(f"[서버 -> 라즈베리파이 전송 완료]: {cmd_packet.strip()}")
                    else:
                        print("[경고] 라즈베리파이가 연결되어 있지 않아 명령을 보낼 수 없습니다.")

                except json.JSONDecodeError:
                    pass
                except (ConnectionResetError, OSError) as e:
                    print(f"[경고] 명령 전송 중 라즈베리파이 소켓 끊김: {e}")
                    self.raspi_writer = None

        except websockets.exceptions.ConnectionClosedError:
            pass
        finally:
            self.ui.web_clients.remove(websocket)

    # 비동기 루프 및 서버 시작
    async def main_loop(self):
        tcp_server = await asyncio.start_server(self.handle_raspi, '0.0.0.0', 9999)
        ws_server = await websockets.serve(self.handle_web, '0.0.0.0', 8765)
        
        print("🚀 서버 구동 시작 - TCP(9999), WebSocket(8765)")
        async with tcp_server, ws_server:
            await asyncio.gather(
                tcp_server.serve_forever(),
                ws_server.wait_closed()
            )

    def start_asyncio_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.main_loop())


# --- [메인 실행부] ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    window = ServerMainWindow()
    window.show()

    net_server = NetworkServer(window)
    net_thread = threading.Thread(target=net_server.start_asyncio_loop, daemon=True)
    net_thread.start()

    sys.exit(app.exec())