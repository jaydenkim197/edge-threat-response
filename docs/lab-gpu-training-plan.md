# 프로젝트 인프라 — 연구실 GPU 서버 운영 가이드

## 연구실 서버 파일 경로

2026-11-30 KST · 신규 학습·개발 평가와 이관한 실험 자료는 `lab-gpu`에서 조회한다. 아래 `~/`는 연구실 서버의 접속 계정 홈이다. 이 절을 현재 경로의 기준으로 사용한다.

| 자료 | 현재 위치 및 조회 방법 |
| --- | --- |
| 연구실 학습 작업·GPU 잠금 | `~/etr-training/`. 기존 병렬 작업 폴더와 공용 `locks/`를 사용한다. |
| 야간 큐 상태·실행 결과 | `~/etr-p430-overnight-20261126/status.json`, 같은 폴더의 `jobs/<실험 ID>/`. 시도별 명세·로그·종료 영수증과 `work.json`의 출력 위치를 확인한다. |
| 2차 최적화 코드·환경 | `~/etr-training/phase2-incoming/phase2-code/` 및 `~/etr-gpu-benchmark-20261126/.venv/`. 대안 모델 환경과 증거는 `~/etr-alt04-20261127/`에 있다. |
| P430 개발 릴리스 | `~/etr-training/phase2-incoming/phase2-data/`. `development-receipt.json`과 `runs/p430-site-20261124-v1/{plan.json,protection.json,tiles/}`에서 실행 범위와 고정 분할을 확인한다. |
| P430 자체 촬영 중앙 크롭 | 개발 릴리스의 `runs/p430-t1-20261120-v1/dataset/`에 1,739쌍과 명세가 있다. 시간 경계 완충 162쌍은 `~/etr-training/pc-retirement-20261128/p430-development/pc12/dataset/`에 별도 보관한다. 두 경로의 이미지 이름 교차는 0건이다. |
| M2·검수 외부 CCTV 개발 입력 | 개발 릴리스의 `data/processed/m2-real-20261107-v1/`와 `data/processed/s1-video-reviewed-20261114-v1/`에 각각 학습용 11,884쌍과 1,135쌍이 있다. |
| PC11~14 모델·결과·승인 자료 | `~/etr-training/pc-retirement-20261128/`. `supplement/<node>/`, `site-development/<node>/`, `pc12/`, `pc14/`, `checkpoints/pc14/`, `pc13-historical-work/pc13/` 등에서 매니페스트와 검증 영수증을 조회한다. |
| 과거 학습 데이터 복원 | 위 보관본의 `datasets-20261130/source-training-catalog.jsonl`에서 릴리스와 각 파일 SHA를 찾고 `restore-index.json`의 SHA 키로 서버 파일을 찾는다. 이번에 인덱스 19,917개 대상 경로가 모두 존재함을 확인했다. `receipt.json`과 `unresolved.json`에 원래 해시로 복원하지 못한 RAW v2 파일 8개를 기록했다. |
| 종료한 검수 사이트 | `~/etr-review-migration-20261130/`. `final-offline-snapshot/verification.json`으로 DB 사본, `groups/`로 정적 자료 전송을 확인한다. 루트의 `verification.json`이 전체 오프라인 이관 완료 영수증이다. [운영 종료·보관 상태](team-review-deployment.md#검수-사이트-운영-종료--2026-11-30) |

### 기존 모델 파일 찾기

다음 경로는 `~/etr-training/pc-retirement-20261128/` 기준이다. 파일 해시를 각 매니페스트와 대조하고, 기존 실험의 Windows 경로는 파일 출처를 확인하는 데 사용한다.

| 모델·기록 | 보관본 상대 경로 |
| --- | --- |
| M2-n | `supplement/pc13/runs/training/m2-real-20261107-v1-raw-m2-n/weights/best.pt` |
| S1-n (합성 보강) | `supplement/pc13/runs/training/s1-synthetic-20261108-v2-raw-s1-n/weights/best.pt` |
| S1+CCTV (D0) | `supplement/pc13/runs/training/s1-video-reviewed-20261114-v1/weights/best.pt` |
| P430 D1 및 공통 결과 | `site-development/pc13/runs/p430-site-20261124-v1-pc13/`의 `train/weights/epoch0.pt`와 `result.json` |
| RF-DETR Windows 체크포인트 13개 | `checkpoints/pc14/`의 `manifest.json`과 `receipt.json` |

기존 학습 실행 파일은 해당 보관본에서 원본 경로가 들어 있는 `manifest.json`을 먼저 확인한다. 노드별 매니페스트가 `scope`와 `path`를 제공하는 경우 두 값을 붙인 경로가 그 매니페스트 디렉터리 기준이다. 보관 파일을 재사용할 때 원래 SHA를 검증하고 새 실행에 필요한 Linux 경로는 별도 설정으로 지정한다.

11/24 최종 독립 평가 영상·파생물·정답은 기존 보호 위치에 둔다. M2 보호 테스트 사본과 11/17·19 개발 원본 영상의 오프라인 보관은 운영자 보관본을 참조한다. 장비 배포 경로는 [Orin 운영 문서](orin-runtime-setup.md)를 따른다.

2026-11-26 KST · 연구실 GPU 6장 사용 승인 `DECISION` · 단일 GPU 합성 연산과 벤치마크용 가상환경 `VERIFIED` · 실제 데이터 동시 부하와 학습 큐 확장 `PLANNED`

## 2026-11-28 GPU별 병렬 실행

서버의 전력·냉각 여유에 대한 사용자 확인에 따라 독립 작업은 GPU별로 배정한다. 새 Linux Worker의 `parallel_gpu: true`는 지정 UUID의 잠금과 해당 GPU의 CUDA 점유를 검사한다. Worker마다 대기열·상태·출력 폴더는 별도로 두고 잠금 디렉터리는 공유한다. `exit_when_done: true`를 사용하는 단일 작업 Worker는 종료 영수증을 쓴 뒤 끝난다.

20:30 KST에 RTX 3090 #2의 YOLO26m Teacher와 #1의 YOLO26n 일반 대조군이 동시에 학습 중임을 PID·GPU 점유·대조군 진행 상태로 확인했다. 다음 작업은 입력 승인·선행 조건·GPU 메모리에 맞춰 배정한다. 두 장 동시 본학습 확인이며 여섯 장 동시 부하의 장기 실측은 아직 없다. [대기열 처리](p430-overnight-queue.md#2026-11-28-독립-대조군-병렬-실행)

## 새 Codex 세션의 접속 절차

연구실 네트워크 또는 승인된 VPN에 연결된 Windows 호스트에서 기존 OpenSSH alias `lab-gpu`와 로컬 SSH Agent를 사용한다. 로컬 SSH 설정과 신뢰할 호스트 키는 접속 호스트에서 관리한다. 비밀번호, 토큰, SSH 개인키와 SSH 설정 원문은 저장소에 넣지 않는다. 클라우드 세션은 별도로 승인된 네트워크·인증 경로가 제공될 때 접속할 수 있다.

PowerShell에서 다음 읽기 전용 명령으로 접속과 GPU 상태를 확인한다. 첫 쿼리는 물리 번호, UUID, PCI bus ID, VRAM, 사용률이다. 둘째 쿼리는 현재 CUDA 작업의 UUID를 보여준다.

```powershell
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 lab-gpu 'hostname && nvidia-smi --query-gpu=index,uuid,pci.bus_id,name,memory.total,memory.used,utilization.gpu --format=csv,noheader && nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader'
```

별칭을 찾지 못하거나 연결이 타임아웃되면 실행 호스트의 로컬 SSH 설정과 네트워크를 확인한다. 공개키 인증 거부는 그 호스트의 SSH Agent와 등록 상태를 점검한다. 호스트 키가 미등록이거나 변경됐으면 운영자가 제공한 지문을 먼저 대조한다. 접속과 상태 조회가 성공하면 실제 작업 직전에 [GPU 예약 절차](#gpu-예약장시간-실행복구)를 적용한다.

## 장비 및 실행 환경

Windows의 기존 SSH alias와 OpenSSH Agent로 `BatchMode=yes` 접속했다. 서버는 Linux Mint 20.3 x86-64, glibc 2.31이며 Threadripper 3960X 24코어/48스레드와 RAM 251 GiB를 장착하고 있다. 조회 당시 가용 RAM은 232 GiB였다. 일반 사용자 홈은 쓰기 가능하고 루트와 같은 NVMe ext4에 있다. `df`의 여유 279 GiB는 해당 파일시스템의 공유 수치다. 계정별 quota는 확인되지 않았다. 별도 HDD와 NVMe 마운트는 초기 운영에서 제외한다. Git 2.25.1, rsync 3.1.3, `nohup`, `flock`, `sha256sum`을 확인했다. `tmux`·`screen`은 PATH에 없고, 사용자 systemd는 조회 시 동작하나 `Linger=no`였다.

| 물리 GPU ID | 사양 | 사용 승인 및 우선 용도 |
| --- | --- | --- |
| 0, 5 | RTX 3080 각 10 GiB, Ampere, CC 8.6 | 승인 · 640 입력 n/s 공통 비교 |
| 1, 2 | RTX 3090 각 24 GiB, Ampere, CC 8.6 | 승인 · YOLO26m, P2, 고해상도, 조건부 증류 |
| 3, 4 | GTX 1080 Ti 각 11 GiB, Pascal, CC 6.1 | 승인 · FP32 평가·배치 추론, 처리량이 유리할 때 가벼운 학습 |
| PC11~14 각 0 | RTX 3060 각 12 GiB, Ampere, CC 8.6 | 승인 · 독립 seed 재현, 평가·수집, Holding 학습 |

18:24 KST 조사에서 연구실 여섯 장의 물리 번호·PCI bus ID·UUID를 대조했고 CUDA 작업 목록이 비어 있었다. 사용 승인은 이후의 유휴 상태를 보장하지 않는다. UUID 원문과 접속 값은 로컬 운영 정보로 관리한다. 기존 드라이버 560.35.05는 CUDA 12.6을 보고한다. 시스템 Python은 3.8.10이며 프로젝트는 Python ≥3.10이 필요하다. 홈의 벤치마크 전용 환경에서 CPython 3.12.16, PyTorch 2.6.0+cu124, torchvision 0.21.0+cu124, Ultralytics 8.4.152를 설치하고 의존성을 검사했다. PC11~14의 기존 가상환경에서도 torch·torchvision·Ultralytics의 같은 버전을 확인했다. 연구실 Linux wheel 지원 목록에는 `sm_60`과 `sm_86`이 있으며 Pascal 6.1과 Ampere 8.6의 실제 CUDA NMS·학습 스텝을 별도로 확인한다. [NVIDIA 드라이버 호환 표](https://docs.nvidia.com/cuda/archive/12.6.3/cuda-toolkit-release-notes/index.html#cuda-toolkit-and-minimum-required-driver-version-for-cuda-minor-version-compatibility) · [CUDA 바이너리 호환성](https://docs.nvidia.com/cuda/cuda-programming-guide/pdf/cuda-programming-guide.pdf) · [PyTorch 공식 cu124 wheel](https://pytorch.org/get-started/previous-versions/#v260)

## 사용 범위

- 2026-11-28부터 신규 학습·평가의 사용 승인 범위는 연구실 물리 ID **0~5**다. PC11~14는 기존 실험 자료 이관을 위해 접속한다. GPU를 비우기 위해 다른 사용자의 프로세스를 종료하거나 파일을 수정하지 않는다. 시스템 전역 설정·NVIDIA 드라이버·GPU 전력 제한은 기존 구성을 사용한다. RTX PRO 6000은 배정 목록에서 제외한다.
- 사용자 홈과 프로젝트 전용 가상환경 범위에서 작업한다. `sudo`, 공유 디스크 사용, 부팅 시 자동 실행이 필요해지면 연구실 운영 권한을 확인한다.
- 데이터와 가중치는 승인된 입력만 전송하고 원본과 수신본 해시를 대조한다. 최종 독립 평가 영상·파생 프레임·정답은 외부 반입 대상에서 제외한다.

## 사용자 전용 구축과 검증

1. 홈의 사용자 전용 디렉터리에 소스, 가상환경, 읽기 전용 입력 릴리스, 실행 기록을 둔다. 새 작업 폴더는 `umask 077`로 만들고 입력·압축본·예상 체크포인트를 합친 용량을 복사 직전에 확인한다. 시스템 Python·드라이버·공용 마운트는 기존 구성을 사용한다.
2. 서버에서 공개 GitHub 저장소의 `main` 조회에 성공했다. HTTPS로 독립 clone 후 학습 실행 커밋을 detached checkout으로 고정한다. legacy submodule은 필요할 때 별도 범위로 받는다. 코드 출처·커밋, 환경과 큰 데이터는 별도로 관리한다. SSH agent forwarding 없이 기존 로컬 인증 경로를 사용한다.
3. 홈에 공식 릴리스의 uv 또는 관리형 CPython을 검증해 설치하고, Python 3.12를 프로젝트 전용 `.venv`로 고정한다. 우선 PC13과 동일한 torch 2.6.0/cu124, torchvision 0.21.0/cu124, Ultralytics 8.4.152를 사용한다. 서버에서 공식 cu124 wheel 목록과 PyPI에 접속을 확인했다. 바이너리 wheel이 CUDA 런타임을 제공하므로 기존 드라이버로 검증을 시작할 수 있다. `pip check`, import, freeze와 wheel 해시, PC13과 버전 차이를 기록한다. OpenCV GUI 라이브러리 의존 문제가 있어 headless 전환이 필요하면 중복 설치 없이 해당 차이를 기록하고 검증한다. [uv Python 설치](https://docs.astral.sh/uv/guides/install-python/) · [PyTorch 공식 cu124 wheel](https://pytorch.org/get-started/previous-versions/#v260) · [PC CUDA 환경](training-cuda-handoff.md)
4. 실행할 GPU 하나씩 UUID를 마스킹해 가시 장치 1개와 `cuda:0`을 확인한다. `nvidia-smi`로 해당 PID가 할당 UUID에 있는지 대조한다. [CUDA smoke](../tools/cuda_training_smoke.py)로 모델 초기화·validation·체크포인트 저장과 재로딩을 확인한다. SSH 종료 후 작업이 유지되고 다른 세션으로 로그를 읽을 수 있는지도 시험한다. 본 실행 배치는 개발 입력에서 별도로 정한다. Pascal은 우선 FP32 기준으로 배치하고, AMP와 패키지 업그레이드는 따로 검증한다. [NVIDIA Pascal 사양](https://developer.nvidia.com/cuda/gpus/legacy)

## PC11~14 자료 전달과 검증

기존 입력 릴리스는 PC13에서 수집했다. 2026-11-28 운영 전환 후 보존 경로는 **PC11~14 → 로컬 Windows → 연구실 서버**다. 서버에서 PC13의 기존 SSH endpoint에 직접 연결하는 시험은 거부됐다. Windows OpenSSH와 기존 SSH 인증 경로를 사용한다.

- 각 PC 접속 시 기존 P430 Worker의 `pause.request`를 확인하거나 생성한 뒤, 현재 학습이 끝난 출력부터 수집한다. 가중치, 학습 설정, 지표와 실행 영수증의 원본 경로·파일 크기·SHA-256을 manifest에 기록한다. 서버의 `~/etr-training/pc-retirement-20261128/<node>/`에서 manifest와 검증 영수증을 확인한다. PC의 원본을 보존한다.
- 승인된 데이터 릴리스는 서버 보관본과 manifest를 먼저 대조한다. 추가 학습 반입은 필요한 개발 분할의 계보와 해시를 확인한 자료에 한한다. 검수 DB·인증 설정은 별도 비공개 오프라인 보관에 속한다. 11/24 최종 독립 영상·프레임·정답은 기존 보호 위치에 둔다.

2026-11-29 PC12·14 보완 이관 `VERIFIED`. 서버의 `pc-retirement-20261128/` 아래 `supplement/`, `site-development/`, `p430-development/`, `checkpoints/`에 파일 목록과 검증 영수증을 보관한다. 기존 서버 자료를 해시로 대조해 재사용했으며, 논리 파일 3,453개를 원본 SHA-256과 다시 대조해 불일치 0건을 확인했다. 이 수에는 P430 개발 자료 162쌍과 PC14 RF-DETR `.ckpt` 13개가 포함된다. 두 PC에 있는 M2 보호 테스트셋 1,423쌍은 별도 보관본을 검증하기 전까지 적어도 한 사본을 유지한다.

2026-11-30 PC11·13 보완 이관 `VERIFIED`. 기존 서버 사본을 해시로 대조한 뒤 누락분을 보냈다. 초기·보완 보관본을 합쳐 PC11 761개, PC12 2,838개, PC13 4,626개, PC14 1,602개 경로의 SHA-256을 원본과 대조했고 불일치는 0건이다. 서버 `pc-retirement-20261128/`에 노드별 manifest와 영수증을 보관한다. `datasets-20261130/`에는 승인된 과거 train 입력의 복원 인덱스와 영수증이 있다. 기존 객체 19,650개를 재사용했고 누락 267개를 옮겼다. RAW v2 실패 때 변형된 JPEG 8개는 원래 manifest와 해시가 달라 실패 증거 ZIP에 따로 기록했다.

- 보호 M2 테스트셋 1,423쌍, 11/17·19 P430 개발 원본 2개, PC13 stash 3개와 미커밋 작업트리 변경분 2건은 운영자 Windows의 별도 비공개 보관본에서 해시를 확인했다. 최종 독립 평가 자료는 기존 보호 위치를 사용한다.
- PC13의 검수 사이트 예약 작업과 공개 연결은 2026-11-30에 종료했다. 연구실 서버는 비공개 오프라인 보관을 맡는다. 운영 검수 사이트의 26개 묶음과 종료 시점 DB 이관을 파일별 SHA-256으로 검증했다. 2026-12-01에 10월 3일 검수 DB와 Catargiu v11·Dangerous Items VOC 원본 ZIP을 추가로 보관하고 PC13과 서버의 SHA-256을 대조했다. 공급자 ZIP과 이관 영수증은 `~/etr-training/pc-retirement-20261128/provider-verified-20261130/`에 있다. US Mock Attack 원본 ZIP은 연구실 서버에서 동일 제공자 리비전으로 다시 받아 PC13 원본과 SHA-256 및 ZIP CRC를 검증했다. P430 QA 미커밋 변경 6개는 `~/etr-training/pc-retirement-20261128/pc13-qa-20261201/`에 원본 파일·패치와 함께 보관했다. 서버에서 패치를 적용해 복원도 확인했다.

PC13 전체 폴더 삭제를 판단할 때 운영 종료 시점 검수 DB와 이전 개발·운영 시점의 스냅샷을 구분한다. `data/review/team-server/backups/`에서 현재 운영 이관 범위 밖의 해시 고유 SQLite 545개를 확인했다. 2026-12-01에 자동 백업 DB 545종과 S1 자료 구축 DB 32개를 포함한 SQLite 파일을 추가 이관했다. 중복을 제거한 객체 593개와 원래 경로 43,258개를 `~/etr-training/pc-retirement-20261128/pc13-remaining-20261201/historical-review-databases.zip`에 담았다. SHA-256과 SQLite 무결성 검사에서 불일치가 없었다. PC13 전체 정리는 나머지 고유 프로젝트 자료의 검증 뒤 판단한다. CCTV-only 전송 ZIP 내부 2,816개 항목은 승인된 서버 보관본에 같은 SHA-256으로 존재한다. M2 전송 ZIP은 서버와 운영자 보호 보관본을 합쳐 29,466개 중 29,465개가 일치했으며 유일한 차이는 재생성 가능한 `labels.cache`다. [검수 사이트 운영 종료](team-review-deployment.md#검수-사이트-운영-종료--2026-11-30)
- PC11·12·14는 검증된 학습 복제본과 학습 큐를 정리 범위로 본다. 원격접속 도구와 별도 작업공간을 따로 관리한다.

- 릴리스는 승인된 train과 tune/dev-check를 분할별 디렉터리와 manifest로 내보낸다. 목록에서 지정한 M2, 외부 CCTV, P430의 개발 이미지·라벨, 타일과 parent ID, 출처·그룹·split, 계획·설정, 승인된 초기/비교 가중치, 보호 목록의 해시 메타데이터를 포함한다. 승인된 학습 입력과 별도로 P430의 기존 `tune/dev-check`를 평가 전용으로 배치한다. 11/24 최종 독립 영상·프레임·정답과 기존 평가 보호 자료는 전송 대상에서 제외한다.
- 대용량은 상대 경로로 만든 tar를 분할하거나 파일 묶음별로 전송한다. PC13 `Get-FileHash`의 소스 값과 Windows 및 서버 `sha256sum`을 대조하고, 서버에서는 압축 해제 전 아카이브 목록으로 경로·분할을 확인한 뒤 파일별 SHA-256, 수량, 그룹 교차를 검사한다. 불일치한 반입본은 승인하지 않는다. 회수할 때도 체크포인트·설정·결과의 해시를 서버와 PC13에서 확인한다.
- PC13에서 D0 `c6e5244f649de9722c956e0c861e98975c4334e08cdd9c0a6a74dd53f0e28d0a`, D1 `212a4b80e44674a3863daf240e127af797ac34f235a6e8356f23936b6348d190`, 기존 계획 `8a92eefb8f4bf275d5ace1aae46edb37ad7c6fce02a0484e497fec96deb0a28c`의 파일 해시를 확인했다. 전체 데이터의 서버 수신 검증은 전송 시 수행한다.
- 기존 [P430 실행기](../tools/run_p430_site.py)는 PC11~14 전용 노드명, 데이터 디렉터리 구조, 공용 `gpu0-training.lock`을 사용한다. Linux에서 해당 실행기의 자료 검증·평가 로직을 재사용하려면 서버 입력 경로와 장치별 잠금을 연결하고 공통 추출 순서와 예산을 확인해야 한다. Windows 절대 경로가 있는 YAML·이미지 리스트는 Linux 경로로 재생성한다. 원본 release는 보존하고 변환본과 새 해시를 별도 기록한다.

## GPU 예약·장시간 실행·복구

- 모든 트랙에서 동일한 물리 UUID별 `flock`을 공유한다. 한 UUID에는 한 작업을 배정한다. 잠금을 획득한 뒤 `nvidia-smi -i "$GPU_UUID"`에서 물리 ID→전체 UUID와 할당 모델·VRAM을 확인하고, CUDA 작업을 재조회한다. UUID 불일치, 다른 작업 점유, 잠금 실패 시 보류한다. `CUDA_VISIBLE_DEVICES=<전체 UUID>`를 해당 프로세스에만 설정하고 trainer에는 `device=0`을 전달한다. 이 잠금은 우리 프로젝트 안의 경쟁을 막는다. 연구실 전체의 독점 예약이 필요하면 운영자 일정이나 예약 시스템을 사용한다. [Ultralytics 장치 선택](https://docs.ultralytics.com/reference/utils/torch_utils/#ultralytics.utils.torch_utils.select_device)
- 트랙별 run ID·출력·로그·설정 캐시를 분리하고 승인 데이터는 공용 읽기 전용 입력으로 재사용한다. 스왑·공용 CPU/I/O 경합을 줄이기 위해 작은 worker 수부터 시작한다. 작업 순서와 서버 동시 실행 상한은 [통합 실행 계획](training-resource-schedule.md)을 따른다.
- 사용자 홈에서 `nohup`으로 표준 입력을 닫고 작업별 stdout/stderr를 저장한다. PID, 시작 시각, UUID, 데이터/설정/소스 해시, 상태, 종료 코드를 남긴다. 재접속해 `tail -F`, PID와 시작 시각, `results.csv` 마지막 행, 해당 UUID의 GPU 상태를 함께 확인한다. 연결 해제 유지 시험을 통과한 방식으로만 본 실행에 사용한다. 호스트 재부팅이나 로그아웃 정책으로 종료되면 원인을 남기고, 동일 조건의 optimizer 상태가 들어 있는 최신 학습 체크포인트와 manifest를 검증해 새 시도 ID로 재개한다. optimizer가 빠진 가중치는 새 fine-tuning의 초기값으로만 사용한다. 자동 부팅 재개가 필요하면 연구실 스케줄러나 사용자 서비스 지속 권한을 확인한다.
- 공유 디스크로의 이동이나 장기 디스크 예약은 해당 권한을 확인한 뒤 진행한다. 프로젝트 전용 홈 환경에는 관리자 설정이 필요하지 않다.

[Track A·B·C 통합 실행 계획](training-resource-schedule.md) · [Track A 실험](p430-phase2-optimization-plan.md)
