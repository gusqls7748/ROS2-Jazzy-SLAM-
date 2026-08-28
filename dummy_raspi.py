# dummy_raspi.py (예외 처리 추가 버전)
import json
import random
import socket
import threading
import time


def receive_commands(sock):
    """PC 서버(웹 명령)로부터 넘어오는 명령 수신 스레드"""
    while True:
        try:
            data = sock.recv(1024)
            if not data:
                break
            print(
                f"\n[라즈베리파이 수신] PC서버에서 도착한 명령: {data.decode('utf-8').strip()}"
            )
        except:
            break


client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

try:
    client.connect(('127.0.0.1', 9999))
    print("PC 서버에 성공적으로 연결되었습니다.")

    # 서버 수신 스레드 시작
    recv_thread = threading.Thread(
        target=receive_commands, args=(client,), daemon=True
    )
    recv_thread.start()

    # 가짜 센서 데이터 전송 루프
    while True:
        dummy_rpm = random.randint(100, 200)
        data = json.dumps({'rpm': dummy_rpm}) + '\n'

        client.sendall(data.encode('utf-8'))
        print(f"[라즈베리파이 척 하기] 보낸 RPM: {dummy_rpm}")
        time.sleep(1)

except (ConnectionRefusedError, ConnectionResetError, BrokenPipeError) as e:
    print(f"\n[연결 끊김/에러] PC 서버와의 통신이 종료되었습니다: {e}")
finally:
    client.close()