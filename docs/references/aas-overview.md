# 국제표준 AAS와 시스템 연계 방안

- 작성일: 2026.12.16.
- 근거 자료
  - KAMP(인공지능 제조 플랫폼) 「제조데이터 표준 참조모델」 페이지 (www.kamp-ai.kr/dataRefer)
  - 한국생산기술연구원 「피더 가이던스」 V0.9.6과 `01_NC_Roll_Feeder_V0.9.8.aasx`
  - GitHub `kosmo-AAS/kasmo-AAS_Pubilc`의 `2025_KPC_Public` 폴더 (AASX 60개 내려받음)
  - IEC·IDTA 공개 목록 (웹 검색, 2026.12.16. 기준)
- 자료 위치: `resources/AAS/2025_KPC_Public/` (기관별·장비별 폴더)

---

## 1. AAS란

**자산 관리 셸(AAS, Asset Administration Shell)**은 설비·부품·소프트웨어 같은 물리 자산을 표준 형식의 디지털 정보로 표현하는 구조다. 독일 Industrie 4.0에서 나온 개념으로, "디지털 트윈의 표준 껍데기"라고 볼 수 있다.

- 목적 (IEC 63278-1): 둘 이상의 소프트웨어가 정보를 주고받고, 받은 정보를 믿을 수 있고 안전하게 함께 쓰게 한다.
- 핵심 아이디어: 회사·시스템마다 제각각인 설비 데이터 이름과 구조를 하나로 맞춘다. 그러면 다른 회사·시스템과 데이터를 주고받을 때 구조를 새로 설계할 필요가 없다.

### 1.1 구성 요소

```
AAS (자산 하나에 하나)
 └─ Submodel (주제별 데이터 묶음: 명판, 기술 사양, 운영 데이터 …)
     └─ SubmodelElementCollection / List (비슷한 항목 묶음)
         └─ Property (값 하나: 온도, 시리얼 번호 …)
```

| 요소 | 뜻 |
|---|---|
| Submodel | 자산의 한 측면을 표현하는 데이터 묶음. 필수 서브모델은 정해져 있지 않다 |
| Property | 자산 특성값 하나. 반드시 의미(semantic) 식별자를 가진다 |
| Semantic ID | 항목의 뜻을 전 세계에서 하나로 정하는 식별자. ECLASS·IEC CDD에 등록된 IRDI를 쓰거나, 없으면 URI로 직접 정의한다 |
| Concept Description | 항목의 정의·단위·형식을 담은 사전 항목 |
| AASX | AAS를 파일 하나로 묶은 패키지 형식 (압축 파일 안에 XML·JSON과 첨부 파일) |
| assetKind | Type(장비 유형 견본) 또는 Instance(실제 설비 한 대) |

### 1.2 표준 현황

| 문서 | 내용 | 상태 |
|---|---|---|
| IEC 63278-1 | AAS 구조 (Part 1) | 1판 2023.12. 발행, EN IEC 63278-1:2024로 유럽 채택 |
| IDTA-01001 Part 1 | 메타모델 | 3.1 (2025.05.), 3.1.1 보완판, 3.2 (2026.07.) |
| IDTA-01002 Part 2 | API (REST 인터페이스) | 3.1, 3.1.1, 3.2 |
| IDTA-01003-a Part 3a | 데이터 명세 (IEC 61360) | 3.1.1 |
| IDTA-01005 Part 5 | AASX 패키지 형식 | 3.1, 3.2 |
| IDTA 02xxx | 서브모델 템플릿 (분야별 표준 서브모델) | 템플릿마다 따로 발행 |

- IEC 63278의 Part 1 다음 파트, 국내 KS 부합화 여부는 **확인 필요**.
- KAMP 참조모델은 AAS 3.0 메타모델(`https://admin-shell.io/aas/3/0`)로 작성되어 있다.

### 1.3 이 시스템과 관련 있는 IDTA 서브모델 템플릿

| 번호 | 이름 | 내용 | 시스템 연계 |
|---|---|---|---|
| IDTA 02013 | Reliability | 장치의 신뢰성 특성 (VDMA 66413 기반). 항목: MTTF, MTBF(단위 년), B10(10 % 고장까지 평균 사이클 수), 운전 조건. **MTTR·가용도 항목은 없다** | **RAM 결과 출력** (MTBF·MTTF만) |
| IDTA 02018 | Maintenance Instructions | 정비 지시와 정비 주기 | **지식 카드 → 형식지 출력** |
| IDTA 02048 | Predictive Maintenance | 잔여 수명(RUL) 예측 메타데이터. 1.0 (2025.06.11.) | 신뢰도 재계산 결과 출력 |
| IDTA 02008 | Time Series Data | 시계열 데이터의 의미 정의 | SPC 측정 데이터 연결 |
| IDTA 02019 | Plant Asset Management | 정비·교체 결정 지원 (2024.11.) | 정비 결정 근거 |
| IDTA 02014 | Functional Safety | 기능 안전 정보 | FMECA 안전 관련 고장 모드 |
| — | Digital Nameplate, Technical Data, Handover Documentation(VDI 2770), Hierarchical Structures | 명판, 사양, 인수 문서, 구성품 계층 | 장비 마스터, 구조 분석 |

> 원문 PDF는 `resources/AAS/specs/`에 받아 두었다(4장). 02013은 항목을 확인했고, 나머지 템플릿은 구현 단계에서 세부 항목을 확인한다.

---

## 2. KAMP 제조데이터 표준 참조모델

### 2.1 무엇인가

KAMP가 국내 제조 설비 종류별로 미리 만든 **AAS 견본(Type)**이다. 회사는 견본을 내려받아 자기 설비 값만 채우면 된다. 장비마다 AASX 파일과 사용 가이드(docx)가 짝으로 있다.

활용 순서: 검색(보유 설비명으로 참조모델·가이던스 찾기) → 입력(예시 값을 우리 설비 값으로 바꾸기) → 활용(완성한 AAS를 보관하거나 스마트공장 솔루션과 연동)

### 2.2 내려받은 자료 (`2025_KPC_Public`)

| 작성 기관 | 장비 수 | 예 |
|---|---|---|
| INTERX | 35 | 방전가공기, 프레스, 절단기, 용접 로봇, 컨베이어, 질화로·침탄로·템퍼링로·용체화로·균질화로, 도금조 |
| KPC | 10 | 코팅기, 래핑기, AMR, 크레인, 핫러너, 전조기 |
| 한국생산기술연구원 | 15 | 기계식 프레스, 언코일러, 레벨러, 피더, 건조기, 소결로, 다이캐스팅, 사상기 |

- AASX 60개(약 15 MB)만 받았다. 장비별 가이드 docx 60개(약 630 MB)는 받지 않았다. 피더 가이던스만 사용자 제공본을 복사해 두었다.
- 사용자가 준 피더 AASX는 저장소 파일과 해시값이 같다.

### 2.3 60개 모델 분석 결과

**서브모델 사용 빈도 (60개 가운데)**

| 서브모델 | 개수 | 서브모델 | 개수 |
|---|---|---|---|
| TechnicalData | 60 | Nameplate / DigitalNameplate | 45 / 15 |
| Identification | 60 | CarbonFootprint | 45 |
| AIModelNameplate | 54 | DataSource (OPC UA, MQTT, Modbus, ERP·MES 연결) | 45 |
| PredictiveMaintenance | 54 | AssetInterfacesMappingConfiguration | 41 |
| AssetInterfacesDescription | 51 | HierarchicalStructures | 14 |
| OperationalData / OperationData | 50 / 10 | 장비별 안전 서브모델 (Press·Uncoiler·Leveller·Feeder) | 각 1 |
| HandoverDocumentation / Documentation | 47 / 15 | 공정 능력 서브모델 (Heating·Washing·Plasma) | 각 1 |

**RAM·SPC와 관련 있는 항목**

| 항목 | 있는 모델 수 | 내용 |
|---|---|---|
| AlarmCode | 44 | 알람 코드·내용 |
| MaintenanceHistory | 37 | 정비 날짜, 정비 유형, 작업 코드·내용, 요청 번호, 계획일 |
| AccumulationOperationTime / TotalOperationTime | 32 / 7 | 누적 가동 시간 |
| DesignLife | 5 | 설계 수명 |
| RemainingUsefulLifePrediction | 54 | RUL 값, 신뢰 구간, 경계 조건(평균·표준편차·왜도), 사전 경보, 정비 필요 여부 |
| 온도·전류·진동·압력 | 수백 개 항목 | 장비 상태 특성 (SPC 관리 특성 후보) |
| *ProcessCapability (3개 모델) | 3 | 온도 균일도, 응답 시간, 안정성 등 (Cp·Cpk 같은 통계 지수는 아님) |

**없는 항목 (= 이 시스템이 채울 자리)**

- MTBF, MTTR, 가용도 같은 **RAM 지표**
- 정비 이력의 **수리 소요 시간과 그 내역**(진단·접근·교체·조정·시험)
- 알람·정비 이력과 **고장 모드의 연결**
- FMEA(S·O·D, AP), 치명도 같은 **위험 분석 결과**
- Pmk·Ppk·Cpk 같은 **통계적 공정 능력 지수**

### 2.4 피더 모델 예 (한국생산기술연구원, NC 롤 피더)

| 서브모델 | 주요 내용 |
|---|---|
| DigitalNameplate | 제조사, 모델, 시리얼 번호, 제조 연도, 버전 |
| TechnicalData | 최대·최소 판 폭·두께, 최대 이송 길이·속도, 이송 정밀도, 무게 |
| OperationalData | MaintenanceAlarm(비상 정지, 신호등, 기계 정지), OperationControl(운전 모드, 속도 설정, 이송 길이), MachineStatus(누적 이송 횟수, 준비 상태, 사이클 타임, 현재 속도) |
| HierarchicalStructures | 피더 → 서보 모터, 이송 롤 세트 |
| MachineFeederSafety | 광 커튼, 비상 정지, 클램프 센서 상태, 안전 속도 제한, LOTO 상태 |
| HandoverDocumentation | VDI 2770 문서 목록 |
| CAD | 기계 CAD 파일 |

- 값은 모두 비어 있다 (Type 견본, 속성 112개 가운데 값 0개).
- 가이던스는 언코일러 → 레벨러 → 피더 → 기계식 프레스로 이어지는 **프레스 라인** 활용 시나리오를 설명한다(설비 도입, 생산·품질 관리, 예측 보전, 안전 통합 감시, 에너지, 생애 주기 이력).
- 가이던스 4장 유의 사항: ECLASS·CDD에 맞는 의미 정의가 없으면 직접 URI로 정의해 쓴다. 단위나 형식이 다르면 기존 정의를 쓰지 않고 새로 정의한다.

---

## 3. 시스템 연계 방안

### 3.1 기본 구상: AAS로 받고, 분석하고, AAS로 돌려준다

```mermaid
flowchart LR
    subgraph IN[AAS 입력]
        N[Nameplate·Identification<br/>장비 식별]
        T[TechnicalData<br/>사양]
        H[HierarchicalStructures<br/>구성품 트리]
        O[OperationalData·DataSource<br/>상태값, 수집 경로]
        M[MaintenanceHistory·AlarmCode<br/>OperationTime]
        D[HandoverDocumentation<br/>문서]
    end
    subgraph SYS[통합 분석 시스템]
        E[장비 마스터]
        F[FMECA 구조·기능 분석]
        S[SPC 관리 특성]
        R[RAM 계산]
        K[지식 카드]
    end
    subgraph OUT[AAS 출력]
        RE[Reliability<br/>IDTA 02013]
        MI[MaintenanceInstructions<br/>IDTA 02018]
        PM[PredictiveMaintenance<br/>IDTA 02048]
        RA[자체 정의 서브모델<br/>RiskAnalysis·ProcessCapability]
    end
    N --> E
    T --> E
    H --> F
    O --> S
    M --> R
    D --> K
    R --> RE
    R --> PM
    K --> MI
    F --> RA
    S --> RA
```

### 3.2 입력 연계 (AAS → 시스템)

| AAS 서브모델·항목 | 시스템에서 쓰는 곳 | 효과 |
|---|---|---|
| Identification, Nameplate | EQUIPMENT 식별 번호, 이름, 제조 정보 | 장비 마스터를 손으로 만들 필요 없음 |
| TechnicalData | 장비 사양, 공정 능력 비교 기준 (예: 이송 정밀도) | 규격 한계(USL·LSL) 설정 근거 |
| HierarchicalStructures | FMECA 품목 계층, AIAG-VDA 2단계 **구조 분석** | 구조 분석의 출발점을 표준 데이터로 확보 |
| OperationalData의 온도·진동·전류 등 | SPC **장비 상태 특성** 후보 목록 | 관리 특성 선정 시간 단축 |
| DataSource (OPC UA 노드, MQTT 토픽) | 측정값 수집 경로 정의 | 실시간 SPC 연결 경로 |
| AlarmCode, MaintenanceAlarm | FAILURE_EVENT 후보 (알람 → 고장 모드 대응표 필요) | 고장 사건 자동 수집 |
| MaintenanceHistory | REPAIR_EVENT (정비 유형으로 예방·사후 구분) | MTBM, 정비 이력 |
| AccumulationOperationTime | 누적 운용 시간 T | 베이지안 MTBF 재계산의 분모 |
| DesignLife, PredictiveMaintenance | 사전 분포·비교 기준 | 설계값과 현장값 비교 |
| 안전 서브모델 (광 커튼, 비상 정지, LOTO) | FMECA 안전 관련 고장 모드, 검출 수단 | MIL-STD-882E 위험 행렬과 연결 |
| HandoverDocumentation | 매뉴얼·회로도 참조 | 지식 카드의 근거 문서 |

### 3.3 출력 연계 (시스템 → AAS)

| 시스템 결과 | AAS 출력 위치 | 비고 |
|---|---|---|
| MTBF, MTTF, B10 | IDTA 02013 Reliability | 원문 확인함. MTBF 단위가 년이므로 시간 단위 값을 바꿔 넣는다 |
| 가동·정지·준비 시간, 양품·불량 수량 | IDTA 02066 PVM (ISO 22400-2) | ISO 22400 가용률·OEE 계산 가능 |
| MTTR, MDT, MTBM, Ai, Aa, Ao, 8 760시간 가동 시간 | 자체 정의 `RAMIndicators` (최소 범위) | IDTA에 해당 항목이 없음. 의미 ID는 ISO 22400-2 온톨로지 IRI 우선 ([ram-availability-standards.md](ram-availability-standards.md)) |
| 지식 카드(표준화 완료) | IDTA 02018 Maintenance Instructions, HandoverDocumentation 문서 | 형식지를 표준 형식으로 배포 |
| 와이블·베이지안 기반 잔여 수명 | IDTA 02048 Predictive Maintenance | 경계 조건 형식이 이미 있다 |
| FMECA 치명도, P-FMEA S·O·D·AP | 자체 정의 서브모델 `RiskAnalysis` | 표준 템플릿 없음. 가이던스 4장 규칙대로 URI로 의미 정의 |
| Pm·Pmk, Pp·Ppk, Cp·Cpk | 자체 정의 서브모델 `ProcessCapabilityIndex` | 기존 *ProcessCapability 서브모델은 통계 지수가 아니므로 별도 정의 |
| MTTR 요소별 수리 기록 | MaintenanceHistory 확장 항목 | 진단·접근·교체·조정·시험 시간 추가 |

### 3.4 범용화와의 관계

AAS는 특정 산업이나 회사에 매이지 않는 국제 표준이다. 이 시스템의 목표(모든 제조 공정 공통)와 잘 맞는다.

- **입력이 범용**: 어떤 설비든 AAS만 있으면 장비 마스터와 관리 특성 후보가 자동으로 생긴다. KAMP 60종 참조모델이 바로 시험 데이터가 된다.
- **방법이 범용**: AIAG-VDA(자동차)와 MIL(신뢰성 공학)의 방법을 산업 중립으로 쓴다.
- **출력이 범용**: 결과를 AAS로 돌려주면 다른 회사·시스템도 구조를 새로 설계하지 않고 받아 쓴다.

포트폴리오 메시지: "AIAG-VDA 품질 방법론 + 신뢰성 공학 + 국제표준 AAS 데이터 = 어느 공정에나 꽂아 쓰는 품질·신뢰성 통합 관리 시스템"

### 3.5 구현 고려 사항

- Python 라이브러리: Eclipse BaSyx Python SDK(`basyx-python-sdk`)로 AASX를 읽고 쓴다. Python 3.15 지원 여부 **확인 필요**.
- 자체 정의 의미 식별자: 예) `https://<도메인>/ids/sm/RiskAnalysis/1/0`. 도메인은 프로젝트 저장소 주소로 정한다.
- 보안: DataSource 서브모델에는 Password 항목이 있다. 시스템은 AAS를 내보낼 때 접속 정보·비밀번호를 비우고 내보낸다.
- 참조모델은 Type 견본이라 값이 비어 있다. 시연에는 견본 구조에 가상 값을 채운 Instance를 만들어 쓴다.

---

## 4. 보유 명세 문서 (`resources/AAS/specs/`)

| 파일 | 문서 | 판 | 쪽수 | 비고 |
|---|---|---|---|---|
| `IEC-63278-1-2023.pdf` | IEC 63278-1 AAS 구조 | 1판 2023 | 14 | 정식판 **미리보기 샘플** (iTeh) |
| `IEC-63278-1-2022.pdf` | prEN IEC 63278-1 (위원회 투표안 CDV 65/925/CDV) | 2022 | 15 | 초안 미리보기 (사용자 제공) |
| `IDTA-01001-3-0.pdf` | Part 1 메타모델 | 3.0 (2023.04.) | 215 | **KAMP 참조모델이 쓰는 판** (사용자 제공) |
| `IDTA-01001-3-1-1_…Part1_Metamodel.pdf` | Part 1 메타모델 | 3.1.1 | 265 | |
| `IDTA-01001-3-2_…Part1_Metamodel.pdf` | Part 1 메타모델 | 3.2 | 290 | 최신 |
| `IDTA-01002-3-1-1_…Part2_API.pdf` | Part 2 API | 3.1.1 | 234 | |
| `IDTA-01002-3-2_…Part2_API.pdf` | Part 2 API | 3.2 | 329 | 최신 |
| `IDTA-01003-a-3-1-1_…Part3a_DataSpecification.pdf` | Part 3a 데이터 명세 (IEC 61360) | 3.1.1 | 76 | |
| `IDTA_01005-25-01_…Part5_AASXPackageFileFormat.pdf` | Part 5 AASX 패키지 | 3.1 | 26 | |
| `IDTA-01005-3-2_…Part5_PackageFileFormat.pdf` | Part 5 AASX 패키지 | 3.2 | 25 | 최신 |
| `IDTA-02013-1-0_Submodel_Reliability.pdf` | Reliability | 1.0 | 15 | |
| `IDTA-02018-1-0_Submodel_MaintenanceInstructions.pdf` | Maintenance Instructions | 1.0 | 37 | |
| `IDTA-02048_Submodel_PredictiveMaintenance.pdf` | Predictive Maintenance | 1.0 | 25 | |
| `IDTA-02008-1-1_Submodel_TimeSeriesData.pdf` | Time Series Data | 1.1 | 39 | |
| `IDTA-02019-1-0_Submodel_PlantAssetManagement.pdf` | Plant Asset Management | 1.0 | 25 | |
| `IDTA-02014-1-0_Submodel_FunctionalSafety.pdf` | Functional Safety | 1.0 | 21 | |
| `templates/IDTA 02066_Submodel_PVM.pdf` (+ 템플릿 JSON) | Process Variables for Manufacturing KPIs | 1.0 | | ISO 22400-2 시간 요소 |
| `templates/IDTA 02067_Submodel_ProductionCalendar.pdf` (+ 템플릿 JSON) | Production Calendar | 1.0 | | 계획 가동 시간 기준 |
| `templates/IDTA 02010-1-0_Submodel_ServiceRequestNotification.pdf` (+ AASX) | Service Request Notification | 1.0 | | 고장 접수 형식 후보 |
| `templates/IDTA 02049_Submodel_QualityControlForMachining.pdf` | Quality Control for Machining | 1.0 | | CNC 시연 참고 |
| `templates/ISO22400-2_ontology_hsu-aut.owl` | ISO 22400-2 KPI 온톨로지 (02066 의미 ID 출처) | | | MIT 라이선스 |

- IEC 63278-1 정식판 전문은 유료라 구하지 못했다. 구조 정의는 IDTA Part 1이 같은 내용을 더 자세히 담고 있어 개발에는 지장이 없다.
- 구현은 KAMP 참조모델과 같은 **메타모델 3.0**을 기준으로 하고, 3.1·3.2 변경점은 필요할 때 확인한다.

## 5. 시연용 예제 공정 후보 (AAS 자료 기준)

| 후보 | 구성 장비 (보유 AASX) | 장점 |
|---|---|---|
| **프레스 라인** | 언코일러, 레벨러, 피더, 기계식 프레스 (한국생산기술연구원) | 가이던스가 라인 단위 시나리오를 이미 설명한다. 장비별 안전 서브모델이 있어 FMECA 안전 분석과 잘 맞는다. 직렬 RBD 예제로 알맞다 |
| **열처리 라인** | 침탄로, 질화로, 템퍼링로, 용체화로, 균질화로 (INTERX) | AX-PBL 열처리 과제 경험과 기준서를 그대로 이어 쓸 수 있다 |
| 용접 셀 | 아크 용접 로봇, 이산화탄소 용접기, 마찰교반 용접기 (INTERX) | IEC 60974-4를 예방 정비 근거로 쓸 수 있다 |
