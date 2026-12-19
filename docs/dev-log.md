# 개발 기록

시스템이 어떤 순서로, 어떤 판단을 거쳐 만들어지는지 남긴다. 설계 결정의 배경은 [chat-log/](chat-log/), 설계 자체는 [system-design.md](system-design.md), 시험은 [test-plan.md](test-plan.md)에 있다.

기록 방식: 작업 단위마다 **한 일 → 만든·고친 파일 → 부딪힌 문제와 해결 → 확인 방법 → 다음 할 일**을 적는다.

---

## 2026.12.16. 개발 1단계 착수: 뼈대·계산 모듈·통합 데이터셋

### 1. 개발 환경 확인

- Python 3.15.3이 최신판이라 과학 계산 패키지가 설치되는지부터 확인했다.
- 명령: `python -m pip install --only-binary=:all: numpy pandas scipy pyyaml pytest`
  - `--only-binary`로 소스 컴파일 없이 바로 설치되는지 확인했다. 컴파일러가 필요하면 실패하게 해 두어야 3.12·3.13 가상 환경으로 바꿀지 판단할 수 있다.
- 결과: numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pyyaml 6.0.5, pytest 9.2.0 모두 설치됨 → 3.15를 그대로 쓴다.
- Streamlit·plotly는 화면 단계에서 설치한다(`pip install -e .[app]`).

### 2. 프로젝트 뼈대

| 파일·폴더 | 역할 |
|---|---|
| `pyproject.toml` | 의존 패키지, `core` 패키지 등록, pytest 설정(`pythonpath = ["."]`) |
| `README.md` | 프로젝트 소개, 폴더, 실행 방법, 데이터 출처 |
| `app/Home.py` | Streamlit 진입점. 지금은 데이터셋 목록만 보여 준다 |
| `config/` | 코드에 값을 박지 않고 YAML로 뺐다. 산업·공정이 바뀌면 이 파일만 바꾼다(설계서 1.3절 범용화 방안 ①) |
| `core/` | 계산 모듈. 화면·저장소와 분리해 시험하기 쉽게 했다 |
| `scripts/build_dataset.py` | 원천 데이터 + 가상 데이터 → 통합 CSV |
| `tests/` | 계산식·데이터셋 시험 |

- 문제: `pip install -e .` 때 setuptools가 `core`, `app`, `scripts`를 모두 패키지 후보로 찾아 오류를 낼 수 있다.
- 해결: `[tool.setuptools] packages = ["core"]`로 계산 모듈만 패키지로 지정했다. 설치·시험으로 확인함.

### 3. 설정 파일 (`config/`)

| 파일 | 내용 | 값의 출처 |
|---|---|---|
| `profiles/general.yaml` | 기간 8 760시간, IEC 용어 정의, 공정 능력 목표값, FMECA β 대표값, OCAP 반복 기준 | SPC 매뉴얼 표 8-1·9-3, MIL-STD-1629A, fmea-criteria.md |
| `press_line.yaml` | 관리 특성 4개, 기준 A(판정 범위)·기준 B(평균 ± 3σ) | KAMP 설명 시트, data-strategy.md 3.3절 계산값 |
| `press_line_fmea.yaml` | 공정 단계 4개, FMECA 고장 모드 17개, P-FMEA 7행 | 고장 모드 3종은 실데이터, 나머지는 가정 |
| `synthetic.yaml` | 장비 5대의 사전 MTBF·형상 모수·예방 정비, 수리 시간 요소 분포, 시드 | 가정값. 분포 형태만 규격 근거(338B, 470A 4.4.3.1) |

- β 값: MIL-STD-1629A는 구간(0.10 초과 1.00 미만 등)으로 정하므로 계산용 대표값(0.5, 0.05)을 프로파일에 두었다. 바꿀 수 있다.
- P-FMEA의 O는 예방 관리 유형으로 허용되는 범위 안에 있어야 한다. 빌드할 때 `pfmea.occurrence_allowed()`로 검사해 어긋나면 멈추게 했다.

### 4. 계산 모듈 (`core/`)

| 모듈 | 주요 함수 | 설계서 절 |
|---|---|---|
| `ram.py` | 가용도 식 5종, 직렬·병렬·k-out-of-n, `metrics_from_records`, `monte_carlo_series` | 3.1 |
| `maintainability.py` | 실제 정비 시간·복구 시간 구성, 정비도 예측, 로그정규 적합, 전후 요소 비교 | 3.4 |
| `bayes.py` | 감마 사전·사후 갱신, 중도 절단 와이블 최우추정 | 3.6 |
| `fmeca.py` | Cm, Cr, α 합 검사, MIL-STD-882E 위험 등급 | 3.2 |
| `pfmea.py` | AP 조회표, RPN(참고), 특성 등급, 조치 상태, O 범위 검사 | 3.3 |
| `spc.py` | I-MR, X̄-R, p 관리도, Rule 1~5, EWMA, CUSUM | 3.5 |
| `capability.py` | 일반 기하 방법(정규·경험·분포 적합), Cw·Cwk, 지수 이름, 목표 판정, 정규성 | 3.7 |

**판단한 내용**

- 용어: 사용자 결정으로 IEC 60050-192를 따랐다. 변수 이름도 `mttr`(복구), `macmt`(실제 정비)로 나눠 코드에서 섞이지 않게 했다.
- Ai 분모는 MACMT, 정상 상태 가용도 A의 분모는 MTTR이다. 둘을 함께 보면 지연이 가용도를 얼마나 깎는지 바로 보인다.
- 몬테카를로는 장비별 정지 구간을 모두 모아 겹친 구간을 한 번만 센다(직렬 공정에서 두 장비가 동시에 멈춘 시간을 두 번 세지 않기 위해).
- 와이블 최우추정은 scipy `weibull_min.fit`이 중도 절단 자료를 받지 못해 로그 우도를 직접 써서 최소화했다.
- AP 조회표는 fmea-criteria.md 3장의 표를 그대로 옮긴 문자열 표다. 표와 한 칸씩 대조하기 쉽게 하려고 계산식으로 바꾸지 않았다.
- MIL-STD-882E 위험 행렬은 처음에 기억으로 옮겼으므로, 보유 원문(표 III)을 pdftotext로 뽑아 대조했다. 일치함.

**부딪힌 문제**

- `fmeca.check_alpha()`가 `equipment` 열 이름을 가정해 빌드가 `KeyError`로 멈췄다. 데이터셋은 `equipment_id`를 쓴다. → 열 이름을 인자(`key`, 기본값 `equipment_id`)로 받게 고쳤다.

### 5. 통합 데이터셋 (`scripts/build_dataset.py` → `data/processed/`)

**구성 원칙**: 실데이터를 최대한 쓰고, 없는 부분만 가상으로 채운다. 모든 표에 `source` 열을 둔다. 데이터 사전: [data/processed/README.md](../data/processed/README.md)

**순서**

1. 프레스 원시 데이터 읽기 → 날짜 복원 → `press_measurement.csv`
2. 품질 결과 시트 → 일자별 생산 수와 연결 → `press_daily_quality.csv`
3. CNC 실험 25개 파일 이어 붙이기 → `cnc_experiment.csv`, `cnc_timeseries.csv`
4. Ford `.arff` 두 개 읽기 → `ford_signal.csv`
5. 설정 파일 → 공정·장비·특성·FMECA·P-FMEA 표. 이때 AP와 특성 등급을 `core`로 계산한다
6. 가상 고장·수리·예방 정비 모의 → `failure_event.csv`, `repair_event.csv`, `pm_event.csv`
7. 지식 카드 14장 → `knowledge_item.csv`
8. `manifest.csv`에 파일별 행 수·출처 기록

**원천 데이터에서 발견한 문제와 처리**

| 문제 | 찾은 방법 | 처리 |
|---|---|---|
| 2020.05.26. 1 634행의 날짜가 깨짐 (시각만 1 500행, 2138~9988년 값 134행) | 행마다 자료형을 세고, 날짜별 행 수를 셈 | `idx`가 1로 돌아가는 곳을 하루의 시작으로 보고 블록 안의 정상 날짜로 복원, `date_repaired = 1` |
| 품질 결과의 `Press-01~55` | 행 구조를 확인: 하루 3행(불량 유형 1·2·3) × 19일 | 설비 이름이 아니라 행 번호로 판단. 원래 값은 `kamp_row_label`에 보존 |
| 2020.05.19. 품질 기록은 있으나 측정 데이터 없음 | 생산 수 0인 날을 찾음 | 처음에는 0으로 넣었다가, 불량률이 무한대가 되므로 빈칸으로 바꿈 |
| `FordA_TRAIN.txt` 손상 | 이전 검토(data-review.md) | `.arff`를 읽음 |

**가상 고장 모의 방식**

- 장비마다 0~8 760시간을 따라가며 "다음 고장"과 "다음 예방 정비" 가운데 먼저 오는 사건을 처리한다.
- 고장 간격: 와이블(사전 MTBF와 형상 모수로 η 계산). 수리하면 새것과 같다고 본다. 예방 정비는 수명 나이를 되돌리지 않는다.
- 고장 모드: 장비의 α 비율로 뽑는다.
- 복구 시간: 요소 8개를 로그정규로 뽑아 더한다. 부품 교체가 필요한 고장(확률 0.3)만 물류 지연이 생긴다.
- 형식지화: 2020.11.02. 뒤에 일어난 **암묵지 고장 모드(`tacit: true`)만** 진단·조정·행정 지연이 짧은 분포를 쓴다. 지식 카드가 없는 고장 모드는 그대로 둔다. 효과가 지식이 있는 곳에만 나타나야 시스템이 "어느 카드가 효과를 냈는지"를 가려낼 수 있는지 시험할 수 있다.

**결과**

| 항목 | 값 |
|---|---|
| 고장 / 예방 정비 | 64건 / 78건 |
| 평균 복구 시간 (전 → 후) | 6.69시간 → 2.78시간 |
| 진단 시간 (전 → 후) | 1.77시간 → 0.46시간 |
| 장비별 Ao | 0.982 (금형) ~ 0.994 (레벨러) |
| P-FMEA AP | H 6행, M 1행 → 관리 특성 4개 모두 Major |

### 6. 확인

- `python -m pytest` → 54개 통과 (계산 46, 데이터셋 8). 상세: [test-plan.md](test-plan.md)
- `python -m pip install -e ".[dev]"` 설치 확인

### 7. 다음 할 일

- 2단계: RAM 화면과 장비별 지표 표, 몬테카를로 분포. 정비도 예측을 470A 예제와 비교하는 시험 추가
- 4단계 준비: SPC 매뉴얼 예제값으로 공정 능력 시험 추가
- 결정 필요: `ford_signal.csv`(약 28 MB)를 저장소에 넣을지

---

## 2026.12.16. 저장 방식 결정과 다음 단계 계획

### 결정

- 데이터는 당분간 **CSV(`data/processed/`)로만 관리**한다. SQLite·SQLAlchemy 적재는 보류한다. `ford_signal.csv`(약 28 MB)도 CSV로 그대로 둔다.

### 다음 단계 계획 (제안)

| 순서 | 단계 | 할 일 | 완료 기준 |
|---|---|---|---|
| 2-0 | 데이터 읽기 층 | `core/data.py`: CSV를 읽어 형식·연결 검사 뒤 표로 돌려줌. 화면·분석이 CSV를 직접 읽지 않게 한 곳으로 모음 | 데이터셋 시험 통과, 잘못된 CSV를 넣으면 어느 열이 문제인지 알려 줌 |
| 2 | RAM·정비도 분석 | 장비별 MTBF·MTTR·MACMT·Ai·A·Ao, 라인(직렬) 가용도, 형식지화 전후 비교, 수리 시간 요소별 단축, 베이지안 고장률 갱신, 와이블 적합, 8 760시간 몬테카를로 분포. 화면 "2. RAM 분석" | 몬테카를로 평균이 해석 해와 일치, 470A 예제와 정비도 예측 비교 시험 |
| 3 | SPC·공정 능력 (실데이터) | 프레스 64 359타: 일자 부분군 X̄-s 또는 I-MR, Rule 1~5, 불량률 p 관리도, 정규성, 기준 A·B 공정 능력, 일자별 Cpk 추이. 화면 "6. SPC", "7. 공정 능력" | SPC 매뉴얼 예제값과 지수 일치 시험 |
| 4 | FMECA·P-FMEA | 2단계 고장률로 Cm·Cr 계산, 치명도 행렬, Cr 파레토, 882E 위험 등급, AP 분포, 특성 등급. 화면 "3. FMECA", "4. P-FMEA" | 치명도·AP가 기준 표와 일치 |
| 5 | 지식 관리·OCAP·폐루프 | 지식 카드 표준화 → O·D 재평가 → AP → MTTR·가용도 재계산 → 지표 이력(`snapshot.csv`) 저장, SPC 이탈 → OCAP 단계 기록 | 카드 하나를 표준화하면 관련 지표가 모두 갱신되는 시나리오 시험 |
| 6 | 통합 화면·AAS 출력·배포 | 통합 대시보드, AAS 출력(IDTA 02013·02066 + RAMIndicators), README, Streamlit Community Cloud | 공개 링크에서 개선 전후 시연 |

- 설계서 7장 원안은 FMEA(3단계)가 SPC(4단계)보다 앞이다. SPC·공정 능력은 실데이터로 바로 결과가 나오므로 순서를 바꿔 실데이터 결과를 먼저 보이는 안을 제안한다. FMECA는 2단계 고장률이 있어야 의미가 있어서 RAM 뒤에 두는 순서는 그대로다.
- 단계마다 dev-log.md와 test-plan.md를 갱신한다.

---

## 2026.12.16. 화면 디자인 기준 준비

- 사용자가 루트에 `DESIGN.md`(PenSlate 디자인 철학)를 넣었다. 화면은 이 기준을 따른다.
- DESIGN.md는 펜 필기 앱 문서라, 시각 원칙(회색 톤, 둥근 사각형, 절제, 움직임 곡선, 고정폭 숫자, 시안 먼저)만 가져오고 펜·타이머·파일 형식 규칙은 제외했다.
- `docs/ui-design.md` 새로 만듦: 적용 범위, 원칙별 적용, 기준 화면 1 440 × 960 CSS 픽셀(배율 확인 필요), 색 표, **회색만으로 차트를 구분하는 규칙**(밝기·선 모양·표식·글자), 웹 요소별 모서리·크기, 작업 순서, Streamlit 한계.
- `.streamlit/config.toml` 새로 만듦: 밝은 테마 색, 강조색 회색, 도구 메뉴 최소화. 판마다 다른 항목(baseRadius, 어두운 테마)은 주석으로 두고 Streamlit 설치 뒤 확인한다.
- 발견: `app/Home.py`의 설명 문구가 "절제된 화면" 원칙에 어긋난다 → 첫 화면 시안 단계에서 정리.
- 다음: 첫 화면(RAM 분석 또는 SPC) 구현 전에 시안 이미지를 먼저 만든다.

---

## 2026.12.16. SPC · 공정 능력 화면 시안

- 사용자가 첫 화면으로 SPC·공정 능력을 골랐다. 진행 중에 기준 화면을 **FHD 1 920 × 1 080**으로 바꾸고, **글자는 명사형, 이동·연결은 아이콘 단추**로 하라는 결정이 추가됐다(ui-design.md 3·3.1절, CLAUDE.md 반영).
- 시안에 실제 숫자를 넣으려고 `core`로 프레스 실데이터를 먼저 계산했다(부분군 n = 5, 100타 간격 644개, X̄-R, Rule 1~5, 기준 A·B 공정 능력, 일자별 Ppk, 일 단위 p 관리도).
- 계산 중 발견:
  - 가압 시간과 압력 1의 통계가 완전히 같게 나와 확인 → 압력 1 ≈ 0.5 × 가압 시간(상관 0.998 5), 압력 합계 = 압력 1 + 압력 2. 독립 특성은 사실상 2개.
  - 2020.05.04. 변동이 평소의 약 15배, 2020.05.13. 압력 2 계단형 이동.
  - SciPy 1.18에서 `stats.anderson`이 `method` 인자 없이 쓰면 경고를 낸다 → `core/capability.normality()` 구현 단계에서 고친다.
- 시안 방식: `docs/mockups/spc/mockup.html` 하나에 세 배치(#A·#B·#C)를 두고 SVG로 직접 그렸다. Edge 헤드리스(`--window-size=1920,1080 --screenshot`)로 PNG를 만들었다.
- 1차 렌더링에서 Rule 1 위반 585점의 큰 네모가 선을 덮고 표 마지막 줄이 잘려, 표식을 작게 하고 위쪽에 위반 위치 띠를 두고 표 여백을 줄였다.
- 결과: `spc-A.png`, `spc-B.png`, `spc-C.png`, 비교와 추천은 `docs/mockups/spc/README.md`. 추천 C안.
- 다음: 사용자 선택과 "큐" 뒤 구현. 구현 때 관리 한계 산정 구간(안정 구간 기준)을 정한다.

---

## 2026.12.16. SPC 새 시안 D와 통계 방법 문서

- 참고 대시보드 검토 결과를 적용해 그래프를 많이 쓰는 SPC 시안 D를 만들었다(`docs/mockups/spc/mockup-d.html`, `spc-D.png`).
- 추가 계산(`spc_calc2.py`, 작업용): 기준 구간(2020.05.14. 이후) 관리 한계, 일자 × 규칙 위반 수, 전·후 Ppk, 일자별 평균·표준편차, 일자별 Ppk 추세 회귀, 특성 사이 단순·다중 회귀, 일자 × 불량 유형.
- 결과: 기준 구간 전 → 후 Ppk(B) 가압 시간 0.57 → 3.21, 압력 2 0.96 → 2.35. 압력 1 = 0.499 × 가압 시간 + 0.72 (R² 0.997), 압력 합계 = 압력 1 + 압력 2 (R² 0.999).
- 문제: PowerShell 큰따옴표 문자열 안에서 자바스크립트 템플릿 문자열(`` ` ``, `${}`)이 PowerShell 변수·이스케이프로 바뀌어 화면이 비었다 → 해당 줄을 Edit 도구로 고쳤다. 앞으로 JS 수정은 Edit 도구로 한다.
- 문서: `docs/statistics-methods.md`(선형 회귀 설명과 이 프로젝트 사용처).
- 다음: 시안 선택과 "큐" 뒤 구현. `core/capability.trend()`, 파생 특성 표시, 부분군 설계 재검토.

### 2026.12.16. 시안 D 수정: X̄ 관리도 세로 범위

- 사용자 지적: X̄ 관리도가 위쪽으로 치우쳐 보기 불편함 → 세로 범위를 중심선 기준 같은 폭으로 바꾸고, 범위 밖 규격선·점은 가장자리 표시로 바꿨다.
- 발견: 압력 2 기준 구간 측정값은 267·269 두 가지뿐(분해능 부족) → 거짓 경보 원인. 구현 때 분해능 점검을 넣는다.
- 시안에 `#CH-PT`처럼 특성을 고르는 주소를 추가하고 `spc-D-PT.png`를 만들었다.

### 2026.12.16. 시안 D 수정 2: 기준 구간 선택, 설명 아이콘, 분포 곡선

- 기준 구간 칸 막대(생산일 단위), 등급 표시 삭제, i 아이콘 말풍선, 분포 카드 곡선(KDE·정규)·평균·중앙값·왜도·첨도.
- 분포 곡선 계산: `spc_calc3.py`(작업용). `scipy.stats.gaussian_kde`를 2만 개 표본에 적용, 정규 곡선은 전체 평균·표준편차.
- Ppk 2.35 원인 확인: 기준 B 공차 = 전체 σ × 6, 기준 구간 σ는 그 1/3 → statistics-methods.md 9장.
- 문제: PowerShell 해시 리터럴 안의 JS 템플릿 문자열이 다시 구문 오류를 냄 → 치환은 Python 스크립트(`patch_d.py`)로 했다.

### 2026.12.16. 시안 D 수정 3: 정렬 정리, Ppk 하나만

- 그리는 코드(`d_script.js`, 작업용)를 다시 써서 `mockup-d.html`에 끼워 넣었다(`splice_d.py`). 글자는 모두 세로 중앙 기준, 그래프마다 글자 띠 분리, 날짜 눈금 겹침 건너뛰기.
- 사용자 결정: Ppk는 화면에 하나만 → A·B 전환, 전 → 후 막대, 전체 Ppk 타일 삭제. data-strategy.md 3.3에 표시 변경을 적었다.
- 확인: Edge 헤드리스 1 920 × 1 080 렌더링과 회귀 카드 확대 이미지로 겹침이 없는지 봤다.

### 2026.12.16. 기준 B 개정: 기준 구간 σ

- `config/press_line.yaml`: `spec_B`를 기준 구간 평균 ± 3σ로 바꾸고 이전 값은 `spec_B_v1`, 구간은 `baseline`에 적었다.
- `scripts/build_dataset.py`로 데이터셋을 다시 만들었다(characteristic.csv 기준 B 갱신). pytest 54 passed (1.31 s). 시험 내용은 바뀌지 않았다(기준 A가 기준 B보다 넓다는 확인은 그대로 성립).
- 시안 수치를 다시 계산했다: 기준 구간 Ppk ≈ 1.00, 이전 구간 0.15 / 0.14 / −0.48 / −0.37.

---

## 2026.12.16. 3단계 SPC · 공정 능력 화면 구현 (시안 D, 사용자 "큐")

**한 일**
- 환경: `python -m pip install -e ".[app]"` → Streamlit 1.68.0, Plotly 7.2.0. (`pip` 명령은 PATH에 없어 `python -m pip` 사용)
- core 보강
  - `core/data.py`(2-0 단계 데이터 로더): `load()`, `config()`, `production_days()`
  - `core/spc.py`: `sample_subgroups()`, `xbar_r_from_baseline()`(기준 구간으로 한계, 전체 판정), `rule_counts()`
  - `core/capability.py`: `trend()`(일자별 Ppk 회귀), `resolution()`(측정 분해능), `normality()`를 SciPy 1.17+ 방식(`method="interpolate"`, p-값)으로 바꿔 FutureWarning 해결
  - `core/spc_analysis.py`: 화면 계산 묶음(특성별 관리도·Ppk·Cwk·분포 곡선, 특성 관계 회귀, 불량률)
- 화면
  - `app/Home.py`: `st.navigation`(숨김)으로 화면을 묶는 진입점
  - `app/ui.py`: 회색 스타일, 왼쪽 아이콘 막대(아직 없는 화면은 흐리게), 지표 타일, Plotly 공통 배치
  - `app/views/spc.py`: 시안 D 구현. 특성 요약 표는 `st.dataframe`의 추세선·막대 칸과 행 선택, 기준 구간은 생산일 단위 `select_slider`, 그래프는 Plotly
  - `app/views/dataset.py`: 기존 데이터셋 목록 화면
  - `.claude/launch.json`: 미리 보기 서버 설정
- 시험: `tests/test_spc_screen.py` 9개 추가 → 전체 63개 통과

**부딪힌 문제와 해결**
- Plotly `update_layout`에 `showlegend`가 두 번 들어감 → `layout()`에서 기본값으로 바꿈.
- 글꼴 CSS를 `[class*="st-"]`에 걸어 아이콘 글꼴까지 덮어 "refresh" 글자가 보임 → `.stApp`에만 적용, 새로 고침은 "↻" 글자 단추로.
- 히트맵 날짜("05.04")를 Plotly가 숫자로 읽음 → x축 `type="category"`.
- Plotly 주석 `yref="container"` 미지원 → 그림 영역 기준 비율로 위치 계산.
- 고친 `app/ui.py`가 실행 중인 서버에 반영되지 않음(가져온 모듈은 다시 읽지 않음) → 서버 재시작.
- 1 080 px를 47 px 넘음 → 그래프 높이와 위쪽 여백을 줄여 정확히 1 080 px.

**확인 방법**: `python -m pytest -q` / `streamlit run app/Home.py` 후 1 920 × 1 080에서 확인(test-plan.md 2.10). 화면 이미지 `docs/mockups/spc/impl-spc.png`.

**다음 할 일**
- 히트맵 칸은 Plotly 한계로 둥근 모서리가 아님 → 필요하면 도형으로 다시 그림.
- 표의 Ppk 막대에 목표 눈금이 없음(Streamlit 막대 칸 한계).
- 화면 자동 시험(`AppTest`) 추가.
- 2단계 RAM 분석 화면 시안.

---

## 2026.12.17. SPC 화면 마무리

**한 일**
- 히트맵 둥근 칸: Plotly 히트맵은 칸 모서리를 둥글게 못 해, 행마다 막대(`go.Bar`, `cornerradius=4`)를 칸으로 쓰고 숫자를 칸 가운데에 넣었다. 짙은 칸은 밝은 글자. 날짜 눈금은 겹치면 건너뛴다.
- 표 Ppk 막대: `ProgressColumn` 대신 SVG 그림(`ImageColumn`, `ppk_bar()`)으로 그려 목표 1.33 점선 눈금을 넣었다. 목표 미만은 옅은 회색, 이상은 짙은 회색.
- 화면 자동 시험: `tests/test_app.py` 4개(AppTest). 상대 경로는 시험 파일 기준으로 풀리므로 `data.ROOT` 기준 절대 경로를 썼다.
- 결과: pytest 67 passed. 화면 캡처 `docs/mockups/spc/impl-spc.png` 갱신(1 920 × 1 080, 한 화면).

**남은 일**: 다음 화면(RAM 분석) 시안.

## 2026.12.17. SPC 화면 글자·관리도 정리 (사용자 의견 9건)

**한 일** (`app/views/spc.py`, `app/ui.py`)
- 제목 옆 부제(프레스 라인 ~ 05.29.), X̄ 관리도 제목 옆 부분군 설명, 일자별 규칙 위반 "부분군 수" 삭제.
- 지표 타일: "목표 1.33", "부분군 644개 중", "부분군 내 변동" 삭제. 값을 "1.00 / 1.33", "213 / 644"로 표시(뒤쪽은 작은 회색 글자).
- 관리도 세로 눈금: 범위 양 끝(548.4·551.6) 대신 LCL·CL·UCL 값(가압 시간 549.4·550.0·550.6).
- X̄ 관리도 오른쪽 위: "▲ 6점 · ▼ 1점 · USL·LSL" 대신 "부분군 n = 5 · 100타 간격".
- 높이: X̄ 관리도 282 → 254 px(90 %), R 관리도 118 → 146 px.
- 시험: 화면 시험 기대값을 새 표시에 맞춤("/ 1.33", "/ 644"). 67 passed.

**판단**: 사용자가 적은 551.9·548.1은 규격 한계(USL·LSL)라서 관리 한계 선 옆에 쓰지 않고, 실제 UCL·LCL 값을 눈금으로 넣었다. 규격 한계는 분포 그래프 아래에 그대로 남는다.

**부딪힌 문제**: Edge 헤드리스 캡처에서 표의 Ppk 막대(그림 칸)가 비어 보임 → 그림을 다 불러오기 전에 찍힌 탓. `--virtual-time-budget=40000`으로 해결. 실제 브라우저에서는 정상.

## 2026.12.17. 장비 구성표(LCN)와 사전 MTBF

- 한 일
  - 프레스 라인 장비 5대의 가상 LCN 구성표를 만들었다. 81행, 최하위 부품 56종이다. 금형은 브래킷·커버 대리 항목으로 넣었다.
  - `core/lcn.py`: LCN에서 레벨과 상위 조립을 계산하고, 입력을 검사하고, 누적 수량으로 고장률을 합산해 장비 사전 MTBF를 낸다. 횟수형 부품은 SPM 30으로 시간당 고장률로 바꾼다.
  - `scripts/build_dataset.py`: `lcn.csv`를 저장하고, `equipment.csv`의 사전 MTBF를 LCN 합으로 바꿨다.
  - `config/synthetic.yaml`: 기존 `prior_mtbf`를 고장 사건 생성용 `true_mtbf`로 이름을 바꿨다.
- 만든·고친 파일: `config/press_line_lcn.yaml`, `core/lcn.py`, `tests/test_lcn.py`, `scripts/build_dataset.py`, `config/synthetic.yaml`, `data/processed/lcn.csv`·`equipment.csv`·`fmeca_mode.csv`·`manifest.csv`
- 결과(사전 MTBF ÷ 생성용 MTBF)

| 장비 | 사전 MTBF | 생성용 MTBF | 배율 |
|---|---|---|---|
| 언코일러 | 2 370 h | 1 500 h | 1.58 |
| 레벨러 | 2 058 h | 1 200 h | 1.71 |
| NC 롤 피더 | 1 608 h | 900 h | 1.79 |
| 기계식 프레스 | 1 010 h | 600 h | 1.68 |
| 프레스 금형 | 646 h | 400 h | 1.62 |

  - 프레스 고장률의 43 %는 클러치·브레이크 조립에서, 금형 고장률의 75 %는 상형(펀치·스프링)에서 나온다. 둘 다 횟수형 부품이다.
- 부딪힌 문제: 사전 MTBF를 바꾸면 고장 사건이 다시 만들어질 수 있었다. 생성용 MTBF를 따로 두어 `failure_event.csv`를 그대로 유지했다(파일 해시 비교로 확인).
- 바뀐 값: `fmeca_mode.csv`의 λp와 8 760시간 Cm이 새 사전 고장률로 바뀌었다.
- 확인: `python -m pytest -q` → 74 passed
- 다음 할 일: 정비 작업(Task Code) 표와 MTTR 계산(설계서 4.3절, [task-code.md](references/task-code.md))

## 2026.12.17. 정비 작업 표(Task Code)와 FMEA 설정 오류 수정

- 한 일
  - 가상 정비 작업 표를 만들었다(`config/press_line_tasks.yaml`). 비계획 17건은 고장 모드마다 하나씩, 계획 5건은 점검·윤활·청소·정기 재연마다.
  - `core/task.py`: Task Code 검사, TASK·SUBTASK·TASK_PART·MODE_TASK 표 만들기, 작업 빈도와 장비 예측 실수리 시간 계산
  - 데이터셋에 `task.csv`·`subtask.csv`·`task_part.csv`·`mode_task.csv`를 추가하고, `equipment.csv`에 `pred_mct_h`를 추가했다.
- 결과(예측 실수리 시간, 가상 수리 기록의 형식지화 전 평균 실수리 시간과 비교)

| 장비 | 예측 | 가상 기록 |
|---|---|---|
| 언코일러 | 2.19 h | 4.89 h |
| 레벨러 | 3.82 h | 3.50 h |
| NC 롤 피더 | 1.79 h | 2.35 h |
| 기계식 프레스 | 4.82 h | 6.57 h |
| 프레스 금형 | 3.22 h | 3.07 h |

- 부딪힌 문제: `config/press_line_fmea.yaml`의 고장 영향 문장에 쉼표가 있는데 따옴표가 없어, YAML이 문장 뒷부분을 새 키로 읽었다. 그 결과 `pfmea.csv`·`fmeca_mode.csv`에 "선별·일부 폐기", "평탄도 불량" 같은 열이 생기고 영향 문장이 잘렸다. 영향 문장 24개를 따옴표로 감싸 고치고, 열 이름 검사 시험을 추가했다.
- 확인: `python -m pytest -q` → 85 passed. `failure_event.csv`는 바뀌지 않음(해시 비교)
- 다음 할 일: P-FMEA 표를 사용자 양식(34열)에 맞출지 결정, 고장 기록에 수행 Task Code 연결

## 2026.12.17. P-FMEA 양식 34열, 수리 기록–작업 연결, RAM 화면 시안 A

- 한 일
  - `config/press_line_fmea.yaml`의 P-FMEA 7행을 양식 34열 내용으로 다시 썼다(구조·기능, 고장 영향 세 칸, 6단계 조치·예측 S·O·D, 데이터 연계).
  - `core/pfmea.build_table`: 양식 열 순서로 표를 만들고, 행마다 발생 근거(KAMP 일별 불량 기록)를 붙인다. 발생 기록이 없으면 오류.
  - `repair_event.csv`에 수행 작업(`task_lcn`, `task_code`)과 예측 작업 시간(`pred_met_h`)을 붙였다. 난수를 쓰지 않아 고장 기록은 그대로다(해시 비교).
  - RAM 화면 시안 A: `docs/mockups/ram/make_mockup.py`가 실제 가상 데이터로 `mockup-a.html`을 만들고, Edge headless로 `ram-A.png`(1 920 × 1 080)를 찍는다.
  - 남은 결정을 `docs/open-decisions.md`에 모았다.
- 부딪힌 문제: 시험에서 pandas 정수(numpy int64)를 `action_priority`에 넘기면 정수 검사에 걸렸다. 시험 쪽에서 `int()`로 바꿨다.
- 확인한 한계: 가상 수리 시간은 장비 단위 분포라서 작업별 예측 시간과 맞지 않는다(예: P0302 예측 10 h, 실측 전 평균 4.5 h). 결정 7번으로 남겼다.
- 확인: `python -m pytest -q` → 92 passed
- 다음 할 일: 시안 A 승인 뒤 RAM 화면 구현, `open-decisions.md` 결정 반영

## 2026.12.18. RAM 화면 시안 B (조립체 단위), 작업 표 절차 정보

- 한 일
  - 작업 표: 공구·주의 사항·예비 절차·차후 절차를 넣고, 준비 작업 10건(전원 차단·잠금 4, 잠금 해제·운전 복귀 시험 4, 금형 탈착·장착 2)을 추가했다. 작업 32건, 세부 작업 104건
  - `core/task.py`: 절차 참조 검사(없는 작업·자기 참조 오류), 준비 작업 빈도 0, 조립체별 MTTR(`assembly_mct`)
  - `core/lcn.py`·LCN 설정: 조립체 설명 20건, 보정 사유 7건, 부품·조립체 MTBF와 할당 사유 문장
  - 시안 B: `docs/mockups/ram/make_mockup_b.py` → `mockup-b.html`, `ram-B.png`
- 확인: `python -m pytest -q` → 96 passed. 고장 기록 변화 없음(해시 비교)
- 다음 할 일: 시안 B 승인("큐") 뒤 Streamlit 구현. 주 구동부(P01)·제어·안전부(P07)처럼 비계획 작업이 없는 조립체의 작업 정의

## 2026.12.18. 부품 고장률 근거 모델, LCN 번호 규칙, 공구 규격, 시안 C

- 한 일
  - `core/lcn.py`
    - 출처(NPRD·EPRD·NSWC-11), Category·Subcategory, 자료 환경·품질과 MIL-HDBK-338B 표 10.3-2·10.3-3 변환 계수
    - NSWC-11 베어링 식 7-4 계산(`nswc_lambda`)
    - 현실성 점검(`check`), LCN 번호 검사(`check_lcn`)
  - LCN 설정
    - 번호를 새 규칙으로 바꿨다(P02 → PAB, P0201 → PAB01). 작업·FMECA 설정과 시안 스크립트도 함께 바꿨다.
    - 항목명 15개를 NPRD-2023 Part Descriptions 목록의 실제 이름으로 바꿨다.
    - 베어링 4종을 NSWC-11 계산으로 바꿨다.
    - 자료 환경이 다른 예를 넣었다: V 벨트 GM, 루프 센서 GB, PLC·광전자 안전 장치 EPRD GB.
    - 대리 항목 사유 9건, 마모 사유 6건
  - `core/task.py`: 공구 규격 검사(`check_tool`). 작업 32건의 공구를 범위·분해능·드라이브·소켓·정격 하중까지 적었다.
  - 시안 C: `docs/mockups/ram/make_mockup_c.py` → `mockup-c.html`, `ram-C.png`. 시안 B도 새 LCN과 공구로 다시 찍었다.
- 부딪힌 문제
  - NPRD 서문에 환경 변환표가 없다. MIL-HDBK-338B 표 10.3-3을 찾아 근거로 썼다. 다만 이 표는 전자 장비 직렬 MTBF용이라 기계 부품에는 참고 수준이다.
  - NSWC-11 표 7-2의 CR 식은 R = 90 %에서 정확히 1이 아니다(0.9997). 손 계산 시험은 상대 오차 10⁻³로 비교한다.
  - 점검 경계 100 000 h에서 부동소수점 오차로 "검토 필요"가 잘못 나왔다. 반올림해서 비교하도록 고쳤다.
  - 유니버설 조인트 항목(Shaft,Universal Joint)이 Shaft 범주라 구조 부품으로 잘못 걸렸다. 구조 부품 목록에서 Shaft를 뺐다.
- 확인
  - `python -m pytest -q` → 114 passed
  - `failure_event.csv` 해시가 같다.
  - 현실성 점검에서는 FAA03 하나만 "검토 필요"로 걸렸다(남은 결정 8).
- 다음 할 일: 시안 B·C 승인 뒤 Streamlit 구현. FAA03 자료값을 다시 고르고, EPRD 항목명을 대조한다.

## 2026.12.18. 출처 하나만, 하부 조립체·분석 범위, 공구·정비 물자 대장, 조립체 선택 목록

- 한 일
  - `core/lcn.py`
    - 출처 섞기 금지(`_check_source`): 보정 계수 폐지, 자료집 값과 NSWC-11 입력을 함께 넣으면 오류
    - 분석 범위 `ram`·`maint`(상위 값 물려받기)
  - LCN 설정
    - 보정 계수 3건을 뺐다(UAC01, PAC02, PAC04).
    - 광전자 안전 장치를 하부 조립체로 만들고(PAG03 → PAG0301~03), RAM만 계산하는 품목 7개를 표시했다.
  - 공구·정비 물자 대장
    - `config/press_line_support.yaml`: 51종(공구 LCN T…, 품번, 규격, 분류, 단위, 보유 수량, 제작사, 단가)
    - 작업 32건의 공구를 `[품번, 수량]`으로 바꿨다. 토크 렌치와 소켓을 나눴다.
  - `core/task.py`: `support_table`, `task_tool` 표를 만들고, 정비 대상이 아닌 품목의 작업을 막는다.
  - `scripts/build_dataset.py`: `support_item.csv`, `task_tool.csv`를 저장한다.
  - 근거 문구를 MIL-STD-1388-2B에서 GEIA-STD-0007-B로 바꿨다(사용자 지시). 0007-C 원문은 확인 필요
  - 시안 C: 왼쪽 조립체 표를 빼고, 머리 타일에서 펼치는 선택 목록(트리)을 넣었다. 펼친 상태와 닫은 상태를 두 장 만들었다. 시안 B 작업 카드는 공구 품번·품명·규격·수량으로 보인다.
- 부딪힌 문제: 시험 보조 함수가 `lam0=None`을 키로 넘겨, NSWC 부품에 자료집 값이 있다고 판단했다. None·빈칸은 키에서 빼도록 고쳤다.
- 확인
  - `python -m pytest -q` → 119 passed
  - `failure_event.csv` 해시가 같다.
- 다음 할 일: 시안 승인 뒤 구현. 시안 B도 조립체 선택 목록으로 바꾼다.


## 2026.12.19. 작업 컴퓨터 이동: 노트북(Windows ARM64) 환경 구성

- 한 일
  - 이 컴퓨터에는 Python 3.12.10 (ARM64)만 있다. `pyproject.toml`이 3.12 이상이라 그대로 쓴다.
  - `python -m pip install --only-binary=:all: -e ".[dev,app]"`로 설치했다. numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0, plotly 7.2.0은 데스크톱과 같은 판이다.
- 부딪힌 문제
  - Streamlit이 1.68.0이 아니라 **0.84.1**로 설치됐다. Streamlit 1.x가 요구하는 pyarrow에 Windows ARM64용 바이너리(wheel)가 PyPI에 없어서, pip가 pyarrow가 필요 없는 옛 판으로 내려갔다(`pip install --dry-run "streamlit==1.68.0"`으로 확인).
  - 0.84.1에는 `st.navigation`, `streamlit.testing.v1`이 없어 화면을 실행할 수 없다.
- 해결 방안(미정)
  - ① x64 Python을 함께 설치하고 가상 환경을 따로 만든다(에뮬레이션으로 돌며 모든 패키지 바이너리가 있다).
  - ② pyarrow를 소스에서 빌드한다(C++ 빌드 도구와 Arrow 라이브러리가 필요해 비현실적).
- 확인: `python -m pytest -q` → 115 passed, 1 skipped(화면 시험 모듈 `tests/test_app.py` 4개, `streamlit.testing.v1` 없음)
- 다음 할 일: 화면 실행 환경 결정 뒤 화면 시험 4개와 화면 확인

### 2026.12.19. x64 Python 가상 환경으로 해결 (위 ①안)

- 한 일
  - `winget install --id Python.Python.3.12 --architecture x64 --scope user`로 x64 Python 3.12.10을 설치했다(`%LOCALAPPDATA%\Programs\Python\Python312`). ARM64판(`Python312-arm64`)은 그대로 둔다.
  - 가상 환경 `C:\Users\raimt\.venvs\stack`을 만들고 `pip install --only-binary=:all: -e ".[dev,app]" "streamlit==1.68.0"`으로 설치했다. Streamlit 1.68.0, pyarrow 26.0.1, numpy 2.5.5, scipy 1.18.1
  - 가상 환경은 OneDrive가 수백 MB를 동기화하지 않도록 프로젝트 밖에 두었다.
  - `.claude/launch.json`에 노트북용 설정 `streamlit-laptop`(가상 환경 python)을 추가했다. 데스크톱용 `streamlit`은 그대로다.
- 알아 둘 점
  - `py` 기본값이 x64 3.12로 바뀌었다. `python` 명령은 PATH 순서상 ARM64판이다(Streamlit 0.84.1이 깔려 있어 화면에는 쓰지 않는다).
  - 노트북에서는 `C:\Users\raimt\.venvs\stack\Scripts\python.exe`로 시험과 화면을 실행한다.
- 확인
  - `python -m pytest -q -W error::FutureWarning` (가상 환경) → **119 passed** (12.2 s)
  - `streamlit-laptop` 미리 보기, 1 920 × 1 080: SPC 화면 정상, 콘솔 오류 없음

## 2026.12.19. GitHub 1차 업로드 준비 (데이터 없는 소개용 저장소)

- 목적(사용자 결정): 저장소는 시스템의 구성과 만드는 과정을 보여 주는 용도다. 데이터는 올리지 않고, 실행 환경 공개(Streamlit Community Cloud)도 하지 않는다.
- 한 일
  - `.gitignore`: `data/**`(데이터 사전 `data/processed/README.md`만 허용), 데이터 형식 파일(csv·xlsx·arff·parquet·aasx·pdf 등), 참고 이미지(`*.webp`), 시안용 실측 추출값(`docs/mockups/spc/data.js`), `*.egg-info/`, `.pytest_cache/`, `.claude/settings.local.json`
  - 커밋 차단 훅 `.githooks/pre-commit`: `git add -f`로 강제로 넣어도 데이터 폴더, 규격 원문, 데이터 형식 파일, PDF, 5 MB 초과 파일이 섞이면 커밋을 멈춘다. `git config core.hooksPath .githooks`로 켠다(저장소를 새로 받을 때마다 한 번).
  - `.gitattributes`: 훅 파일은 LF로 고정(CRLF면 sh가 읽지 못함)
  - README: 소개용으로 다시 썼다(화면 이미지, 폐루프 흐름, 모듈 표, 진행 현황, 기록 문서 안내, 데이터 미포함 이유). 실행 방법은 접어 두었다.
  - `git init -b main`
- 부딪힌 문제
  - 시안 `docs/mockups/spc/data.js`(186 KB)에 KAMP 실측값에서 뽑은 부분군 평균이 들어 있었다. 데이터로 보고 뺐다. 시안 HTML은 이 파일을 불러 쓰기만 하므로, 저장소에서는 SPC 시안 HTML이 비어 보인다(PNG 이미지는 남김).
  - 첫 커밋 전에는 `git restore --staged`가 HEAD가 없어 실패한다 → `git rm --cached`로 뺐다.
- 확인
  - 시험 1: `data/processed/lcn.csv`, `data.js`를 `git add -f`로 넣고 훅 실행 → 두 파일 "커밋 차단", 종료 코드 1
  - 시험 2: 정상 목록으로 훅 실행 → 종료 코드 0
  - 올라갈 파일 84개, 데이터 사전 외 데이터 파일 없음
- 업로드(2026.12.19.)
  - 저장소: https://github.com/LEEARAYAN/Stack_Project (공개, 사용자가 빈 저장소로 만듦)
  - 작성자: 저장소 설정(`git config`, 전역 아님)으로 이름 `LEEARAYAN`, 메일은 GitHub noreply(`숫자ID+아이디@users.noreply.github.com`). 2017년 이후 계정이라 숫자 ID가 붙는 형식을 썼다.
  - 첫 커밋 `805908f`(84개 파일), `git push -u origin main`. 인증은 Git Credential Manager 브라우저 로그인(사용자가 직접)
  - 확인: GitHub API로 올라간 파일 목록을 받아 csv·pdf·xlsx·arff·data.js·resources·webp가 없음을 확인. `data/`에는 `data/processed/README.md`만 있다.
- 다음 할 일: 작업 단위마다 커밋·푸시로 최신화. 데스크톱에서 받을 때 `git config core.hooksPath .githooks`

## 2026.12.19. 소개 페이지(GitHub Pages용)와 출발 질문 변경

- 한 일
  - `docs/index.html`: 소개 페이지 한 장. 사용자 결정으로 시안 없이 바로 만들고, 공개 전에 화면 이미지로 확인받는다.
    - 구성: 개요(출발 질문, 지표 타일 6개) → 폐루프 구성(SVG 흐름도, 원칙 4개) → 화면(SPC 구현, RAM 시안 B·C) → 계산 모듈·데이터 표 → 진행 현황 6단계 → 개발 과정(날짜별 요약, 기록 문서 8개 링크)
    - 화면 기준 적용: 회색 톤, 둥근 사각형, 고정폭 숫자, 명사형 글자, 왼쪽 아이콘 막대(절 이동), › 아이콘 단추(저장소 문서로 이동)
    - 데이터 없이 글과 이미지만 쓴다. 문서 링크는 GitHub 저장소 주소로 건다.
  - 출발 질문 변경(사용자 지시): "방산에서 익힌 RAM·PSA 업무를 SPC와 조합하면 더 좋은 결과물이 나오지 않을까?". 소개 페이지, README, 설계서 1.0절(1.4판), CLAUDE.md를 고쳤다. 대상 범위(모든 제조 공정 공통)는 그대로다.
  - `.claude/launch.json`에 정적 미리 보기 `pages`(`python -m http.server 8600 --directory docs`) 추가
  - 화면 이미지: `docs/mockups/site/page-full.png`(전체, 1 920 × 4 300)
- 부딪힌 문제
  - 흐름도 위쪽 되먹임 글자가 단계 이름 줄과 겹침 → 단계 이름 줄을 없애고 그림 위아래 여백을 늘려 글자를 곡선 바깥에 둠
  - SPC → 공정 능력 선이 MTTR 상자를 가로지름 → 상자 사이 통로(y 273)로 돌림
  - 진행 현황 상태 글자가 두 줄로 꺾임 → 칸 폭 190 px, 줄바꿈 금지
  - 왼쪽 막대 표시가 한 절 늦게 바뀜 → 감시 띠를 화면 위 20~25 % 위치로 옮김
  - Edge 헤드리스 `--screenshot`은 명령이 끝난 뒤 늦게 파일을 남긴다(바로 확인하면 없음). 결과 `page-full.png`
- 확인: 미리 보기 1 920 × 1 080에서 절마다 겹침·잘림 없음, 콘솔 오류 없음
- 다음 할 일: 사용자 확인 뒤 커밋·푸시, GitHub Pages 켜기(Settings → Pages → main /docs), README 맨 위에 페이지 링크

## 2026.12.19. 공개 문서에서 유료 규격 내용 정리

- 이유: 공개 저장소에 AIAG-VDA FMEA 핸드북 평가표의 번역 전체(`fmea-criteria.md` 2·3장)와 보관 중인 유료 규격 파일 이름·수록 범위(`standards-catalog.md`)가 들어 있었다.
- 한 일
  - 원본 두 문서를 `resources/notes/`(비공개)에 `*-full.md`로 옮겨 보관
  - `fmea-criteria.md`: 심각도·발생도·검출도·AP 표를 지우고 출처 조항(부록 C2.1·C2.2·C2.4·C2.5)과 이 프로젝트의 쓰임만 남김. 4장 이후(조치 상태, 보고서, SPC 연계)는 AX-PBL 기준서 내용이라 유지
  - `standards-catalog.md`: 파일 이름·쪽수·수록 범위 열과 보관 경로를 지우고 문서·판·쓰는 곳만 남김
  - `standards-summary.md`, `core/pfmea.py` 설명 문구에서 스캔본·"그대로 옮김" 표현 정리
  - CLAUDE.md에 공개 문서 규칙 추가: 유료 규격의 표·문구(번역 포함)와 보관 파일 이름을 적지 않는다.
- 남긴 것: `core/pfmea.py`의 AP 조회표(기능 구현에 필요), 설계서 3.7절의 목표값 표(수치 몇 개)
- 확인: 시험 119개 통과. `git grep`으로 파일 이름·"재구성"·"OCR" 표현이 남지 않음을 확인
- 남은 일: GitHub에 이미 올라간 이전 커밋 2개에는 옛 내용이 남아 있다. 지우려면 이력을 새로 만들어 다시 올려야 한다.

## 2026.12.19. 소개 페이지 글자 넘침 수정, 이력 다시 만들기

- 사용자 지적: 글자가 칸을 넘어가는 곳이 많다.
- 측정: 페이지에서 스크립트로 ① 칸보다 넓은 글자(scrollWidth > clientWidth), ② 한 줄이어야 할 칸(타일 설명, 원칙 카드, 일지, 표 칸, 문서 카드)의 줄 수를 셌다. 1 920에서는 표·카드·타일 설명이 2~3줄로 꺾였고, 1 280에서는 일지·모듈 표가 더 꺾였다.
- 고친 것
  - 한 줄 칸은 줄바꿈 금지 + "…" 줄임, 잘린 글자는 마우스를 올리면 전체 글자(DESIGN.md 긴 이름 규칙)
  - 글자 줄이기: 타일 설명, 원칙 카드, 화면 제목 설명, 모듈·데이터 표(열 폭 고정), 일지 항목
  - 너비 1 560 이하: 4칸 묶음(원칙·일지·문서) → 2칸, 모듈·데이터 표 → 위아래
- 확인: 1 920·1 440·1 280에서 잘림 0, 꺾임 0(1 280에서 남은 1건은 글자를 더 줄여 해결). 전체 캡처 `docs/mockups/site/page-full.png`
- 이력 다시 만들기(사용자 지시): GitHub 이전 커밋에 남은 번역 평가표와 보관 파일 이름을 지우려고, 지금까지의 이력을 커밋 하나로 합쳐 `main`에 강제로 올렸다(force push).

## 2026.12.19. 개발 방식(Claude Code와 역할 구분) 공개

- 사용자 결정: Claude Code로 만든다는 사실을 숨기지 않고 역할을 나눠 밝힌다.
- 한 일
  - README "개발 방식" 절: 본인(출발 질문·방법론 선택, 규격 해석, 설계 결정, 화면 기준, 결과 검토)과 Claude Code(코드·시험 작성, 문서 정리, 화면 구현, 규격 원문 조사·요약) 표. 대화 기록의 "사용자 지시·결정"이 본인 판단이라는 안내, `CLAUDE.md` 링크
  - 소개 페이지 개발 과정 절: 제목 설명에 "Claude Code와 함께 개발", 역할 카드 2개(본인 · Claude Code)
- 확인: 1 920·1 280에서 잘림 0. 전체 캡처 갱신

## 2026.12.19. GitHub Pages 공개

- 사용자가 Settings → Pages에서 `main` / `/docs`를 켰다.
- 확인: https://leearayan.github.io/Stack_Project/ 응답 200, 화면 이미지 응답 200, 최신 커밋 내용(역할 카드) 반영
- README 맨 위에 페이지 주소를 넣었다.
- 최신화 방법: `docs/index.html`이나 이미지를 고쳐 `main`에 올리면 1~2분 뒤 페이지에 반영된다.

## 2026.12.19. 소개 페이지를 설계 중심으로 재구성

- 사용자 지시
  - 페이지는 설계를 보여 주는 자리이므로 지표 타일(계산 모듈 수, 시험 수, MTTR, Ppk 등)은 뺀다.
  - 데이터는 동작 확인용 시험 데이터다. 본질은 프로그램 설계이고 데이터는 잘 돌아가는지 확인하는 첨가제다.
  - 의견·아이디어 요청을 넣는다(GitHub Issues).
- 한 일 (`docs/index.html`)
  - 첫 화면: 지표 타일 6개 삭제, 소개 글을 "하나의 데이터 모델과 폐루프로 묶은 프로그램 설계"로 변경
  - 새 절 "설계 구조": 계층(설정 → 데이터셋 → 계산 → 화면), 데이터 모델(엔터티 21개를 구성·분석·정비·감시·지식으로 묶음, 주요 연결 4개), 핵심 설계 결정 6개(LCN 번호, 사전 고장률, 정비 작업 단위 MTTR, 베이지안 갱신, FMECA·P-FMEA 구분, 산업 프로파일). 근거는 설계서 1.2절·3.6절·4장
  - 원칙 카드: CA·AP, 근거 카드는 설계 결정으로 옮기고 "규격은 틀만 차용", "자동화는 알림까지"(설계서 1.2절)로 교체
  - 순서: 개요 → 폐루프 → 설계 구조 → 계산 모듈 → 화면 → 진행 → 개발 과정 → 의견
  - 데이터 표 삭제, 계산 모듈 아래 "시험 데이터: 동작 확인용 입력" 한 줄로 축소. "실데이터" 표현 정리
  - 의견·아이디어 절과 왼쪽 막대 아이콘(GitHub Issues 새 글)
- README: "시험 데이터" 절 첫머리에 "본질은 프로그램 설계, 데이터는 시험 입력", 끝에 "의견 · 아이디어" 절
- 문제와 해결: 한글이 든 수식 칩을 고정폭 글꼴로 쓰니 글자 간격이 벌어짐 → 본문 글꼴로 변경
- 확인: 1 920·1 280에서 잘림 0. 전체 캡처 `docs/mockups/site/page-full.png`(1 920 × 5 100)

## 2026.12.19. 인수인계 문서

- 데스크탑에서 이어 하려고 `docs/handoff.md`를 만들었다. 지금 상태, 이날 한 일 9가지, 데스크탑 첫 확인 순서, OneDrive와 git을 함께 쓸 때의 주의, 남은 일 목록.
- 다음 할 일: 데스크탑에서 `git status`·시험 확인, open-decisions 1번(RAM 시안 B·C 승인)
