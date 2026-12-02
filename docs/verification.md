# Verification Matrix

## 2026-12-02 — A 자산 통합과 배포 모델 동결

모델·학습·평가 근거를 수업 작업공간의 `runs/p430-a-consolidation/model-experiment-inventory`에 통합했다. 실험·판정 135개 행과 장기 보고서의 171개 참조 절을 연결했다. 로컬 파일 목록, 보고서 판독, 원시 결과 재집계, 가중치 해시, 모델 로딩을 구분했다. [모델 및 자료 계보](model-data-plan.md)

**A 공통 개발 평가.** 25 W Orin의 같은 FP16 640 전체 화면+6타일, 후보 하한 0.05와 기존 실행기를 사용했다. 기존 D1 예측과 새 Blur50+BN 예측을 과거 11/17·11/19 승인 개발 585장과 대조했다. 운영점은 D1 0.25, Blur50+BN 0.25830078125로 고정했다. 298장 튜닝과 287장 확인셋을 구분했고, 아래는 확인셋의 박스 IoU 0.50 결과다.

| A 후보 | 정검출 / 140 | 소형 / 58 | 음성 프레임 오탐 / 147 | FP 박스 | 박스 정밀도 | 하한 0.05 AP50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 | 85 | 50 | 1 | 27 | 75.89% | 60.45% |
| Blur50+BN | 93 | 54 | 2 | 17 | 84.55% | 71.20% |

11/17의 정검출은 84→92/119, 11/19는 두 조건 모두 1/21이었다. 모든 FP 박스를 줄인 Blur50+BN이 음성 프레임 오탐 상한을 넘었다. 최종 연구 배포에는 D1과 COCO YOLO26n Pose, `0331a02`의 B5를 사용한다. 11/24 편집본과 연속 원본은 같은 촬영의 개발 자료다. 사용자 보고상 KD 학습은 완료됐다. 최종 Teacher·적응 모델·KD Student·짝 비증류 대조군을 회수할 증빙은 부족하며 두 모델의 짝 비교와 증류 효과는 미검증이다.

**RF-DETR 대안.** 과거 사람 선택 타일은 이전 6타일 D1에서 TP 81→85/140, 소형 47/58 및 음성 오탐 0/147을 유지했다. 기존 TensorRT FP32 엔진의 검증 모듈 경로를 복구해 승인 튜닝 텐서 12개의 운영점 출력을 Orin에서 대조했다. 허용 일치 기준을 통과했으며 GPU 적재 입력의 엔진 단독 p95는 1타일 119.78 ms, 직렬 6타일 716.40 ms였다. 현재 동기식 전처리와 결합한 4 Hz 속도 및 정확도 개선 증거가 확보되지 않아 보조 경로는 배포에 적용하지 않았다.

**최종 구성의 전체 파일 실측.** 25 W Orin에서 D1, Pose, `0331a02` B5를 통합해 4K HEVC 전체 원본 853.154초를 NVDEC·한 샘플 미리 읽기·4 Hz·1배속으로 처리했다. 디코딩 21,332프레임과 3,413개 유효 슬롯의 프레임 번호·PTS가 독립 시간표와 일치했다. 누락·조치 오류는 0건, 벽시계 853.201초, 전체 출력 p95 244.58 ms, 마지막 30초 p95 243.74 ms, 마지막 출력 170.89 ms였다. 250 ms를 넘은 슬롯은 128개였으며 사전 전체·끝부분 기준을 통과했다. 4K 원본 알림 26건에는 사건 정답을 적용하지 않았다.

선정 구성의 사건 점수는 11/24 편집본의 앞선 실측에서 정탐 5/5, 실제 출력 적시 4/5, 정밀도 5/13이다. 두 정확도 지표는 90% 목표에 미달했고 팔 뻗기 F7110은 미검출이었다. 경계 통제 결과는 아래의 오프라인 재생에 해당한다. 별도 촬영과 라이브 입력 성능은 미검증이다. 선정 구성의 이전 120초 및 `48d12f9`의 원본 전체에 대한 측정도 각각 보존했다. 전체 저장소 테스트 363개 중 361개가 통과했고 2개는 건너뛰었다.

## 2026-12-02 — 편집 경계 통제와 B 기준 선정

11/24 편집본과 연속 원본의 프레임을 대조했다. P1 F191→F192에 대응하는 원본 PTS는 81.936→93.575초로 11.639초 차이다. 원본 290프레임을 건너뛰었고, 해당 구간에서 두 참가자의 손이 손잡이 주변에 겹쳐 같은 사람의 소지가 계속됐는지는 미검증이다. N3 F4891→F4892도 원본 540.851→551.809초를 건너뛰었으며 양쪽은 기존 음성이다. 편집본 8,859개 프레임의 표시 시계를 전수 확인해 타이틀 내부를 제외하고 확인한 시계 점프는 두 건이다. 1초 해상도의 표시 시각으로 같은 초 안의 짧은 편집은 확인할 수 없다.

같은 Orin 보관 검출의 1,182개 프레임·PTS와 기존 채점 노출 268.3초를 유지했다. 9개 타이틀 뒤와 두 내부 편집 직후 각 첫 분석 표본에서 두 구성 모두 새로운 파이프라인을 시작했다. 아래의 경계 적용 수치는 영상 시각 기준 오프라인 재생이다. 기존 편집본의 실제 출력 적시 4/5와 정밀도 5/15·5/13은 당시 실측이다.

| 경계 적용 재생 | 집기 `63369b5` | 집기+이력 `0331a02` |
| --- | ---: | ---: |
| 기존 사건 ID의 연결을 가정한 비교 | 정탐 5/5 · 적시 4/5 · 정밀도 5/15(33.33%) · 중복 10 | 정탐 5/5 · 적시 4/5 · 정밀도 5/14(35.71%) · 중복 9 |
| 시퀀스별 가시 소지 구간 | 정탐 6/6 · 적시 5/6 · 정밀도 6/15(40.00%) · 중복 9 | 정탐 6/6 · 적시 5/6 · 정밀도 6/14(42.86%) · 중복 8 |

P1의 F90–191과 F192–447이 두 가시 구간을 이룬다. 후자는 F192부터 소지가 보이며 F203 알림까지 영상 시각으로 0.367초다. 이 분모 증가는 관찰 구간에 대한 것이며 물리적 사건 수와 시작 시각은 미확정이다. P2·P3·P4·N5의 정답은 동일하다. 두 채점 방식에 배경·근거 불일치·미검수 알림은 0건이다. P4의 첫 알림 F2693(+1.133초)과 선행 접촉 구간의 무알림을 유지했다. P2는 +8.800초, 팔 뻗기 F7110은 `CLEAR`였다.

두 구성에 같은 경계를 적용하면 F203은 양쪽에서 발생한다. `0331a02`는 같은 시퀀스의 F375 중복만 줄였고 기존 첫 정탐 다섯 프레임을 보존해 연구 기준으로 유지한다. 관찰된 놓음·재소지, 새 소지자, 별도 칼, 관찰 단절의 회귀 테스트 12개가 통과했다. 전체 363개 중 361개 통과, 2개 건너뜀이다. 시퀀스 경계 적용의 실제 출력 지연은 미측정이다. `0331a02`의 이전 4K 120초 구간과 `48d12f9`의 원본 전체 853.154초 실측을 아래에 각각 보존한다. 이 자료와 같은 촬영의 연속 원본은 개발·오류 분석에 사용된 회귀 범위다.

**A 회수.** 사용자 보고상 KD 학습은 완료됐다. 로컬 사본과 이관 인덱스에서 Teacher·적응 모델·KD Student·비증류 대조군의 최종 가중치와 완료 기록을 확보하지 못했다. D1을 유지한다. 새 모델의 개발 비교, P2의 초기 2초와 팔 뻗기 개선, 독립 촬영·라이브 입력 성능은 미검증이다.

## 2026-12-01 — 알림 이력과 관찰 불확실성 분리

`63369b5`의 11/24 관찰 집기 기준은 중복 10건이다. 과거 14건을 프레임별로 대조했고, 현재의 10건은 모두 같은 사람 ID에서 칼 ID가 바뀌었다. 같은 쌍의 재확정은 0건이다. 별도로 돌린 기존 두 이력 옵션에서 현재 10건의 이력 생성·연결 실패와 공백을 확인했다. 예를 들어 P4의 F3015는 직전 정탐의 칼 ID가 달라지면서 공백이 5초에서 9초로 바뀌었다.

같은 1,182개 검출·PTS와 정답에서 [3초 관찰 불확실성 이력](../configs/replay/p430-cctv-b5-d1-unknown-history.json)은 기존 첫 정탐 5개와 적시 4개를 모두 유지했다. 정밀도는 5/15(33.33%)에서 5/13(38.46%)로, 중복은 10건에서 8건으로 바뀌었다. 두 구성의 기타 오알림은 0건이다. P4 선행 접촉은 계속 억제됐으며 정탐 F2693은 영상 기준 1.133초로 동일했다. 줄어든 두 건 중 F203은 편집본의 잘린 경계를 가로지르므로 제외된 원본 구간의 물리적 연속성은 미검증이다. 11/24는 개발에 사용한 편집본의 회귀 평가다. 11/17·11/19 개발 컷에서는 기존 정탐·적시·중복 수가 같았다.

기존 구성의 판정·알림 파일이 바이트 단위로 재현됐다. 양쪽의 파일 재생에서 기본 쌍 투표, 상태와 사람–칼 연결을 합계 1,340개 프레임에서 대조했다. 정지 소지, 실제 놓음·재소지, 소유권 이동과 되돌아옴, 다른 칼, 관찰 단절과 만료를 포함한 새 회귀 테스트 12개가 통과했다. 저장소 전체 363개 중 361개가 통과했고 2개는 건너뛰었다.

**Orin 편집본 실측.** Jetson Orin Nano Super 25 W에서 1080p 편집본을 4 Hz·1배속으로 입력했다. 1,182/1,182 슬롯, 295.430초, 출력 p95 222.46 ms, 누락·조치 오류 0을 기록했다. 검출 파일 해시와 원본 프레임·PTS는 기존 집기 설정과 일치했다. 정답 5건, 실제 출력 기준 2초 이내 4건, 정밀도 5/13(38.46%)으로 재생 비교와 일치했다. 실제 P4는 +1.337초로 이전 +1.339초와 같은 원본 프레임에서 알렸다. P2는 실제 +8.987초에 알렸고, 팔 뻗기 표본 F7110은 여전히 `CLEAR`였다. 적시 재현율과 정밀도는 각 90% 목표에 미달했다.

**Orin 4K 처리.** 같은 NVDEC·한 샘플 미리 읽기로 원본 `[60,180)`을 4 Hz·1배속 실행했다. 원본 프레임·PTS 및 검출 해시가 기존 집기 실행과 일치했다. 480/480 슬롯, 벽시계 119.934초, 전체 p95 203.67 ms, 마지막 30초 p95 198.26 ms, 마지막 출력 182.82 ms, 누락·조치 오류 0을 확인해 구간의 지속 처리 기준을 충족했다. 250 ms를 초과한 슬롯은 14개였다. 4K 구간의 알림 정확도와 선정 설정의 원본 전체·라이브 입력 성능은 미측정이다. 원본 전체 853.154초 실측의 설정은 `48d12f9`다.

**선정 범위.** 개발 재생과 보드 실행의 비교 기준을 충족해 새 설정을 연구 프로파일로 적용했다. 시연은 실제 Orin 이벤트에 연결했고 처리 지연은 페이스드 원시 로그로 산정했다. 사용자 보고상 KD 학습은 완료됐으며, 승인 경로 상태 변화나 산출물 전달이 확인되면 최종 Teacher·KD Student 및 비증류 체크포인트와 완료 로그의 A 비교를 진행한다. 독립 촬영의 일반화 성능은 미검증이다.

## 2026-12-01 — 후속 소지 판단과 P2 검출 진단

**B 실측.** `48d12f9`를 기준선으로 보존했다. 11/17과 11/19의 개발 영상과 이전에 본 11/24 편집본을 같은 검출과 정답으로 재생했다. 같은 D1 검출을 쓴 실제 11/24 Orin 1배속 비교도 수행했다. 검출 JSONL과 1,182개 원본 프레임·PTS가 같았고 누락 및 기록 오류가 없었다. 5개 사건 중 실제 출력 기준 2초 적시는 두 조건 모두 4개였다. 집기 조건은 선행 탁자 접촉을 포함한 중복 외 오알림 4건을 제거했다. P4는 첫 올바른 경보가 시작 후 1.339초, P2는 8.983초였다.

| D1 실제 알림 | 2초 내 정탐, 영상 / 실제 출력 | 정밀도 | 중복 / 기타 FP | 1080p 출력 p95 |
| --- | ---: | ---: | ---: | ---: |
| 기존 B5 | 4/5 / 4/5 | 5/23 = 21.74% | 14 / 4 | 225.48 ms |
| 집기 조건 B5 | 4/5 / 4/5 | 5/15 = 33.33% | 10 / 0 | 224.65 ms |

**사건 이력.** 기준선 중복 14건 중 13건은 같은 사람의 칼 ID 변경이었다. 이전 칼 트랙 만료 9건, 기존 트랙의 일시 미검출 3건, 두 후보 동시 관측 1건이다. 이력 재연결 두 옵션을 추가하고 새 쌍의 독립 투표, 실제 놓음·재소지·다른 칼·소유자 변경·손목 관측 끊김의 회귀 조건을 확인했다. 고정 실제 로그에서 두 이력 조건은 집기 조건에 비해 오알림을 추가로 줄이지 못해 연구 프로파일에는 집기 조건만 사용한다. [선정 설정](../configs/replay/p430-cctv-b5-d1-observed-pickup.json)

**A 단계 진단.** Orin FP16에서 최초 2초의 고정 8프레임과 팔 뻗기 프레임을 계측했다. CUDA Graph는 단계 출력 계측에서 껐으며 처리 지연 평가에는 이 실행을 사용하지 않았다. D1·MIX70 모두 P2 각 프레임에 위치 IoU 0.50 이상의 원시 후보가 있었다. 최초 단계의 0.05 기준 아래인 프레임은 D1 5/8, MIX70 4/8이었다. D1 F630은 타일 내부 NMS, D1 F623과 MIX70 F615·F623·F630은 최종 병합 NMS에서 올바른 위치 후보를 잃었다. 타일 내부 경계에 의한 엄격 후보 제거는 이 표본에서 확인되지 않았다. 엄격 후보가 병합 뒤 남은 프레임은 D1 F600(0.12683), MIX70 F608(0.13843) 하나씩이었으며 운영점에 미달했다. 237초 팔 뻗기의 최고 원시 엄격 점수 역시 0.05 아래였다. 앞선 개발 클립의 손목 보조 약한 후보는 보행 확인 표본 3/6을 개선하지 못했고 탁자 오알림을 1건 늘렸다. 보강 크롭은 보행 표본에서 발동 조건을 충족하지 못했고 탁자 5회에서 후보를 운영점 위로 올리지 못했다. 검출 A 수정의 채택 근거는 확보되지 않았다.

**4K 재확인.** 동일 4K NVDEC·한 샘플 미리 읽기와 25 W Orin에서 원본 `[60,180)`을 다시 실행했다. 집기 조건은 같은 480개 프레임 번호·PTS 및 동일 검출 JSONL과 누락·조치 오류 0을 기록했다. 벽시계 119.941초, 전체 출력 p95 208.62 ms, 마지막 30초 p95 201.91 ms, 마지막 출력 189.17 ms로 기존 120초 기준을 충족했다. 원본 전체의 별도 장시간 증거는 아래의 기준 구성 기록에 있다.

**판정.** 영상 및 실제 출력 적시 재현율 80%와 정밀도 33.33%는 각각 90% 목표에 미달했다. 사용자가 KD 학습 완료를 보고했다. 승인 SSH의 사용자 인증 전 연결 거절과 VPN 645로 현재 서버의 종료 기록 및 가중치 회수·비교가 차단됐다. 독립 촬영의 일반화 정확도와 최종 구성의 라이브 알림은 미검증이다.

## 2026-12-01 — 기존 학습 자산과 관계별 B5 통합

기존 `ca577ca`의 검출·알림 원시 로그를 보존했다. D1·MIX70·저편향 YOLO26n과 포즈 가중치의 해시와 클래스를 검증했다. 승인된 연구실 서버는 SSH 핸드셰이크 전에 연결이 거절됐고 승인 VPN 프로파일의 재접속도 실패했다. Teacher 마지막으로 회수한 로컬 영수증은 10/50 epoch이며 후속 적응·KD Student의 완료 또는 최종 체크포인트는 확인하지 못했다. 기존 KD 합성 실행은 학습 경로의 증거로만 남긴다. 승인 개발 자료의 11/17·19 원본 및 이미지 분할만 후보·임계값 결정에 사용했다. 11/24 편집본은 이전 결함 분석에 이미 사용돼 이번에도 탐색적 비교다.

### Orin 개발 A 비교

승인된 튜닝 이미지 298장과 확인 이미지 287장을 가중치와 해시를 대조해 재사용했다. 칼 출력 하한 0.05와 IoU 0.50에서 평가했다. 타일 후보는 같은 가중치로 중앙 6타일과 전체 화면 1장을 처리한다. 개발 튜닝에서 정밀도 0.80과 음성 프레임 오탐 비율 5%를 선별 조건으로 두고 6개 임계값만 비교했다. 확인셋에서는 튜닝에서 고른 동일 운영점의 값을 기록했다.

| 프로파일 | 운영점 | 확인 TP / FP / FN | 소형 TP / 58 | 음성 오탐 / 147 | 확인 칼 P / R / F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| D1 전체 화면 | 0.288373 | 6 / 2 / 134 | 1 | 0 | 75.00 / 4.29 / 8.11% |
| D1 전체 + 6타일 | 0.25 | 85 / 27 / 55 | 50 | 1 | 75.89 / 60.71 / 67.46% |
| MIX70 전체 + 6타일 | 0.288373 | 98 / 25 / 42 | 49 | 7 | 79.67 / 70.00 / 74.52% |
| 저편향 전체 + 6타일 | 0.35 | 78 / 38 / 62 | 33 | 4 | 67.24 / 55.71 / 60.94% |

확인 단계에서 두 선별 조건을 모두 통과한 프로파일은 없었다. F1이 가장 높은 MIX70과 소형 검출·음성 오탐에서 상대적으로 유리한 D1의 혼합 입력을 통합 비교 후보로 유지했다. 음성 프레임 오탐 비율은 사건 알림 정밀도와 구분한다.

### 동일 검출에 대한 B와 개발 클립

기존 전체·타일 D1의 각각 동일한 검출 로그에 B3·B5를 적용했다. 기존 B3 이벤트는 바이트까지 재현했다. 전체 화면의 적시 알림은 2/5→3/5, 정밀도는 5/9→5/14였다. 타일의 적시 알림은 2/5→4/5, 정밀도는 3/14→4/16이었다. B3에서 놓쳤던 타일 P3·P4의 적시 소지 알림이 B5에서 기록됐다. 이 비교의 B5는 저장 로그 리플레이 값이다.

11/17·19 개발 클립의 고정 검출로 비교했을 때 두 모델 모두 탁자 주변 통과 장면의 오경보가 B3의 1건에서 B5의 0건이 됐다. 보행 소지는 관찰 시작 후 D1 B5에서 0.36초, MIX70 B5에서 1.36초에 맞는 알림이 있었다. 새 소지자가 0.96초만 보이는 전달 구간의 적시 알림은 두 B5 모두 없었다. 선택형 재무장 보호는 이 데이터에서 정탐과 오경보 총계가 같아 통합 프로파일에서 기본값 `false`를 사용한다. 손목 가시성이 낮은 경우 근접 기하 단서로 인한 오판, 객체 추적 단절로 인한 중복은 남는다.

### Orin 1080p 편집본의 통합 A→B 실측

세 프로파일을 Orin Nano 25 W에서 4 Hz·1배속·동기 JPEG로 각각 재실행했다. 295.3초 편집본의 전체 1,182슬롯은 모든 구성에서 유효했고, 스냅샷 및 기록 오류는 없었다. 타이틀 27.0초를 제외한 268.3초의 사건을 원본 시간 및 박스 근거와 일대일로 대응했다. 실제 출력의 적시 재현율은 해당 알림의 실측 처리 지연을 추가한 값이다.

| 프로파일 | 칼 TP/FP/FN | 칼 정밀도 / 재현율 / AP50 | 원본 / 출력 R@2s | 알림 정밀도 | 오알림 | 출력 지연 p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 전체+B3 기준선 | 2/1/26 | 66.67 / 7.14 / 11.39% | 2/5 / 2/5 | 5/9 = 55.56% | 4 | 78.25 ms |
| MIX70 전체+6타일+B5 | 18/5/10 | 78.26 / 64.29 / 65.43% | 4/5 / 4/5 | 5/28 = 17.86% | 23 | 229.08 ms |
| D1 전체+6타일+B5 | 13/5/15 | 72.22 / 46.43 / 55.30% | 4/5 / 4/5 | 5/23 = 21.74% | 18 | 225.48 ms |

세 구성 모두 사람 정답 35개를 검출했다. 칼 IoU 0.50의 희소 A 표본과 사건 경보의 위치 판정(칼 IoU 0.20)은 별도 계산했다. 초기 2초의 엄격한 사람–칼 연결은 B3 16/41, MIX70 B5 15/41, D1 B5 9/41이다. 두 B5는 P3 집기, P4의 두 사람과 N5의 일시 가림 사건을 기한 내 알렸고 P2 이동 소지에서 8개의 초기 검수 프레임 모두 올바른 칼을 놓쳤다. D1 P2 출력은 시작 후 8.985초였다. N5 이후 237.00초 팔 뻗기 예시에서 두 B5에서도 칼이 검출되지 않았다.

D1 B5는 중복 14, 배경 3, 잘못된 근거 1건을 냈다. MIX70 B5는 중복 17, 배경 3, 잘못된 근거 2건을 구별했고 내려놓는 동작의 오알림 한 건은 원본에서도 두 유형 사이의 판정이 어려웠다. 이미 해당 사건의 일대일 대응이 완료돼 전체 오알림과 정밀도 분모는 확정된다. 두 B5 모두 90%인 적시 재현율과 정밀도 목표에 **미달**했다. 이 한 장면 비교와 5개의 사건은 독립 현장 일반화에 **미검증**이다.

D1 중복 가운데 13건은 같은 사람에서 칼 추적 ID만 바뀐 경우였고, 1건은 같은 쌍을 다시 확정한 경우였다. 오류 확인 후 같은 편집본의 고정 검출로 기존 손목 재알림 억제를 사후 재생했다. 오알림은 18→4건, 정밀도는 21.74→55.56%였으나 영상 시간 기준 적시 재현율은 4/5→3/5였다. 탁자 접촉의 선행 오알림이 P4의 올바른 최초 경보를 0.867→4.367초로 늦췄다. 실측 최종 비교는 끈 설정을 유지한다.

### 4K 원본의 직렬 처리

편집본이 나온 동일한 P430 3840×2160 HEVC 25 fps 파일에서 원본 시각 `[60,180)`을 비교했다. 원본의 가시 소지가 편집 컷보다 앞선 구간이 있어 이 시간축에서는 편집본 정답을 재사용하지 않았다. 표는 파일에 실제 기록한 처리 결과다. 초기 구간 접근과 모델 예열은 1배속 시계 시작 전에 수행했다.

| 직렬 프로파일 | 유효 / 예정 슬롯 | 벽시계 | 출력 p95 / 마지막 출력 지연 | 250 ms 초과 |
| --- | ---: | ---: | ---: | ---: |
| D1 전체+B3 기준선 | 480/480 | 121.86초 | 1,697.46 / 1,708.48 ms | 459/480 |
| MIX70 전체+6타일+B5 | 480/480 | 136.98초 | 16,208.46 / 16,918.91 ms | 480/480 |
| D1 전체+6타일+B5 | 480/480 | 135.88초 | 15,209.58 / 15,846.69 ms | 480/480 |

세 구성에서 누락과 기록 오류는 0건이었다. 후보 두 구성의 출력 지연은 마지막 30초에도 증가했고 직렬 경로는 이 원본의 4 Hz 지속 처리 기준에 **미달**했다. 디코딩을 포함한 실제 출력 지연을 사용하고 검출기 실행 시간과 구별했다.

같은 원본에서 편집에 들어오지 않은 탁자 음성 `[460,484)`에는 96개 샘플의 프레임·PTS를 미리 고정했다. 세 구성의 로그는 모두 같은 96개와 일치했다. 오알림은 기준선 0건, D1 B5 0건, MIX70 B5 1건이었다. 이 한 건은 빈 손의 칼 오검출이 손목 단서를 통과한 사례다. 양성 사건 수나 다른 촬영의 일반화에는 이 24초를 사용하지 않는다.

### 4K 원본 4 Hz 미리 읽기와 하드웨어 디코딩 확인

소프트웨어 디코더의 다음 분석 프레임 한 장을 추론과 겹쳤다. 세 번의 실행 모두 직렬 실행과 480개 원본 프레임·PTS, 검출·판단 SHA-256, 이벤트의 의미와 JPEG 내용이 일치했다. 종료 시점의 출력 경과가 줄었으나 세 구성 모두 전체와 마지막 30초의 지연 조건을 초과했다.

| 소프트웨어 미리 읽기 프로파일 | 유효 / 예정 슬롯 | 벽시계 | 전체 / 마지막 30초 p95 | 마지막 지연 | 250 ms 초과 |
| --- | ---: | ---: | ---: | ---: | ---: |
| D1 전체+B3 기준선 | 480/480 | 120.679초 | 708.08 / 796.69 ms | 605.84 ms | 256 |
| D1 전체+6타일+B5 | 480/480 | 120.620초 | 736.17 / 857.33 ms | 640.94 ms | 238 |
| MIX70 전체+6타일+B5 | 480/480 | 120.484초 | 496.53 / 399.95 ms | 446.14 ms | 166 |

별도 NVDEC 확인에서 같은 원본의 처음 75초를 GStreamer NVIDIA 하드웨어 디코더로 읽었다. 1,876프레임을 40.634초(46.17fps)에 디코딩했고, 4 Hz에서 고른 300개 원본 프레임 번호와 PTS는 소프트웨어의 비교표와 1ns 허용 폭 내에서 모두 일치했다. 이 값은 디코딩만 포함한다.

소프트웨어 미리 읽기 3 Hz 재시험은 같은 원본·구간에서 세 구성 모두 360/360 유효 슬롯 및 누락·조치 오류 0건을 기록했다. 세 구성 모두 333.33 ms의 지연 한도와 120.5초의 벽시계를 함께 적용한 지속 처리 판정에 미달했다. MIX70은 벽시계와 마지막 출력 지연을 충족했다.

| 소프트웨어 미리 읽기 3 Hz | 벽시계 | 전체 / 마지막 30초 출력 p95 | 마지막 출력 지연 |
| --- | ---: | ---: | ---: |
| D1 전체+B3 기준선 | 123.480초 | 3,050.22 / 3,184.72 ms | 3,326.57 ms |
| D1 전체+6타일+B5 | 121.533초 | 1,323.01 / 1,445.05 ms | 1,562.75 ms |
| MIX70 전체+6타일+B5 | 120.337초 | 742.98 / 989.49 ms | 260.78 ms |

### 4K 원본에 연결한 NVDEC와 추론

하드웨어 디코딩과 두 프레임의 원시 앱 싱크만으로는 4 Hz를 유지하지 못했다. 세 번 모두 소프트웨어와 같은 480개 원본 프레임 번호·PTS를 유효하게 처리했고 조치 오류는 없었다.

| 하드웨어 디코딩, 선택 샘플 준비 직렬 | 벽시계 | 전체 / 마지막 30초 출력 p95 | 마지막 출력 지연 |
| --- | ---: | ---: | ---: |
| D1 전체+B3 기준선 | 126.226초 | 5,985.83 / 6,257.08 ms | 6,332.38 ms |
| D1 전체+6타일+B5 | 180.100초 | 57,364.17 / 59,503.86 ms | 60,201.36 ms |
| MIX70 전체+6타일+B5 | 177.350초 | 54,785.81 / 56,750.42 ms | 57,452.66 ms |

D1의 연속된 분석 시작 간격에서 이전 프레임 처리를 뺀 중앙값은 203.16 ms였고, 처리 자체의 중앙값은 166.08 ms였다. 두 단계를 겹칠 필요가 있어 다음 분석 프레임 한 장의 가져오기와 BGR 변환을 별도 작업에서 수행했다. 시스템은 원본 시각에 맞춰 이를 소비한다. 입력 디코더 사이에서 같은 원본 프레임 번호와 PTS를 얻었지만 일부 픽셀과 검출 값이 달라졌다. 따라서 원본의 처리 속도 확인과 편집본에서 얻은 사건 정량을 각각 해당 경로의 결과로 해석한다.

선택 샘플 준비를 겹친 D1+B5 실행은 120초 구간의 480개 전부 유효, 누락·조치 오류 0, 벽시계 119.935초, 출력 지연 p95 214.23 ms, 마지막 30초 p95 200.24 ms, 마지막 지연 184.58 ms를 기록했다. 250 ms를 넘은 슬롯은 17/480개이고 첫 30초의 p95는 295.45 ms였다. 사전에 정한 전 구간 및 끝부분 기준을 통과했다. 미리 읽기 전후 원본 시간·검출·판단, 경로를 제외한 사건 값과 JPEG 해시가 일치했다. 이 결과와 편집본에서 두 B5 중 더 높은 사건 정밀도를 근거로 D1+B5를 연구 프로파일로 선택했다.

| 하드웨어 디코딩과 한 샘플 미리 읽기, 4 Hz | 벽시계 | 전체 / 마지막 30초 출력 p95 | 마지막 출력 지연 | 250 ms 초과 | 120초 판정 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| D1 전체+B3 기준선 | 119.817초 | 89.38 / 84.14 ms | 66.52 ms | 1 | 통과 |
| D1 전체+6타일+B5 | 119.935초 | 214.23 / 200.24 ms | 184.58 ms | 17 | 통과 |
| MIX70 전체+6타일+B5 | 119.924초 | 214.38 / 201.46 ms | 173.95 ms | 16 | 통과 |

세 실행에서 480/480 유효 슬롯, 누락·조치 오류 0, OpenCV와 같은 원본 프레임 및 PTS를 확인했다. 같은 하드웨어 입력의 직렬과 미리 읽기 사이에서 검출·판단·알림·스냅샷 증거가 모두 일치했다.

### 선정 D1+B5의 4K 원본 전체 검증

Jetson Orin Nano 25 W에서 같은 D1+B5를 4 Hz·1배속 NVDEC와 선택 프레임 한 장 미리 읽기로 원본의 끝까지 처리했다. 사전 기준은 전체 3,413개의 유효 슬롯, 누락·조치 오류 0, 벽시계 853.654초 이하, 전체 p95·마지막 30초 p95·마지막 출력 각각 250 ms 이하다. 21,332프레임을 디코딩했고 분석 슬롯 3,413/3,413의 원본 프레임 번호와 PTS가 독립 OpenCV 전수 디코딩과 일치했다. PTS 최대 차이는 0 ns였다.

| 4K 전체 원본 시계 | 벽시계 | 전체 p95 | 마지막 30초 p95 | 마지막 출력 | 250 ms 초과 / 최대 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 853.154초 | 853.227초 | 242.35 ms | 237.73 ms | 192.02 ms | 101/3,413 / 675.77 ms |

파일 4 Hz 1배속 지속 처리 조건을 **달성**했다. 예열 11.770초는 재생 시계 시작 전이었다. 전체/마지막 30초 기준을 충족했고 개별 샘플의 250 ms 초과도 기록했다. 31개의 원시 경보가 있었고 이 4K 시간축에는 사건별 손 소지 정답을 붙이지 않았다. 다섯 사건의 90% 적시 재현율과 90% 정밀도는 1080p 편집본에서 각각 **미달**이다. 독립 촬영 정확도, 최종 Teacher·KD 가중치 및 라이브 RTSP·외부 경보의 최종 구성은 **미검증**이다.

## 2026-12-01 — 고정형 CCTV A·B 실제 편집본 실행

P430 편집본 `p430-20261124`는 1920×1080, 30 fps, 프레임 8,859개, 295.3초다. 시나리오 구분용 타이틀 9개(27.0초)를 B 평가에서 제외해 268.3초를 채점했다. 모형 칼을 사용한 연출 영상이다. 11월 24일은 편집본·시나리오 문서의 식별일이며, 카메라 OSD에 11월 23일로 표시된 구간이 있어 평가 시간은 편집 원본의 PTS를 사용했다.

원본 SHA-256은 `88d76b4a26dc24be05de3e8b427c330fed038753e64b1074d53d47b7a509d10c`, 독립적으로 먼저 작성한 단일 검수자 초안 정답은 `f75e44d72c737bb23c8191c6dcea68138614552266c31b385a9a15e04567d3f8`이다. 공식 평가 승인, 원본 촬영 간 독립성 및 이중 검수는 확인되지 않았다. 다음 값은 한 편집본에 대한 탐색적 실측이며 목표의 적용 범위도 이 자료에 한정한다.

### A. 객체 검출 및 A → B 연결 진단

Orin Nano 25 W, L4T 39.2.0, 동일 4 Hz 및 COCO 사람·D1 칼 가중치를 사용했다. 전체 화면과 1920×1080의 768×640 겹침 타일 여섯 개를 비교했다. 사람 운영점 0.50, 칼 0.288373351, 칼 후보 하한 0.15다. 같은 고정 샘플에서 IoU 0.5 일대일 대응으로 계산했다. 사람은 34개 프레임·35개 객체, 칼은 31개 프레임·28개 객체를 채점했다. 칼 판독이 어려운 3개 프레임은 칼 계산에서만 뺐다. AP50은 모델이 기록한 후보로 계산한 101점 보간 값이다.

| 입력 | 클래스 | TP / FP / FN | 정밀도 | 재현율 | 후보 제한 AP50 |
| --- | --- | --- | --- | --- | --- |
| 전체 | 사람 | 35 / 0 / 0 | 100% | 100% | 100% |
| 6타일 | 사람 | 35 / 0 / 0 | 100% | 100% | 100% |
| 전체 | 칼 | 2 / 1 / 26 | 66.67% | 7.14% | 11.39% |
| 6타일 | 칼 | 8 / 4 / 20 | 66.67% | 28.57% | 46.05% |

발생 시작 후 2초 내 41개 별도 분석 샘플에서 양쪽 상자 모두 IoU 0.5인 B3 사람–칼 연결은 전체 화면 16/41, 타일 5/41이었다. 나머지 25개와 36개에는 올바른 칼 검출이 없었다. 고정 간격 객체 검출 표본에서 타일의 재현율이 올랐지만 사건 시작부의 증거는 감소했다.

| 소지 사건 | 정답 샘플 | 전체 / 타일 올바른 연결 | 최초 칼 일치(시작 후 초), 전체 / 타일 | 칼 관측 누락 연속 최대 슬롯, 전체 / 타일 |
| --- | --- | --- | --- | --- |
| P1 정지 | 9 | 9 / 1 | 0.000 / 0.767 | 0 / 5 |
| P2 이동 | 8 | 0 / 0 | 미관측 / 미관측 | 8 / 8 |
| P3 집기 | 8 | 4 / 1 | 0.833 / 0.333 | 3 / 6 |
| P4 두 사람 | 8 | 3 / 0 | 0.633 / 미관측 | 2 / 8 |
| N5 일시 가림 | 8 | 0 / 3 | 미관측 / 0.200 | 8 / 4 |

한 슬롯은 0.25초다. 연속 최대값은 주석한 샘플에서 확인한 공백 규모이며 전체 영상의 연속 검출 공백은 미측정이다.

연속 N5 사건 중 팔을 몸통 밖으로 뻗었던 237.000초(프레임 7110)에서는 두 조건 모두 사람 IoU 0.959, 올바른 칼 검출 0건, B3 `CLEAR`였다. 타일에서 나온 점수 0.161의 칼 후보는 바닥에 위치해 정답 칼과 IoU 0이었다. 팔 뻗기를 평가 대상에 남긴 대표 누락으로 기록한다.

### B. 손 소지 사건과 알림

평가 가능한 손 소지 사건은 P1·P2·P3·P4·N5 총 5건이다. 처음 보이는 컷에서 이미 손에 든 P1·N5는 편집 영상의 첫 가시 프레임을 시작으로 사용했다. 같은 영상의 양성 구간과 사람·칼 근거를 일대일로 대응했다. 시간 호환 폭은 조기·지연 모두 0초, 사람 IoU 0.5, 칼 IoU 0.2다. 작은 칼 위치를 확인하는 사건 평가의 완화 IoU이므로 A와 시작부 연결 진단에 쓴 IoU 0.5와 구분한다. 시작부에 없던 근거는 알림 시점의 원본을 보고 검수했다. 위치 미확인 알림은 최종 표에서 0건이다.

| 검출 입력 / 판단 | 2초 내 / 지연 / 미대응 사건 | R@2s | TP / 전체 알림 | 알림 정밀도 | FP (중복 / 배경 / 위치 오류) | FP/시간 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 전체 / B0 | 3 / 2 / 0 | 60% | 5 / 16 | 31.25% | 11 (10 / 1 / 0) | 147.60 |
| 전체 / B3 | 2 / 3 / 0 | 40% | 5 / 9 | 55.56% | 4 (3 / 1 / 0) | 53.67 |
| 6타일 / B0 | 3 / 2 / 0 | 60% | 5 / 28 | 17.86% | 23 (19 / 4 / 0) | 308.61 |
| 6타일 / B3 | 2 / 1 / 2 | 40% | 3 / 14 | 21.43% | 11 (9 / 2 / 0) | 147.60 |

B1은 각 검출기에서 B3와 동일한 집계였다. B2의 합계는 B0와 같았으며, 타일의 FP 23건 중 한 건은 판정에서 잘못 고른 위치 증거로 분류됐다. 끝까지 같은 검출을 입력으로 재생했다. B3에서 FP는 전체 11→4, 타일 23→11로 감소했고, 두 조건에서 적시 정답 사건은 3→2로 줄었다. 같은 영상의 알림은 타일의 박스 재현율 증가와 같은 방향으로 개선되지 않았다.

- 적시 대응은 전체+B3에서 P1·P4, 타일+B3에서 P1·N5였다. 타일의 P2·P3는 대응하지 못했다.
- 타일 P3에서 48.267초에 탁자 위에 놓인 칼로 알림이 발생했다. 51.167초에 사람이 집기 시작했지만 이후 분석 샘플에서도 `CONFIRMED`가 이어져 새로운 올바른 알림이 발생하지 않았다.
- 타일 P4에서 집기 전 88.000초에 오알림이 났다. 88.633초에 실제 소지가 시작되고 88.767초 분석 샘플에서 `COOLDOWN`이 됐다. 올바른 위치의 첫 알림은 100.767초로 약 12.133초 늦었다.

**R@2s ≥ 90%와 알림 정밀도 ≥ 90%는 모두 미달**이다. 이 편집본에서는 전체+B3가 같은 적시 재현율과 더 높은 알림 정밀도·낮은 지연을 보인 비교 기준이다. 6타일은 고정 박스 표본에서 좋아진 부분과 사건 시작부 성능 손실을 확인한 실험으로 보존한다. 이번 비교 후 임계값을 다시 맞추지 않았다. 배포 후보 확정을 위한 독립 반복 검증과 공식 정답 승인은 필요하다.

### 1배속 파일 지속 처리

Orin Nano 25 W에서 두 B3 조건을 파일 4 Hz, 같은 병렬 스냅샷 기록으로 실행했다. 각각 8,859프레임을 디코딩하고 예정 분석 슬롯 1,182개를 모두 처리했다. 무효 프레임, 누락 슬롯 및 조치 오류는 0개였다. 분석 전 첫 검출 예열은 전체 10.882초, 타일 10.913초였으며 아래 측정 시간에서 빠진다.

| 실행 | 1배속 측정 시간 | 프레임 처리 p95 | 소스 예정 → 기록 완료 p95 | 250 ms 초과 | 1분 단위 출력 지연 p95, 처음 → 끝 | 스냅샷 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 전체+B3 | 295.333초 | 78.74 ms | 79.45 ms | 2 / 1,182 | 81.72 → 76.90 ms | 9 |
| 6타일+B3 | 295.422초 | 165.71 ms | 172.49 ms | 8 / 1,182 | 205.60 → 167.88 ms | 14 |

동기 실행에 앱 대기열은 없고 관찰된 지연은 누적되지 않았다. 실제 영상 파일의 4 Hz 지속 처리 목표는 두 조건에서 달성했다. 별도 A-only 전체 화면의 추론 p95는 70.93 ms, 페이스드 타일은 164.75 ms였다. 전체 A-only와 1배속 B3의 검출 로그가 바이트까지 같았고, 두 조건의 B3 재생 판단은 스냅샷 필드를 빼면 실제 실행 사건과 일치했다. 실제 카메라 연속 연결과 물리 GPIO의 시간은 이번 실험에서 미측정이다.

### 산출물과 실행 근거

- [실행과 재평가 명령](controlled-experiment-protocol.md#6-실행과-결과-확인). 소스·가중치·설정 SHA-256과 버전은 각 실행 `summary.json`의 provenance를 보존한다.
- 저장소 비공개 `runs/p430-final-20261201/`의 `baseline-a/`, `baseline-1x/`, `tiles-run/`, `baseline-replay/`, `tiles-replay/`에 원시 검출·판단·사건과 지연 기록이 있다. `baseline-a-box-eval/`, `tiles-box-eval/`에 객체 요약 CSV와 프레임별 박스·연결 JSONL이 있다. `event-comparison/`에 B0~B3 전체 평가표와 원시 매칭이 있다. `pipeline-parity.json`은 실제 실행과 재생 판단의 대조, 스냅샷 재생과 타이틀 경계 상태를 기록한다.
- 상위 작업공간의 비공개 `runs/p430-final-20261201/`에 모델 출력을 열기 전에 작성한 `truth.json`과 후속 위치 확인 `evidence-baseline.json`, `evidence-tiles.json`을 보관한다.
- 같은 비공개 폴더의 `p430-demo-full.mp4`는 타일 전체 8,859프레임, `p430-demo-highlight.mp4`는 성공·탁자 위 칼 오알림·팔 뻗기 누락을 담은 편집 하이라이트 2,250프레임이다. `p430-demo-baseline.mp4`는 전체 화면+B3의 비교용 첫 장면 705프레임이다. 세 결과를 1280×720 30 fps H.264로 압축 후 전체 재디코딩했다. 파일별 `*.receipt.json`에 원본 범위, 해시와 인코딩 조건을 기록했다. 본문 B3 상태는 로그에 기반하며 박스는 설정이 내보낸 검출 후보를 표시한다.

아래 날짜별 기록은 각 실험 당시의 개발·하드웨어 증거다.


<!-- cctv-inference-diagnosis-20261108:begin -->
## 2026-11-08 — CCTV 추론·전처리·매칭 진단 VERIFIED

83장×3checkpoint의 직접PIL추론과cached예측이좌표·score까지일치했다. PIL/파일경로/BGR 18개대조는예측·원RGBpixel이같고, 249개입력의독립640tensor와최대차이는5.96e-8, GT좌표왕복최대오차는1.14e-13px다. 독립NumPy/Ultralytics IoU와fullframe 모든probe matching count가일치하고GT주입은31TP/0FP/0FN이다.

소프트웨어·PC13·해당입력의정의된검사범위VERIFIED이며모든라벨/학습원인·실제P430/Orin 성능검증은아니다. 새학습/제품코드/고정GT·이전결과 변경없음. source별GT·예측중첩127개를개인바탕화면에보관하고Git에는raw이미지를올리지않는다. [CCTV 추론·평가 경로 진단](../reports/evaluation/cctv-inference-diagnosis-2026-11-08/report.md).
<!-- cctv-inference-diagnosis-20261108:end -->

<!-- s1-synthetic-20261108:begin -->
## 2026-11-08 — S1 학습·공통 평가 VERIFIED

- 준비: 합성176장(양성161/음성15·knife163), train12,060/val·test 각1,423. 기존 M2 실사·holdout identity/순서/hash와 고유325개 평가 이미지 보호를 확인했다. 준비 당시210tests(208pass/2skip), 별도 평가12pass는 [실행 기록](../reports/training/s1-synthetic-2026-11-08/report.md)에 보존한다.
- 완료: queue/invocation `passed`, 50 epoch·실제37,700 update, best/last/CSV artifact SHA 확인. 4checkpoint×7셋×2tracks=56개 partition, 각28 fixed/308 threshold행이다.
- 이번 재검산: frozen 입력·GT·이미지·checkpoint·protocol·prediction SHA, 56개 fixed metrics, S1의14개 AP50/AP50–95 재계산과 기존 기준42개 partition 재현이 모두 일치했다. 그림 PNG/SVG/PDF도 생성·확인했다.
- 결과 한계: S1의 일부 공개/합성 Recall 개선은 실제 CCTV 검출 개선으로 이어지지 않았다(모두0/31). 단일 seed/불완전 source·세션 proxy/열린 개발 평가이며 D*·Orin·실제 HOI·독립 final은 미검증이다. [S1 대 M1·M2 결과](../reports/evaluation/s1-synthetic-2026-11-08/report.md).
<!-- s1-synthetic-20261108:end -->

<!-- m2-variants-comparison-20261107:begin -->
## 2026-11-07 — 완료된 M2 변형의 공통 비교 VERIFIED

학습4종의50epoch/37,150update/완료state/best.pt SHA·반입을검증했다. 기존평가10+집계2=12tests/compileall, PC13동일9조건×7셋×2tracks완료(126partitions), confidence693행×2를검증했다. 이전52reference partition의fixed/AP50재현, .25curve=126fixed집계일치, 원입력/모델/예측/프로토콜SHA보존과그림레이아웃을확인했다. source9de95ce+기록된driver SHA다.

새3모델CCTV0/31, 기존M2/960추론1/31이며seed/증강/해상도효과는source별로엇갈린다. 연구용개발평가VERIFIED이고실제Orin비용/실제Holding/물리GPIO/독립final/D*는아니다. [CSV·재검산·재현driver·관측·한계](../reports/evaluation/m2-variants-2026-11-07/report.md).
<!-- m2-variants-comparison-20261107:end -->

<!-- m2-parallel-20261107:begin -->
## 2026-11-07 — 병렬 M2 설정·앙상블 검증

신규3개 profile의 차이를 해상도/증강bundle/seed로 제한하고 공통50epoch·batch16을 검증했다. 관련12tests·compileall 통과. 캐시 앙상블의 source/frame·입력 SHA·COCO/fixed/paired bootstrap 재계산 통과이며, 확대US83에서 TP0/31·FP2로 기존n과 같다. 검수 DB·기존 학습은 유지한다. 필수D0누락 후속평가를 training과 분리해 v2로 교체하고 새waiting/preflight를 확인했다. 세 추가장비 각13tests·전송/동일inventory/초기weight hash·CUDA preflight·실제loader·다수batch 진행을 확인해 실행은 VERIFIED다. PC11 합성960/batch16/FP32 1epoch·validation도 통과했다. 전체50epoch·새모델 정확도·Orin은 아직 미검증이다. [상세 증거](../reports/training/m2-parallel-2026-11-07/report.md).
<!-- m2-parallel-20261107:end -->

<!-- m2-real-20261107:begin -->
## 2026-11-07 — M2 입력·실행 지원 검증

M1 train 문제·불확실88장 제외 + Open Images 별도train594장으로 train11,884/val1,423/test1,423을 준비했다. 기존 holdout 이미지·라벨·identity 순서를 보존하고 source15,545개+US Mock100개+새594개 proxy graph를 검사했다. 신규 보호/기존 source 그룹 교차에 의한 추가 제외는 없었다. RAW-M2-n 단일 선택·hash-bound 승인·격리 source/runtime launcher와 기준 checkpoint 선택 평가를 구현했다.

PC13 ML 전체201tests 실행(199통과/2 optional 비교skip), 평가 환경 비교8+reference1 통과, 실제 데이터 hash/decode/좌표/사본·holdout 보존, compileall·PowerShell parser 통과다. 전체 학습·새 정확도·Orin·독립 final은 이 준비 검증에 포함하지 않는다. M2는50epoch·37,150updates로 M1의35,600과 다르며 순수 정제 ablation이 아니다. [수량·해시·검증·실행 기록](../reports/training/m2-real-2026-11-07/report.md).
실행 후 확인: CUDA preflight passed, M1과 동일 초기 checkpoint/전체학습인자 일치, source06936e8/queue80c14125…로 detached 학습 시작. 실제loader train11,888/batches743/batch16/val1,423/accumulate1 통과, GPU 연산 중이다. dependent 평가 worker의 환경·reference/확대suite hash preflight와 waiting 상태를 확인했다. 전체50epoch·37,150update·후속 정확도는 아직 미검증이다.
추가 실행 검증: 첫1/50epoch의 train·validation과 results.csv 1행 저장, 실제743updates를 확인했다. 전체50epoch 완료·새 정확도 결론은 아직 아니다.
<!-- m2-real-20261107:end -->

<!-- roboflow-cctv-v3-20261107:begin -->
## 2026-11-07 — CCTV V3 제한 감사·7장 검수 후보 준비

50장 주석에서 47장 이미지를 확보해 SHA/decode/치수/knife 좌표를 검사했다. 칼 40장·44 boxes, 기존 15,645개 참조와 exact byte 중복 0 / dHash≤4 후보 14장 / 보호 그룹 직접 연결 4장을 확인했다. 표본 내부 원 split 교차 유사 pair는 2쌍이다. 동일 byte가 아니라는 이유로 새 자료로 승인하지 않는다.

7장 선별 팩과 40장 감사 팩을 별도 QA DB의 기존 ReviewStore로 로드하고, 이미지 hash·빈 reviewer·reviews/history 0을 확인했다. PC13의 기존 image screening 5개+review web 7개 테스트가 통과했다. 원 source 참조·운영 config hash는 불변이다. 운영 ReviewStore/판정/배정·모델·학습 자료는 변경하지 않았다. 실제 사람 판정·운영 등록/모바일 QA·데이터 채택·성능 검증은 남아 있다. [수치·범위·증거](../reports/datasets/roboflow-cctv-v3-2026-11-07/report.md), [사이트 인계](handoffs/2026-11-07-roboflow-cctv-v3-review.md).
<!-- roboflow-cctv-v3-20261107:end -->

<!-- docs-refresh-20261106:begin -->
## 현재 검증 요약 — 2026-11-06

| 대상 | 완료 증거 | 남은 검증 |
|---|---|---|
| RAW 4종·공통 개발 평가 | 각 50 epoch·35,600 update, 8개 모델 조건×6개 개발셋, 960 추론 비교 ([보고서](../reports/evaluation/raw-detector-selection-2026-11-06/report.md)) | M2/T1·D*·독립 최종 성능 |
| P430/Orin R1/B3 | main/sub 각각 300 valid frame, metadata·snapshot·mock 경보·표시 ([보고서](../reports/runtime/p430-yolo26n-2026-11-05/report.md)) | 새 모델의 실물 비용·물리 GPIO·독립 사건 성능 |
| HOI/B4 | 합성 CPU·Orin CUDA, sidecar·replay·평가기 연결 ([보고서](../reports/runtime/hoi-b4-integration-2026-11-05/report.md)) | 실제 pair 정답·학습·Holding 및 사건 효과 |
| 추가 GPU 노드 | PC11/12/14 각 32개 테스트, FP32·AMP·재로딩·43개 버전 대조 ([PC11·12](../reports/training/pc11-pc12-cuda-readiness-2026-11-06/report.md), [PC14](../reports/training/pc14-cuda-readiness-2026-11-06/report.md)) | 실제 전체 자료 학습·분산 학습·장시간 실행 |
| 검수 집계 | 20:35 KST 읽기 전용 조회: 준비 3,625 / 판정 2,673 / 정상 2,527 / 보류 146 | 정상 판정은 source 전체 채택·Holding 정답·학습 승인을 뜻하지 않음 |
| 서버 주소 | 11/06 hostname 복구 기록: `pc13.tail37c267.ts.net` | 실제 휴대폰 홈 화면 실행·재부팅 복구 등 기존 미검증 항목 |

아래는 실행 당시의 날짜별 기록이다. 과거 카메라 미연결·첫 학습 대기·실패 상태를 현재 상태로 읽지 않는다. 이번 갱신은 새 제품 테스트·학습·하드웨어 검증이 아닌 문서 점검이다. [점검 목록](../reports/documentation/current-docs-audit-2026-11-06/report.md).
<!-- docs-refresh-20261106:end -->

<!-- pc11-pc12-cuda-ready-20261106:begin -->
2026-11-06 PC11/12 후속: 각기존Python3.12.4·독립clone/venv·source cb5cb700·PC14reference43패키지버전전부일치/추가패키지없음확인(프로젝트제외). 두장치의기존driver610.88유지, 각training15+RAW10+HOI7=32tests·pip check·compile/CLI·CUDA forward/backward·실제YOLO FP32/AMP합성8train/4val/1epoch·best/last생성/재추론·합성G/VG CPU학습후CUDA추론/B4연결VERIFIED. 새SSH Git provenance/repo clean통과. PC11의첫2회pip다운로드시도는중단보존/공식wheel2,532,302,369bytes·SHA3313061c…검증설치로복구했다. 실사정확도·실제HOI CUDA학습·full corpus·DDP·Orin성능은검증하지않았다. [각PC JSON·테스트로그·버전대조](../reports/training/pc11-pc12-cuda-readiness-2026-11-06/report.md).
<!-- pc11-pc12-cuda-ready-20261106:end -->

<!-- pc14-cuda-ready-20261106:begin -->
2026-11-06 후속: 사용자키등록후PC11/12 SSH 인증·whoami·GPU조회VERIFIED(각RTX3060 12288MiB/i9-13900/RAM31.75GiB/driver610.88/C여유196.23·179.42GiB). 이전키인증거부는해결됐다. PC14는cb5cb700독립clone·venv에PC13pin설치/driver유지, pip check·compile·training15+RAW10+HOI7=**32 tests**·CLI·실제CUDA FP32/AMP합성학습8train/4val/1epoch·checkpoint생성/재추론·합성G/VG CUDA추론/B4연결을통과했다. config/font cache의hash보존이동후추론과repo clean, 새SSH Git provenance도확인했다. 실사정확도/full run/Orin성능/실제HOI CUDA학습의증거는아니다. PC11/12학습환경은아직미설치/미검증이다. [환경·검증JSON·테스트로그·경로](../reports/training/pc14-cuda-readiness-2026-11-06/report.md).
<!-- pc14-cuda-ready-20261106:end -->

<!-- gpu-host-connections-20261106:begin -->
2026-11-06 추가 GPU PC 접속 점검: PC14 `pc14@100.69.149.56`는 지정 ED25519 키/BatchMode SSH로 `desktop-bd5oamn\pc14` 인증·원격 명령 실행을 확인했다. i9-13900/RAM31.75GiB/C드라이브 여유143.41GiB/RTX3060 12288MiB·driver560.94/GPU사용0%·메모리0MiB(snapshot), Python3.12.4를 읽기 전용 확인했다. 기본 Anaconda 환경에는 torch/torchvision/ultralytics/OpenCV가 없고 git은PATH에서발견되지않았다. CUDA kernel/학습준비완료는미검증이다. PC11 `pc11@100.120.195.40`/PC12 `pc12@100.78.203.54`는SSH까지응답하나동일키의인증은거부됐다. 공개키등록이필요하며GPU/런타임은미검증이다. 설치·원격설정·데이터전송·학습은실행하지않았다.
<!-- gpu-host-connections-20261106:end -->

<!-- reviewed-next-training-20261106:begin -->
2026-11-06 검수 후속: SQLite read-only transaction/팩·이미지hash·기존RAWgroup·bbox대조로 정상2,527장(고유SHA2,527), 기존학습정상1,805/보류88/새실사직접검사후보39를 확인했다. 새39의전체전이적그룹검사·materialization은미완료다. 기존평가source e295586/격리venv에서US Mock정상83장·31GT·52음성·16sequence에대해5모델조건실제inference/집계passed, sourcehash보존을확인했다. M1-n640 TP0/31·FP2,960 TP1/31·FP2다. threshold캐시진단도완료했으며운영설정/리뷰DB/기존split은수정하지않았다. v1suite정책누락은inference전실패보존/v2정확한정책으로통과. 새전체학습·Orin교체·최종사건평가는미실행이며186테스트는이전실행기록이다. [수치·raw·해시·한계](../reports/datasets/reviewed-next-training-2026-11-06/report.md).
<!-- reviewed-next-training-20261106:end -->

<!-- raw-results-20261106:begin -->
2026-11-06: RAW4모델50epoch/각35600 updates/queue passed, 체크포인트·invocationhash 확인. AP8×6기존캐시재검증·predict8×6완료·원본162파일hash보존·수정source e295586의PC13평가venv 전체186 tests/22.970초/skip0 통과. 같은640-trained M1-n/s의960추론2×6도passed다. source별CSV·모든protocol·학습환경/CSV·그림과한계는 [공통결과](../reports/evaluation/raw-detector-selection-2026-11-06/report.md)에있다. 새데이터/모델학습·최종D*·실제사건정확도·M1/960 Orin비용은미검증/미실행으로구분했다. PC14 tailnet/SSH응답만확인했고계정인증/GPU는아직미검증이다.
<!-- raw-results-20261106:end -->

<!-- p430-live-confirmed-20261105:begin -->
2026-11-05 실제CCTV: auth200·sub640×360/120frame·main3840×2160/60frame probe와 각각YOLO26n/B3 300valid frames/action error0을 확인했다. local GUI30frame smoke·지속표시591frame/활성 창·사용자 실제화면 확인까지 통과했다. core8a52fc8 PC13 평가venv 전체184 tests/17.553초/skip0 통과. 로컬 관련RTSP3 tests·viewer help/compile 통과. 로컬 전체HTTP Win10053 오류1/skip2 및 Orin 전체 선택pi_heif 누락 오류1/skip2는 미통과로 남겼다. [간단LAN 기록](cctv-local-network-setup.md), [raw 위치·성능 측정 경계·한계](../reports/runtime/p430-yolo26n-2026-11-05/report.md). 정확도/HOI/GPIO/WAN 제거/재부팅·장시간 안정성은 승격하지 않는다.
<!-- p430-live-confirmed-20261105:end -->

<!-- p430-yolo-deployment-20261105:begin -->
2026-11-05 후속: Save 후 Orin RTSP200/554·8000 open을 확인했다. sub decode0frame와 authenticated DESCRIBE401은 실패로 보존한다. 신규RAW-R1-n SHA 전송 일치, Orin GPU 파일53 valid frames/B3/event2/snapshot2/action error0/exit0은 통과했다. 실제CCTV·HOI 정확도/물리GPIO/FPS·WAN 제거/재부팅은 미검증이다. [설정·범위·원시 위치](../reports/runtime/p430-yolo26n-2026-11-05/report.md). 코드 변경 없이 실제 배포/파일 통합을 검증했으므로 전체 테스트를 불필요하게 반복하지 않았다.
<!-- p430-yolo-deployment-20261105:end -->

<!-- p430-lan-diagnosis-20261105:begin -->
2026-11-05 P430: 실제 Orin 유선 경로·ARP/MAC 일치·ping2/2를 확인했다. 노트북과 Orin에서9000 open,554/8000/80/443 connection refused를 재현했다. Client의RTSP/ONVIF 체크 표시만 확인했으며 Save 적용·RTSP 인증/영상·추론·WAN 제거·GPIO는 미검증이다. 코드/드라이버/네트워크 변경 없이 진단했고 [실측·후속 절차](p430-camera-setup.md)를 기록했다.
<!-- p430-lan-diagnosis-20261105:end -->

<!-- november-integration-evidence-20261105:begin -->
2026-11-05 후속: PC13 평가 venv의 최신 source 전체183 tests(23.077초, skip0), Orin target27 tests와 G/VG CUDA 가상 영상 연결·PC13 checkpoint strict load를 확인했다. 새 모델 실제 정확도/카메라/GPIO는 미검증이다. [범위·환경·hash](../reports/runtime/hoi-b4-integration-2026-11-05/report.md). RAW 전체50epoch 및8모델 공통 비교는 아직 실행 중/대기다. Legacy7361/Open Images train594의 확보는 전역 중복 검사나 학습 recipe 채택과 구분한다.
<!-- november-integration-evidence-20261105:end -->

<!-- hoi-b4-implementation-20261105:begin -->
## 2026-11-05 추가 검증

- PC 전체181 tests(2 skip: pycocotools 선택 환경), compileall, HOI/detect CLI help 통과. 신규 검증은 미검수 승인 scope·source bytes·동일 loader/update 예산·JPEG 비파괴 거부/복원 사본·GPU claim·관계 GT 누수/불확실·B4 cache/hash/이벤트 평가·RTSP queue/drop/인증정보 미노출을 포함한다.
- CPU 가상 G/VG 각1epoch 실제 학습·checkpoint reload 동일 예측, fake detector 영상4frame→sidecar→B0~B4 replay, 강제 threshold0의 B4 event1/snapshot1/mock alarm 통과. 실제 관계 정확도·pretrained visual 학습·카메라/GPIO는 검증하지 않았다.
- PC13 RAW v2 queue의 R1이 실제 loader11392/batch16/accumulate1/712batches를 통과해 여러 epoch를 완료했다. source hash·분할·보호 그룹·사본 보존을 확인했다. 네 모델의 전체 완료와 비교 결과는 아직 아니다. 실제 실행/결과는 ignored `runs/training`과 후속 보고서로 추적한다.
- 첫 로더 검증은 잘린 JPEG 누락을 감지해 gradient 시작 전 중단했다. 원본이 아닌 trainer 사본8개가 바뀌었음을 확인했고, 원본 해시 기반 새 사본에서8개를 제외했다. 기존 사본/실패 기록/원본은 보존했다.
- 초기 전체 테스트 중 Ultralytics가 손상 이미지 처리에 사용하는 선택 의존성 pi-heif1.4.0을 로컬 venv에 자동 설치했다. 이후 자동 설치를 끄고 재검증했다. PC13/Orin 패키지 일괄 업데이트는 하지 않았다.
<!-- hoi-b4-implementation-20261105:end -->

<!-- raw-source-implementation-20261105:begin -->
2026-11-05: RAW 예비 학습 경로의 동일 draw/common holdout, 해시 변조/허위 검수 거부, 보호 이미지 제외, queue 순차/실패 중단, VOC 의미/좌표 및 기존 training 회귀를 PC에서 검증했다(신규5+기존14 tests, compileall). 실제 원본 전체 준비·GPU 학습·모델 선정은 이 항목 작성 시 미검증이다. [범위](raw-source-training.md).
<!-- raw-source-implementation-20261105:end -->

판단 core·PC 영상/replay와 실제 Orin의 native GPU·파일 입력 smoke를 검증했다. Orin camera/GPIO·실제 사건 성능·장시간/재부팅은 미검증이다. `VERIFIED`는 해당 환경·범위의 실행 증거가 있을 때만 부여한다.

## 2026-11-04 다중 평가셋의 pretrained 대 fine-tuned 비교

- PC13 RTX3060/Python3.12.4/torch2.6.0+cu124/Ultralytics8.4.152·격리 RF-DETR1.11.2/pycocotools2.0.11 환경에서9개 모델×6개 동일 frozen set(263images/241GT)을 완료했다. default predict/v2와 클래스별 후보/v3를 각각54개/총108개로 보존했다. 전체 FP32 dtype·hash-bound weights/class map·source/truth/prediction identity 및 source input/DEIM source 전후 보존을 확인했다. Orin/카메라/GPIO·사건 성능 검증은 아니다.
- 같은 n의 주 비교 SOHAS test AP50 7.26→35.69%, Open Images84.90→7.85%; RF Large test AP50 38.41%, conf.25 recall30%(custom35%). 실제 CCTV8GT에서 RF Large TP1, customTP0/FP25다. DaSCI는 관련-source, synthetic은 별도, 외부 pretrained corpus overlap 미확인이다. 최종 D*나 독립 final-test 성능으로 승격하지 않았다.
- YOLO predict의 단일 최고 class와 validator multi-label 차이를 실제 source/합성 회귀로 확인했다. DEIM HF에서 빠진 비학습 scalar0.5/4만 pinned source와 대조해 복원하고 나머지 state는 strict load했다. v1 실패 후 v2 전체 재실행, 후보 convention 점검 후 v3 전체 재실행을 보존했다. AP는 전 모델 동일 COCO evaluator이며 이전 native AP와 혼합하지 않는다.
- 로컬 UTF-8 관련4 tests 통과/optional3 skip·두 CLI 개발 비교 guard·compileall 통과. PC13 최종 전체160 tests17.396s/compileall·기존 ML pip check 정상이다. QA HEIF 검사에서 pi-heif1.4.0이 실험 venv에만 추가됐고 benchmark lock과 분리 기록했다. 표·PNG 육안 확인·SVG XML/PDF 구조 검사와 Open Images completeness 재검수 항목을 기록했으며 원 라벨/운영 판정은 수정하지 않았다.
- [원시 경로·protocol·환경·수치·source SHA·통계 한계](../reports/evaluation/pretrained-vs-finetuned-2026-11-04/report.md). group bootstrap2,000회는 descriptive recall 차이이며 AP 유의성·독립 세션·반복 학습 효과를 증명하지 않는다.

## 2026-11-04 기성 YOLO26x와 개발 best의 동일 이미지 평가

- PC13 RTX3060/Python3.12.4/torch2.6.0+cu124/Ultralytics8.4.152에서 custom n640·COCO n640·x640·x1280의 val23/test23 native AP와 canonical JSONL bbox 평가4개 조건을 완료했다. FP32/batch1/square, knife ID custom0/COCO43, 실제 one-to-many 경로를 확인했다. test AP50은34.43/6.33/19.44/24.98%, 고정 conf.25·IoU.5 TP7/0/1/1(20GT)이다. AP와 best-F1 P/R·고정 P/R은 구분한다.
- 원본 config/manifest/authorization/split lists·weight3개와 val/test image/label 전후 hash 동일. `completed_opened_development_comparison`, `training_started=false`를 확인했다. v1/v2 필수 train key 누락은 평가 YAML `train: []`로 해결했다. v3 launcher의 후속 cp949 로그 출력 실패를 child 평가 실패/성공 exit0로 오기하지 않는다.
- 로컬 Python3.12.14 UTF-8 mode 기존 evaluator7 tests·script compileall·test-open flag 없으면 파일 접근 전 거부하는 guard 통과. 전체 suite/Orin·카메라·GPIO·FPS/사건 지표는 이번 검증 범위가 아니다. 자동 contact sheet는 사람 검수/라벨 승인으로 승격하지 않는다.
- 직접 사용자 요청에 따라 기존 reserved test23장을 개발 비교에 사용했으므로 이제 unseen final test가 아니다. source split 자체를 바꾸거나 source 승인을 추가하지 않았다. [원시 경로·환경·수치·hash·재현](../reports/evaluation/ready-yolo-comparison-2026-11-04/report.md). 대형 기성 모델 즉시 교체·최종 D* 채택은 하지 않았다.

## 2026-11-02 Orin THP 메모리 증가 분리·수정

- 기본 THP에서600.119초/7,515frame·VmRSS+211.664MiB로 이전 약216MiB 증가를 재현했다. 초기/종료 AnonHugePages403,456→972,800KiB, GC/heap/device/host cache 분리 결과가 THP resident inflation을 지지한다. 수정은 current Orin worker의 PR_SET_THP_DISABLE이며 전역 policy/OS/driver/power는 유지했다.
- local UTF-8 mode 관련7 tests, 실제 Orin 전체153 tests12.955s·compileall 통과. 플랫폼 no-op·idempotence·진단 inherit·syscall/확인 실패·모델 로드 전 차단을 검사했다. 실제 flag0→1/global값 불변도 확인했다.
- 수정후600.103초/valid7,291frame·VmRSS+11.453MiB(94.59% 감소), smaps AnonHugePages 전후0KiB·event/snapshot275/action error0·최고57.718°C다. 전역 THP `[always] madvise never`/25W 유지. file 처리율12.5225→12.1496frames/s(-2.98%)로 이번 single-run trade-off를 기록했다.
- 공통7,291frame detections 전행 동일·run event ID 정규화 decisions 동일. 실제 CLI53frame/B3 event2/JPEG2/동일 JSONL B0~B3·이전 canonical SHA 일치. source/input/model/config hash·단계별 cache 진단·그림/CSV는 [실측 보고서](../reports/runtime/orin-memory-2026-11-02/report.md)에 있다. camera/GPIO·실제 event 성능·24h/leak-free 검증은 아니다.

## 2026-10-27 Orin 파일 운용·통신 격리·600초 반복

- 수정 전 결과 덮어쓰기·중단 로그 부재·snapshot 실패 누락·누락 weight/backend 진입·all-error CLI 성공을 회귀 테스트로 재현했다. 수정 후 local 관련15 tests와 실제 Orin 전체148 tests13.035s·tool compileall 통과. 실제 두 CLI×기존 output/누락 weight4건 expected exit2, 기존7개 파일 hash 불변·누락 output 생성0이다.
- 기존25W/L4T39.2.0 pilot에서 network namespace(loopback만/ENETUNREACH) 내부 native GPU CLI valid53/detection59/B3 event2/JPEG2/action error0, same-input B0~B3 event4/3/3/2를 확인했다. host network smoke와 canonical JSONL SHA 동일·host SSH 유지/재접속이다. 물리 회선 복구/재부팅은 시험하지 않았다.
- 고정 train montage/2weights/640/device0, B3/K2-N3/rearm2를 warmup53 후600.086s 반복했다. valid7,375frame/12.2899 file frames/s, event278/snapshot278/action error0, 최고 관측60.75°C·최소 MemAvailable5,085,100KiB·25W 전후 동일. inference mean/p95 79.0926/85.0422ms, processing79.5621/86.4304ms(decode/진단 log write 제외)다. 정상 종료·profile/tegrastats 잔류 없음이다.
- RSS는 약215.70MiB 증가해 원인 미확정이다. 별도 no-ML121회 decode6,413frame/133.746s는+4.85MiB로 같은 규모를 재현하지 못했다. 원인 attribution·실제 camera 장시간 검사는 남는다. camera FPS/실제 event 정확도·GPIO latency/24h/leak-free 검증으로 승격하지 않는다. [실측·hash·재현·raw 위치](../reports/runtime/orin-readiness-2026-10-27/report.md), [운영 절차](orin-runtime-setup.md).

## 2026-10-27 Orin 최초 native GPU·파일 입력 smoke

- 실제Orin(p3767-0005 Super/약8GB/NVMe/25W), Ubuntu24.04.4/L4T39.2.0/kernel6.8.12-1021-tegra/driver595.78/system CUDA13.2.2를 관측했다. 계획39.2.1과 다르므로 플랫폼/runtime 정식 채택은 하지 않고 기존OS/driver/power를 변경하지 않았다. SSH key BatchMode 재접속을 확인했다.
- 격리venv torch2.14.1+cu132/vision0.29.1+cu132에서 실제 CUDA matmul·cuDNN convolution·torchvision NMS/synchronize 통과, CUDA 경고0. Ultralytics8.4.152/NumPy1.26.4/OpenCV4.11.0.86, pip check 정상이다. source base9ad86e0 + 신규tools에서 실제Orin 전체141 tests13.058s·tool compileall 통과.
- PC13과동일 weight2개/FFV1 영상 hash를 확인하고 native device0 `etr-run`을 실행했다. valid53/canonical59·B3 event2/snapshot2/action error0, frame19/40의 JPEG bytes가 원 decoded event frame 재인코딩과 일치했다. 같은 Orin JSONL의 B0/B1/B2/B3 events4/3/3/2가 고정fixture 기대frame과 일치한다. raw: Orin ignored `runs/orin-setup-20261027-v1/`, `runs/orin-file-smoke-20261027-v1/`.
- 학습 이미지 조합의 파일 경로 검증이며 실제 촬영/사건 성능·GPIO·TensorRT·장시간/재부팅/FPS를 검증한 것은 아니다. 카메라 node는 없고 source 추가 학습·site/DB 변경은 하지 않았다. [환경·hash·한계](../reports/runtime/orin-native-smoke-2026-10-27/report.md), [재실행](orin-runtime-setup.md).

## 2026-10-26 신규 후보304장 검수 배포

- PC13에서 Catargiu17장/ATM237장/Dangerous VOC50장을 추가해 전체1,219장·준비 source9개를 확인했다. 기존915장과 새304장 exact 중복0, protected864개 signature/proxy 재대조와 신규 source끼리 dHash 검사를 수행했다. Catargiu38개 proxy/유사 후보는 격리하고 domain mismatch20개는 이번 묶음에서 제외했다. 실제 session 독립성·학습 승인은 미검증이다.
- SQLite consistent backup 후 기존 reviews/history/metadata/users/assignments row count/hash 동일, registry10행 유지+3행 추가, 신규 운영 테스트 판정·배정0. 기존 DEV manifest/val/test/config/authorization과 pack input hash도 보존했다.
- helper 회귀2개 및 전체140 tests·compileall 통과: PC13 Python3.12.4, `6917937` tracked archive+candidate overlay. 최초 tests-only QA는 configs/fixture 부재로 실패해 전체 archive로 다시 검증했다. 신규 dependency/runtime/UI 질문 변경은 없다.
- 격리 복제 DB에서3개 묶음×Android412/iPhone390px의 저장·메모·재접속·최근 이어가기·reload·version409와 원본100개 Dangerous 판정 불변을 확인했다. Edge Chromium/질문2개/버튼46px/overflow0. 실제 Safari/WebKit/휴대폰 설치 검증은 아니다. 공개 HTTPS도 새/기존 image ID를 읽어 검증했고 claim/save를 차단했다.
- [버전·원본 hash·누락 후보·상세 증거](../reports/datasets/additional-review-2026-10-26/report.md). PC13 raw `data/review/additional-sources-20261026/`;1,219장/466판정은 배포 직후 snapshot이다. 자동 학습·기존 val/test 재분할·Orin 실기기 검증은 실행하지 않았다.

## 2026-10-26 신규 best.pt PC 영상 통합

- PC13 RTX3060/Python3.12.4에서 새 DEV-SOHAS best.pt + COCO person의 실제 CUDA 추론을 기존 runtime에 연결했다. train 이미지3개+blank의53frame FFV1/10fps 영상은 전frame decode pixel hash가 encode 전과 동일하고53개가 서로 다르다. valid53/detections59, 같은 JSONL의 B0/B1/B2/B3 event 수4/3/3/2가 fixture 기대 frame과 일치한다. 최종 사건 성능 비교가 아니다.
- Live B3 event/snapshot2, action error0, 전4상태·중복 억제·clear/rearm 확인. frame19/40의 decoded frame을 JPEG로 재인코딩한 bytes가 저장 snapshot과 일치한다. 별도 `etr-run.exe`에서도 동일 source ID/config의 JSONL hash가 detection-only/live API와 같다.
- Required knife adapter frame21 예외는 error1/partial detections0·K2/N3 유지,21/22 연속 예외는 error2·22 cooldown·재등장 rearm을 확인했다. fault별 event2/snapshot2/action error0이다. 실제 오류 관측과 인위적 fault injection을 구분한다.
- 관련 detector3/runtime2/replay CLI1 tests, 전체138 tests·driver compileall 통과. source `baf6106` + 신규 driver. [실행 조건·hash·재현·한계](../reports/runtime/development-best-video-2026-10-26/report.md), PC13 ignored `runs/runtime/best-pc-video-20261026-v1/`. 사이트/DB/승인/학습/val·test는 변경하지 않았다. 실영상·manual GT·Orin/camera/GPIO·FPS/지연·장기 운용은 미검증이다.

## 2026-10-26 SOHAS gap150장 검수 사이트 배포 검증

- 기준 `9563fba`, 기존 runtime/두 질문/이름 선택/immutable batch 연결을 재사용하고 운영 config에100장·50장만 추가했다. 새 준비/질문/학습 기능을 구현하지 않았다. [운영 안내](team-review-deployment.md#2026-10-26-추가-검수150장-배포).
- 배포 직전 현재765개 pack image bytes와 신규150개의 image/source/XML SHA-256·Git blob·decode/dimension·raw bbox·선택 lineage를 대조했다. cross-pack exact 중복0·내부 중복0이다. 준비 input hash와 보호된 val/test proxy component를 재계산해 교차0을 확인했다. camera/session/negative 진위·좌표 원 의미·학습 승인은 미검증/미승인이다.
- SQLite backup API로 변경 전 DB/config를 일관되게 보관했다. 기존 reviews/history/metadata/users/assignments의 row count/hash 동일·기존 registry8행 유지+2행 추가·기존 IDs0–199 보존·신규 판정/history0을 확인했다. gap input과 DEV manifest/train·val·test list/YAML/config/authorization bytes도 불변이다. raw: PC13 ignored `data/review/sohas-gap-deployment-20261026/{before-deploy-backup,audit-immediately-before-deploy.json,preservation.json,after-migration.json,final-status.json}`.
- PC13 Python3.12.4 team12 tests·전체138 tests·compileall 통과. 운영과 DB/secret을 분리한8795 QA에서 Edge Chromium Pixel7/412px 및 iPhone13 크기/390px 프로필의 정상 form 이름 선택·ID200/300 새 배치 배정·두 질문 저장·다음·쿠키/임시 입력 복원·최근 이어가기·메모 저장·reload·stale version409를 확인했다. QA 중 기존200개 판정 불변·overflow0·버튼46px다. 이것은 Safari/WebKit/실물 홈 화면 설치 검증이 아니다.
- 실제 Funnel HTTPS에서 이름 선택·SOHAS350장/4batch·준비 후보7개·IDs0,100,200,300,349 image200·두 질문·모바일 두 크기의 overflow0을 확인했다. 생산 claim/save를 차단해 운영 테스트 판정0·배정0이다. 저장/이어가기 시험 판정은 복제 QA DB에만 있다. browser raw는 개발 PC ignored `data/review/sohas-gap-deployment-20261026/{browser-qa-result.json,public-check-result.json}`.
- 결과: 전체915장/466판정, SOHAS350장/199판정/history268, 새150장0판정. Runtime source·승인·훈련·val/test 재분할은 변경하지 않았다. QA 서버/tunnel은 종료하고 `ETR-Team-Review` 운영은 유지한다.

## 2026-10-26 개발 모델 오류 진단·후속 설정 검증

- PC13 Python3.12.4 격리 source overlay: `python -m unittest discover -s tests -q` 전체136 tests, `compileall -q src tests` 통과. 실제 학습/진단 환경은 기존 RTX3060 venv이며 로컬 bundled Python의 전체 ML/web 의존성 검증으로 대신하지 않았다.
- SGD best의 실제 train137/val23 inference·고정 IoU/conf sweep·오류 분류·val contact sheet4장 생성 성공. test image/label은 진단에 열지 않는다(승인 검증의 무결성 hash 읽기만 수행). 원시 결과: PC13 ignored `runs/diagnostics-sohas-20261026-sgd-v2/`, COCO 비교 `runs/diagnostics-sohas-20261026-coco-v1/`. source는 QA overlay, Git base `5a13891` + 본 변경이다. 학습/평가 input bytes와 checkpoint는 보존했다.
- 23장 validation을 사용한 개발 분석이며 final test·사건 지표·Orin FPS·실제 카메라 성능을 검증한 것이 아니다. 후속 실제 학습 결과는 완료 후 추가한다.
- 후속 완료: source `8d57c25`에서 AdamW와 AdamW+scale.9 각50epoch/exit0/재검증·checkpoint reload 진단 완료. 세 run의 manifest/pretrained/train·val·test list SHA 동일, 각450 planned updates, test 평가0을 확인했다. 신규 source-link2 tests 포함 전체138 tests·compileall 통과. source audit와150장 fresh 검수팩 생성도 실제 실행했으며 input hash·protected proxy/기존 review 선택0·unique150·source blob/XML/decode를 확인했다. 새 source를 학습하거나 사람 판정을 쓰지 않았다. [지표/설정/hash와 한계](../reports/training/development-error-analysis-2026-10-26/report.md).

## 2026-10-26 최신 검수와 학습 진입 점검

- 후속 사용자 승인: SOHAS 정상183개 개발용 예비 학습을 허용했다. 신규 개발 scope·source/review/label·group split·hash-bound 입력 검증6 tests 로컬 Python3.12.14 통과. PC13 Python3.12.4 격리 QA tree에서 전체130 tests/compileall 통과(첫 기존 HTTP socket10053 후 해당7개/전체 재검증). 로컬 전체 검증은 werkzeug 미설치1 error/12 skipped로 통과가 아니며 실제 학습 환경 검증과 구분한다. 공식 R1/H1 gate·원 좌표/실제 session/최종 평가 승인은 유지한다. 실제 실행 증거는 후속 기록한다.
- 실제 DEV-SOHAS `b390fe9`: 183장/161 objects·17 proxy groups, train137/val23/reserved-test23, snapshot selected review183개 freshness 확인·materialization·CUDA preflight 통과. SSH 독립50epochs/203.265s/exit0, best+last 저장 및 best hash/class0knife·GPU composite1 valid frame smoke를 검증했다. Val P.5354/R.2143/mAP50 .2658/mAP50-95 .1025는 소형 개발셋 결과이며 test23 미사용·최종 연구/Orin/실제 경보 성능이 아니다. [원시 위치·aggregate 보고](../reports/training/sohas-reviewed-development-2026-10-26/report.md).

- PC13 운영 DB를 read-only 집계한 결과765개 중466개 판정, SOHAS 정상183개(양성130/음성53)다. 이는 전체 raw source 승인·좌표 의미·독립 session group 검증이 아니다. raw snapshot은 ignored `data/work/review-candidates/20261026-training-v1/`에 있다.
- 실제 `training_pair check`에서 CUDA RTX3060/로컬 `yolo26n.pt`를 확인했지만 승인된 materialized manifest 부재로 expected exit2/blocked/`training_started=false`였다. 증거는 PC13 ignored `runs/sohas-reviewed-readiness-20261026-v1/readiness.json`, 실행 코드 `a867622`다. 학습 runner의 승인 차단을 우회하지 않았다. 개발용 예비 학습으로 범위를 구분할지와 남은 좌표/group/split 계약은 사용자 판단 대기다.

| 요구사항 | 검증 방법 | 환경 | 최근 결과 | 증거 위치 | 상태 |
|---|---|---|---|---|---|
| 보존형 검수 배치 확대 | immutable base/추가 pack·registry prefix·old/new IDs·권한·stale version·cookie/draft·전 DB backup tests, 합성 확대 모바일 저장/재접속·실제 migration hash 비교·외부 HTTPS | 개발 PC Python3.11 / PC13 Python3.12, Chrome/Android412px·WebKit/iPhone390px, 2026-10-04 | 양 PC 전체107 tests·JS·compileall 통과; fixture 추가 sample 저장/재접속·overflow0·버튼46px. SOHAS 추가100장 decode·Git blob/XML dimension·cross-source SHA-256 중복0. 운영 기존 reviews/history/metadata/users/assignments table hash 동일·registry8행 추가. public form·기존/추가 image·200장 확인, QA 판정/배정0, legacy held 집계 호환성 보완 | `tests/test_review_expansion.py`, `tests/test_team_review.py`, [운영 절차·765/307/32 snapshot](team-review-deployment.md), ignored `data/review/expansion-qa-20261004/`, PC13 `data/review/expansion-work-20261004/` | PC13 migration·외부 HTTPS `VERIFIED`; 저장/재접속은 합성 fixture `VERIFIED`; 실제 휴대폰 설치/재부팅·source/학습 승인 별도 |
| 이름 선택·모바일 홈 화면 검수 | native form Origin·비관리자 이름 선택·관리자 코드/만료·배정/저장/재접속 tests; Chrome/Android 및 WebKit/iPhone 합성 browser smoke; manifest/icons·installability 검사·PC13 HTTPS 확인 | 개발 PC Python 3.11, PC13 Python 3.12, Chrome Pixel 7 412px, WebKit iPhone 13 390px, 2026-10-04 | 관련 21 tests·JS·compileall、PC13 전체 88 tests 통과; 두 browser 저장/재접속/이어하기/문제 메모 draft 복원 성공; 버튼 46px·가로 overflow 0; 외부 HTTPS 이름 5/5·7개 후보·양 browser 화면/이미지 성공; local/public Chrome installability 오류 0; 실제 새 판정 0건 | `tests/test_team_review.py`, [팀 배포 기록](team-review-deployment.md), ignored `data/review/mobile-qa-20261004/` | PC browser·PC13 외부 HTTPS 이름 선택 `VERIFIED`; 실제 휴대폰 설치·재부팅 복구 `NOT VERIFIED` |
| PC13 팀 데이터셋 중앙 웹 검수 | 8후보 catalog·7개 표본 pack, SOHAS 기존 판정/이력 이관, 로그인/권한/Host·Origin·CSRF/배정/충돌/백업 test, 실제 config의 인증·첫 이미지 smoke, 외부 HTTPS·PC13 시작 작업 확인 | 개발 PC Python 3.11, PC13 Windows Python 3.12, 2026-10-04 | 로컬 84 tests·PC13 관련 5 tests 통과; PC13 이전 6판정·40 history 유지. 외부 `/login` 200·미인증 catalog/image 401, 관리자 HTTPS 로그인 후 7개 후보 catalog와 Dangerous 첫 이미지 200. 개인 계정 5/5 외부 로그인, 7개 준비 후보 공통 `simple-v2` 계약 확인, 새 판정 0건. Dangerous Items knife 임시 매핑, ACF 원본 404 | `tests/test_team_review.py`, `tests/test_provision_team_review.py`, `tools/check_team_review.py`, [배포 기록](team-review-deployment.md), PC13 ignored `data/review/team-server/` | 서버·외부 HTTPS 인증/이미지·개인 로그인 `VERIFIED`; 팀원 판정 저장/재개·재부팅 복구 `NOT VERIFIED`; source 채택 `PLANNED` |
| SOHAS 저장 상태·2-question UI | 실제 DB read-only quick_check/count·SQLite consistent backup, legacy/v2 compatibility·positive/negative mapping tests, 별도 QA browser 저장/다음/재개 | Windows 노트북 / Python 3.11.9, 2026-10-03 | 관찰 시점 실제 5행·history 39건·integrity ok, 수정 전 backup; 전체 79 tests 통과, 화면 질문 2개·별도 QA 1행 저장/재개 성공; 새 8768 서버와 기존 8765 병행 | `tests/test_review_web.py`, ignored 원본 pack의 `backup-before-simple-ui.sqlite3`, 별도 `simple-v2-ui-qa.sqlite3` | 로컬 저장·호환성 `VERIFIED`; 팀 배포/공개 서비스 `NOT VERIFIED` |
| SOHAS 로컬 버튼 검수 UI | store/API validation·재개·입력 보존·version 충돌·Host/Origin/CSRF·CSV export tests, 실제 브라우저 버튼 저장/다음/새로고침/확대/음성 필터, Windows launcher와 wheel build | Windows 노트북 / Python 3.11.9, 2026-10-03 | 전체 76 tests 통과, JS 문법·compileall 통과, 실제 100장 표시; 별도 QA DB 저장/재개 성공, 실제 human DB 0행; launcher 기존 서버 재사용·새 서버 시작 성공, wheel UI 자산 3개 포함 | `tests/test_review_web.py`, `tools/start_review.ps1`, ignored `data/review/sohas-click-review-20261003/`, QA DB | 로컬 UI·저장 `VERIFIED`; 인간 검수·source 채택·학습 `PLANNED` |
| SOHAS 제한된 이미지 검수 pack | pinned 100 image sparse checkout, blob/SHA-256·decode·XML dimension·raw bbox overlay, fixture 및 전체 tests | RTX PC/Pillow, Windows 로컬 테스트, 2026-10-03 | 100 images decode·dimension 검사 통과, 31,100,785 bytes / knife 103 objects / 7 sheets, 전체 72 tests 통과 | `tools/sohas_review_images.py`, `tests/test_sohas_review_images.py`, ignored `data/review/sohas-100-20261003-final/` | sample decode/tooling `VERIFIED`; 인간 검수·좌표·negative·split·학습 `PLANNED` |
| SSH 종료 후 GPU 작업 지속 | 생성 데이터 GPU 작업을 지연 실행, 시작 SSH 종료 후 새 세션에서 exit/summary 확인 | Windows RTX 3060, 2026-10-03 | 단순 Start-Process 방식 실패; Win32_Process CIM 생성 방식은 CUDA/AMP 1 epoch·validation·checkpoint reload 완료, 학습 exit 0, 5.875 s | `docs/training-cuda-handoff.md`, 원격 ignored `runs/pc13-cim-smoke-20261002/` | 단기 연결 종료 `VERIFIED`; full run·재부팅/절전/로그아웃 `PLANNED` |
| Windows SOHAS byte-exact audit | 로컬 SSH, 원격 fast-forward·전체 tests, 별도 autocrlf=false label staging으로 CLI 재실행 | Windows / Python 3.12.4 학습 PC, 2026-10-02 | 70 tests 통과; 초기 XML 4,686개 checkout byte 오류 재현 후 원본 보존·새 staging에서 오류 0, Cloud와 동일 집계·검수 목록 100개 | `reports/datasets/sohas-dasci-metadata-2026-10-02/report.md`, 원격 ignored `data/source-audit/sohas-voc-pc13-byte-exact-20261002/` | label 구조 `VERIFIED`; 이미지·권리·좌표·학습 `PLANNED` |
| SOHAS VOC 승인 전 변환·audit | 다중 knife·좌표 convention·오류/보류·immutability 테스트, 고정 upstream metadata/label dry-run | Cloud Linux x86_64 / Python 3.12.14, 2026-10-02 | 전체 70 tests 통과; image metadata 5,859 / VOC knife 2,349 / YOLO knife 2,277 / count 차이 58 / orphan 83; 100개 검수 대기 표본, image checkout 0 | `tests/test_sohas_voc.py`, `reports/datasets/sohas-dasci-metadata-2026-10-02/report.md`, ignored `data/source-audit/sohas-voc-cloud-final/` | tooling·label 구조 `VERIFIED`; 좌표·시각 검수·권리·split·학습 `PLANNED` |
| SOHAS YOLO–VOC annotation 대조 | 고정 upstream tree·YAML 확인, 원격 label/XML sparse checkout 후 source split/basename으로 knife row/object count 비교 | Windows PowerShell, 2026-10-02, upstream `48860b9` | YOLO image/label 5,859/5,859, DaSCI overlap 1,985 유지; knife YOLO 2,277 vs VOC 2,349, 58 images 불일치 | `reports/datasets/sohas-dasci-metadata-2026-10-02/report.md`, 원격 `data/source-audit/` | annotation 개수 `VERIFIED`; 이미지·좌표·negative·권리·학습 `PLANNED` |
| 원격 RTX 3060 학습 환경 | 격리 venv·pip check·전체 tests·CUDA backward·YOLO26n FP32/AMP 1 epoch·validation·checkpoint reload/infer | Windows, Python 3.12.4, RTX 3060 12 GB, driver 560.94, torch 2.6.0+cu124, 2026-10-02 | pip check 정상; 56 tests 통과; 생성 8 train/4 val에서 두 smoke 통과, AMP 활성화 확인 | `reports/training/pc13-cuda-smoke-2026-10-02/report.md`, 원격 `runs/pc13-cuda-amp-smoke-20261002/` | 학습 plumbing `VERIFIED`; 실제 dataset full run·Orin `PLANNED` |
| 개발 저장소 경로·동기화 경계 | 이동 전후 Git status·remote·submodule 확인, 로컬 import·CLI smoke·단위 테스트 | Windows, 2026-09-29 | `03_개발_GitHub`만 활성 Git; `main`과 `origin/main` 일치, submodule 동일 commit; Python import·CLI help 성공, 56 tests 통과 | `docs/development-log.md`, Git status | `VERIFIED` (로컬 경로·실행), 외부 자동화 경로 `UNVERIFIED` |
| 현행 문서 구조·링크 | 삭제 문서 참조 검색, Markdown 로컬 링크 확인, `git diff --check` | Windows PowerShell, 2026-09-26 | 중복 계획 2개 제거, 문서 19개 로컬 링크 오류 0건; 코드·실험 결과 불변 | `docs/development-log.md`, Git diff | `VERIFIED` (문서 정합성) |
| 기준 저장소·legacy source | Git remote, commit, submodule 상태 확인 | 개발 PC | 저장소 및 고정 submodule 연결 | Git history, `.gitmodules` | `VERIFIED` |
| legacy dataset inventory | image/label·YAML·training script·annotation format·filename group 점검 | 개발 PC, fixed submodule | 7,364 image-label pairs, missing/empty 0, knife-only, bbox 7,613 + polygon 1,447; split 교차 group 확인 | `docs/model-data-plan.md` | `VERIFIED` (구조), 품질·권리 `PLANNED` |
| dataset validator·manifest | synthetic fixture와 legacy read-only audit | Windows, Python 3.11.9 | 13 tests 통과; 7,364 images·9,060 objects 파싱, invalid/missing 0 | `tests/`, `reports/datasets/legacy-2026-09-14/` | `VERIFIED` (구조) |
| group split·leakage 검사 | source/session/exact hash의 split 교차 fixture와 legacy manifest smoke | Windows, Python 3.11.9 | source group·exact duplicate 동시 보존; 기존 split 교차 group 317 탐지 | audit report, split smoke output은 로컬 temp | `VERIFIED` (PC) |
| 개발 PC ML runtime | 격리 venv의 package/GPU inventory | Windows, Python 3.11.9 | `.venv-ml`: torch 2.14.0+cpu, torchvision 0.29.0, Ultralytics 8.4.152, OpenCV 5.0.0.93; CUDA false | training smoke report | `VERIFIED` (PC local) |
| knife-only dataset materialization | 전체 planned manifest export, label·group·hash 재검사 | Windows, development default split | 7,361 images/labels, 9,057 objects, exact duplicate 3장 제거, polygon 1,447건 bbox 변환; bad label/group/hash leakage 0 | local `data/processed`, training smoke report | `VERIFIED` (structure); 연구 split `PROPOSAL` |
| YOLO26n CPU training smoke | 32 train/8 val, 320 px, 1 epoch, batch 4; checkpoint reload/infer | Ryzen 5 4600H CPU | 18.282 s, best/last.pt 생성, 재로딩·1 image inference 성공 | `reports/training/yolo26n-cpu-smoke-2026-09-15/` | `VERIFIED` (plumbing only) |
| Dataset visual-review pack | 전체 decode와 source/split/format/normalized-area stratified sample/contact sheet | Windows, Pillow 12.3.0 | 7,361/7,361 decode 성공, 오류 0; 128장·8 contact sheets | `reports/datasets/legacy-visual-review-v1/`, local `data/review/` | tooling/decode `VERIFIED`; 사람 판정 `PENDING` |
| 공개 source 역할·admission policy | 공식 source page/paper desk review와 target-domain 기준 문서화 | 개발 PC, 2026-09-26 | 약 3 m fixed/elevated indoor CCTV 기준과 training/holdout/synthetic 역할 분리. SOHAS license 표기 충돌·ACF 원 저장소 접근 실패 확인 | `docs/dataset-source-strategy.md`, `docs/dataset-evaluation-criteria.md`, `docs/prior-work-and-dataset-review.md` | 평가 절차 `DECISION`; raw package·권리·sample/dedup audit `PLANNED` |
| SOHAS–DaSCI metadata 중복·보관 위치 | 공식 Git image/XML tree의 basename·blob ID 비교, Google Drive 폴더 목록·보고서 업로드 metadata 재조회 | Windows PowerShell, 2026-10-02; 원본 Git commit `48860b9` | DaSCI 2,078장 중 1,985장 SOHAS와 byte-identical; 93장 byte-unique 후보. SOHAS image 5,859장/XML 5,942개, orphan XML 83개. 팀 Drive 폴더·하위 4개 및 보고서 업로드 확인 | `reports/datasets/sohas-dasci-metadata-2026-10-02/report.md`, `docs/dataset-source-strategy.md`, Drive 보관본 | metadata·Drive 보관 `VERIFIED`; perceptual 중복·이미지 품질·권리·학습 `PLANNED` |
| Pre-Orin adapter/video scaffold | fake detector 단위 test와 actual Ultralytics CPU image/video·JSONL·snapshot integration | 개발 PC, Python 3.11.9 | single/composite remap·fail-closed·3 valid frames·9 detections·B3 event/snapshot 1·action error 0 | `tests/test_detector.py`, `tests/test_runtime.py`, `reports/runtime/pre-orin-detector-integration-2026-09-15/` | `VERIFIED` (PC integration); 성능/Orin `PLANNED` |
| CUDA training handoff | GPU-required preflight, config/notebook JSON validation, evidence contract test | 개발 PC CPU | preflight가 CUDA false를 탐지해 expected exit 2; dataset manifest/config/Git/environment 기록 확인 | `docs/training-cuda-handoff.md`, `configs/training/cuda-baseline-v1.json`, `tests/test_training.py` | tooling `VERIFIED`; CUDA full run `PLANNED` |
| Orin Nano platform inventory | SKU·RAM·firmware·저장장치·JetPack·전원 모드 확인 | Jetson Orin Nano 실기기 | 미수행 | - | `PLANNED` |
| JetPack 7.2.1 설치 | Jetson Linux 39.2.1 부팅과 SDK 구성 확인 | Jetson Orin Nano 실기기 | 공식 지원 환경만 확인, 설치 미수행 | NVIDIA 공식 문서 | `PLANNED` |
| detector runtime smoke test | native GPU access·model load·고정 이미지 추론 후 container 대안 비교 | Orin Nano, 후보 runtime/image | 미수행 | - | `PLANNED` |
| 기존 모델 추론 재현 | 기준 영상/카메라 입력으로 실행 | Orin Nano adapter 또는 격리된 legacy Nano 환경 | 미수행 | - | `PLANNED` |
| GPIO LED·부저 경보 | 정상·경보·복구 상태 수동 시험 | Jetson Orin Nano 실기기 | 미수행 | - | `PLANNED` |
| geometry association | 단위 테스트: v1 distance+bbox와 v2 expanded-bbox-only, 진단 거리, 경계 | 개발 PC, Python 3.11.9 | schema v1 호환과 v2 구현, 관련 test 통과 | `tests/test_spatial.py`, `tests/test_pipeline_config.py` | `VERIFIED` (순수 로직) |
| K-of-N confirmation | 단위 테스트: 조기 확인, dropout, window 만료, 잘못된 K/N | 개발 PC, Python 3.11.9 | 구현, 관련 test 통과 | `tests/test_temporal_state_machine.py` | `VERIFIED` (순수 로직) |
| 4-state machine | 단위 테스트: 전 상태, action 중복 억제, clear rearm | 개발 PC, Python 3.11.9 | 구현, 관련 test 통과 | `tests/test_temporal_state_machine.py`, `tests/test_pipeline.py` | `VERIFIED` (순수 로직) |
| 사건 metadata·snapshot | recorded detection + actual file-input frame, port failure 통합 test | 개발 PC, Python 3.11.9 | metadata·deterministic ID·저장 실패 격리; B3 event에 JPEG snapshot 1장 저장 | `tests/test_pipeline.py`, `tests/test_runtime.py`, integration report | file input `VERIFIED`; camera/보존정책 `PLANNED` |
| B0~B3 ablation | 동일 recorded detection·설정으로 4 policy replay | 개발 PC, Python 3.11.9 | 9 frames에서 최초 event B0=0, B1=1, B2=1, B3=2; mode당 2 events | `tests/test_pipeline.py`, `reports/replay/increment-a-smoke/report.md` | policy/replay `VERIFIED`; 모델·본 실험 `PLANNED` |
| 카메라 복구 | 연결 해제·재연결 fault injection | Jetson 실기기 | 미구현 | - | `PLANNED` |
| 로컬 경보의 오프라인 유지 | 네트워크 차단 상태 시스템 시험 | Jetson 실기기 | 미구현 | - | `PLANNED` |
| 성능·자원 기록 | 고정 입력, 해상도, 런타임으로 benchmark | Orin Nano, 선택적으로 legacy Nano | 미수행 | - | `PLANNED` |
| 개인정보·보존 정책 | 수집 전 정책·기관 요구사항 확인 | 프로젝트 운영 환경 | 미수행 | - | `PLANNED` |

## 2026-10-04 사건 평가·촬영·R1/H1 준비 검증

- **평가기**: 단위/통합 8 tests에서 일대일 매칭·반복/배경 FP·FN·허용 창 경계·음수 지연·ignore 분모·undefined 지표·session/group leakage·replay hash 변조·출력 덮어쓰기 거부를 확인했다. 가상 JSONL→B0~B3→평가에서 B0 TP/FP/FN=1/1/1, B1~B3=2/0/0. 이는 가상 계약 검증이며 모델 성능이 아니다. [가상 보고서](../reports/evaluation/event-evaluator-synthetic-2026-10-04/report.md).
- **촬영 절차**: P1~P4/N1~N5, Near/Medium/Far, inclusive frame/half-open time, source-level GT와 세션/group 분리 양식이 준비됐다. N5는 positive dropout robustness로 정리했다. 실제 촬영·동의·거리·허용 오차·반복 수 동결은 미수행이다.
- **학습 준비**: 기존 training 4 + pair 5 tests에서 공통 양성/val/test·draw budget·pending 승인 차단·batch override·bytes 변조·group split·fake runner evidence/비교를 확인했다. fake fixture는 실제 모델이나 사람 승인 근거가 아니다. 실제 YOLODataset(로컬 Ultralytics 8.4.152)에서도 생성 이미지의 반복 목록 길이를 보존했다(R1 6/5 unique/3 backgrounds, H1 6/2 unique/0 backgrounds). GPU 학습은 실행하지 않았다.
- **개발 PC**: Python 3.11.9에서 `python -m unittest discover -s tests -q` **101 tests 통과**. 실제 CPU/GPU full training·Orin·GPIO 지연은 미검증이다. 원시 runtime 출력은 ignored `runs/event-evaluation-synthetic-v1/`에 있다.
- **PC13**: commit `9833a72`, Python 3.12.4에서도 전체 101 tests·compileall·editable install·pip check·신규 CLI help와 실제 가상 replay→평가가 통과했다. readiness에서 CUDA RTX 3060·로컬 weight가 확인됐으나 승인된 SOHAS materialized manifest 부재를 탐지해 예상 exit 2 / blocked / training_started=false로 종료했다. raw: PC13 ignored `runs/sohas-pair-readiness-20261004/readiness.json`, `runs/event-evaluation-synthetic-v1/`. 실제 GPU full training은 미실행이다.

## 2026-10-04 검수 판정의 학습 후보 연결

- 신규6 tests/전체113 tests(Python3.11.9) 통과. DB와 image/CSV/evidence 원 bytes 보존, ro 쓰기 차단/missing DB 비생성, pack hash·image·registry 검증, 기존/추가 sample ID 연결과 legacy/v2 verdict, 불완전 음성·mapping 미확정·외부 exact duplicate 보류, 모든 approval=false·개인 정보/credential 미출력을 확인했다.
- PC13/Python3.12.4 commit `8cd14d9`: 전체113 tests/compileall 통과. 실제 ready source7개/pack8개/765개 표본/309개 판정 snapshot의 이미지 bytes·pack fingerprint·registry를 검증했다. 실사 후보180·합성36·외부평가21·보류72·미검수456·학습승인0, ready pack 간 exact duplicate0그룹. 모든manifest765행 approval=false, 각 pack DB writes=0, tracked remote checkout clean을 확인했다. 서비스 restart/DB write 없이 실행했고 private raw는 PC13 ignored `data/work/review-candidates/20261004-v1/`. [aggregate 증거](../reports/datasets/review-candidates-2026-10-04/report.md).
- 구현은 read-only snapshot/미승인 후보까지이며 실제 SOHAS 좌표·권리·source 전체 품질·near duplicate·실제 session/group split·학습·Orin은 검증하지 않았다. [실행 계약](dataset-evaluation-criteria.md#6-웹-판정--미승인-학습-후보-snapshot).

## 2026-10-04 이미지 자동 검사·knife bbox 평가 기반

- Python3.11.9: 신규 이미지 검사4/bbox 평가6 및 전체123 tests 통과, compileall 통과. 원 bytes/출력 보호·변조/손상/dimension·exact/visual pair 구분·low-info/aspect·pinned XML identity·coordinate compatibility 미승격, bbox 일대일 TP/FP/FN·small recall·음성 FP·분모0·approval/partition·missing/error prediction 거부를 검사했다.
- PC13에서 pinned SOHAS image5,859장 확보와 새 VOC audit 구조오류0·knife2349/YOLO2277·count 차이58/orphan83을 확인했다. 전체 decode/유사 pair·실제 CLI 결과는 실행 후 별도 evidence로 기록한다. 실제 human gate/full training/Orin은 미검증이다.
- 후속 `f774a1a`/`b86a5a6`: 양 PC 전체124 tests/compileall 통과. 실제 full SOHAS5859·review765 decode/hash/dimension 오류0, source exact1쌍·두 좌표 해석 모두호환·비기본 EXIF1장. Full source+다른 표본6424 cached signature 비교에서 exact5쌍(그중SOHAS–Dangerous4)/visual5756/cross-source34를 기록했다. 가상 bbox CLI TP2/FP2/FN1·small1/2·negative FP1 확인, 성능 주장이 아니다. site/DB/판정 변경·full training 없이 public login HTTP200 확인. [aggregate 증거와 한계](../reports/datasets/image-screening-2026-10-04/report.md).

## Benchmark 최소 기록 항목

- 날짜, Git commit 또는 소스 버전, 장비, JetPack/OS, 전원 모드
- 모델 파일·런타임·정밀도·입력 해상도·입력 영상
- FPS, inference latency, end-to-end alert latency
- CPU/GPU/RAM, 온도, 전력 측정 방법
- 검출·경보 시나리오와 false alarms per hour 산출 방법

## Evidence status rules

- `UNVERIFIED`: 과거 자료나 출처는 있으나 현재 조건에서 재현하지 못함
- `TARGET`: 근거와 승인 절차를 거쳐 정한 목표이며 측정 결과가 아님
- `MEASURED`: 고정된 환경·명령·입력과 raw evidence가 있는 관측값

현재 기존 발표의 Precision 96.2%, Recall 85.1%, mAP50 93.7%는 모두 `UNVERIFIED`이다. 신규 정량 목표는 baseline과 scenario 규모를 확인한 뒤 기록한다.
