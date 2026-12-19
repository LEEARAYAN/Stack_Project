# 시험 항목과 시험 방법

- 작성일: 2026.12.16.
- 대상: `core/` 계산 모듈 7개, `data/processed/` 통합 데이터셋
- 시험 코드: `tests/test_core.py` (46개), `tests/test_dataset.py` (8개)
- 최근 결과: 2026.12.19. 노트북(Windows ARM64, x64 Python 3.12.10 가상 환경 `C:\Users\raimt\.venvs\stack`, Streamlit 1.68.0)에서 **119개 모두 통과**(12.2초, `-W error::FutureWarning`). ARM64 Python에서는 Streamlit 1.x를 설치할 수 없어 화면 시험 4개가 건너뛰어진다(dev-log.md 2026.12.19.). 그 전: 2026.12.18. **119개 모두 통과** (이전: 2026.12.17. 67개) (Python 3.15.3, pytest 9.2.0, Streamlit 1.68.0, 약 4.5초, `-W error::FutureWarning`로도 통과)

---

## 1. 시험 방법

### 1.1 준비 (처음 한 번)

프로젝트 폴더에서 PowerShell로 실행한다.

```powershell
python -m pip install -e ".[dev]"
```

numpy, pandas, scipy, pyyaml, openpyxl, pytest가 설치된다.

### 1.2 데이터셋 만들기

데이터셋 시험(2장 8절)은 `data/processed/`가 있어야 돈다. 없으면 건너뛴다(skip).

```powershell
python scripts/build_dataset.py
```

실행하면 파일별 행 수가 출력되고 마지막에 `완료:`가 나온다. 시드가 고정되어 있어 다시 실행해도 같은 결과가 나온다.

### 1.3 시험 실행

| 목적 | 명령 |
|---|---|
| 전체 시험 | `python -m pytest` |
| 결과를 한 줄씩 보기 | `python -m pytest -v` |
| 계산 모듈만 | `python -m pytest tests/test_core.py` |
| 데이터셋만 | `python -m pytest tests/test_dataset.py` |
| 이름으로 골라 실행 (예: AP) | `python -m pytest -k action_priority` |
| 실패한 시험만 다시 | `python -m pytest --lf` |

### 1.4 결과 읽기

- 마지막 줄 `96 passed`면 통과다.
- `failed`가 있으면 위쪽에 시험 이름, 기대값, 실제값이 나온다.
- `skipped`가 있으면 데이터셋을 아직 만들지 않은 경우다. 1.2를 먼저 실행한다.

### 1.5 기대값을 정한 방법

| 방식 | 쓰는 곳 |
|---|---|
| **손 계산**: 식에 간단한 숫자를 넣어 미리 계산한 값 | 가용도, RBD, Cm, 관리 한계, 공정 능력 |
| **규격 표 대조**: 규격·기준서 표의 칸을 그대로 옮긴 값 | AP 조회표(fmea-criteria.md 3장), MIL-STD-882E 표 III, 관리도 계수 |
| **모수 복원**: 정해진 분포에서 난수를 만들고 추정값이 원래 모수로 돌아오는지 확인 | 와이블 최우추정, 로그정규 적합 |
| **해석 해 비교**: 모의실험 결과가 식으로 구한 값과 맞는지 확인 | 몬테카를로 가용도 |
| **정합성 검사**: 파일 사이의 연결과 값의 범위 | 데이터셋 |

---

## 2. 시험 항목

### 2.1 RAM (`core/ram.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_availability_formulas` | 가용도 식 | Ai(MTBF 100, MACMT 1) = 100/101; Ao(MTBM 90, MDT 10) = 0.9; ISO 22400 가용률(APT 450, PBT 500) = 0.9; 가용도 0.99의 8 760시간 정지 시간 = 87.6시간 | 470A 식 1·2, ISO 22400-2 |
| `test_rbd` | 신뢰도 블록 다이어그램 | 직렬 0.9·0.9 = 0.81; 병렬 = 0.99; 3중 2 (0.9) = 0.972; 2중 1 = 병렬과 같음 | 확률 계산 |
| `test_weibull_mean_roundtrip` | 와이블 평균 ↔ η 변환 | 평균 1 000시간, β 2 → η → 평균 1 000시간; R(η) = e⁻¹ | 와이블 정의 |
| `test_metrics_from_records` | 기록에서 지표 계산 | 기간 1 000시간, 고장 2건(복구 2·4시간, 실제 정비 1·2시간), 예방 정비 1건(1시간) → 운용 993시간, MTBF 496.5, MTTR 3, MACMT 1.5, MTBM 331, MDT 7/3, Ao 0.993, Ai > A | IEC 60050-192 용어 |
| `test_monte_carlo_matches_analytic` | 몬테카를로 구간 가용도 | MTBF 200, 복구 약 10시간, 400회 → 평균 ≈ 200/210 (±0.005) | 338B 10.4.1.2 |

### 2.2 정비도 (`core/maintainability.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_restoration_composition` | 복구 시간 구성 | 진단 1, 접근 0.3, 교체 0.6, 재조립 0.3, 조정 0.8 → 실제 정비 3.0; 여기에 발견 0.1, 행정 0.5, 물류 2 → 복구 5.6 | IEC 60050-192-07-22·23 |
| `test_predicted_mttr` | 정비도 예측 | λ 0.001·0.003, Mct 2·1 → 0.005/0.004 = 1.25 | 470A 4.4.1.6 |
| `test_lognormal_fit` | 로그정규 적합 | 중앙값 2, σ 0.5인 난수 20 000개 → 중앙값 2, 평균 2·e^0.125 (±2 %) | 470A 식 7~9 |

### 2.3 고장률 재계산 (`core/bayes.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_gamma_update` | 감마 사전·사후 갱신 | 사전 MTBF 1 000시간(가상 고장 2건), 2 000시간 동안 3건 → λ = 5/4 000; 신뢰 구간이 λ를 감쌈 | 설계서 3.6 |
| `test_weibull_mle_recovers_parameters` | 와이블 최우추정 | β 2, η 500 난수 3 000개 → β ±5 %, η ±3 % | 모수 복원 |
| `test_weibull_mle_with_censoring` | 중도 절단 자료 | β 1.5 난수를 700시간에서 자름 → β ±6 % | 모수 복원 |

### 2.4 FMECA (`core/fmeca.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_mode_criticality` | 고장 모드 치명도 수 | β 1, α 0.5, λ 0.001, t 8 760 → 4.38; β 1.2는 오류 | 1629A Task 102 |
| `test_item_criticality_and_alpha` | 품목 치명도 수, α 합 | 같은 장비·범주 Cm 1.0 + 0.5 → Cr 1.5; α 0.6 + 0.4 = 1 | 1629A Task 102 |
| `test_risk_assessment_code` | 위험 등급 | (1, A) High; (3, D) Medium; (4, E) Low; F Eliminated | **MIL-STD-882E 표 III 원문과 대조함** |

### 2.5 P-FMEA (`core/pfmea.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_action_priority` (13개) | AP 조회표 | S·O·D → H/M/L. 각 S 구간의 경계(9·7·4·2·1), O 경계, D 경계(7·5·2·1)가 들어가게 골랐다. 예: (9, 4, 1) M, (9, 2, 5) M, (7, 2, 7) M, (5, 6, 1) L, (3, 8, 8) M, (1, 10, 10) L | fmea-criteria.md 3장 |
| `test_action_priority_input_check` | 입력 검사 | S 11 → 오류 | |
| `test_characteristic_class` | AP → 특성 등급 | H·S9 Critical; H·S8 Major; M Minor; L Others | fmea-criteria.md 6.1 |
| `test_occurrence_rule` | 예방 관리 유형과 O | 행위적 O 8 허용; 모범 사례 O 6 불허 | 설계서 3.3 |

### 2.6 SPC (`core/spc.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_imr_limits` | I-MR 한계 | 10, 12, 11, 13, 12 → 중심 11.6, I 상한 = 11.6 + 3 × 1.5/1.128, MR 상한 = 3.267 × 1.5 | 관리도 계수 d2·D4 |
| `test_xbar_r_limits` | X̄-R 한계 | 부분군 (1,2,3), (2,3,4), (3,4,5) → 중심 3, 상한 3 + 1.023 × 2, σ = 2/1.693 | A2·d2 |
| `test_c4` | c4 계수 | n 5 → 0.9400 | 계수 표 |
| `test_p_chart` | p 관리도 중심 | 불량 5·10, 생산 100·100 → 0.075 | |
| `test_rules` (5개) | Rule 1~5 각각 | Rule 1: 3.5σ 한 점; Rule 2: 3점 중 2점 2.5σ; Rule 3: 5점 중 4점 1.5σ; Rule 4: 9점 연속 +0.5σ; Rule 5: 15점 연속 ±0.2σ | fmea-criteria.md 6.2 |
| `test_rules_no_false_alarm_on_mixed_data` | 거짓 경보 없음 | 위아래로 섞인 15점 → 위반 없음 | |
| `test_ewma_cusum_detect_shift` | 작은 이동 검출 | 20점 0 다음 20점 +1.5σ → 이동 뒤 신호, CUSUM은 이동 전 신호 없음 | |

### 2.7 공정 능력 (`core/capability.py`)

| 시험 | 확인 내용 | 입력 → 기대값 | 근거 |
|---|---|---|---|
| `test_geometric_equals_normal_formula` | 일반 기하 방법 = 정규 식 | 평균 10, σ 1, 규격 7~13 → 지수 6/(6s), k 지수 3/(3s) | SPC 매뉴얼 일반 기하 방법 |
| `test_off_center_k_index` | 치우친 공정 | 평균 11 → k 지수 2/(3s) | |
| `test_one_sided_spec` | 한쪽 규격 | 상한만 11, 평균 5 → 지수 없음(nan), k 지수 약 2 | |
| `test_index_name_and_judge` | 지수 이름과 목표 판정 | 장비 승인 → Pm·Pmk; 안정 → Cp·Cpk; 불안정 → Pp·Ppk; Major 1.4는 양산 목표 1.33 통과, 장비 목표 1.67 미달 | 매뉴얼 표 8-1·9-3 |
| `test_within_indices` | Cw·Cwk | 부분군 내 σ 1, 평균 10, 규격 7~13 → 1.0, 1.0 | |

### 2.8 통합 데이터셋 (`tests/test_dataset.py`)

| 시험 | 확인 내용 | 기대 |
|---|---|---|
| `test_manifest_matches_files` | `manifest.csv`의 행 수 = 실제 파일 행 수 | 모든 파일 일치 |
| `test_every_table_marks_source` | 모든 표에 `source` 열 | 값은 `kamp` 또는 `synthetic`만 |
| `test_press_measurement` | 프레스 측정값 | 64 359행, 날짜가 모두 2020.05., 번호 중복 없음 (날짜 복원 확인) |
| `test_quality_links_to_production` | 품질 결과 | 불량 합계 63개, 불량 유형 1·2·3 |
| `test_foreign_keys` | 표 사이 연결 | 고장 모드의 장비, 고장 사건의 고장 모드, 수리–고장 1:1, 수리에 적은 지식 카드가 모두 존재 |
| `test_repair_time_composition` | 복구 시간 = 요소 합 | 기간 끝에서 잘린 기록만 짧을 수 있음 |
| `test_knowledge_shortens_restoration` | 가상 시나리오 의도 | 형식지화 뒤 평균 복구 시간 < 전 |
| `test_characteristic_specs` | 기준 A·B | 기준 B가 기준 A 안에 있음 |

### 2.9 SPC 화면용 계산 (`tests/test_spc_screen.py`, 2026.12.16. 추가)

| 시험 | 확인 내용 | 입력과 기대 | 근거 |
|---|---|---|---|
| `test_sample_subgroups_shape` | 100타 간격 연속 5타 부분군 | 0~999 → 시작 0, 100, …, 900 / 10 × 5, 두 번째 부분군 100~104 | 정의 |
| `test_xbar_r_from_baseline_uses_only_baseline` | 관리 한계를 기준 구간으로만 정함 | 앞 10개 부분군 +6 이동, 기준 구간 30개 → 한계 = 기준 구간만으로 계산한 X̄-R 한계, 판정 대상은 40개 | 관리도 1단계·2단계 구분 |
| `test_xbar_r_from_baseline_empty_raises` | 기준 구간이 비면 오류 | ValueError | |
| `test_rule_counts` | 날짜·규칙별 위반 수 | 위반 3건 → {a: R1 1, b: R1 1·R3 1} | 손 계산 |
| `test_trend_declining_and_flat` | 일자별 Ppk 추세 회귀 | 3.0 − 0.1i → 기울기 −0.1, 저하 판정 / 1.0·1.02 반복 → 저하 아님, p > 0.05 / 점 2개 → nan | statistics-methods.md 3.2 |
| `test_resolution` | 측정 분해능 점검 | 267·269 두 값 → 경고 / 0.1 단위 정규 2 000개 → 경고 없음 | statistics-methods.md 7장 |
| `test_normality_no_future_warning` | SciPy 1.17+ 경고 없음 | 정규 500개 → FutureWarning 없음, p-값 0~1, 정규 판정 | SciPy anderson `method` 인자 |
| `test_baseline_ppk_close_to_one` | 기준 B 2판 정의 확인 | 기준 구간 Ppk 0.9~1.05 (공차 반올림 허용), 히트맵 날짜 수 = 생산일 수 | data-strategy.md 3.3 |
| `test_relations_regression` | 특성 사이 회귀 | 압력 1 기울기 0.498 7 ± 0.001, R² > 0.99 / 압력 합계 계수 1.00 ± 0.01 | statistics-methods.md 3.1 |

### 2.10 화면 확인 (수동, 2026.12.16.)

| 확인 | 방법 | 결과 |
|---|---|---|
| FHD 한 화면에 들어감 | 1 920 × 1 080 창에서 본문 scrollHeight = 1 080 | 통과 |
| 실행 오류 없음 | 화면에 stException 없음 | 통과 |
| 특성 선택 | 표에서 압력 2 행 선택 → 관리도 제목·지표·분해능 경고 바뀜 | 통과 |
| 화면 이미지 | Edge 헤드리스 캡처 `docs/mockups/spc/impl-spc.png` | 저장 |

### 2.11 화면 자동 시험 (`tests/test_app.py`, 2026.12.17. 추가)

`streamlit.testing.v1.AppTest`로 화면 스크립트를 실제로 실행한다. 브라우저 없이 돌고, 데이터셋이 없으면 건너뛴다.

| 시험 | 확인 내용 | 기대 |
|---|---|---|
| `test_spc_renders_default` | SPC 화면 첫 실행 | 오류 없음, 제목·"X̄ 관리도 · 가압 시간"(첫 선택 특성)·Ppk·비정규 표시, 그래프 8개 |
| `test_spc_whole_period_baseline` | 기준 구간을 전체 기간으로 변경 | 오류 없음 |
| `test_spc_limits_all` | 관리 한계 · 전체로 전환 | 오류 없음, 관리도 부제가 "관리 한계 전체" |
| `test_dataset_page` | 데이터셋 화면 | 오류 없음, 표 1개 |

---

### 2.12 장비 구성표 LCN (`tests/test_lcn.py`, 2026.12.17. 추가)

| 시험 | 확인 내용 | 입력과 기대값 | 근거 |
|---|---|---|---|
| `test_level_and_parent` | LCN에서 레벨·상위 조립 계산 | P → 1, PAB → 2, PAB01 → 3. 상위는 끝 2자리를 뗀 값 | 설계서 4.2절 |
| `test_rollup_hand_calc` | 누적 수량과 고장률 합산 | 조립 2개 × 베어링 3개 × 10 × 2.0 = 120 / 10⁶ h, 횟수형 밸브 0.1 × 30 SPM × 60 × 2 = 360 / 10⁶ h, 전동기 25 × 0.5 = 12.5 → 장비 492.5 / 10⁶ h, MTBF = 10⁶ / 492.5 | 손 계산 |
| `test_validate_rejects` (4건) | 잘못된 입력 거부 | 고장률 없는 최하위 부품, 상위 없는 LCN, 길이 오류, LCN 중복 → 오류 | 설계서 4.2절 |
| `test_press_line_config` | 프레스 라인 가상 구성표 | 장비 5대 모두 있음. 사전 MTBF ÷ 생성용 MTBF가 1~3 사이. 레벨 2 비율 합 = 1. 연결한 고장 모드가 FMECA에 있음 | 가정(핸드북 값이 현장보다 낙관적) |

- 데이터셋을 다시 만든 뒤에도 `failure_event.csv`는 바이트 단위로 같았다(생성용 MTBF를 따로 둬서 고장 사건이 바뀌지 않음).
- 최근 결과: 2026.12.17. `python -m pytest -q` → 74 passed

### 2.13 정비 작업 표 (`tests/test_task.py`, 2026.12.17. 추가)

| 시험 | 확인 내용 | 입력과 기대값 | 근거 |
|---|---|---|---|
| `test_parse_code` | Task Code 칸 나누기 | `HGOOAAA` → 교체·비계획·현장·장비 정지·AA. 6자리, 없는 기능·주기 코드, 기관 구분 O 아님 → 오류 | MIL-STD-1388-2B DED 427 |
| `test_frequency_and_mct_hand_calc` | 작업 빈도와 예측 실수리 시간 | λ = 400 / 10⁶ h, α 0.25·0.75, 연간 1 000 h → 빈도 0.1·0.3회. 계획 점검 1 000 ÷ 100 = 10회. 경과 시간 2 h·5 h → 실수리 시간 (0.1 × 2 + 0.3 × 5) ÷ 0.4 = 4.25 h(계획 작업 제외). 시간 0인 세부 작업은 만들지 않음 | DED 430, MIL-HDBK-470A 4.4.1.6, 손 계산 |
| `test_validate_rejects` (6건) | 잘못된 작업 거부 | 자기 LCN 부품 없는 교체, 없는 LCN, 고장 모드 없는 비계획 작업, 주기 없는 계획 작업, 없는 고장 모드, 작업 키 중복 → 오류 | 1388-2B 표 CI 규칙 b, 설계서 4.3절 |
| `test_every_mode_needs_task` | 모든 고장 모드에 작업 | 작업이 없는 모드가 있으면 오류 | 설계서 4.3절 |
| `test_press_line_tasks` | 프레스 라인 가상 작업 표 | 고장 모드 17개 모두 연결. 장비별 비계획 빈도 합 = λ × 8 760(α 합 1). 예측 실수리 시간 0.5~12 h | 가정 |

### 2.14 데이터셋 열 이름 (`tests/test_dataset.py::test_synthetic_columns_are_not_text`, 2026.12.17. 추가)

- 가상 표의 열 이름에 한글이 없어야 한다. YAML 흐름 표기에서 쉼표가 든 문장을 따옴표 없이 쓰면 문장 일부가 열 이름이 되던 오류(`pfmea.csv`·`fmeca_mode.csv`)를 막는다.
- 최근 결과: 2026.12.17. `python -m pytest -q` → 85 passed

### 2.15 P-FMEA 양식 표와 수리 기록–작업 연결 (`tests/test_pfmea_form.py`, 2026.12.17. 추가)

| 시험 | 확인 내용 | 입력과 기대값 | 근거 |
|---|---|---|---|
| `test_form_columns_and_trigger` | 양식 열 순서와 발생 근거 | 앞 34열이 양식 A~AH 순서. 불량 수 0인 날을 빼고 최초 2020-05-05, 최근 2020-05-06, 발생 2일. AP·예측 AP가 조회표 결과와 같다. S 7이면 특별 특성 "-" | 양식(`pfmea-template-review.md`), AIAG-VDA 부록 C |
| `test_no_occurrence_no_row` | 발생했을 때만 | 발생 기록이 없는 불량 유형으로 행을 만들면 오류 | 설계서 4.4절 |
| `test_rejects` (4건) | 잘못된 값 거부 | 4M 범주 밖, 데이터 가용성 값 밖, 예측 S > 현재 S, 조치 상태 값 밖 → 오류 | 핸드북 3.2.3, 5.4절 |
| `test_dataset_pfmea_and_repair_task` | 데이터셋 결과 | `pfmea.csv`에 34열이 있고 모든 행의 발생 일수 ≥ 1. 수리 기록 64건 모두 수행 작업이 있고, 그 작업은 고장 모드에 연결된 작업 | 설계서 4.3·4.4절 |

- 최근 결과: 2026.12.17. `python -m pytest -q` → 92 passed

### 2.16 예비·차후 절차, 조립체 MTTR, 할당 사유 (`tests/test_task.py`, 2026.12.18. 추가)

| 시험 | 확인 내용 | 입력과 기대값 | 근거 |
|---|---|---|---|
| `test_pre_post_and_support` | 예비·차후 절차와 준비 작업 | 절차 참조가 열에 남는다. 준비 작업 빈도 0. 예비 절차 시간을 본 작업 시간에 더하지 않아 밸브 교체 2 h 그대로, 장비 MTTR 4.25 h 그대로. 조립체 MTTR XAA 2 h, XAB 5 h | 설계서 4.3절, 사용자 결정(2026.12.18.) |
| `test_pre_post_rejects` (2건) | 잘못된 절차 참조 | 없는 작업, 자기 자신 참조 → 오류 | 설계서 4.3절 |
| `test_lcn_basis_and_mtbf` | 부품·조립체 MTBF, 할당 사유 | λ 100/10⁶ h → 부품 MTBF 10 000 h. 장비 λ 400/10⁶ h → 2 500 h. 사유 문장에 기준값과 단위가 들어가고, 조립 행은 빈칸 | 설계서 4.2절 |

- 최근 결과: 2026.12.18. `python -m pytest -q` → 96 passed

### 2.17 LCN 번호 규칙, 부품 고장률 근거, 공구 규격 (`tests/test_lcn.py`, `tests/test_task.py`, 2026.12.18. 추가)

| 시험 | 확인 내용 | 입력과 기대값 | 근거 |
|---|---|---|---|
| `test_validate_rejects` (추가 9건) | 근거 누락·번호 규칙 위반 | 출처 없음, Category 없음, 변환 계수 없는 환경(SF), 사유 없는 보정, NSWC 입력 없음, 조립체에 I, 숫자 조립체 X01, 부품에 O, 부품 A0 → 모두 오류 | 설계서 4.2.1·4.2.2절 |
| `test_lcn_numbering_accepts_letter_parts` | 허용 번호 | PZZ, PAB00, PAB99, PABA1, PABZ9 통과 | 설계서 4.2.1절 |
| `test_environment_and_quality_conversion` | 환경·품질 변환 | λ₀ 10, GB → GF: MTBF × 0.5 → λ 20. GM → GF → λ 4. Military → Commercial(× 0.3) → λ 33.3. 같은 환경이면 계수 1, 근거에 338B 문구 없음. Category Bearing, Subcategory Roller | MIL-HDBK-338B 표 10.3-2·10.3-3 |
| `test_nswc_bearing_hand_calc` | NSWC-11 베어링 식 | 롤러, 100 rpm, LA/LS 0.5, 신뢰도 90 %, 중간 충격, 보통 오염, 80 mm → λ = 10⁶/L10 × 1.3 × 1.8 (L10 = 10⁶/6 000 × 2^3.3). 계수 순서 λBE,B·CR·Cν·CCW·Ct·CSF·CC. 신뢰도 50 %면 0.29배 | NSWC-11 7장 식 7-2·7-4, 표 7-2~7-4 |
| `test_plausibility_check` | 현실성 점검 | 나사 MTBF 10 h → 검토 필요. 일반 부품 2 000 h → 검토 필요, 마모 사유 있으면 마모 부품. 100 000 h → 정상 | 설계서 4.2.2절, 사용자 지시 |
| `test_press_line_evidence` | 프레스 라인 설정 | 출처 NPRD·EPRD·NSWC-11 모두 쓰임. 모든 부품에 근거·점검 있음. 자료 환경이 다른 부품은 모두 계수가 붙음 | 설계서 4.2.2절 |
| `test_tool_without_size_rejected` (3건) | 공구 규격 누락 | 규격 없는 토크 렌치·하이트 게이지·천장 크레인 → 오류 | 설계서 4.3절, 사용자 지시 |
| `test_tool_with_size_accepted` | 공구 규격 통과 | 토크 렌치 20~100 N·m 3/8 in 각 드라이브 소켓 17 mm, 소모품(탈지 세척제) 통과 | 설계서 4.3절 |

- 기존 시험의 LCN 번호를 새 규칙으로 바꿨다(X01 → XAA, X0101 → XAA01).
- 최근 결과: 2026.12.18. `python -m pytest -q` → 114 passed. `failure_event.csv`는 바뀌지 않았다(해시 비교).

### 2.18 출처 하나만, 분석 범위, 공구 대장 (`tests/test_lcn.py`, `tests/test_task.py`, 2026.12.18. 추가)

| 시험 | 확인 내용 | 입력과 기대값 | 근거 |
|---|---|---|---|
| `test_validate_rejects` (추가 2건, 1건 변경) | 출처 섞기 금지 | 보정 계수(factor) 넣음, NPRD 부품에 NSWC 입력, NSWC 부품에 자료집 값 → 모두 오류 | 설계서 4.2.2절, 사용자 지시 |
| `test_ram_maint_flags_inherit` | 분석 범위 물려받기, 하부 조립체 | 조립 maint true → 하부 조립 false → 그 아래 부품 false(물려받음). ram false 부품. 4단계 LCN XAA0101 레벨 4 | 설계서 4.2.3절, GEIA-STD-0007-B XB |
| `test_nswc_part_has_no_category` | NSWC 부품 표시 | Category 빈칸, λ = 입력 고정값 | 설계서 4.2.2절 |
| `test_tool_without_size_rejected` (3건, 바꿈) | 대장 규격 누락 | 규격 없는 토크 렌치, 숫자 없는 하이트 게이지, 숫자 없는 천장 크레인 → 오류 | 설계서 4.3.1절 |
| `test_tool_ledger_and_task_link` | 대장과 작업 연결 | 품번 TL-1101 × 1, MT-1701 × 0.5 → task_tool 2행. 없는 품번 → 오류. 공구 LCN에 I → 오류 | 설계서 4.3.1절, GEIA-STD-0007-B EA·CG |
| `test_task_on_non_maint_item_rejected` | 정비 대상 아닌 품목의 작업 | maint false 부품에 작업 → 오류 | 설계서 4.2.3절 |

- `test_rollup_hand_calc`의 보정 계수를 빼고 기준값을 20으로 바꿨다(결과 같음).
- 최근 결과: 2026.12.18. `python -m pytest -q` → 119 passed. `failure_event.csv` 변화 없음

## 3. 아직 시험하지 않은 것

| 항목 | 이유 | 계획 |
|---|---|---|
| 일반 기하 방법의 비정규 분포 (`method="johnsonsu"` 등) | 매뉴얼 예제값을 아직 옮기지 않음 | 4단계에서 매뉴얼 예제로 시험 |
| 공정 능력 값을 AIAG-VDA SPC 매뉴얼 예제와 비교 | 같음 | 4단계 |
| 정비도 예측을 MIL-HDBK-470A 예제(표 값)와 비교 | 예제 표 추출 필요 | 2단계 |
| 화면 모양(겹침·정렬) | AppTest는 그림을 보지 않음 | 화면을 바꿀 때 2.10 수동 확인과 캡처 이미지로 본다 |
| 폐루프 재계산(지식 카드 → O·D·AP·MTTR 갱신) | `core/loop.py` 미작성 | 5단계 |
| 고장 기록의 수행 작업과 예측 작업 시간 비교 | 고장 기록에 Task Code 미연결 | RAM 화면 단계 |

## 4. 시험을 추가할 때

1. 기대값을 먼저 손 계산이나 규격 표로 정하고, 어디서 왔는지 이 문서 2장 표의 "근거" 칸에 적는다.
2. `tests/` 파일에 `test_`로 시작하는 함수를 만든다.
3. `python -m pytest`로 전체를 돌려 통과를 확인한다.
4. 이 문서 맨 위 "최근 결과"와 2장 표를 갱신한다.
