# ROS2-Jazzy-SLAM-
ROS2-Jazzy-SLAM시뮬레이션

#### 키고 순서
```markdown
1. VM 켜고 터미널 열기

터미널마다 아래 순서대로 입력하세요.

터미널 1: Gazebo 시뮬레이션 (우리 도면 맵)
bash
export TURTLEBOT3_MODEL=burger
ros2 launch ~/slam_project/launch/my_floorplan_world.launch.py

→ 이게 뜨면 Gazebo 창에 우리가 만든 건물 도면(사무실/강의실/화장실/계단)과 로봇이 나타납니다.

# 도면
![alt text](image-2.png)

터미널 2: SLAM (Cartographer)
bash
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=True

→ RViz2 창이 자동으로 뜨면서 SLAM 지도 생성이 시작됩니다.

⚠️ 주의: slam_toolbox는 켜지 마세요! (두 개 동시 실행하면 지도가 깨짐)

터미널 3: Nav2 (자율 이동 담당)
bash
export TURTLEBOT3_MODEL=burger
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=True

→ 로봇을 실제로 움직이게 해주는 핵심 조각. 이게 없으면 explore_lite가 목표만 계산하고 로봇은 안 움직입니다.

터미널 4: 자율 탐색 (explore_lite)
bash
cd ~/slam_project/ros2_ws
source install/setup.bash
export TURTLEBOT3_MODEL=burger
ros2 launch explore_lite explore.launch.py

→ 로봇이 스스로 미탐색 영역을 찾아 돌아다니기 시작합니다.

(선택) 터미널 5: 수동 조작하고 싶을 때만
bash
export TURTLEBOT3_MODEL=burger
ros2 run turtlebot3_teleop teleop_keyboard

※ 자율 탐색(explore_lite)과 동시에 켜지 마세요 — 명령 충돌납니다.

탐색 끝나면: 지도 저장

터미널에 No frontiers found, stopping. 메시지가 뜨면 탐색 완료입니다.

bash
cd ~/slam_project/maps
ros2 run nav2_map_server map_saver_cli -f my_custom_map_$(date +%Y%m%d)

(오늘 날짜가 파일명에 자동으로 붙어서, 여러 번 저장해도 안 헷갈립니다)

다 끝나고 종료할 때
bash
pkill -9 -f ros2
pkill -9 -f gz
한눈에 요약 (복붙용)
bash
# 터미널1
export TURTLEBOT3_MODEL=burger
ros2 launch ~/slam_project/launch/my_floorplan_world.launch.py

# 터미널2
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=True

# 터미널3
export TURTLEBOT3_MODEL=burger
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=True

# 터미널4
cd ~/slam_project/ros2_ws && source install/setup.bash
export TURTLEBOT3_MODEL=burger
ros2 launch explore_lite explore.launch.py

```

Add → By display type → Map → Topic: /map, Fixed Frame: map

![alt text](image.png)

## ROS2 Jazzy 설치

```bash
sudo apt upgrade -y

## ROS2 Jazzy Desktop
sudo apt update
sudo apt install ros-jazzy-desktop -y

#ROS2 Jazzy Desktop 설치 완료
# .bashrc source 설정 완료
# colcon, rosdep 설치 및 초기화 완료

# Gazebo + SLAM 패키지 설치

#ROS2 동작 테스트 (talker/listener)

#ROS2가 실제로 통신까지 잘 되는지 확인해볼게요. 터미널 2개가 필요합니다.

```
# 실행하면 계속 Publishing: 'Hello World: N' 메시지가 출력됩니다.
#터미널 1 (talker 실행)
```bash
ros2 run demo_nodes_cpp talker
```

#터미널 2 (새 터미널 열어서 listener 실행)
```bash
ros2 run demo_nodes_py listener
```
#실행하면 talker가 보낸 메시지를 받아서 I heard: [Hello World: N] 형태로 출력됩니다.

#두 터미널에서 서로 메시지가 주고받아지는 게 보이면 ROS2 설치와 통신이 완벽하게 작동하는 겁니다. Ctrl+C로 종료하시면 돼요.

### Gazebo 시뮬레이션 월드 실행

```bash
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```
- 실행화면
![alt text](image-1.png)

ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py

ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=True

```메뉴
# 터미널 1: Gazebo 시뮬레이션
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py

# 터미널 2: SLAM (cartographer만 - slam_toolbox는 실행 안 함)
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=True

# 터미널 3: Nav2 (자율 이동 담당 - 이번에 빠졌던 핵심 조각)
export TURTLEBOT3_MODEL=burger
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=True

# 터미널 4: 자율 탐색
export TURTLEBOT3_MODEL=burger
ros2 launch explore_lite explore.launch.py
```

3. 작동 방식 이해하기

map2gazebo는 PNG 파일을 직접 읽는 게 아니라, ROS2의 /map 토픽(OccupancyGrid)을 구독해서 3D 메쉬(벽)로 변환하는 방식이에요. 그래서 순서가 이렇게 됩니다:

우리 도면(floorplan.png)을 표준 지도 포맷(PGM+YAML)으로 저장
nav2_map_server로 그 지도를 /map 토픽에 발행(publish)
map2gazebo가 그 토픽을 구독해서 3D 벽 메쉬(.stl 또는 .dae) 파일로 변환
그 메쉬를 Gazebo world 파일에 넣어서 로드
4. 지도용 YAML 파일 만들기
bash
nano ~/slam_project/maps/floorplan.yaml

### 1일차

# 지금까지 진행 상황 정리

## ✅ 완료된 것들

### 1. 환경 구축
- VMware Workstation에 Ubuntu 24.04 설치
- ROS2 Jazzy Desktop 설치 및 환경변수 설정 (`.bashrc`)
- talker/listener 테스트로 ROS2 통신 정상 확인

### 2. 기본 시뮬레이션 (TurtleBot3)
- `ros-jazzy-ros-gz`, `ros-jazzy-turtlebot3*` 등 설치
- Gazebo에 TurtleBot3 + 기본 맵(원기둥 장애물) 스폰 성공
- Cartographer로 SLAM 지도 생성 성공 (키보드 조작으로 확인)
- **교훈**: SLAM은 한 번에 하나만 켜야 함 (cartographer/slam_toolbox 중복 실행 시 지도 깨짐)

### 3. 자율 탐색 시도 (explore_lite)
- `m-explore-ros2` 클론 및 빌드 성공
- **교훈**: `explore_lite`만으로는 로봇이 못 움직임 → **Nav2가 반드시 같이 있어야** 실제 이동 명령(`/cmd_vel`)이 나감

### 4. 프로젝트 폴더 구조 통합
```
~/slam_project/
├── ros2_ws/     (ROS2 워크스페이스 - explore_lite 등)
├── maps/        (floorplan.png, floorplan.yaml)
└── worlds/      (Gazebo world 저장 예정)
```
- **교훈**: `colcon build --symlink-install`은 절대경로 심볼릭 링크를 만들어서, 폴더 이동 후엔 **재빌드 필요**

### 5. 직접 그린 도면 → 지도 변환 (진행 중)
- 손그림 도면(사무실/강의실/화장실/엘리베이터/계단)을 흑백으로 정리
- `~/slam_project/maps/floorplan.png` + `floorplan.yaml` 작성
- `nav2_map_server`로 `/map` 토픽 발행 **성공** ✅
- RViz2에서 지도 시각화 확인 (컬러가 반전돼 보이지만 데이터 자체는 정상)

---

## 🔲 남은 작업

1. **`map2gazebo` 설치 확인/빌드** (git clone까지 안내드렸는데 결과 확인 안 됨)
   ```bash
   ls ~/slam_project/ros2_ws/src/
   ```
2. `map2gazebo` 실행 → 우리 도면을 3D 벽 메쉬(.dae/.stl)로 변환
3. 변환된 메쉬를 Gazebo world 파일에 넣어서 로드
4. 그 world에 TurtleBot3 스폰
5. Cartographer(SLAM 1개만) + Nav2 + explore_lite로 **우리가 그린 도면을 로봇이 자율 탐색하며 지도화**
6. 완성되면 `map_saver_cli`로 최종 지도 저장

---

지금 위치는 **"내 도면 → 3D Gazebo 벽으로 변환하기 직전"** 단계예요. 이어서 하시겠어요?

🚀 내 전용 도면 맵 자율 탐색 매뉴얼
# 터미널 1: Gazebo 시뮬레이션 (내가 만든 3D 도면 맵 로드)
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py world:=/home/ubuntu/slam_project/worlds/my_floorplan.world

# 터미널 2: SLAM (cartographer만 - slam_toolbox는 실행 안 함)
export TURTLEBOT3_MODEL=burger
ros2 launch turtlebot3_cartographer cartographer.launch.py use_sim_time:=True

# 터미널 3: Nav2 (자율 이동 담당 - 이번에 빠졌던 핵심 조각)
export TURTLEBOT3_MODEL=burger
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=True

# 터미널 4: 자율 탐색
cd ~/slam_project/ros2_ws
source install/setup.bash
export TURTLEBOT3_MODEL=burger
ros2 launch explore_lite explore.launch.py

Bash
# 워크스페이스 환경 로드 후 실행
cd ~/slam_project/ros2_ws
source install/setup.bash
export TURTLEBOT3_MODEL=burger
ros2 launch explore_lite explore.launch.py
5️⃣ (추가) 터미널 5: 완성된 지도 저장
로봇이 맵 탐색을 마치면 아래 명령어로 최종 지도를 파일로 저장합니다.

Bash
cd ~/slam_project/maps
ros2 run nav2_map_server map_saver_cli -f my_custom_map

## 1일차 

- 1단계 : 개발환경 확인

- ubuntu 

### Publish
- ros2 topic pub /robot_state std_msgs/msg/String "{data: 'Hello Qt'}"

### Subscribe
- ros2 topic echo /robot_state

```css
Publisher = 데이터를 보내는 사람
Topic = 데이터가 지나가는 통로
Subscriber = 데이터를 받는 사람
```
