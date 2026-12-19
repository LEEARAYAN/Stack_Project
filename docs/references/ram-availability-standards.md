# MTTR·가용도 관련 규격 정리

- 작성일: 2026.12.16.
- 목적: 시스템의 MTTR·MTBF·가용도 정의와 계산식을 규격에 근거해 정하고, AAS 출력 형식을 정한다.
- 원칙: **AAS 출력은 IDTA 템플릿을 먼저 쓴다.** IDTA에 없는 항목만 자체 정의하고, 이때도 의미 ID는 공개 규격 어휘를 쓴다(사용자 결정, 2026.12.16.).

---

## 1. 조사한 규격

| 규격 | 보유 | 다루는 내용 | 시스템에서 쓰는 곳 |
|---|---|---|---|
| MIL-HDBK-470A (1997) | 전문 (`resources/MIL SPEC/`) | 2.2.1.1 식 1 고유 가용도 Ai, 2.2.1.2 식 2 운용 가용도 Ao(MTBM·MDT), 4.4.1.6 정비도 예측, 4.4.3 수리 시간 분포(로그정규·정규·지수, 식 7~21), 부록 A 식 A-1(Ao를 MTBF·MTTR로 바꾸는 절차) | **Ai·Ao·MTTR 계산식의 1차 근거** |
| MIL-HDBK-338B (1998) | 전문 (`resources/RAM-specs/`, 이번에 받음) | 5.7.1 가용도 다섯 가지(순간 A(t), 임무 Am, 정상 상태 As, 달성 Aa 식 5.106, 고유 Ai 식 5.107), 5.7.2 마르코프 모델, 10.4.1.2 구간 가용도, 10.7 가용도 배분 | **8 760시간 구간 가용도와 Aa의 근거**, 마르코프 검증 |
| IEC 61703:2016 | 미리보기 19쪽 (목차) | 신뢰성·가용성·정비성 용어의 수학식. 6.1.2 가용도 식, 6.1.8 복구 관련 식, 5.1 가동·정지 시간 구성 | 정의 대조용. 본문은 **확인 필요** |
| IEC 60050-192:2015 | 없음 (IEC Electropedia에서 무료 열람) | 신인성 용어 (MTTR = mean time to restoration 등) | 용어 표기 |
| ISO 22400-2:2014 | 없음. 공개 온톨로지(hsu-aut, MIT 라이선스)로 정의 확인 | 제조 운영 KPI. MTBF, MTTF, MTTR(평균 복구 시간), 가용률 = APT / PBT, OEE = 가용률 × 효율 × 품질률 | **IDTA 02066의 근거. OEE 쪽 가용률** |
| EN 15341:2019+A1:2022, EN 13306:2017 | 없음 | 정비 KPI, 정비 용어 | 참고만 |
| SEMI E10-0422 | 없음 (유료) | 반도체 장비 RAM·가동률 상태 분류 | 참고만 |

못 구한 문서: MIL-HDBK-472(정비도 예측), MIL-STD-471A(정비도 실증). everyspec 주소가 404였다. 470A 4.4.1.6.1.1이 472의 예측 절차를 요약하고 있어 개발에는 지장이 없다.

## 2. IDTA 템플릿 조사 결과

IDTA 공식 저장소(`admin-shell-io/submodel-templates`)의 공개 템플릿 58종을 확인했다.

| 템플릿 | RAM 관련 내용 | 판단 |
|---|---|---|
| **02013 Reliability** | MTTF, MTBF(단위 년), B10, 운전 조건 | MTBF·MTTF 출력에 쓴다 |
| **02066 Process Variables for Manufacturing KPIs (PVM)** | ISO 22400-2 시간 요소: 계획 가동 시간(PBT), 실제 생산 시간(APT), 실제 정지 시간(ADOT), 지연·준비 시간, 양품·불량 수량 등. 의미 ID는 ISO 22400-2 온톨로지 IRI | **가동·정지 시간 출력에 쓴다.** OEE와 ISO 22400 가용률을 계산할 수 있다 |
| **02067 Production Calendar** | 교대·휴무 등 생산 달력 | 계획 가동 시간의 기준(8 760시간 중 계획 시간)에 쓴다 |
| 02010 Service Request Notification | 정비·서비스 요청 통지 | 고장 접수 기록 형식 후보. 세부 항목 **확인 필요** |
| 02049 Quality Control for Machining | 가공 품질 관리 | CNC 시연에서 참고 |
| 02048 Predictive Maintenance | 잔여 수명, 정지 시간 감소 목적 | MTTR·가용도 항목 없음 |
| 02018, 02019, 02008, 02014 | 정비 지침, 설비 관리 사양, 시계열, 기능 안전 | MTTR·가용도 항목 없음 |

**결론**: MTTR, Ai, Ao, Aa를 직접 담는 IDTA 템플릿은 없다. 다만 시간 요소(02066)와 신뢰도(02013)는 IDTA로 낼 수 있어 자체 정의 범위가 작아진다.

## 3. 시스템 정의 (확정안)

### 3.1 지표와 계산식

| 지표 | 식 | 근거 | 비고 |
|---|---|---|---|
| MTBF | 운용 시간 합 / 고장 수 | ISO 22400-2, MIL-HDBK-470A | 데이터가 쌓이면 와이블 추정으로 바꾼다 |
| MACMT (실제 고장 정비 시간 평균) | Σ(λi · Mct,i) / Σλi (예측), 실측은 Mct 평균 | IEC 60050-192-07-22, MIL-HDBK-470A 4.4.1.6, 4.4.3 | 로그정규로 다룬다. Mct = 진단 + 접근 + 교체 + 재조립 + 조정·시험 |
| MTTR (평균 복구 시간) | 고장 발견 전 시간 + 행정 지연 + 물류 지연 + Mct 의 평균 | IEC 60050-192-07-23, ISO 22400-2 | |
| MDT | 고장·예방 정비 정지 시간 전체의 평균 | IEC 60050-192-08-10, MIL-HDBK-470A 2.2.1.2 | |
| MTBM | 운용 시간 합 / (고장 정비 + 예방 정비 횟수) | MIL-HDBK-470A 2.2.1.2 | |
| **Ai** 고유 가용도 | MTBF / (MTBF + MACMT) | 470A 식 1, 338B 식 5.107 | 설계 성능. 지연 제외 |
| **A** 정상 상태 가용도 | MTBF / (MTBF + MTTR) | IEC 61703 6.4 | 고장 정지만, 지연 포함 |
| **Aa** 달성 가용도 | 가동 시간 / 전체 시간 (예방 정비 포함, 지연 제외) | 338B 식 5.106, 10.4.1 | |
| **Ao** 운용 가용도 | MTBM / (MTBM + MDT) | 470A 식 2 | 형식지화 효과(진단 시간·지연 감소)가 가장 잘 보이는 지표 |
| 8 760시간 예상 가동 시간 | Ao × 8 760 h (구간 가용도는 몬테카를로로 분포까지 계산) | 338B 10.4.1.2 | 사용자 처음 요구 |
| ISO 22400 가용률 | APT / PBT | ISO 22400-2 | **Ai·Ao와 다른 지표다.** 계획 가동 시간 대비 실제 생산 시간. OEE의 한 요소 |
| OEE | 가용률 × 효율 × 품질률 | ISO 22400-2 | 선택 표시. 품질률은 프레스 불량 데이터로 계산 |

### 3.2 용어 주의

- **MTTR 뜻이 규격마다 다르다.** MIL-HDBK-470A는 "mean time to repair"(실제 수리 시간), ISO 22400-2·IEC 60050-192는 "mean time to restoration"(복구 시간)을 쓴다.
- **결정 (2026.12.16.): IEC·ISO를 따른다.** 시스템의 MTTR은 평균 복구 시간(192-07-23)이다. MIL의 실제 수리 시간(Mct)은 MACMT(192-07-22)로 부르고, 고유 가용도는 Ai = MTBF / (MTBF + MACMT)로 계산한다. 3.1절 표의 "MTTR" 가운데 470A 식에 쓰인 것은 MACMT로 읽는다.
- IEC도 두 개념을 별도 용어로 나눈다. IEC 61703:2016 목차(미리보기)에서 확인한 용어:

| IEV 번호 | 용어 | 약어 | 이 시스템의 대응 |
|---|---|---|---|
| 192-07-21 | 평균 수리 시간 (mean repair time) | MRT | — |
| 192-07-22 | 평균 실제 고장 정비 시간 (mean active corrective maintenance time) | MACMT | **MTTR (MIL-HDBK-470A의 Mct)** |
| 192-07-23 | 평균 복구 시간 (mean time to restoration) | MTTR | MDT에 가까움 |
| 192-07-26 | 평균 행정 지연 (mean administrative delay) | MAD | MDT 구성 요소 |
| 192-07-27 | 평균 물류 지연 (mean logistic delay) | MLD | MDT 구성 요소 (부품 대기) |
| 192-08-10 | 평균 정지 시간 (mean down time) | MDT | MDT |

- 복구 시간은 고장 시점부터 기능 회복까지 전체 시간이므로 고장 발견 전 시간, 행정 지연, 물류 지연, 실제 수리 시간이 모두 들어간다. 정확한 구성은 IEC 61703 그림 2와 IEC 60050-192 원문으로 확인한다(미리보기에 본문 없음, **확인 필요**).
- 같은 약어 MTTR이 MIL 문헌에서는 실제 수리 시간을, IEC·ISO 문헌에서는 복구 시간을 뜻한다. 화면과 AAS 출력에는 약어만 쓰지 않고 정의를 함께 적는다.
- **"가용도"와 "가용률"을 구분한다.** RAM의 가용도(Ai·Aa·Ao)는 고장·정비 때문에 쓸 수 없는 시간의 비율이고, ISO 22400의 가용률은 계획 시간 대비 생산 시간 비율(준비·대기 손실 포함)이다. 화면에서도 두 이름을 섞지 않는다.

## 4. AAS 출력 배정 (IDTA 우선)

| 출력 값 | 서브모델 | 의미 ID |
|---|---|---|
| MTBF, MTTF, B10 | **IDTA 02013 Reliability** | 02013의 IRDI (MTBF·MTTF는 년 단위로 바꿔 넣음) |
| 계획 가동 시간, 실제 생산 시간, 실제 정지 시간, 준비 시간, 양품·불량 수량 | **IDTA 02066 PVM** | ISO 22400-2 온톨로지 IRI (`http://www.w3id.org/hsu-aut/ISO22400-2#…`) |
| 교대·휴무 (계획 시간 기준) | **IDTA 02067 Production Calendar** | 02067 정의 |
| 정비 지침 (형식지화 결과) | **IDTA 02018 Maintenance Instructions** | 02018 정의 |
| 잔여 수명 등 예측 신호 | **IDTA 02048 Predictive Maintenance** | 02048 정의 |
| MTTR, MDT, MTBM, Ai, Aa, Ao, 8 760시간 가동 시간 | 자체 정의 `RAMIndicators` (최소 범위) | MTTR·MTBF는 ISO 22400-2 온톨로지 IRI(`#MeanTimeToRestoration` 등)를 그대로 쓰고, 나머지는 시스템 URI를 만들고 근거 조항(470A 식 1·2, 338B 식 5.106)을 설명에 적는다 |

## 5. 보유 파일 (이번에 추가)

- `resources/RAM-specs/MIL-HDBK-338B.pdf` (1 046쪽, 공개 문서)
- `resources/RAM-specs/IEC-61703-ed2-preview-vde.pdf` (19쪽, 미리보기)
- `resources/AAS/specs/templates/`: IDTA 02066 PDF와 템플릿 JSON, 02067 PDF와 템플릿 JSON, 02010 PDF와 AASX, 02049 PDF
- `resources/AAS/specs/templates/ISO22400-2_ontology_hsu-aut.owl` (ISO 22400-2 KPI 온톨로지, MIT 라이선스)
