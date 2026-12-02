# 고정형 CCTV 검출과 소지 사건 평가

[Master Project Plan](project-plan.md)의 A·B 목표에 대한 평가 기준이다. 촬영은 확보분을 사용하고 개발·시연·최종 평가의 자료 역할을 명시한다.

## 1. 평가 범위와 버전 고정

촬영 원본 ID, 파일 SHA-256, 영상 크기·FPS·시간축, 관찰 구간, 허용구역, 제외 구간·사유를 결과 보기 전에 기록한다. 카메라 높이와 대상 거리, 목표 범위와 실제 평가 화면을 분리한다. 전체 원본 평가에서 타일이나 ROI가 덮지 않는 대상은 분모에 남는다.

같은 녹화의 인접 프레임, 잘린 클립, 크롭·증강 이미지, 동일 사건의 동시 촬영본은 같은 원본·사건 그룹에 둔다. 11/24 편집본과 같은 촬영의 연속 원본은 이미 개발·오류 분석에 사용한 회귀 자료다. 독립 최종 평가에는 개발에 사용하지 않은 별도 촬영 그룹을 동결한다. 최종 실행에는 영상·정답·설정·코드·가중치·정책·동결 증거를 함께 보관한다. [기존 보관 규정](lab-gpu-training-plan.md)

## 2. 정답

| 정답 | 포함 항목 |
| --- | --- |
| 객체 A | 분석 프레임별 `person`, `knife` 원본 좌표, 박스 판독 상태 및 알려진 음성. 가시적인 놓인 칼 및 허리·주머니에 꽂힌 칼은 `knife`를 유지한다. |
| 연결 A → B | 어느 사람과 어느 칼이 손 소지에 해당하는지. 다른 사람에 연결하거나 가까이 놓인 칼은 소지 쌍에 포함하지 않는다. |
| 사건 B | 사람이 손의 칼을 확인할 수 있는 최초 시각과 보이지 않거나 더 이상 손 소지가 아닌 최초 시각, 시작·종료 프레임, 소지자·칼 식별 또는 위치. 정지·이동·팔 뻗기 포함. |
| 평가 상태 | 모호하거나 판독 불가한 사유와 시간, 사건 없이 평가하는 정상 구간. 허리·주머니에 꽂힌 칼은 B 소지 범위 밖이다. |

원본 디코딩 기준 프레임을 0부터 기록한다. 시간 범위는 `[start_s, end_s)`다. 이번 탐색 평가의 `end_frame_exclusive`는 구간 직후 첫 프레임 번호이며, 기존 시간 전용 평가 양식의 `end_frame`은 구간에 포함되는 마지막 양성 프레임 번호다. 가변 프레임률에서 시각은 실제 PTS를 사용한다. 잘랐거나 재인코딩했다면 원본과 파생 시간축을 대조한다. 첫 작성자는 검출·알림 출력을 보지 않은 영상 판독으로 초안을 만들고 검수자를 기록한다. 사람이 판독 가능한 사례를 모델 누락으로 인해 제외하지 않는다.

N5는 손에서 놓은 근거가 없이 일시적으로 가려진 연속 사건으로 주석했다. 가려짐 전후의 관찰을 바탕으로 사건 ID를 유지하며 가려진 동안의 칼 검출이나 위치 확인은 관찰한 프레임에 한해 평가한다.

편집으로 관찰이 끊긴 경우 근거와 처음 들어오는 프레임을 사전에 고정해 같은 검출의 모든 구성에 적용한다. 첫 분석 표본을 처리하기 전에 새 파이프라인을 시작한다. 편집 경계로 양성 구간이 나뉘면 시퀀스별 가시 구간의 앞·뒤와 기존 사건 ID의 대응을 기록한다. 진입 시 이미 보이는 소지는 시퀀스에서 처음 보이는 시각을 사용하고 실제 소지 시작이나 별개 사건 여부를 판단하지 않는다. 원래 사건 연결 가정의 점수도 별도로 보존한다. 기존 제외 구간, 시간·위치 기준과 나머지 양성·음성 노출을 유지한다. [비교 도구](../tools/compare_cctv_sequences.py) · [12월 2일 재생 결과](verification.md)

## 3. 비교와 지표

- A는 같은 입력 원본, 분석 시점 및 정답으로 전체 화면과 선택한 개선안을 비교한다. 클래스별 정밀도·재현율·AP는 해당 클래스의 bbox 정답과 점수 범위가 있을 때 산출한다. 고정 임계값 IoU 박스 평가와 AP는 별도로 표기한다. 규모, 가림, 명암, 첫 올바른 검출까지의 시간 및 검출 공백을 함께 기록할 수 있다. [COCO 평가](https://cocodataset.org/dataset/detection-eval.htm) · [TIDE](https://www.ecva.net/papers/eccv_2020/papers_ECCV/html/849_ECCV_2020_paper.php)
- 연결은 정답 소지자의 사람과 칼이 A 출력에 존재하는지와 실제 해당 관계로 선택했는지를 구분한다. 파일마다 재현할 수 있는 시간·위치 매칭 조건을 먼저 적는다.
- B를 비교할 때는 같은 검출 JSONL과 분석 시점, 허용 정책 및 재무장·매칭 규칙을 사용한다. A도 바뀌면 전체 시스템 비교로 표시한다.
- 평가 대상 알림은 이벤트 로그에 기록된 사건이다. B5는 같은 소스의 전체 상태와 별개로 각 관계가 `CONFIRMED`에 들어갈 수 있다. 같은 정답에 반복 알림이 들어오면 정탐은 하나만 허용한다. 시간과 근거 위치에 맞는 후보 중 미매칭 정답과 일대일 대응을 승인한다. 다른 소지자·배경·중복은 거짓 알림이다. 판독 불가 및 승인된 제외 구간 처리와 상대 시각 허용 폭은 사전 고정한다. [NIST ActEV](https://actev.nist.gov/SRL) · [Street Scene](https://merl.com/publications/docs/TR2020-017.pdf)
- `R@2s`는 `0 ≤ 알림시각 − t0 ≤ 2`를 만족한 올바른 대응 수를, 알림이 없는 사건까지 포함한 전체 평가 가능한 정답 수로 나눈다. 2초를 넘은 올바른 대응은 지연 건수다. 알림 정밀도는 올바른 일대일 대응 수를 평가 알림 수로 나눈다. 분모가 0이면 미정의다. 전체 평가시간당 FP와 중복·배경·오연결 건수를 기록한다.
- 시간과 위치 중 하나만 확인한 결과는 해당 부분 지표다. 기존 `etr-evaluate`의 source-level 시간 매칭 결과는 호환을 위해 보존한다. 시간만 일치했다고 손 소지의 정확도를 확정할 수 없다.

## 4. 실행 성능

선택 Hz의 예정 분석 슬롯과 실처리 수를 기록한다. 실제 영상 시각에 맞춰 공급하는 동안 드롭·대기열(또는 큐 동등 지표), 지연 분포 및 증가 추세를 본다. 영상 시각의 판단 지연, 디코딩·검출·출력 실시간 지연, 오프라인 결과 영상 내보내기 시간을 각각 기록한다. Jetson 목표는 보드 버전·전력·입력·모델·분석 주기를 명시한 보드 실행으로 확인한다. 파일, 생성 루프백, 실제 RTSP 경로는 실험별로 표시한다. [NVIDIA 측정 문서](https://docs.nvidia.com/deeplearning/tensorrt/latest/performance/benchmarking.html)

파일 1배속에서 기록 완료 기준의 `R@2s`는 대응 사건별 `source_due_to_output_ms`를 해당 알림의 프레임과 원본 PTS로 연결한다. 영상 기준 판단 지연에 그 사건의 실제 관측 지연을 더한다. 이 값은 전체 p95를 일괄 더한 값이나 GPIO 반응 시간이 아니다.

## 5. 산출물 및 평가 상태

재실행 명령, 환경·버전, 영상·설정·가중치 지문, 검출·판단·사건 원시 로그, 매칭 원시표·요약표, 재생 가능한 결과 영상과 재생 확인을 기록한다. 부분 시험은 검증한 범위를 명시한다. 목표별 달성·미달·미검증은 결과와 별도로 확인한다. [현재 실행과 결과](verification.md)

## 6. 실행과 결과 확인

### B5와 전체 화면+6타일 통합 비교

MIX70은 [검출 설정](../configs/detection/p430-cctv-integrated.json)과 [B5 설정](../configs/replay/p430-cctv-b5-mix70.json), D1은 [검출 설정](../configs/detection/p430-cctv-d1-hybrid.json)과 [B5 설정](../configs/replay/p430-cctv-b5-d1.json)을 사용한다. 두 검출 설정의 보호 가중치는 지정 경로와 해시가 맞아야 한다. 아래 명령은 MIX70 예시다. 원본 파일의 동일 구간은 `--from-s 60 --until-s 180`으로 비교한다. 실제 배포 조건의 B3·B5 점수는 각각과 같은 정책·검출 JSONL의 리플레이, 동일 입출력 시각·위치 정답과 연결해 기록한다.

```bash
export PYTHONPATH=src OPENCV_FFMPEG_CAPTURE_OPTIONS='threads;4'
VIDEO=/authorized/path/p430-20261124.mp4
OUT=runs/p430-kd-reproduction
CONFIG=configs/replay/p430-cctv-b5-mix70.json
etr-run --input "$VIDEO" --source-id p430-20261124 --sample-hz 4 --pace-1x --detector-config configs/detection/p430-cctv-integrated.json --pipeline-config "$CONFIG" --output-dir "$OUT/mix70"
etr-replay --input "$OUT/mix70/detections.jsonl" --config "$CONFIG" --modes B3,B5 --output-dir "$OUT/mix70-replay"
```

기존 검출에서 B만 바꿀 때는 같은 설정의 `--modes B3,B5`를 사용한다. 모델 또는 운영 임계값까지 바뀐 비교에서만 `evaluate_cctv_events.py --compare-deployments`를 사용한다. 파일 실행의 이벤트·지연 로그가 같은 리플레이에 맞으면 평가 CSV에 두 시간 기준의 적시 판정이 함께 나온다.

원본 파일 4 Hz 실측에서 직렬과 `--prefetch-file` 조건을 따로 기록한다. 두 경우에 `--from-s 60 --until-s 180`, 보드 전력, 디코더 스레드 수, 모델·정책, 스냅샷 방식을 고정한다. 480개 유효 슬롯, 누락·기록 오류 0건, 벽시계 120.5초 이하, 전체 및 마지막 30초의 출력 p95와 마지막 출력 지연 각각 250 ms 이하를 120초 지속 처리 조건으로 둔다. 원본 PTS 및 프레임 번호, 검출·판단·알림 일치 여부도 확인한다.

같은 4K HEVC 원본을 하드웨어 경로로 검증할 때는 같은 프로파일·4 Hz·1배속·구간에서 `--nvdec-hevc-file`을 지정한다. 선택 패킷과 색 변환을 현재 추론에 겹치는 조건은 `--prefetch-file`을 함께 사용한다. PTS는 GStreamer 구간을 소스 타임라인으로 변환한 값이다. OpenCV와 원본 프레임 번호 및 PTS는 1 ns 허용 폭에서 대조한다. 색 변환 경로가 다른 경우 검출·판단·알림도 각각 대조한다. 디코딩 단독 확인 시간은 추론을 포함한 1배속 판정과 분리한다.

### 2026-12-01 P430 파일 비교

설정은 [전체 화면](../configs/detection/p430-cctv-full-frame.json), [겹침 타일](../configs/detection/p430-cctv-tiles.json), [B3 정책](../configs/replay/p430-cctv.json), [사건 평가](../configs/evaluation/p430-cctv-pilot.json)에 있다. 사람 모델과 D1 칼 모델을 설정의 경로에 둘 수 있는 승인 환경에서 영상 절대경로를 지정한다. 현재 구성의 `device: 0`, CUDA Graph, 칼 FP16은 Orin 시험 설정이다. 실행별로 새 출력 경로를 사용한다.

```bash
export PYTHONPATH=src
VIDEO=/authorized/path/p430-20261124.mp4
OUT=runs/p430-final-20261201
PIPE=configs/replay/p430-cctv.json
etr-detect --input "$VIDEO" --source-id p430-20261124 --sample-hz 4 --detector-config configs/detection/p430-cctv-full-frame.json --output-dir "$OUT/baseline-a"
etr-run --input "$VIDEO" --source-id p430-20261124 --sample-hz 4 --pace-1x --parallel-jpeg --detector-config configs/detection/p430-cctv-full-frame.json --pipeline-config "$PIPE" --output-dir "$OUT/baseline-1x"
etr-run --input "$VIDEO" --source-id p430-20261124 --sample-hz 4 --pace-1x --parallel-jpeg --detector-config configs/detection/p430-cctv-tiles.json --pipeline-config "$PIPE" --output-dir "$OUT/tiles-run"
etr-replay --input "$OUT/baseline-a/detections.jsonl" --config "$PIPE" --modes B0,B1,B2,B3 --output-dir "$OUT/baseline-replay"
etr-replay --input "$OUT/tiles-run/detections.jsonl" --config "$PIPE" --modes B0,B1,B2,B3 --output-dir "$OUT/tiles-replay"
```

정답의 사람·칼 박스, 사건 구간, 분석 샘플의 소지자와 칼 좌표는 검출 결과를 열기 전 작성한다. 확정한 작업용 정답 `TRUTH`와 실행 기록이 있는 환경에서 A와 연결 진단을 계산한다.

```bash
TRUTH=/authorized/path/truth.json
BASE_REVIEW=/authorized/path/evidence-baseline.json
TILE_REVIEW=/authorized/path/evidence-tiles.json
python tools/evaluate_cctv_boxes.py --truth "$TRUTH" --run-dir "$OUT/baseline-a" --replay-dir "$OUT/baseline-replay/B3" --detector-config configs/detection/p430-cctv-full-frame.json --pipeline-config "$PIPE" --output-dir "$OUT/baseline-a-box-eval"
python tools/evaluate_cctv_boxes.py --truth "$TRUTH" --run-dir "$OUT/tiles-run" --detector-config configs/detection/p430-cctv-tiles.json --pipeline-config "$PIPE" --output-dir "$OUT/tiles-box-eval"
python tools/evaluate_cctv_events.py --truth "$TRUTH" --policy configs/evaluation/p430-cctv-pilot.json --run full-frame "$OUT/baseline-a" "$OUT/baseline-replay" --run tiles "$OUT/tiles-run" "$OUT/tiles-replay" --supplement "$BASE_REVIEW" --supplement "$TILE_REVIEW" --output-dir "$OUT/event-comparison"
```

`evaluate_cctv_boxes.py`는 클래스마다 IoU 0.5에서 confidence 우선 일대일 대응을 사용한다. 사람 운영점 0.50, 칼 0.288373351이고 칼 검출 출력 후보 하한은 0.15다. `truncated_ap50`은 기록된 후보만 사용하는 101점 AP50이다. 원래 점수 전체 범위의 COCO AP는 별도 지표다. 연결 진단은 시작부터 2초 내에 수동 주석한 분석 샘플에서 같은 임계값과 사람·칼 IoU 0.5를 사용한다. 미관찰 시간이나 미검수 프레임으로 공백 길이를 연장하지 않는다.

`evaluate_cctv_events.py`의 위치 확인은 해당 시각의 사람·칼 근거를 사용한다. 정답에서 위치 근거를 검수하지 않은 시각의 양성 구간 내 알림은 추가 확인이 필요하며, 선택적 `--supplement`로 그 확인 기록을 연결한다. 확인 전에는 시간 중첩만으로 정확한 위치를 추정하지 않는다.

### 실제 실행의 시연 파일

```powershell
$env:PYTHONPATH = 'src'
python tools/render_cctv_demo.py --input VIDEO.mp4 --run-dir RUN_DIR --output DEMO.mp4
```

`RUN_DIR`에는 해당 영상으로 생성한 `summary.json`, `detections.jsonl`, `decisions.jsonl`, `events.jsonl`이 필요하다. `--start-s`, `--end-s`로 시연 구간을 선택할 수 있다. 원본 시각, 분석 샘플 시각, 실제 알림 시각과 근거 프레임은 화면에 표시된다. 박스는 원래 분석 프레임으로부터 0.5초까지만 유지하며 이 경우 마지막 샘플 시각을 표시한다. MP4는 오디오 없는 1280×720 고정 FPS 오프라인 결과다. 전달본은 FFmpeg의 H.264 CRF 22로 압축했다. 하이라이트는 원본 시각 [1.5, 54.5)초와 [226.5, 248.5)초를 이어 붙였으며, 실제 압축 명령과 편집 구간은 전달본의 영수증에 있다. 전체 재디코딩으로 산출물을 확인하고 실시간 속도는 별도 페이스드 기록을 사용한다.

### 기존 시간 전용 평가

호환되는 시간 전용 평가기의 가상 자료 재현 예시다. 위치 검증이 없는 이전 실험의 결과는 이 시간 전용 계약으로 해석한다.

```powershell
$env:PYTHONPATH = 'src'
python -m edge_threat_response.replay_cli --input tests/fixtures/replay/basic.jsonl --config configs/replay/development-v2.example.json --output-dir runs/event-evaluation-synthetic-v1/replay
python -m edge_threat_response.evaluate_cli --ground-truth tests/fixtures/evaluation/ground-truth.json --replay-manifest tests/fixtures/evaluation/replay-manifest.json --policy configs/evaluation/synthetic.example.json --output-dir runs/event-evaluation-synthetic-v1/evaluation
```

`etr-evaluate`의 예제 [정답](../templates/experiments/ground-truth.template.json)과 [연결표](../templates/experiments/replay-manifest.template.json)에서 시간·그룹 계약을 확인한다. 원래 독립 평가 경로는 `--freeze-receipt`로 고정된 검출·가중치·입력·정답·정책의 지문을 대조한다. 이 대조는 독립 촬영 및 관계 정답의 실제 검수를 담당자가 확인해야 한다는 점을 바꾸지 않는다. 현재 실행에 사용한 명령과 결과의 적용 범위는 [Verification](verification.md)에 연결한다.
