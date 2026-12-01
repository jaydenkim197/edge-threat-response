# System Architecture

## 확보된 영상의 실행 경로

```text
고정형 CCTV 영상 + 시간축
  → 원본 프레임과 선택한 분석 시점
  → A: 사람·칼 검출 및 원본 좌표 복원
  → B: 칼 검출 / 사람–칼 연결 → 최근 관측 확인 → 경보 상태 전이
  → 사건 시각·근거 프레임·검출/판단/알림 기록
  → 독립 정답 매칭과 영상 시연
```

| 책임 | 현재 구현 |
| --- | --- |
| 영상 입력 | `media.py`가 OpenCV로 파일을 디코딩한다. `etr-detect`와 `etr-run`의 `--sample-hz`는 비어 있지 않은 분석 슬롯마다 원본 시각과 프레임 번호를 남긴다. `etr-run --pace-1x`는 파일 시간에 맞춰 실행하고 예약 슬롯과 출력 지연을 기록한다. RTSP는 별도 어댑터에서 최신 디코딩 프레임과 드롭을 기록한다. |
| A | `detect_cli.py` 및 `detector.py`가 전체 화면 모델 또는 복합 검출기로 사람과 칼을 표준 좌표·이름으로 변환한다. P430 겹침 타일은 `p430_tile_detector.py`의 선택 동작이다. |
| 연결과 B | `spatial.py`, `temporal.py`, `state_machine.py`, `pipeline.py`는 사람–칼 연관성, 최근 관측 및 상태 전이를 처리한다. 같은 검출을 `etr-replay`로 여러 판단 방식에서 재사용할 수 있다. |
| 사건·근거 | `runtime.py`의 `etr-run`이 현재 입력 프레임을 스냅샷과 연결한다. 사건은 `CONFIRMED`에 진입한 시점에 기록한다. Jetson GPIO는 명시적 설정을 받는 별도 출력 포트다. |
| 오프라인 시연 | `tools/render_cctv_demo.py`에서 실제 입력의 해시와 실행 로그의 프레임·이벤트를 대조한다. 분석 샘플의 박스, 상태, 경보 시각 및 근거 프레임을 덧붙인 MP4를 생성하고 전체를 다시 디코딩한다. |
| 평가 | `tools/evaluate_cctv_boxes.py`는 표본 사람·칼 상자와 시작부 연결을 채점한다. `tools/evaluate_cctv_events.py`는 수동 위치 근거를 같은 원본 시각의 알림과 연결한다. 시간·위치 조건과 산출물 사용법은 [평가 절차](controlled-experiment-protocol.md)에 있다. |

### Detector / media adapter — `IMPLEMENTED`, PC `VERIFIED`

- 단일 또는 composite 어댑터는 모델 클래스와 confidence를 표준 `person`, `knife`에 대응한다. 필수 구성요소가 실패하면 해당 프레임 전체를 `detector_error`로 남긴다.
- P430 D1 `p430_tile640`은 1920×1080 입력 또는 3840×2160의 중앙 1920×1080을 768×640 겹침 타일 여섯 개로 처리한다. 타일 내부 경계에 잘린 후보를 제외하고 타일 위치를 되돌려 IoU 0.55 NMS로 중복을 정리한 후 원본 위치로 복원한다. 원본 화면의 중앙 외 사례는 A·B의 전체 평가 분모에 포함한다.
- 타일의 모델 입력은 기본 640이며 높이·폭 순서의 `[640, 768]`도 지원한다. `premerge_conf`는 타일 후보 하한이고 `conf`는 병합 후 출력 하한이다. `half`는 선택형 FP16이다. 설정의 가중치·정밀도·해상도와 원본 좌표를 측정 결과에 남긴다.
- 보드 최적화로 선택형 `cuda_graph`, `parallel_cuda` 및 B3 `--parallel-jpeg`가 있다. 기본 CPU 실행과 별도 조건이다. RTSP의 시각은 호스트 디코딩 완료 경계이고, 파일의 시각은 원본 타임라인이다. [Orin 환경과 재현](orin-runtime-setup.md)

## 사람–칼 연결, 시간 처리, alert 상태

칼마다 가장 가까운 사람 후보를 골라 칼 중심이 확장한 사람 상자에 있는지 판단한다. 거리 결합 정책은 사람이 차지하는 상자 대각선으로 중심 간 거리를 정규화해 추가 조건으로 사용한다. 이러한 특징은 관찰 근거로서 사용되며, 가까이 놓인 칼과 손에 든 칼 또는 다른 소지자를 신뢰성 있게 구분하는지는 평가해야 한다.

B0는 현재 칼 검출, B1은 K-of-N 칼 검출, B2는 현재의 기하 쌍, B3는 K-of-N 기하 쌍을 사용한다. B4는 별도 관계 모델의 Holding 점수로 후보만 교체한다. 점수와 원본 프레임 대응을 확인하고 모델이 없으면 오류를 반환한다. B3의 기본 K-of-N은 소스 단위이고 추적 ID가 없다. `missing`과 `detector_error`는 시간창에서 양성 관측을 추가하지 않는다. [B4 관계 규격](hoi-annotation-contract.md)

`CLEAR` → `CANDIDATE` → `CONFIRMED`의 전이에서 사건과 알림을 함께 호출한다. 근거가 사라지면 `COOLDOWN`으로 들어가고, 설정한 수의 연속 clear sample에서 재무장한다. 지속 사건 중 반복 표시와 별도 사건 알림 수를 구분한다.

## 기록과 실패 계약

- `detections.jsonl`은 `source_id`, `frame_index`, `timestamp_s`, 상태, `label/confidence/bbox_xyxy` 검출로 구성된다. 판단은 `decisions.jsonl`, 사건은 `events.jsonl`, 단계별 시간은 `latency.jsonl`에 기록한다.
- 사건에는 ID, 분석 프레임과 시각, 정책·모델 식별자, 선택적 연결 증거, 스냅샷 상태가 담긴다. snapshot·기록·alarm의 실패는 조치 오류로 남긴다. 계보에는 파일·검출/판단 설정·가중치의 식별 정보와 SHA-256이 포함된다.
- 탐색적 검출 자료를 사건 정답으로 승격하지 않는다. 객체 박스, 사람–칼 관계 및 사건의 관찰 구간을 따로 주석한다. 과거 검수 사이트의 보관 상태와 박스 정의는 [검수 운영 기록](team-review-deployment.md)에 있다.
- 2026-11-05 Orin에서 본 P430 RTSP는 과거 연동 조건이다. L4T 39.2.0 보드 기록과 계획 39.2.1을 구분한다. 장비를 변경한 코드나 후보의 실기기 성능은 해당 실행에서 확인한다. [실기기 증거](../reports/runtime/p430-yolo26n-2026-11-05/report.md) · [현재 검증](verification.md)
