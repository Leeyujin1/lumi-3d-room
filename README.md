# 루미 & 3D 방 · LumiVoice

> 음성비서 **루미**와 고양이 캐릭터가 3D 방에서 함께 생활하는 데스크톱 컴패니언 시뮬레이터
> **Python 3 · Tkinter · Pillow · NumPy** 로 직접 설계·제작한 개인 프로젝트입니다.

루미와 고양이가 방 안을 스스로 돌아다니며 청소·독서·퍼즐·간식·낮잠·포옹 같은 활동을 하고, 가구를 사서 방을 꾸미고, 옷을 갈아입고, 함께 놀고, 외출·배달·요리 같은 살림을 하면서 하루를 보내는 데스크톱 앱입니다. 방은 외부 3D 라이브러리 없이 **Pillow만으로 직접 구현한 원근 투영 렌더러**(`room3d.py`)로 그립니다.

---

## 주요 기능

### 3D 방 렌더링과 조작 — `room3d.py`
- 커스텀 소프트웨어 3D 렌더러: yaw/pitch 원근 투영, 캐릭터·가구의 깊이 정렬과 가림(occlusion) 처리
- 빈 곳 드래그로 **시점 회전(yaw ±44°, pitch 15~43°)**, 휠로 시점 높이, `Ctrl`+휠로 5단계 확대/축소
- 가구 드래그 이동(드롭 시 위치 저장), 가구 **우클릭으로 90° 회전**
- 화장실 문·베란다 문 클릭으로 열고 닫기, 방 조명·스탠드 스위치, 밤 모드, 계절(봄/여름/가을/겨울)·날씨·시간대에 따라 바뀌는 창밖 풍경
- 베란다 빨래터로 캐릭터를 드래그하면 빨래하러 가는 등 캐릭터 드래그 상호작용
- 창 크기에 맞춰 자동 재계산되는 적응형 뷰포트

### 루미와 고양이의 생활 시뮬레이션 — `roomlife.py`, `home.py`, `daily.py`, `more.py`
- 격자 기반 경로 탐색과 상태 머신(이동 → 도착 → 작업 → 대기)으로 두 캐릭터가 자율적으로 생활
- 기분 미터(허기·피로·청결·애정)와 친밀도, 바닥에 흩어진 물건(퍼즐·스티커·정리), 페어 활동(포옹·무릎 낮잠·깃털 놀이·따라가기·같이 하품·함께 독서 등)
- 머리 쓰다듬기(펫), 대화 말풍선, 감정·컨디션 표시, 자동 생활(루틴) 모드
- **날씨·시간대 연동**: Open-Meteo API로 현재 기온·날씨 코드와 일출·일몰을 받아(15분마다 갱신, 실패 시 오프라인 간격) 아침/낮/오후/밤 스카이를 자동 전환
- 상태는 홈 폴더의 `home-v1.json`에 저장

### 가구·방 꾸미기·의상 — `furnish.py`, `studio.py`, `storage.py`, `posebook.py`
- **기본 가구 7종**(침대, 컴퓨터 책상, 미니 책상, 책장, 화분, 냉장고, 행거) + **테마 가구 9종**(TV와 게임기, 인형 뽑기, 크리스마스트리, 살구 소파, 원목 협탁, 라벤더 피아노, 꽃 화단, 바다 수족관, 딸기 티 테이블)을 코인으로 구매
- **4가지 테마**(기본 · 숲속 정원 · 별밤 극장 · 딸기 카페)별 팔레트, 가구 공방에서 색상·무늬 변경, 가구 보관함 패널
- 코인 보상과 **도전 과제**(다정한 친구, 함께 놀자, 정리왕, 우리 집 요리사, 집중의 달인, 첫 택배 등)
- **커플 의상 6세트**(민트 세일러, 별빛 마법사, 달빛 잠옷, 별빛 교복, 살구 후드티, 토끼 잠옷)와 **머리핀 6종**(별 리본, 루비 하트, 벚꽃, 초승달, 나비, 딸기) — `posebook.py`가 아틀라스 스프라이트에 머리핀을 합성

### 놀이·공간·살림 — `daily.py`, `more.py`, `rooms_extra.py`
- **미니게임**: 연못 낚시, 인형 뽑기, 별빛 리듬 / 숨바꼭질, 술래잡기, 베개 싸움 / 주사위 보드게임, 카드 대결, TV 게임
- **추가 공간**: 정원, 다락방, 홈시어터 방문(첫 방문 시 업적) + 주방·거실·드레스룸 별도 뷰(`rooms_extra.py`의 `Wing`)
- **살림과 외출**: 공원 산책·장보기 외출, 배달 음식(피자·치킨) 주문과 배달 도착, 세탁·건조, 설거지, 요리, 커튼·화초·트리 장식
- **컴패니언 활동**: 서로 꾸며 주기, 고양이의 간호, 계절 놀이(눈사람·트리 꾸미기·벚꽃 놀이·물놀이·단풍 놀이), 화해하기, 냉장고 간식 나눠 먹기, 선물 편지함(그림 편지), 비밀 업적과 성격 특성(다정한 친구·장난꾸러기·호기심 많은 탐험가)
- **카메라·화면 모드**(`more.py`의 `Camera`): `F7` 루미 추적, `F8` 시네마 모드(전체 화면 + UI 숨김, `Esc` 종료), 항상 위 투명 **바탕화면 미니** 위젯, 마우스 따라가기

### 활동 타이머와 성장 기록 — `activity_time.py`, `growth.py`, `growth_card.py`, `companion.py`
- `activity_time.py`: 활동별 소요 시간 정의와 **루미 / 고양이 / 우리 집** 3열 타이머 바(진행률·남은 시간, 배달·택배·세탁·건조 작업 표시)
- `growth.py` / `growth_card.py`: 집중 시간을 **루미 성장 카드**(Lv, XP 바, 하트, 집중 시간, 누적 XP)로 렌더링 — 집중 1분 = 1 XP, 60 XP마다 레벨업, 5분마다 하트 1개. Pillow 이미지 버전과 Tkinter Canvas 위젯 버전 두 가지
- `companion.py`: Windows 포그라운드 창 제목(인프런, inflearn, 학습 페이지, Visual Studio Code)을 감지해 실제 공부 시간을 누적하고 레벨·XP·하트 문자열을 반환하는 학습 집중 추적 모듈(Windows 전용, Win32 API 사용)

---

## 모듈 구조

| 파일 | 핵심 클래스 / 역할 | 줄 수 |
|---|---|---:|
| `room3d.py` | `Room` — 3D 방 렌더러이자 최상위 런타임 객체. `more.Life`를 생성하고 조명·문·가구 배치·시점을 담당 | 921 |
| `more.py` | `Life(Daily)`, `Camera` — 컴패니언 활동, 미니게임, 장소, 편지·업적, 카메라·시네마·바탕화면 미니 | 407 |
| `daily.py` | `Daily(Studio)` — 하루 일과, 외출·배달·살림, 함께하는 활동과 결과 저장 | 445 |
| `studio.py` | `Studio(Home)` — 옷장·의상 상점·가구 상점·방 꾸미기·도전 과제·요리 | 591 |
| `home.py` | `Home(Life)` — 집 상태(`home-v1.json`), 기분 미터, 날씨/하늘, 페어 활동, 스프라이트 로딩 | 667 |
| `roomlife.py` | `Life` — 캐릭터 이동·경로 탐색·상태 머신·스프라이트 그리기 기본 클래스 | 344 |
| `rooms_extra.py` | `Wing` — 주방·거실·드레스룸 별도 공간 뷰와 요리·독서 액션 | 93 |
| `floorplan.py` | 평면도 좌표, 이동 경계, 문 상태, 창밖 풍경(계절·하늘·날씨) | 202 |
| `furnish.py` | 가구 카탈로그·테마 팔레트·가구 절차적 드로잉과 미리보기 | 209 |
| `storage.py` | 가구 보관함 패널, 외출과 배달 패널 | 113 |
| `posebook.py` | 스프라이트 아틀라스 분할, 행동 프레임 선택, 머리핀 합성 | 161 |
| `activity_time.py` | 활동 소요 시간과 `Timers` 타이머 바 | 68 |
| `growth.py` | `card()` — 성장 카드 이미지 생성(Pillow) | 48 |
| `growth_card.py` | `GrowthCard` — 성장 카드 Tkinter 캔버스 위젯 | 67 |
| `companion.py` | `Study` — 공부 집중 시간 추적(Windows 포그라운드 창 감지) | 37 |

**클래스 계층**: `roomlife.Life` → `home.Home` → `studio.Studio` → `daily.Daily` → `more.Life` (최종 런타임). `room3d.Room`이 이 `more.Life`를 생성해 방과 상호작용합니다.

---

## 스프라이트 에셋 (`assets/`)

`assets/`에는 행동별 스프라이트 시트 20장이 들어 있습니다. 대부분 **1254×1254, 4×4 그리드** 한 장에 의상 4세트 행 × (루미 2프레임 + 고양이 2프레임)이 담긴 아틀라스입니다.

| 시트 | 내용 | 시트 | 내용 |
|---|---|---|---|
| `action_desk.jpg` | 컴퓨터 하기 | `action_mini.jpg` | 미니 책상 공부 |
| `action_shelf.jpg` | 책장에서 책 꺼내기 | `action_fridge.jpg` | 냉장고 간식 |
| `action_cookplay.jpg` | 요리·간식 나누기 | `action_kitchen.jpg` | 주방 활동 |
| `action_pot.jpg` | 화분 물 주기 | `action_garden.jpg` | 꽃 화단 돌보기 |
| `action_bed.jpg` | 잠자기 | `action_sofa.jpg` | 소파에서 쉬기 |
| `action_bath.jpg` | 손 씻기 | `action_clean.jpg` | 청소·정리 |
| `action_rack.jpg` | 옷 고르기 | `action_keys.jpg` | 피아노 연주 |
| `action_table.jpg` | 협탁 정리(닦기) | `action_puzzle.jpg` | 퍼즐 맞추기 |
| `action_sticker.jpg` | 스티커 붙이기 | `action_back.jpg` | 컴퓨터 앞 뒷모습 |
| `action_props.jpg` | 소품 아이콘(그릇·선물·피자·보드게임 등) | `action_pins.jpg` | 머리핀 6종(1536×1024, 3×2) |

### 미리 보기

| 데스크 작업 | 미니 책상 공부 | 책장 독서 |
|---|---|---|
| ![Lumi Desk](assets/action_desk.jpg) | ![Lumi Mini](assets/action_mini.jpg) | ![Lumi Shelf](assets/action_shelf.jpg) |
| **요리·간식** | **퍼즐** | **스티커** |
| ![Lumi Cookplay](assets/action_cookplay.jpg) | ![Lumi Puzzle](assets/action_puzzle.jpg) | ![Lumi Sticker](assets/action_sticker.jpg) |
| **주방** | **소파에서 쉬기** | **머리핀 6종** |
| ![Lumi Kitchen](assets/action_kitchen.jpg) | ![Lumi Sofa](assets/action_sofa.jpg) | ![Lumi Pins](assets/action_pins.jpg) |

> **참고**: 실행 코드(`posebook.atlas`)는 투명 채널이 있는 `action_<동작>.png` 시트를 4×4로 잘라 사용합니다. 이 저장소의 `assets/*.jpg`는 공유·미리보기용으로 흰 배경에 합쳐진 JPEG 버전입니다.

---

## 실행 환경과 현재 범위

- **요구 사항**: Python 3, Tkinter(표준 라이브러리), Pillow, NumPy. Windows 기준으로 작성되었습니다(맑은 고딕/Malgun Gothic 폰트, `companion.py`의 Win32 API 호출).
- **아직 포함되지 않은 것**: 이 저장소는 앱의 핵심 모듈 15개를 정리한 코드 포트폴리오입니다. 진입점 런처 **`Lumi.pyw`**(에셋 경로 `D`, 저장 경로 `W`, 위젯 팩토리 `panel`·`button`, 스프라이트 `pictures`, `study`, `persist` 등을 담은 공유 컨텍스트 `g`를 만들고 `room3d.Room(g)`을 실행)와 투명 PNG 스프라이트 시트·데이터 파일은 다음 업데이트로 추가할 수 있습니다.
- 모듈 15개는 Python 3 바이트코드 컴파일(`python3 -m py_compile`)로 문법 검증을 마쳤습니다.
- `companion.py`는 원래 프로젝트 폴더 구조(`.../work/voice`, `.../work/lib`)를 상대 경로로 가정하므로 단독 실행 시 경로를 환경에 맞게 조정해야 합니다.

---

## 저장소 구조

```
lumi-3d-room/
├─ room3d.py            # 3D 방 렌더러 (Room)
├─ more.py              # 컴패니언 활동 · 카메라
├─ daily.py             # 일과 · 외출 · 살림
├─ studio.py            # 옷장 · 상점 · 꾸미기
├─ home.py              # 집 상태 · 날씨 · 페어 활동
├─ roomlife.py          # 캐릭터 이동 · 상태 머신
├─ rooms_extra.py       # 주방 · 거실 · 드레스룸 뷰
├─ floorplan.py         # 평면도 · 경계 · 문
├─ furnish.py           # 가구 · 테마
├─ storage.py           # 보관함 · 외출/배달 패널
├─ posebook.py          # 스프라이트 아틀라스 · 머리핀
├─ activity_time.py     # 활동 시간 · 타이머 바
├─ growth.py            # 성장 카드 이미지
├─ growth_card.py       # 성장 카드 위젯
├─ companion.py         # 공부 집중 추적
├─ assets/              # action_*.jpg 스프라이트 시트 20장
├─ .gitignore
└─ README.md
```
