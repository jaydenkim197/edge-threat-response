# 고정형 CCTV의 사람·칼 검출과 손에 든 칼 소지 알림

2026-2 종합설계과제(1) · 2026-12-01 기준

약 4–5 m 높이에서 대각선으로 내려다본 기존 고정형 CCTV 영상을 처리한다. **A**는 사람과 칼의 위치를 검출한다. **B**는 검출된 사람과 칼의 관계 및 관측 시점을 이용해 손에 든 칼의 소지 가능성을 알린다. 경보 시각, 검출 근거, 사건 로그를 함께 보관한다.

2025 MIDAS는 통제된 조건에서의 출발점이다. 이 프로젝트는 넓은 CCTV 화면에서 작고 일부 가려진 칼을 놓치면 후속 소지 판단도 실패한다는 점에서 출발한다. A의 검출 오류, 사람–칼 연결 오류, 시간 조건의 손실, 실제 처리 지연을 각각 측정한다. 시스템 출력은 검출·연결 증거에 기반한 확인 요청이며 공격 의도나 범죄 여부를 판정하는 기능은 범위 밖이다.

## 평가 범위와 목표

- 사람이 영상에서 확인할 수 있는 손의 칼 소지를 대상으로 한다. 정지, 이동, 팔을 뻗은 자세를 포함한다.
- 허리·주머니에 꽂힌 칼과 바닥·책상 등에 놓인 칼은 A의 객체 정답으로 유지한다. B의 양성 사건은 손으로 든 구간이다. 사람이 확인할 수 없는 구간은 사전 정의한 판독 불가 기준에 따른다.
- 목표는 관찰 시작 후 2초 이내 사건 알림 재현율 90% 이상, 알림 정밀도 90% 이상, 선택한 분석 주기에서 대기열 증가 없는 1배속 지속 처리다.
- [현재 측정과 검증 상태](docs/verification.md)에 달성 여부, 실제 분모, 실행 로그와 남은 한계를 기록한다. 이전 이미지 성능과 Jetson 실험의 적용 범위도 이 문서에서 확인한다.

2026-12-01 P430 편집본의 탐색적 실측에서 전체 화면과 6타일이 Orin Nano의 파일 4 Hz·1배속에서 각각 1,182개 분석 슬롯을 전부 처리했다. 두 B3 조건 모두 2초 이내 2/5건을 올바르게 알렸으며, 알림 정밀도는 전체 5/9(55.56%), 타일 3/14(21.43%)였다. 두 정확도 목표가 미달했다. 칼 박스와 사건 시작부의 상반된 결과는 [실험 결과](docs/verification.md)에서 확인할 수 있다.

## 실행

Python 3.10 이상과 OpenCV, PyTorch/torchvision, Ultralytics가 설치된 환경을 사용한다. 영상, 가중치 및 생성 결과는 접근이 허용된 로컬 위치에 두고 가중치 경로와 클래스 ID는 각 검출 설정에 기록한다. PC와 Jetson의 ML 런타임은 각 장비에 맞는 구성을 사용한다.

```powershell
$env:PYTHONPATH = 'src'
python -m edge_threat_response.detect_cli --help
python -m edge_threat_response.replay_cli --help
python -m edge_threat_response.evaluate_cli --help
```

설치형 CLI는 `etr-detect`(검출), `etr-run`(검출·판단·스냅샷), `etr-replay`(동일 검출 재판단), `etr-evaluate`(사건 정량 평가)다. 개발용 모듈 실행과 설치형 명령, 평가 입력 규격 및 현재 비교의 재실행 조건은 [평가 절차](docs/controlled-experiment-protocol.md)와 [검증 기록](docs/verification.md)을 따른다. `python -m unittest discover -s tests -v`로 저장소 테스트를 실행한다.

## 기준 문서

| 문서 | 역할 |
| --- | --- |
| [Master Project Plan](docs/project-plan.md) | 문제 정의, 연구 질문, 범위와 완료 조건 |
| [MVP Research Specification](docs/mvp-research-specification.md) | 소지 정답과 비교 원칙, 후속 기법 선별 기준 |
| [Architecture](docs/architecture.md) | 입력, A·B, 기록 및 평가 경로 |
| [Evaluation](docs/controlled-experiment-protocol.md) | 주석, 데이터 분리, 매칭, 지표와 재실행 |
| [Verification](docs/verification.md), [Development Log](docs/development-log.md) | 확인한 수치와 조건, 변경·실험 이력 |
| [Open Decisions](docs/open-decisions.md), [English overview](docs/research-overview-en.md) | 결정 변경 근거, 외부 안내 |
| [Orin 런타임](docs/orin-runtime-setup.md), [연구실 인프라](docs/lab-gpu-training-plan.md), [데이터 기록](reports/datasets/README.md) | 장비·자료 보관과 이전 실험 재현 |

과거 학습·파일·RTSP 결과는 [보고서](reports/)와 개발 로그에 날짜와 조건을 유지해 보관한다. MIDAS 자산은 [별도 submodule](docs/legacy-asset-selection.md)에 있다. 신규 경로만 확인하려면 일반 clone을 사용하고, 과거 자산이 필요하고 사용 권한을 확인한 경우 `git submodule update --init --recursive`로 복원한다.

코드 저장소는 상위 수업 폴더의 `03_개발_GitHub`다. 원본 영상, 민감 스냅샷, 비공개 검수 및 회의·제출 자료는 저장소 밖 또는 Git에서 제외된 승인 경로에 보관한다. 개발·동기화 절차는 [AGENTS.md](AGENTS.md)를 따른다.
