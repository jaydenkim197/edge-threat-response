# Dataset Source Strategy

<!-- s1-synthetic-20261108:begin -->
## 2026-11-08 — S1 합성 source 사용·평가 완료

사용자 승인에 따라 ATM237장 중 source knife116장/118boxes와 새 Zenodo60장(양성45/제작자 명시 음성15)을 S1 train에 추가했다. 총176장/163knife이며 CC BY-NC4.0 비상업 학술 RAW 개발 실험이다. 기존 Simuletic114/평가75장을 train으로 이동하지 않았고, 실사 M2·val/test·평가 보호를 유지했다.

S1 학습·동일7셋 평가를 완료했다. 합성 Recall은12.7→20.6%로 증가했으나 실제 CCTV는0/31로 개선되지 않았다. 사람 검수 완료·실제 Holding GT·최종 실사 성능으로 승격하지 않는다. 이번 한 구성의 결과로 모든 합성 보강의 효과 부재를 주장하지 않으며 실제 촬영/T1은 계속 필요하다. [S1 대 M1·M2 결과](../reports/evaluation/s1-synthetic-2026-11-08/report.md).
<!-- s1-synthetic-20261108:end -->

<!-- docs-refresh-20261106:begin -->
## 현재 데이터셋 역할 — 2026-11-07

**11/07 사용자 결정:** 제공 라벨의 칼 자료 자동 추출과 코드 검사를 기본으로 하고, 별도 시각 판단은 검수 사이트에 맡긴다([운영 기준](dataset-evaluation-criteria.md)). V3의 7장은 추가 도메인 검수 표본이며 전체 칼 데이터의 사용 가능 수량이 아니다.

| Source | 현재 역할과 사용 범위 |
|---|---|
| SOHAS / Dangerous VOC / Catargiu v11 수정 라벨 | RAW 기준·혼합 학습 완료. 준비량은 각각 4,986 / 3,814 / 5,424장, train은 4,982 / 1,296 / 5,100장 |
| Open Images 별도 train 594장 | M2 네조건 학습·공통비교완료. 기본M2 OI Recall20.5→74.4%이나CCTV.25 TP0/31이다. 평가29장/웹표본580장과구분하며RAW/사람검수완료를구분한다([결과](../reports/evaluation/m2-variants-2026-11-07/report.md)) |
| DaSCI 93장 / US Mock 정상 83장 | 이미 열어본 개발 평가 자료. 새 train 반입 시 관련 source·유사 그룹 전체를 보호 |
| Legacy | 팀원의 L0 재현 트랙. 표본 검수 완료만으로 원본 전체 학습을 승인하지 않음 |
| Simuletic CCTV / ATM | 합성 효과를 보는 S1 후보. 실사 M2에 자동 병합하지 않음 |
| ACF | 원본 미확보·회신 대기. 요청 메일 11/06 20:58 발송을 사용자가 확인. 메일함·원본·라벨 검증과 구분 |
| Roboflow CCTV V3 | 50장 주석·47장 이미지 제한 감사 완료 `VERIFIED`. 고각 유사 1장+다른 고정 실내 6장만 사람 검수 후보 준비. 전체 source의 M2 주력 채택 보류 권장 `PROPOSAL`; 운영·학습 미반입 |
| Roboflow BaranGuclu 499 / Person Weapon Knife Detection 7,946 | 다음 제한 조사 후보 `PROPOSAL`. 실제 표본 검사·채택은 미완료. 이미지 수가 칼·실제 CCTV 수를 뜻하지 않음 |

11/07 [CCTV V3 실물 표본·중복·분할 감사](../reports/datasets/roboflow-cctv-v3-2026-11-07/report.md)를 반영했다. 검수 사이트용 7장 팩은 준비 상태이며 운영 등록·사람 판정·학습 승인은 별도다. 다른 source 수량은 각 원 보고서 조회 시점의 값이다.

M2는 88장 정제+OI594를 반영한 기본 데이터로 해상도·증강·seed 네 실험과 공통 개발 평가를 완료했다([결과](../reports/evaluation/m2-variants-2026-11-07/report.md)). 별도 Q1 학습은 생략했고 D*는 미확정이다. 실제 CCTV 자료 확보 시 T1·HOI를 우선한다([후속 후보 검토](../reports/datasets/cctv-candidate-check-2026-11-06/report.md)). 검수 전 RAW 예비 사용과 정식 reviewed 승인은 구분한다.

제공자가 제한한 자료는 조건 확인과 비공개 접근 준비 전 공개 검수 서비스나 Git에 넣지 않는다([처리 원칙](research-overview-en.md)). [현재 수량·이력 대조](../reports/datasets/reviewed-next-training-2026-11-06/report.md).
<!-- docs-refresh-20261106:end -->

<!-- cctv-candidate-check-20261106:begin -->
2026-11-06 원출처재확인: 신규Roboflow CCTV V3(overview2614/exportv1증강4424·grayscale416·class변환)/CCTV499(버전별수량·설정상이)는제한표본조사후보이며최종채택아님. Catargiu26528을새knife데이터로중복계상하지않는다(기존전체v11 knife조사/M1반입). NTU Fights는fight구간GT,VIRAT은일반활동GT여서현재M2/HOI직접학습후순위이고Simuletic114는기존합성역할유지다. 88장정제는M21회에흡수/Q1독립run후순위·Roboflow각최대50장조사안은PROPOSAL이며새원본/검수/학습은실행하지않았다. 새import의보호범위는확대US Mock83장전체를포함한다. 촬영/T1·HOI준비를공개후보대기로늦추지않는다. [공식링크·전처리·현재확보분·한계](../reports/datasets/cctv-candidate-check-2026-11-06/report.md).
<!-- cctv-candidate-check-20261106:end -->

<!-- reviewed-next-training-20261106:begin -->
2026-11-06 검수 감사: 준비3,625/완료2,673/정상2,527/보류146이다. 정상1,805장은 이미M1학습에 포함돼 중복 증량하지 않는다. Q1 정제안은 기존train88장 보류 후11,290장, 추가실사39장은 별도M2 후보(최종 전이적 그룹검사 미완료)다. 역할은 US Mock외부평가·OI정상29개발평가·DaSCI보호연결·Legacy L0·synthetic S1을 유지한다. OI별도train 웹표본580/Dangerous추가250은이snapshot에서미검수다. 확대 US Mock83장/31GT에서도 M1-n640 0TP·960 1TP라 목표CCTV train적응을 우선한다. Q1/새recipe는PROPOSAL이며원본/DB/split/학습반입은변경하지않았다. [감사·recipe·마일스톤](../reports/datasets/reviewed-next-training-2026-11-06/report.md).
<!-- reviewed-next-training-20261106:end -->

<!-- raw-results-20261106:begin -->
2026-11-06: SOHAS/Dangerous VOC/Catargiu 혼합M1-n이현재후속주력후보다(`PROPOSAL`). 같은263개개발이미지에서source별결과를확인했고, US CCTV8GT의미검출과Open Images 취약성이남았다. 다음보강은기존n모델의데이터축을고정해검증한다. Open Images train594장과자체CCTV는현재학습/평가에자동반입하지않고전역중복·보호그룹/세션·source/라벨기술검사후각기별도recipe로사용한다. RAW의사람검수대기는필수gate가아니며새bbox/HOI GT생성은별개다. [공통결과·데이터방향](../reports/evaluation/raw-detector-selection-2026-11-06/report.md).
<!-- raw-results-20261106:end -->

<!-- november-integration-evidence-20261105:begin -->
2026-11-05 후속 확보: PC13에 Legacy normalized export7361장(전송 전후 image/archive hash 확인), Open Images **별도 train**594장/820 knife boxes(공식 metadata·원 주석·attribution 보존)를 보관했다. 현재 RAW queue에는 추가하지 않았으며 전역 중복/보호 그룹을 검사해 후속 recipe로 구성한다. 미검수 상태와 개별 권리 미확인을 유지한다. [확보 내역](../reports/datasets/additional-train-sources-2026-11-05/report.md).
<!-- november-integration-evidence-20261105:end -->

<!-- hoi-b4-implementation-20261105:begin -->
### 최초 RAW mixture 준비·실행

SOHAS4,986/Dangerous3,814/Catargiu5,424, 합계14,224장의 기술 검사·보호 그룹 제외·공통 분할을 완료했다. train은 SOHAS4,982/Dangerous1,296/Catargiu5,100이며, 공통 val1,423/test1,423이다. 원본/실패 기록을 보존하고 EOF 없는 JPEG8장은 새 학습 사본에서 제외했다. R1/H1/M1-n/M1-s queue를 PC13에서 시작했으나 전체 완료·최종 채택은 아직이다. 미검수이므로 M1 모든 이미지가 실사/CCTV라고 보증하지 않는다.

Open Images 별도 train·Legacy의 PC13 원본 확보 및 새 source 추가는 현재 queue를 변경하지 않고 후속 recipe로 관리한다. DaSCI 기존 고유 후보는 공개 개발 비교와 연결돼 학습에서 보존 제외했다. 합성은 S1, US Mock은 평가용, ACF는 보류다. [RAW 실행 계약](raw-source-training.md).
<!-- hoi-b4-implementation-20261105:end -->

<!-- raw-source-implementation-20261105:begin -->
## 2026-11-05 추가 결정 — 사람 검수 전 원본 예비 학습

사용자는 후보 자료의 **사람 검수 완료를 기다리지 않고 원본 주석으로 예비 학습**하도록 명시적으로 승인했다. 이 결정은 아래 기존 human-review 선행 조건을 `RAW-*` 개발 예비 recipe에 한해 대체한다. 원본 클래스/좌표 변환·파일 무결성·중복/보호 그룹·공통 split·출처 기록은 유지한다. 사람 검수 여부와 negative absence는 확인됐다고 기록하지 않으며, 기존 사이트 판정·DB나 정식 R1/H1 승인 조건을 바꾸지 않는다. [실제 구현 범위와 최초 조합](raw-source-training.md).
<!-- raw-source-implementation-20261105:end -->

상태: target domain·source 역할 분리·채택 gate `DECISION`, 개별 공개 source의 실제 채택·dataset recipe `PROPOSAL`

이 문서는 공개 dataset의 **이미지 수**가 아니라 현장 CCTV 적합성, annotation, 권리, 중복·누수 위험 및 실험 역할을 기준으로 결정한 source 전략이다. 구체 검수 양식과 역할별 gate는 [Dataset Evaluation Criteria](dataset-evaluation-criteria.md)를 따른다. 원본 image, video, annotation 및 model binary는 Git에 넣지 않는다. 학습·평가 채택은 source audit 후 결정한다.

## 2026-11-04 개발 평가에 사용한 표본의 역할 갱신

[기성/파인튜닝 다중 평가](../reports/evaluation/pretrained-vs-finetuned-2026-11-04/report.md)에서 frozen SOHAS val23/test23과 외부 정상 검수분 DaSCI92/US Mock21/Open Images29/Simuletic75를 사용했다. 외부337개 중 정상218개에서 보호 DEV183장과의 dHash 후보1개를 사전 제외했다. 사람 판정/이미지/배정/원 라벨·학습 승인·split은 바꾸지 않았다. 정상 수는 이 작업의 read-only snapshot 기준이며 예전 snapshot을 소급 수정하지 않는다.

이 표본은 이제 개발 모델 비교에 공개된 자료다. DaSCI92개는 모두 보호 자료와 같은 filename family이므로 독립성 근거가 아니며, synthetic75개도 실사 test로 합치지 않는다. US Mock은8knife GT/5positive sequences라 작고, Open Images는 small GT0/음성0이다. 사전학습 corpus의 중복 가능성과 source 권리/좌표 gate는 남는다. Open Images1개에 annotation completeness 재확인 항목이 있으나 사후 label 수정·제외·재계산은 하지 않았다. 논문 최종 평가는 새 camera/session holdout과 수동 GT 검증이 필요하며 이 비교를 source 전체 채택/추가 학습 승인으로 승격하지 않는다.

## 2026-11-05 — 신규 YOLO 다중 데이터셋 조합 및 HOI 자료 범위

사용자 결정: SOHAS 외의 기존 후보도 적극 검토해 **실사 혼합 M1, 자체 촬영 적응 T1, synthetic 보강 S1을 별도 실험으로 비교**한다. 개별 이미지의 학습 채택은 기존 감사 조건에 따라 결정한다. 학술 프로젝트이므로 별도 법률 보고서는 만들지 않지만 라이선스·출처·비영리 제한·촬영 동의는 자료별 간결히 확인하며 일괄 면제로 보지 않는다.

| Source | 이번 11월의 역할 | 실험 투입 시 주의 |
|---|---|---|
| SOHAS | R1 실사 기준 / H1 음성 이미지 제외 비교 | VOC–YOLO knife count 차이·좌표·권리/검수 확인. 기존 DEV183장의 개발용 승인≠전체 source 승인 |
| Dangerous Items | 실사 M1의 knife/유사물체 보강 **우선 후보** | source별 raw class map·bboxes·negative·중복 검수 |
| Catargiu corrected v11 | small-knife / CCTV 시점 보강 **우선 후보** | 사람 검수·소품/게임/제품 사진·세션/중복 재확인 |
| Open Images V7 | 별도 train source에서 M1 선택 보강 | 11/04 개발 평가에 사용한 validation29장을 학습 train 자료로 자동 이동하지 않음; 개별 license·누락 GT 확인 |
| Legacy 2025 MIDAS | L0 별도 재현; 적합·고유 검수 합격분만 L1/M1 후보 | 128장 review, source/split 누수와 2025 수치 재현성 분리 |
| DaSCI | SOHAS와 겹치지 않는 image만 U1/M1 후보 | 공식 2078장 중1985장 동일 blob, 추가93장도 near dup/group gate |
| 자체 CCTV + 스마트폰 | T1 학습 적응 및 HOI holding pair label, **새로운 독립 CCTV final test** | 서로 다른 촬영 session을 train/tuning/final로 사전 고정·참여 동의 |
| Simuletic CCTV/ATM | real-only 모델 대비 **별도 synthetic 증강 ablation** | synthetic 표시·real CCTV 최종 평가로 간주 금지 |
| US Mock Attack | CCTV 이미지/sequence 외부 비교 후보, primary train 제외 | 소표본·카메라/session 독립성/사건 truth 확인 |
| ACF Knife | 원본 접근 장애로 투입 보류 | 확보·권리·라벨 확인 전 결과/학습 주장 금지 |
| HICO-DET/100DOH/Hands23 | HOI 관계/손-물체 사전학습·보조 자료 후보 | Holding GT로 그대로 치환 불가, 실제 활용 전 라벨/weight/권리 호환성 검증 |
| YouTube 영상 | 다양한 장면 조사·촬영 참고. 사용이 허용된 영상만 학습 후보 | 웹 공개가 자유로운 다운로드·재배포·학습 허가는 아님 |

**실험 순서:** (1) R1/H1 학습 baseline 확보 → (2) 동일 pretrained/YOLO26n/학습예산으로 SOHAS 외 **검수 완료 고유 실사 M1** 혼합 결과 비교 → (3) 별도 직접 CCTV train T1의 추가 효과 비교 → (4) synthetic S1은 시간 여유 시 격리. n↔s 크기와 640↔960 해상도는 **데이터를 고정한 다른 실험**이다. 모든 source를 전수 별도 학습하거나 무조건 대규모 통합하는 계획은 아니다. 기존 11/04 공개 평가자료는 tuning/evidence이고 최종 Test는 새 촬영 세션으로 한다.

기존 source audit·approval·group split·source/provenance manifest를 유지한다. 새 혼합 source를 기존 SOHAS-only runner의 승인 파일로 우회 실행하지 않는다. 미검수·학습 불가 source는 예비 연구 대기열에 남기고, 자료가 확보된 조합부터 학습한다.

## 1. Target domain — `DECISION`

최종 카메라의 모델·화각·초점거리와 관찰 거리는 아직 미정이다. 그 전까지 dataset 검수와 controlled scenario 설계에 사용할 목표 환경은 다음으로 고정한다.

- 실내 복도·출입구·공용공간을 보는 약 3 m 높이의 **고정형 CCTV**
- 사람을 위에서 아래로 비스듬히 보는 elevated / oblique viewpoint
- 사람과 함께 나타나는 작거나 먼 knife, 손·팔에 의한 부분 가림, 복잡한 배경
- 정확한 pixel-size 기준은 카메라 선정 뒤 다시 측정한다. 현재는 image area 대비 normalized bbox area와 scene/viewpoint tag를 사용한다.

따라서 정면 인물 사진, 제품 사진, 손과 knife의 close-up이 많은 source는 knife appearance 보강에는 쓸 수 있어도 target-domain 성능의 근거가 될 수 없다.

## 2. Dataset roles and application limits — 초기 역할·배포 이력

현재반입/평가역할은맨위요약을우선한다. 아래9~10월표본수·승인상태는당시기록이며현재전체학습량이아니다.

**2026-10-26 적용 현황:** 아래 표는 source 역할·초기 계획이다. 실제 웹 준비량은 SOHAS350/DaSCI93/Simuletic CCTV114/US Mock100/Dangerous150/Open Images30/Legacy128/Catargiu17/ATM 합성237, 전체1,219장이다. 고정 snapshot의 정상 판정은 SOHAS183/DaSCI92/Simuletic CCTV71이며 SOHAS183개만 사용자 승인된 개발 예비 학습에 사용했다. 다른 source의 학습 승인은 별도다. [추가304장 확보·검수 배포](../reports/datasets/additional-review-2026-10-26/report.md)는 source 확정이나 자동 학습을 뜻하지 않는다. [오류·보강 분석](../reports/training/development-error-analysis-2026-10-26/report.md)의 작은 실사 knife 우선·합성 별도 ablation 원칙을 유지한다. DaSCI92개는 보수적 proxy 연결 시 모두 보호 val/test group과 연결되고 filename family를 빼도18개가 연결돼 무조건 추가할 수 없다. 이는 실제92개 모두 중복이라는 판정이 아니다. Simuletic CCTV71개는 같은 검사에서 연결0이나 독립성·좌표·채택이 자동 승인되지는 않는다.

| 역할 | source | 지금 적용할 양 | 이후 허용 범위 | 이유 |
|---|---|---:|---|---|
| L0 legacy baseline | 기존 MIDAS 7,361장 development export | 신규 1차 recipe에는 0장 | 다른 팀원이 사람 review 후 별도 **legacy-only** baseline run을 담당. 검수 통과 일부의 신규 보강은 별도 L1 후보 | L0의 검수·재현은 핵심 신규 detector 후보의 source audit·학습을 막지 않는다. |
| P1 primary real-world candidate | SOHAS detection | audit 표본만: stratified 100장 | 권리 충돌 해결과 audit 통과 시 첫 public real-data training source 후보 | knife와 smartphone·wallet·card·banknote 등 similar handled object가 있어 hard negative를 다룰 수 있다. |
| P2 knife-diversity candidate | DaSCI / OD-WeaponDetection knife detection | 필요 시 byte-unique 후보 최대 93장 검수 | 실제 visual gap을 메울 때만 SOHAS 보강 실험; 단독·합본 필수 run 아님 | 공식 이미지 파일 기준 2,078장 중 1,985장이 SOHAS와 동일 Git blob이다. 나머지 93장도 near-duplicate·품질·권리 미검증이다. |
| E1 external CCTV test candidate | ACF Knife | 0장 — 논문의 원 저장소가 현재 접근되지 않음 | **Dataset v1 학습에는 0장**. 파일·권리·라벨 확보 시 외부 **이미지** 평가 후보 | 1920×1080 CCTV, small knife 문제와 직접 맞닿아 있다. 영상과 event 정답 확인 전에는 사건 지표를 계산할 수 없다. |
| E2 sequential CCTV test candidate | US Mock Attack | audit 표본만: camera/sequence별 표본 | **Dataset v1 학습에는 0장**. 데이터·시간 순서·event 정답 확인 시 외부 sequence 평가 후보 | 공개 설명상 knife label 수가 적고 연속 frame이라 random image split은 누수 위험이 크다. |
| S1 synthetic viewpoint check | Simuletic CCTV Knife | 필요 시 전체 114장 검수 | primary recipe에는 0장. real-data baseline 이후 별도 synthetic augmentation ablation에만 최대 114장 | target viewpoint에는 가깝지만 synthetic-to-real gap과 작은 표본을 본 결과와 혼동하지 않는다. |
| D1 gap candidate | Dangerous Items | 웹150장; 학습0장 | 공식 CC BY 4.0.2026-10-26 paired VOC–YOLO25쌍으로 raw1=Knife 등5개 map을 지지했다. 전체 라벨·negative·source group gate는 남음. 추가50장은 VOC semantic Knife에서 직접 선정 | 원본 class 근거와 CCTV 적합성·학습 승인은 구분한다. |
| P3 small-knife candidate | Catargiu v11 + corrected labels | 웹17장; 학습0장 | 보호/기존 유사 proxy 후보38장 격리, AI 시각 선별에서 제품/게임 등20장 이번 묶음 제외. 사람·칼 후보의 실제 CCTV 적합성·권리·session 확인 후 재검토 | 큰 dataset이라는 이유로 전체를 받거나 CCTV 주력으로 채택하지 않는다. |
| S2 synthetic viewpoint check | Simuletic ATM | 원본237장 전량 웹 검수; 학습0장 | CC BY-NC 4.0 고정 revision. 실사 baseline 이후 별도 synthetic ablation 후보. 실제 knife 라벨116 images/118 objects, knife 파일명3장 누락 후보 | 합성자료를 실사 평가셋으로 쓰지 않으며 source offender/victim/gun을 MVP 범위에 추가하지 않는다. |
| G1 gap-filling candidate | Open Images V7 | 초기 웹 검수 30장; 학습 0장 | source audit 후 필요한 visual gap만 제한적으로 선정 | web-image domain이고 image별 license·annotation density 확인이 필요하다. |
| person detector | COCO pretrained model | 별도 custom data import 없음 | person detector sanity/composite adapter의 pretrained source | COCO person pretrained model은 사용 가능하되, COCO knife data를 본 project의 knife training corpus로 자동 채택하지 않는다. |

`stratified 100장`은 source 규모가 100장보다 작으면 전체를 뜻한다. 표본은 knife positive와 no-knife negative, source/version·camera/session 및 knife bbox normalized-size 구간을 가능한 범위에서 나누어 뽑는다. 이 수는 **초기 검수 작업량**이며 전체 source의 정확한 구성비, 최종 학습량 또는 연구 표본 수를 보증하지 않는다.

## 3. 신규 detector 후보 recipe — `PROPOSAL`

### 후보 전체 검수와 단계적 확대 — 2026-10-04 작업 추가

사용자는 후보의 사용 가능한 자료를 폭넓게 검수하도록 작업 추가를 요청했다. **검수 pool 확대와 학습 corpus 승인은 별개**이며, 아래의 추가 표본 수·혼합 학습은 `PROPOSAL`이다. 기존 source별 권리·중복·역할 gate와 공통 두 질문 UI를 유지한다. 자료가 많다는 이유만으로 모든 source를 학습에 연결하지 않는다.

| 후보 | 현재 준비된 첫 웹 검수량 | 추가 검수 작업 / 승인 후 역할 |
|---|---:|---|
| SOHAS | 100 | 첫 결과 이후 미검수 고유 image를 확장. knife 양성·knife 부재 후보·작은 bbox·서로 다른 source group을 포함. 주력 실사 학습 후보 |
| DaSCI unique | 93 | 준비된 고유 후보 전체 검수; SOHAS와의 near-duplicate를 추가 확인. 통과한 실사 자료는 보강 후보 |
| Dangerous Items | 100 | **knife class map 확인을 먼저** 하고, 해당 annotation 검토 뒤 작은 칼·blur·가림·유사 물체 구간 확대. 임시 class map의 정상 판정을 학습 승인으로 사용하지 않음 |
| Open Images | 30 | 현재 표본이 validation source임을 보존. 추가 학습 후보는 별도 train source에서 권리·knife annotation을 확인해 선정하며, 기존 평가 자료를 무조건 train으로 이동하지 않음 |
| Legacy | 128 | 팀원의 L0 검수를 유지. source/권리·중복 확인 뒤 고유·적합 실사만 신규 보강 후보로 별도 선정 |
| Simuletic | 114 | 공개 표본 전체 검수. synthetic flag를 유지하고 실사 혼합 pool과 분리하여 S1 비교에만 사용 |
| US Mock Attack | 100 | camera/sequence별 annotation·knife 부재·독립성 확인을 우선. 외부 평가 후보로 보존하고 train에 반입하지 않음 |
| ACF | 0 | 공식 원본 접근·권리·annotation 확보 후 검수에 추가. 접근 실패 자료를 확보했다고 기록하지 않음 |

첫 준비량은 합계 **665장**이며 준비 수와 실제 완료 판정 수는 다르다. 첫 표본만으로 source 전체의 모든 image가 승인된 것으로 취급하지 않는다. 표본 수준 관찰과 개별 image 승인 범위를 구분한다.

큰 source의 확대는 한 번에 약 **100장 내외의 미검수 고유 image**를 제안 단위로 하되, 이 숫자는 팀 작업량 관리용이며 연구 표본 규모가 아니다. 작은 source는 남은 전량, 문제가 몰린 구간은 우선 재검수한다. source/version·group·원 split·bbox-size·양성/음성 분포와 선정 seed를 기록한다. AI/구조 검사는 문제 후보를 추릴 수 있지만 human verdict를 채우지 않는다. 문제/모르겠음은 수정·재검수 queue로 남긴다. 정상인 비-CCTV image는 appearance 보강 가치가 있을 수 있으므로 자동 제외하지 않는다.

추가 pack 준비 시 기존 pack/DB/배정/history를 덮어쓰지 않고 새 batch ID와 image hash로 추적한다. 같은 image를 새 미검수 image처럼 재배정하지 않는다. 팀원에게 추가 질문이나 CSV 제출을 요구하지 않으며, 데이터/판정의 기준 위치는 PC13이다. 이 항목은 **작업 계획**이고 추가 image 다운로드·사이트 배포·DB 변경을 실행한 기록이 아니다.

학습은 승인된 SOHAS로 R1/H1을 먼저 진행해 기준을 얻는다. 모든 후보 검수 완료를 기다려 첫 학습을 지연하지 않는다. 이후 필요하면 **M1 = R1 + 승인된 고유 실사 보강분(DaSCI/Dangerous/Open Images/Legacy)**을 한 개의 혼합 후보로 비교하는 것을 제안한다. source별 이미지·객체·group·draw 비중을 명시하고 중복이나 특정 close-up source의 양으로 CCTV 장면이 압도되지 않도록 sampling을 검토한다. 정확한 비중은 audit/pilot 후 결정한다. M1 비교는 혼합 recipe 전체의 효과이며 source 하나의 기여 증명이 아니다. synthetic은 S1, 독립 CCTV 평가 자료는 holdout으로 분리하고 model/budget/공통 tuning 평가를 통제한다. M1용 multi-source preparation/approval 연결은 아직 구현·승인되지 않았으며 현재 SOHAS R1/H1 runner에 임의로 source를 끼워 넣지 않는다.

원 출처 재확인(2026-10-04): [DaSCI 공식 저장소](https://github.com/ari-dasci/OD-WeaponDetection)는 서로 다른 task의 자료를 구분하고 README/license notice 차이가 여전히 있어 기존 gate를 유지한다. [Simuletic 공식 카드](https://huggingface.co/datasets/Simuletic/cctv-knife-detection-dataset)는 114장 synthetic CCTV sample을 제공한다. 공개 여부가 곧 source별 학습·재배포 승인은 아니다.

L0 재현은 팀원의 독립 트랙이다. 신규 knife detector의 첫 공개 source는 SOHAS로 두되, 출처·권리·라벨·group audit 통과 전에는 학습 recipe를 승인하지 않는다. GPU가 여러 대여도 같은 이미지가 대부분인 DaSCI-only와 SOHAS+DaSCI를 필수 run으로 늘리지 않는다.

| Run | Knife 학습 데이터 | 검증하려는 차이 | 실행 조건 |
|---|---|---|---|
| R1 | SOHAS의 audit-passed knife 양성 및 knife 부재를 확인한 음성 | 공개 실사 기준 detector | SOHAS 권리·annotation·group audit 통과 |
| H1 | R1과 **같은 knife 양성**만 사용; 음성 이미지 제외 | 유사 handheld object 음성의 false-positive 억제 효과 | R1과 같은 split·설정·평가셋을 유지할 수 있을 때 병렬 run |
| T1 | R1 + 직접 촬영한 3 m급 CCTV의 **training session** | 목표 설치 시점의 적응 효과 | 카메라·동의·라벨·독립 tuning/test session 확보 후 |
| L1 | R1 + 팀 검수에서 선별한 legacy 이미지 | 기존 자료의 visual gap 보강 효과 | 팀의 128장 결과와 추가 검수로 적합·고유 이미지가 확인될 때만; 필수 아님 |
| U1 | R1 + DaSCI의 실제 고유·적합 이미지 | 작은 칼/가림 등 확인된 visual gap 보강 | 최대 93장 후보의 near-duplicate·품질 검수 후에만; 필수 아님 |
| S1 | R1 + Simuletic 검수 통과분(최대 114장) | synthetic viewpoint 보강 효과 | real-only R1과 동일한 real holdout을 사용할 때만; 선택 실험 |
| G1 | R1 + 한 종류의 gap-filling source | R1/T1 오류 분석에서 확인된 약점 보강 | Dangerous Items의 권리 확인 또는 Open Images의 개별 image 권리·라벨 검수 후; 선택 실험 |

**우선 학습은 R1과 H1**, 이후 카메라 자료가 준비되면 T1을 검토한다. L1/U1/S1/G1은 GPU가 남는다는 이유로 자동 실행하지 않는다. L1은 팀의 legacy 검수 결과가 긍정적일 때만 검토하며 L0 model의 성능과 별개의 데이터 보강 실험이다. 특히 U1의 기여는 93장 후보의 독립성·target relevance가 입증될 때만 평가한다. T1의 데이터량은 프레임 수로 미리 고정하지 않으며, 촬영 전 session·장면·참여자 단위의 train/tuning/final-test 경계를 정한다. L0와 신규 run은 같은 공통 holdout으로 비교하되, L0의 완료가 R1을 지연시키지는 않는다.

모든 신규 run의 첫 비교에서는 model family/size, pretrained checkpoint, 입력 규격, optimizer·augmentation, seed, **optimizer step 기준의 학습 예산과 schedule**, 평가 threshold 선택 절차를 동일하게 한다. 데이터량이 다르므로 같은 epoch 수만 강제하지 않는다. H1–R1은 음성 포함 **recipe** 비교이지 음성 이미지 하나의 순수 인과효과 증명은 아니다. 공통 **tuning set**에서 후보와 threshold를 고르고 최종 test는 한 번만 사용한다. Detector 선택 뒤 B0~B3는 그 **동일한 최종 weight·detection JSONL**로 실행한다. R1과 H1의 차이가 작으면 상위 후보를 다른 seed로 재실행해 단일 run 우연성을 확인한다.

SOHAS의 non-knife class는 MVP runtime class를 늘리는 근거가 아니다. knife-only model을 유지하고, audit에서 knife가 없다고 확인된 image만 hard-negative empty-label candidate로 사용할 수 있다. source의 원래 class·annotation은 registry에 보존하며, unified `person + knife` model로 자동 변환하지 않는다.

ACF Knife와 US Mock Attack은 primary training source가 아니라 **외부 CCTV generalization evidence** 후보이다. 사용 가능 권리, raw annotation, camera/location/session metadata가 확인되면 training source와 image·sequence가 겹치지 않도록 source/session 단위 holdout으로 보존한다. Bbox만 확보되면 image/frame-level detector 평가에 한정한다. B0~B3 event 지표에는 연속 영상, positive/negative 사건과 수동 start/end 정답이 추가로 필요하다.

## 4. Mandatory audit gate before import

각 source는 아래 항목을 source registry와 review record에 남긴다. 합격·보류·역할 제한 규칙은 [Dataset Evaluation Criteria](dataset-evaluation-criteria.md)를 따른다.

1. **Origin and rights:** 공식 upstream URL, version/date, download checksum, license text, course research usage 범위와 redistribution restriction.
2. **File and label contract:** image count, decoded count, class map, bbox/polygon format, empty/invalid/orphan labels, annotation completeness.
3. **Target-domain suitability:** elevated CCTV 여부, normalized knife bbox-size distribution, person co-occurrence, occlusion, scene/background, hard negatives.
4. **Leakage and duplicates:** source camera/session/group 추출, exact SHA-256, perceptual-hash near-duplicate 및 filename/source lineage comparison. SOHAS–DaSCI 및 legacy와의 cross-source comparison을 포함한다.
5. **Human review:** 표본별 keep/reject/uncertain 사유와 ambiguous annotation rule. person/knife labels가 모두 필요한 unified model은 별도 completeness audit이 필요하다.
6. **Split and recipe:** raw file을 바꾸지 않는 group-aware split manifest, source contribution, run ID, configuration·manifest hash.

권리 불명확, 라벨 오류, cross-source 중복 미해결 자료는 채택을 보류한다. 촬영 세션이 불명확한 자료는 독립 일반화 평가에 쓰지 않는다. 사건 정답이 없는 자료는 detector의 image/frame 평가까지만 허용한다. 공용 CCTV/직접 촬영 영상에는 개인식별정보와 동의·보존·접근 권한 정책을 먼저 적용한다.

## 5. 데이터 보관 방식

- 승인된 학습 자료와 이관한 모델·실험 결과의 기준 보관 위치는 연구실 서버 `~/etr-training/`이다. 분할별 파일, 이전 릴리스 복원, 검수 오프라인 보관은 [연구실 서버 파일 경로](lab-gpu-training-plan.md#연구실-서버-파일-경로)를 따른다. 원본 checksum·manifest·run ID·checkpoint hash를 기록한다. Git에는 코드와 비식별 요약을 보존한다.
- Google Drive의 [모델개발_데이터셋·실험결과](https://drive.google.com/drive/folders/1tBI7EkxKLN41CwHWA60ENXCgOw_0iYiz) 폴더는 이미 준비돼 있으나 현재 자동 동기화·오프사이트 백업은 **설정하지 않았다**. 권리·개인정보 조건을 확인한 자료에 한해 별도 보관본으로 사용할 수 있다. 검수 자료의 이관 범위와 무결성은 [오프라인 보관 기록](team-review-deployment.md#검수-사이트-운영-종료--2026-11-30)에 남긴다.
- 사용 권리 미확정 공개자료 및 동의·접근정책 미확정 자체 CCTV 영상은 팀 공유 Drive 폴더에 올리지 않는다. Google Drive 사용은 source 권리, 개인정보, 데이터 독립성 gate를 면제하지 않는다.

## 6. Evidence and caveats

### 외장 저장장치 없는 운영 — 2026-10-03

- 학습 PC 내장 C드라이브의 `C:\Class6\edge-threat-response\data\`를 작업용 raw/audit/processed 저장 위치로, `runs\`를 학습 결과 위치로 사용한다. 바탕화면에 별도 데이터 사본을 만들지 않는다. 현재 C 여유 공간은 학습 PC 약 144.5 GiB, 노트북 약 16.4 GiB로 확인했다.
- 노트북에는 Git 코드·문서와 필요한 소형 검수 pack만 두고 전체 원본·학습용 복제는 피한다. GitHub는 raw/weight 보관소가 아니며 기존 `data/`, `runs/`, `*.pt` ignore를 유지한다.
- Google Drive는 권리 확인된 자료의 **선택적** 외부 보관 후보이다. 학습 중 Drive mount/sync 폴더를 읽지 않고 PC 내장 드라이브를 사용한다. 실제 업로드/자동 백업은 아직 설정하지 않았다.
- 앞서 기록한 `10 GB` 로컬 한도는 사용자의 새 결정으로 PC13에는 적용하지 않는다. PC13의 실제 여유 공간, source별 archive 크기와 작업량은 계속 확인한다. 검수용으로 필요 없는 원본을 무제한 내려받지는 않는다.
- 사용자 확인 필요: 학습 PC의 `C:\Class6`가 재부팅/수업 후 초기화되지 않고 프로젝트 기간 보존 가능한지. 확인 전에는 PC 로컬 자료를 유일한 장기 보관본으로 삼지 않는다.
- 2026-10-03 사용자가 `C:\Class6` 보존 가능을 확인했다. 그래도 디스크 장애에 대비한 별도 보관본은 필요하며 Drive 실제 업로드 여부와 구분한다.

### SOHAS 내부 연구 준비 범위 — 2026-10-03

사용자가 상용 목적이 아닌 수업·학술 연구임을 명시하고 준비 진행을 요청했다. 공식 [연구진 페이지](https://sci2s.ugr.es/weapons-detection)는 public research purpose를 설명하며 [CC BY](https://creativecommons.org/licenses/by/4.0/)와 [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/) 모두 조건 준수 아래 복제·변형을 허용한다. 이 근거로 **pinned 원본의 제한된 로컬 이미지 확보·내부 검수**는 메일 회신 대기 없이 진행한다. 비상용이라는 사실만으로 모든 권리 문제가 면제되는 것은 아니다.

README/License.md 차이는 해결됐다고 기록하지 않는다. 저자·논문·원본 URL·두 license notice를 보존하고, raw/가공 이미지·trained weight의 외부 공개 또는 Drive 재배포 조건은 별도 확인한다. 권리 확인 메일은 해당 배포 범위를 확인할 선택 수단으로 남긴다. 이미지 label·좌표·negative 진위·group/split/human review gate와 recipe 채택은 그대로다.

기존 deterministic sample 100개만 sparse checkout했고 `tools/sohas_review_images.py`로 decode·Git blob·SHA-256·image/XML dimensions 및 모든 raw knife bbox를 확인/표시했다. 출력은 원격 `data/review/sohas-100-20261003-final/`이며 노트북에는 CSV·evidence·contact sheets만 복사했다. 원본 100장 31,100,785 bytes, knife 객체 103개, contact sheets 7개다. overlay는 raw 좌표의 검수 시각화이며 convention 확정이나 학습 label 생성이 아니다.

- [SOHAS / OD-WeaponDetection 공식 저장소](https://github.com/ari-dasci/OD-WeaponDetection)의 README는 CC BY-SA 4.0을 적지만 [`License.md`](https://github.com/ari-dasci/OD-WeaponDetection/blob/master/License.md)는 CC BY 4.0 전문이다. 실제 적용 범위를 확인하기 전에는 라이선스를 확정하지 않는다. 고정 Git snapshot의 metadata·label 구조 audit는 수행했지만 실제 이미지 package·decode·좌표와 시각적 annotation 완전성은 아직 검증하지 않았다.
- 2026-10-02 공식 저장소 `master` commit `48860b990e4d4f57fe100248887fceb248475dc8`의 [DaSCI 이미지 Git tree](https://api.github.com/repos/ari-dasci/OD-WeaponDetection/git/trees/56fae9b20a3863051e510d001decd466847e9b60)와 [SOHAS train](https://api.github.com/repos/ari-dasci/OD-WeaponDetection/git/trees/e9bd454863bd05af3c534e803609189149dc51e0)·[test](https://api.github.com/repos/ari-dasci/OD-WeaponDetection/git/trees/8c1377c477bbd58c25d05f37b7a4c63ede1fcda1)의 image basename·Git blob ID를 비교했다. DaSCI 2,078장 중 1,985장은 SOHAS와 **동일 basename·동일 blob**이고, 나머지 93장은 byte-unique 후보일 뿐 perceptual uniqueness가 아니다. SOHAS는 5,859 image가 있으나 XML은 5,942개로 image 없는 annotation 83개가 남아 raw import에서 제외해야 한다. 방법과 원자료 링크는 [metadata 보고서](../reports/datasets/sohas-dasci-metadata-2026-10-02/report.md)에 남겼다. 이 audit은 image decode·knife label 완전성·group 독립성 검증을 대체하지 않는다.
- [ACF 논문](https://pmc.ncbi.nlm.nih.gov/articles/PMC9572610/)은 ACF Knife의 1920×1080 CCTV data와 small-object label 문제를 설명한다. 3,559 image와 3,618 knife label은 서로 다른 단위다. 논문이 제시한 [원 저장소](https://github.com/iCUBE-Laboratory/The-Armed-CCTV-Footage)는 2026-09-26 접근에 실패했으므로 raw inventory와 사용 가능성은 미확인이다.
- 같은 논문은 [US Mock Attack source](https://github.com/Deepknowledge-US/US-Real-time-gun-detection-in-CCTV-An-open-problem-dataset)의 5,149 full-HD mock-attack frames와 knife 210 labels를 표기한다. 연속 frame/camera grouping은 raw package에서 다시 확인한다.
- [Simuletic dataset card](https://huggingface.co/datasets/Simuletic/cctv-knife-detection-dataset)는 114 synthetic CCTV-style person/knife sample과 CC BY 4.0을 제시한다. 이는 real CCTV 성능 근거가 아니다.
- [Open Images V7 facts](https://storage.googleapis.com/openimages/web/factsfigures_v7.html)는 규모·class availability 근거일 뿐, 선택 image의 rights/annotation completeness를 보장하지 않는다.

## 7. 초기 준비 순서 — 역사 기록

다음은9~10월최초audit/학습전순서다. 현재는RAW학습완료후M2·T1/HOI·독립평가준비단계이며위현재요약을따른다.

2026-10-02 추가 실제 annotation 대조에서 SOHAS YOLO label은 knife 2,277 objects, 대응 VOC XML은 2,349 objects로 **58개 image에서 knife 개수 불일치**가 확인됐다. YOLO 배포본 image도 DaSCI와 1,985장이 동일하다. [후속 annotation 검증](../reports/datasets/sohas-dasci-metadata-2026-10-02/report.md)에 기록했다. 따라서 GPT의 SOHAS→DaSCI→Combined 3연속 screening을 그대로 실행하지 않는다. R1/H1 우선 전략은 유지하며 **공식 YOLO label을 무검수 복사하지 않고 VOC 전체 knife bbox 재변환과 표본 확인**을 다음 준비 작업으로 둔다. 이 대조는 아직 source 채택 승인이 아니다.

Cloud의 `sohas-voc-audit`가 모든 VOC knife 객체를 보존하는 변환 계약·read-only audit를 구현했고 metadata/label dry-run과 100개 검수 대기 목록을 준비했다. 실제 좌표 convention은 기본 `unknown`으로 보류하며 학습 라벨·split·recipe 승인은 생성하지 않았다. [Cloud dry-run](../reports/datasets/sohas-dasci-metadata-2026-10-02/report.md#cloud-voc-dry-run--2026-10-02)과 [source-specific 계약](model-data-plan.md#sohas-voc-source-specific-audit)을 기준으로 실제 이미지·bbox-size·negative·session 검수를 이어간다.

1. 다른 팀원은 legacy review CSV 128장을 [검수 기준](dataset-evaluation-criteria.md)에 따라 판정하고 L0를 담당한다. 이는 아래 신규 detector 작업의 선행 gate가 아니다.
2. 신규 detector 담당자는 SOHAS의 실제 사용 조건과 원본 package를 확인하고, knife 양성·음성·bbox-size·camera/source-group별 표본을 검수한다. 현재 Drive에는 원본을 올리지 않는다.
3. SOHAS의 image–XML pairing, class map, source-group, 정확·유사 중복을 확인하고 R1/H1에 공통인 group-aware split과 독립 CCTV 평가 후보를 설계한다. DaSCI의 93장 byte-unique 후보는 필요 시 별도 검수한다.
4. audit 결과와 권리 확인으로 R1/H1 recipe를 팀이 승인한 뒤에만 CUDA 학습을 run ID·manifest hash·config·artifact hash와 함께 실행한다.
5. target 카메라가 준비되면 training/tuning/final-test recording session을 먼저 분리해 촬영하고 T1 도입 여부를 판단한다.
