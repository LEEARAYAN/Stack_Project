# 통합 데이터셋 (data/processed)

- 만든 날: 2026.12.16.
- 만드는 방법: `python scripts/build_dataset.py` (같은 시드라 다시 실행해도 결과가 같다)
- 모든 표에 `source` 열이 있다. `kamp` = KAMP 실데이터, `synthetic` = 학습·시연용 가정값
- 파일 목록과 행 수: `manifest.csv`

## 1. 실데이터 (source = kamp)

| 파일 | 행 | 내용 |
|---|---|---|
| `press_measurement.csv` | 64 359 | 프레스 타별 측정값. 장비 `EQ-PRS`(KAMP `Press-01`), 품목 ED5260, 2020.05.04.~2020.05.29. 가운데 18일 |
| `press_daily_quality.csv` | 57 | 일자 × 불량 유형(1 주름, 2 터짐, 3 버)별 불량 수, 그날 생산 수 |
| `cnc_experiment.csv` | 25 | CNC 실험 조건(재질·이송 속도·클램프 압력·공구 상태)과 결과(가공 완료·육안 검사) |
| `cnc_timeseries.csv` | 32 048 | 실험별 X·Y·Z·스핀들 위치·속도·전류·전력 등 48개 변수, 가공 단계 |
| `ford_signal.csv` | 4 921 | 엔진 진동 파형 500점(정규화), 레이블 −1·1, 학습(train)·시험(test) 구분 |

### 정리하면서 고친 내용

- **2020.05.26. 날짜 복원**: 이날 3 135행 가운데 1 634행의 `working time`이 깨져 있었다(시각만 있거나 2138~9988년 같은 엑셀 자동 채우기 값). `idx`가 1로 돌아가는 지점을 하루의 시작으로 보고 블록의 정상 날짜로 채웠다. 고친 행은 `date_repaired = 1`.
- **품질 결과의 `Press-01~55`**: 설비 이름이 아니라 행 번호다(하루 3행 × 19일). 원래 값은 `kamp_row_label`에 남겼다.
- **2020.05.19.**: 품질 결과에는 있지만 측정 데이터가 없다. `produced_qty`를 비워 불량률 계산에서 뺀다.
- `FordA_TRAIN.txt`는 손상되어 `.arff`를 읽었다.

### 주요 열

`press_measurement.csv`: `measurement_id`, `equipment_id`, `kamp_machine`, `item_no`, `production_date`, `day_seq`(일자 안 순번, 원본 idx), `stroke_no`(전체 순번), `press_time_ms`, `pressure_1`, `pressure_2`, `pressure_5`(압력 합계), `date_repaired`

## 2. 분석 기준 (source = synthetic, `config/*.yaml`에서 생성)

| 파일 | 내용 |
|---|---|
| `process.csv`, `process_step.csv` | 프레스 라인과 4단계 (코일 풀기 → 소재 교정 → 소재 이송 → 프레스 성형) |
| `lcn.csv` | 장비 구성표(LCN) 81행: 레벨, 상위 조립, 부품명, 자료집 항목명, 수량, 기준 고장률(시간·횟수), 보정 계수, 누적 수량, 부품·조립 고장률, 비율. 값은 모두 가상. 조립체 설명(`desc`), 할당 보충(`note`), 부품 1개 MTBF(`part_mtbf_h`), 조립체 MTBF(`assy_mtbf_h`), 고장률 할당 사유(`basis`) |
| `equipment.csv` | 장비 5대. 사전 MTBF(`prior_mtbf`) = LCN 부품 고장률 합의 역수. 고장 사건 생성용 MTBF(`true_mtbf`), 와이블 형상 모수, 예방 정비 간격, 연결 AAS 파일 |
| `task.csv` | 정비 작업 32건(LCN + Task Code, 준비 작업 10건 포함). 작업 기능·주기·정비 수준·가동 상태, 연간 빈도, 작업 시간(`met_h`), 공구(`tools`), 주의 사항(`caution`), 예비 절차(`pre_proc`)·차후 절차(`post_proc`, 작업 키 참조), 준비 작업 여부(`support`) |
| `subtask.csv` | 세부 작업 104건. 진단·접근·교체·재조립·조정 시험 시간(분) |
| `task_part.csv` | 작업 투입 부품 10건(작업 키 + 부품 LCN, 수량) |
| `mode_task.csv` | 고장 모드 17개 → 정비 작업 연결 |
| `characteristic.csv` | 관리 특성 4개, 기준 A(데이터 제공 판정 범위)·기준 B(학습용 가정 공차, 평균 ± 3σ), 최초 AP로 정한 특성 등급 |
| `fmeca_mode.csv` | 장비 고장 모드 17개, α·β·심각도 범주, 8 760시간 치명도 수 Cm |
| `pfmea.csv` | P-FMEA 7행(이슈 7건). AIAG-VDA 양식 34열(`issue_no`~`standard_memo`) + 연결 열(`pfmea_id`, `trigger_type`·`trigger_ref`·`first_occurred`·`last_occurred`·`occurrence_days` 발생 근거, `defect_type`, `characteristic`, `prevention_type`, `linked_fmeca`, `rpn_ref`). 고장 모드와 발생 근거는 실제 불량 기록, 나머지는 가정 |

## 3. 가상 데이터 (source = synthetic)

| 파일 | 내용 |
|---|---|
| `failure_event.csv` | 고장 사건. 2020.05.04.부터 8 760시간. 고장 간격 와이블, 고장 모드는 α 비율로 뽑음. `phase` = before / after (형식지화 전후, 2020.11.02. 기준) |
| `repair_event.csv` | 고장마다 복구 시간 요소(로그정규): 고장 발견 전 시간, 행정 지연, 물류 지연, 진단, 접근, 교체, 재조립, 조정·시험. `active_hours`(= MACMT 표본), `restoration_hours`(= MTTR 표본, IEC 60050-192-07-23). `task_lcn`·`task_code` 수행 작업, `pred_met_h` 예측 작업 시간 |
| `pm_event.csv` | 예방 정비 시작 시각과 정지 시간 |
| `knowledge_item.csv` | 지식 카드 14장 (IF·THEN·DO). 장비 11장은 2020.11.02. 표준화, P-FMEA 3장은 검증 단계 |

가정값과 근거는 `config/synthetic.yaml`, `config/press_line_fmea.yaml`에 있다.

## 4. 출처 표기

- 중소벤처기업부, Korea AI Manufacturing Platform(KAMP), 프레스기 AI 데이터셋, KAIST(울산과학기술원, ㈜이피엠솔루션즈), 2020.12.14., www.kamp-ai.kr
- 중소벤처기업부, Korea AI Manufacturing Platform(KAMP), CNC 머신 AI 데이터셋, KAIST(울산과학기술원, ㈜이피엠솔루션즈), 2020.12.14., www.kamp-ai.kr
- 중소벤처기업부, Korea AI Manufacturing Platform(KAMP), Ford 엔진 진동 AI 데이터셋, KAIST(AI 대학원 최재식교수), 2020.12.14., www.kamp-ai.kr
