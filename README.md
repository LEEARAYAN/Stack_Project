# RAM·FMECA·P-FMEA·SPC 통합 폐루프 공정 관리 시스템

> "방산에서 익힌 RAM·PSA 업무를 SPC와 조합하면 더 좋은 결과물이 나오지 않을까?"

방산 체계 지원 분석(PSA)에서 쓰는 RAM·FMECA 방법과, 자동차 산업의 공정 품질 방법(AIAG-VDA P-FMEA·SPC)을 합친다. 장비 신뢰성(RAM·FMECA)과 공정 품질(P-FMEA·SPC)을 한 데이터 모델에 묶고, 결과가 서로를 다시 계산하게 하는 폐루프 시스템이다. 숙련자의 암묵지를 형식지로 바꿨을 때 MTTR·가용도·공정 능력이 얼마나 달라지는지 수치로 보이는 것이 목표다. 특정 산업 전용이 아니라 모든 제조 공정에 공통으로 쓰도록 설계했고, 시연은 프레스 라인(언코일러 → 레벨러 → NC 롤 피더 → 기계식 프레스 → 금형)으로 한다.

**소개 페이지: https://leearayan.github.io/Stack_Project/**

**이 저장소는 시스템이 어떻게 구성되는지, 어떻게 만들어지고 있는지를 보여 주는 용도다.** 데이터는 들어 있지 않다(아래 "데이터"). 개발 중이며 기록을 계속 갱신한다.

---

## 화면

**SPC · 공정 능력** (구현, 2026.12.17.) — KAMP 프레스 공개 데이터 64 359타(시연 입력)

![SPC · 공정 능력](docs/mockups/spc/impl-spc.png)

**RAM · 조립체 / 신뢰도 할당** (시안, 2026.12.18.) — 가상 장비 구성표와 정비 작업

| 조립체 · 정비 작업 | 신뢰도 할당 근거 |
|---|---|
| ![RAM 시안 B](docs/mockups/ram/ram-B.png) | ![RAM 시안 C](docs/mockups/ram/ram-C.png) |

- 화면 기준: FHD 1 920 × 1 080, 회색 톤만 사용, 글자는 명사형, 화면 이동은 아이콘 단추([ui-design.md](docs/ui-design.md))
- 새 화면은 구현 전에 이미지 시안부터 만든다. 시안과 고른 이유: [docs/mockups/](docs/mockups/)

---

## 구성

### 폐루프 흐름

```mermaid
flowchart LR
    A[공정 정의] --> B[RAM 기준선<br/>MTBF·MTTR·가용도]
    A --> C[FMECA<br/>치명도 Cm·Cr]
    A --> D[P-FMEA<br/>S·O·D, AP]
    D -->|암묵지 후보| E[지식 관리]
    D --> F[SPC<br/>관리도, Rule 1~5]
    F -->|이탈| G[OCAP · RCA]
    G --> E
    E -->|진단·조정 시간 단축| H[MTTR 재계산]
    F -->|열화 사건| I[MTBF 재계산]
    H --> J[가용도 재계산]
    I --> J
    J -->|고장률 갱신| C
    E -->|O·D 재평가| D
    F --> K[공정 능력<br/>Pmk·Ppk·Cpk]
```

자세한 설명: [설계서 2장](docs/system-design.md)

### 계산 모듈 (`core/`)

| 모듈 | 하는 일 | 근거 |
|---|---|---|
| `ram.py` | 가용도(Ai·A·Aa·Ao), 직렬·병렬·k-out-of-n, 8 760시간 몬테카를로 | MIL-HDBK-470A, IEC 61703 |
| `maintainability.py` | 수리 시간 요소 분해, 로그정규 적합, 형식지화 전후 비교 | MIL-HDBK-470A 4.4 |
| `bayes.py` | 감마 사전·사후 고장률 갱신, 중도 절단 와이블 최우추정 | 설계서 3.6 |
| `lcn.py` | 장비 구성표(LCN), 부품 고장률 근거(NPRD·EPRD·NSWC-11), 사전 MTBF | MIL-HDBK-338B, NSWC-11 |
| `task.py` | 정비 작업(Task Code), 작업 빈도, 장비·조립체 MTTR, 공구 대장 | MIL-STD-1388-2B, GEIA-STD-0007-B |
| `fmeca.py` | 치명도 수 Cm·Cr, 위험 등급 | MIL-STD-1629A, MIL-STD-882E |
| `pfmea.py` | AP 조회표, 특성 등급, AIAG-VDA 34열 양식 | AIAG-VDA FMEA 핸드북 |
| `spc.py` | X̄-R·I-MR·p 관리도, Rule 1~5, EWMA·CUSUM | AIAG-VDA SPC 매뉴얼 |
| `capability.py` | Pm·Pmk, Pp·Ppk, Cp·Cpk, Cw·Cwk, 정규성, 분해능 | AIAG-VDA SPC 매뉴얼 7~9장 |

핵심 자동화(이상 판정, 우선순위, 신뢰도 갱신)에는 AI를 쓰지 않고, 규격이 정한 규칙과 통계로만 처리한다.

### 폴더

```
core/       계산 모듈
config/     산업 프로파일, 공정 정의, 장비 구성표·정비 작업·공구 대장, 가상 데이터 설정 (YAML)
scripts/    build_dataset.py: 원천 + 가상 데이터 → 통합 CSV 데이터셋
app/        Streamlit 화면
tests/      계산식·데이터셋·화면 시험 (119개)
docs/       설계서, 규격 정리, 개발 기록, 대화 기록, 시안
```

---

## 만드는 과정

### 진행 현황 (2026.12.19.)

| 단계 | 내용 | 상태 |
|---|---|---|
| 1 | 데이터 모델, 통합 데이터셋, 계산 모듈 | 완료 |
| 2 | RAM·정비도: 장비 구성표, 부품 고장률 근거, 정비 작업, MTTR | 계산 완료, 화면 시안 단계 |
| 3 | SPC·공정 능력 | 화면 구현 완료 |
| 4 | FMECA·P-FMEA | 계산·양식 완료, 화면 없음 |
| 5 | 지식 관리·OCAP·폐루프 재계산 | 예정 |
| 6 | 통합 대시보드, AAS 출력 | 예정 |

### 개발 방식

Claude Code(Anthropic의 AI 코딩 도구)와 함께 만든다. 무엇을 왜 만들지는 본인이 정하고, 구현은 Claude Code가 맡는다.

| 본인 | Claude Code |
|---|---|
| 출발 질문과 방향, 방법론 선택 | 코드 작성 |
| 규격 해석과 적용 범위 판단 | 시험 작성과 실행 |
| 설계 결정(데이터 모델, LCN 번호 규칙, CA·AP 구분 등) | 문서 정리(설계서, 개발·대화 기록) |
| 화면 기준과 시안 선택 | 화면 구현 |
| 결과 검토와 수정 지시 | 규격 원문 조사·요약 |

- 판단과 지시는 [대화 기록](docs/chat-log/)에 날짜별로 남아 있다. 기록 문서의 "사용자 지시", "사용자 결정"이 본인의 판단이다.
- 작업 규칙은 루트의 [`CLAUDE.md`](CLAUDE.md)에 있다(문서 기록, 화면 기준, 한국어 작성 기준, 자료 취급).

### 기록 문서

| 문서 | 내용 |
|---|---|
| [설계서](docs/system-design.md) | 목적, 폐루프, 계산식, 데이터 모델, 규격 대응표. 맨 위 개정 이력에 판마다 바뀐 내용 |
| [개발 기록](docs/dev-log.md) | 작업 단위마다 한 일, 부딪힌 문제와 해결, 확인 방법 |
| [대화 기록](docs/chat-log/) | 날짜별 요청, 결정, 바뀐 내용 |
| [시험 계획](docs/test-plan.md) | 시험 항목, 기대값을 정한 근거, 최근 결과 |
| [남은 결정](docs/open-decisions.md) | 정하지 않은 일과 추천 |
| [인수인계](docs/handoff.md) | 지금 상태 · 남은 일 (2026.12.19.) |
| [데이터 전략](docs/data-strategy.md) | 실데이터와 가상 데이터의 범위 |
| [규격 정리](docs/references/) | 규격별 요약과 이 프로젝트에서 쓰는 조항 |

---

## 시험 데이터

**이 프로젝트의 본질은 프로그램 설계다.** 데이터는 설계가 제대로 돌아가는지 확인하는 시험 입력일 뿐이다. 화면과 기록에 나오는 수치(Ppk, MTTR 등)는 계산 흐름을 보여 주는 예시이고, 실제 현장의 성과가 아니다.

- 측정 데이터: KAMP 공개 데이터셋 3종(프레스기, CNC 머신, Ford 엔진 진동)을 시연 입력으로만 쓴다. 출처 표기는 [data/processed/README.md](data/processed/README.md) 4장
- 고장·수리 기록, 장비 구성표, 정비 작업은 실데이터가 없어 가상으로 만들었다. 모든 표에 `source` 열로 구분한다.
- **저장소에는 데이터를 넣지 않는다.** KAMP 데이터의 재배포 조건을 확인하지 않았기 때문이다. `.gitignore`와 커밋 차단 훅(`.githooks/pre-commit`)이 데이터 폴더와 데이터 형식 파일을 막는다. 데이터 사전([data/processed/README.md](data/processed/README.md))만 남긴다.
- 규격 원문(`resources/`)은 저작권 때문에 올리지 않는다.

## 의견 · 아이디어

공정·RAM·SPC 관점의 아이디어나 지적은 [GitHub Issues](https://github.com/LEEARAYAN/Stack_Project/issues/new)로 보내 주면 반영을 검토한다.

<details>
<summary>직접 실행하려면</summary>

1. KAMP(www.kamp-ai.kr)에서 데이터셋을 받아 아래 폴더에 넣는다.

   ```
   data/01. Ford Engine/dataset/      FordA_TRAIN.arff, FordA_TEST.arff
   data/02. CNC Machine/dataset/      CNC 비식별화 원본데이터_1209/ (train.csv, CNC Virtual Data set _v2/experiment_*.csv)
   data/03. Press Machine/dataset/    Press_RawDataSet.xlsx
   ```

2. 설치와 실행 (Python 3.12 이상)

   ```powershell
   python -m pip install -e ".[dev,app]"
   python scripts/build_dataset.py
   python -m pytest
   streamlit run app/Home.py
   ```

- 데이터가 없으면 데이터셋 시험과 화면 시험은 건너뛴다.
- Windows ARM64에서는 Streamlit 1.x가 쓰는 pyarrow를 설치할 수 없다. x64 Python으로 가상 환경을 만든다.
- 저장소를 받은 뒤 `git config core.hooksPath .githooks`로 커밋 차단 훅을 켠다.

</details>
