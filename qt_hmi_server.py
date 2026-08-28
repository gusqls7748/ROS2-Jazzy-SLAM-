import sys
import asyncio
import json
import threading
from pathlib import Path

# PySide6 (Qt) 관련 모듈
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtCore import QObject, Signal, Slot, Property
import websockets

# --- [QML <-> Python 브리지 (데이터 전달자)] ---
class QMLBridge(QObject):
    # QML UI를 갱신하기 위한 시그널들
    statusChanged = Signal(str)
    rpmChanged = Signal(float)  # 그래프를 위해 숫자로 전달
    webCmdChanged = Signal(str)

    def __init__(self):
        super().__init__()
        # 내부 저장 변수
        self._status = "서버 대기 중..."
        self._rpm = 0.0
        self._webCmd = "최근 명령 없음"

    # --- QML에서 읽어갈 속성(Property) 정의 ---
    @Property(str, notify=statusChanged)
    def robotStatus(self): return self._status

    @Property(float, notify=rpmChanged)
    def robotRpm(self): return self._rpm

    @Property(str, notify=webCmdChanged)
    def latestWebCmd(self): return self._webCmd

    # --- Python 내부에서 값을 변경할 때 호출하는 함수 ---
    def set_robot_status(self, val):
        if self._status != val:
            self._status = val
            self.statusChanged.emit(val)

    def set_robot_rpm(self, val):
        try:
            rpm_float = float(val)
            if self._rpm != rpm_float:
                self._rpm = rpm_float
                self.rpmChanged.emit(rpm_float)
        except ValueError: pass

    def set_web_cmd(self, val):
        if self._webCmd != val:
            self._webCmd = val
            self.webCmdChanged.emit(val)


# --- [비동기 네트워크 서버 (기존 로직 유지 + Bridge 연동)] ---
class NetworkServer:
    def __init__(self, bridge_obj):
        self.bridge = bridge_obj # Qt Bridge 객체 저장
        self.web_clients = set()
        self.raspi_writer = None

    # ① 라즈베리파이 통신 (TCP Socket)
    async def handle_raspi(self, reader, writer):
        self.raspi_writer = writer
        addr = writer.get_extra_info('peername')
        print(f"[TCP] 로봇 연결됨 ({addr[0]})")
        
        # UI 상태 변경
        self.bridge.set_robot_status(f"연결됨 ({addr[0]})")
        
        try:
            while True:
                line = await reader.readline()
                if not line: break
                
                message = line.decode('utf-8').strip()
                if not message: continue

                try:
                    parsed = json.loads(message)
                    if "rpm" in parsed:
                        rpm_val = parsed["rpm"] # 숫자형태로 받음
                        
                        # 1. Qt UI(Bridge) 갱신 (그래프 및 텍스트)
                        self.bridge.set_robot_rpm(rpm_val)
                        
                        # 2. 웹 브라우저들로 실시간 브로드캐스트 (텍스트로 변환)
                        websockets.broadcast(self.web_clients, json.dumps({"rpm": str(rpm_val)}))
                except json.JSONDecodeError: pass
        except Exception as e:
            print(f"[TCP 에러] {e}")
        finally:
            self.raspi_writer = None
            print("[TCP] 로봇 연결 끊김")
            # UI 상태 변경
            self.bridge.set_robot_status("연결 끊김 (대기 중)")
            self.bridge.set_robot_rpm(0.0) # RPM 초기화
            writer.close()
            await writer.wait_closed()

    # ② 웹 브라우저 통신 (WebSocket)
    async def handle_web(self, websocket):
        self.web_clients.add(websocket)
        print(f"[WebSocket] 웹 클라이언트 접속: {websocket.remote_address}")
        try:
            async for message in websocket:
                try:
                    parsed = json.loads(message)
                    cmd = parsed.get('cmd')
                    target = parsed.get('target')
                    cmd_str = f"{cmd} -> {target}"
                    
                    # Qt UI(Bridge) 갱신
                    self.bridge.set_web_cmd(cmd_str)
                    
                    # ★ 웹 명령을 라즈베리파이로 역전송
                    if self.raspi_writer is not None:
                        cmd_packet = json.dumps({"cmd": cmd, "target": target}, ensure_ascii=False) + "\n"
                        self.raspi_writer.write(cmd_packet.encode('utf-8'))
                        await self.raspi_writer.drain()
                        print(f"[서버 -> 로봇 전송]: {cmd_packet.strip()}")
                    else:
                        print("[경고] 로봇 미연결 - 명령 전송 불가")

                except json.JSONDecodeError: pass
        except websockets.exceptions.ConnectionClosedError: pass
        finally:
            self.web_clients.remove(websocket)
            print(f"[WebSocket] 웹 클라이언트 접속 종료: {websocket.remote_address}")

    # 비동기 루프 및 서버 시작
    async def main_loop(self):
        tcp_server = await asyncio.start_server(self.handle_raspi, '0.0.0.0', 9999)
        ws_server = await websockets.serve(self.handle_web, '0.0.0.0', 8765)
        
        print(" 서버 구동 시작 - TCP(9999), WebSocket(8765)")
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
    app = QGuiApplication(sys.argv) # Widgets 대신 GUI App 사용
    app.setOrganizationName("MyRobotLab")
    app.setOrganizationDomain("robotlab.com")

    # QML 엔진 생성
    engine = QQmlApplicationEngine()

    # 1. Python-QML 브리지 객체 생성 및 등록
    py_bridge = QMLBridge()
    # QML에서 "PyServer"라는 이름으로 이 객체에 접근 가능하게 함
    engine.rootContext().setContextProperty("PyServer", py_bridge)

    # 2. QML 파일 로드
    qml_file = Path(__file__).parent / "hmi_design.qml"
    engine.load(str(qml_file))

    # QML 로드 실패 시 종료
    if not engine.rootObjects():
        sys.exit(-1)

    # 3. 네트워크 서버 스레드 분리 실행
    net_server = NetworkServer(py_bridge) # 브리지 전달
    net_thread = threading.Thread(target=net_server.start_asyncio_loop, daemon=True)
    net_thread.start()

    sys.exit(app.exec())