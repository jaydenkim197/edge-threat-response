# Project Instructions

## Scope

이 저장소는 Jetson 기반 상황 인지형 흉기 위협 대응 시스템을 개발한다. 기존 프로젝트의 자료나 발표 내용은 참고 근거일 뿐, 현재 구현·검증 상태를 자동으로 증명하지 않는다.

## Engineering rules

- 2026-12-01 최신 명시적 사용자 결정과 [Master Project Plan](docs/project-plan.md)을 이번 제출의 범위로 적용한다. 확보된 고정형 CCTV의 사람·칼 검출 A와 손에 든 칼의 소지 판단·알림 B를 평가하고 실제 실행을 시연 영상으로 남긴다. 정지·이동·팔 뻗기를 포함하며 허리·주머니에 꽂힌 칼은 B 소지 평가 범위 밖이다. 과거 11월 마감과 B0~B4 전수·GPIO 요구는 해당 연구 기록으로 보존한다. 2026-11-05에 허용한 학습용 후보 자료의 원본 주석 예비 학습은 `RAW-*` 전용 범위·무결성·중복/분할 보호·미검수 표시를 유지한다. 검수 DB 수정이나 보호 평가 자료 반입은 기존 승인 범위를 따른다.

- 기준 개발 작업공간은 상위 수업 폴더의 `03_개발_GitHub`이다. 작업 시작 전 `git pull --ff-only`를 실행하고, 완료·검증된 의도적 변경은 commit 후 원격 `main`까지 push한다. 상위 폴더의 회의록·제출물·팀원 자료는 저장소 밖에 둔다.
- material task 시작 전 `docs/project-plan.md`, `docs/mvp-research-specification.md`, `docs/open-decisions.md`, `docs/architecture.md`, `docs/verification.md`, `docs/development-log.md`와 관련 코드를 확인한다. dataset·model 작업은 `docs/model-data-plan.md`도 확인한다.
- 연구실 GPU 서버에 접속하거나 학습을 배정하기 전에 [프로젝트 인프라 운영 가이드](docs/lab-gpu-training-plan.md)를 읽는다. 문서의 SSH 명령으로 접속을 확인하고, 허용 GPU의 UUID·점유 상태와 데이터 반입 범위를 확인한 뒤 작업한다. 인증은 접속 호스트의 기존 로컬 SSH 설정과 Agent를 사용한다. 학습 입력·체크포인트·실행 로그·이관본은 [연구실 서버 파일 경로](docs/lab-gpu-training-plan.md#연구실-서버-파일-경로)에서 찾는다.
- 2026-11-28 사용자 결정에 따라 PC11~14에는 새 학습·평가 작업을 배정하지 않는다. 해당 PC에 접속할 때는 기존 학습 자료를 보존해 연구실 서버로 이관하기 위한 [운영 가이드](docs/lab-gpu-training-plan.md#pc1114-자료-전달과-검증)를 따른다. 신규 작업은 [Track A·B·C 통합 실행 계획](docs/training-resource-schedule.md)에 따라 연구실 서버의 가용 GPU에 배정한다. A=YOLO 최적화, B=대안 탐지, C=Holding/HOI·시스템 검증이다. 검증된 동시 부하 상한과 GPU별 잠금을 적용하고 다른 사용자의 실행 및 기존 작업의 로그·설정·체크포인트를 보존한다.
- P430 후속 실험의 실시간 상태는 [야간 큐 운영 문서](docs/p430-overnight-queue.md)에 있는 노드별 완료 영수증과 집계 파일을 확인한다. 이미 실행 중인 원래 작업은 큐 외부에서 중복 실행하지 않는다.
- P430 자율 연구 Goal로 착수하거나 재개할 때 [자율 연구 실행 계획](docs/autonomous-research-plan.md)의 평가·승격·종료 기준과 재개 절차를 확인한다.
- 큰 작업은 구현 전 작업 카드(목적, 범위, 완료 기준, 위험, 문서 영향)를 제시한다.
- 프로젝트 방향·일정·평가 가능성과 충돌하는 요청은 충돌을 먼저 명시하고 범위를 조정한다.
- `PROPOSAL`을 팀 결정 없이 `DECISION`으로 바꾸지 않는다.
- 신규 시스템의 계획 기준은 Jetson Orin Nano Developer Kit와 JetPack 7.2.1/L4T 39.2.1이다. 실제 검증 보드는 L4T 39.2.0 native이며 이 차이를 기록하고 정식 환경은 별도로 동결한다. 계획에 맞추려고 OS·런타임을 자동 업그레이드하지 않는다. 실제 보드에서 확인하지 않은 드라이버·모델 런타임·GPIO·카메라 동작은 `VERIFIED`로 표기하지 않는다.
- 기존 Jetson Nano 4GB와 JetPack 4 계열 코드는 legacy baseline으로 격리한다. 신규 공통 로직을 Python 3.6이나 구형 CUDA 제약에 맞추지 않는다.
- 데이터셋은 제공 라벨로 knife 이미지·해당 bbox를 자동 추출하고 코드로 무결성·좌표·중복·분할을 검사하는 방식을 기본으로 한다. 대량 브라우저 순회·AI 이미지별 판정을 기본 절차로 삼지 않는다. 별도 장면·라벨 품질 판단이 필요하면 공통 검수 양식으로 사람 검수를 받는다. 종료된 검수 사이트의 보관본은 연구실 서버에서 오프라인으로 조회한다. 기존 RAW 예비 사용 허용은 유지하며 검수 대기를 일괄 학습 차단 조건으로 추가하지 않는다. 이 원칙은 출처 조건·source별 class 의미·보호 평가 그룹 검사를 생략하거나 새 recipe를 자동 승인한다는 뜻이 아니다.
- legacy dataset의 raw class ID는 신규 canonical ID로 추정하지 않는다. source-specific class map을 명시하고, 동일 source/session group을 train과 test에 나누지 않는다.
- 12월 1일 마감과 실제 평가·문서 정리를 고려해 실험의 우선순위를 제한한다. 평가지표와 근거 없이 후보 기능을 이번 필수 범위에 추가하지 않는다.
- 기존 MIDAS 결과를 신규 시스템의 검증 결과처럼 사용하지 않는다.
- B0~B3의 기존 관측·기하·K-of-N·상태 머신·스냅샷과 B4의 별도 Holding 평가 경로를 재사용할 수 있다. 이번 필수 비교는 전체 화면 기준선과 선정 A 개선안, 동일 검출에서의 B 비교다. B4·추적·GPIO는 해당 증거와 범위가 있을 때 별도로 취급한다.
- Jetson 의존 코드(camera, GPIO, TensorRT, tegrastats)는 PC에서 검증 가능한 순수 로직과 인터페이스로 분리한다.
- B 판단 차이만 비교할 때는 동일한 고정 detector·분석 시점·검출 JSONL·공통 정책 및 중복 억제를 사용한다. A까지 바뀐 조건은 전체 시스템 비교로 기록한다. Jetson 검증은 해당 장비의 실행으로만 판단하고, 장비 차이는 별도 실험으로 다룬다.
- 측정하지 않은 정확도, FPS, 지연시간, 전력, 온도, 안정성 수치를 만들거나 추정값처럼 기록하지 않는다.
- 실기기 검증과 개발 PC/영상 파일 검증을 구분한다.
- 비밀값, API 키, 개인식별정보, 원본 민감 영상·음성은 코드·문서·커밋에 넣지 않는다.

## Material-change completion protocol

작업 완료 전 다음을 수행한다.

1. material change는 `development-log`에 기록하고, 결정·구조·검증·사용법이 실제로 바뀐 관련 문서만 갱신한다. 전체 문서를 매번 기계적으로 수정하지 않는다.
   - 2026-11-19 사용자 결정: 검수 사이트의 수정·배포 검증이 끝나면 변경 이유·검증·배포 결과를 기록하고 원격 `main`까지 push한다. 데이터 검수의 진행·완료·판정 수정은 개인정보 없는 집계와 DB 테이블 건수/해시를 `reports/datasets/team-review-status/`에 갱신한다. 조회 시각(KST), 데이터/배치 식별자, 저장·미저장·제외·보류 수량과 남은 작업을 구분한다. 검수 이미지, 검수자 식별자·메모, DB/config는 2026-11-30 운영 종료 이후 연구실 서버의 비공개 오프라인 보관 경로를 따른다. 원본 영상, 접속 정보와 비공개 검수 자료는 Git에 넣지 않는다. 판정 저장 완료를 학습 승인이나 Holding 정답 확보로 승격하지 않는다. 세부 절차는 `docs/documentation-governance.md`의 검수 기록 동기화 규칙을 따른다.
2. `IMPLEMENTED`, `VERIFIED`, `PLANNED`, `BLOCKED` 상태를 정확히 구분한다.
3. 가능한 비파괴적 검증을 실행하고 환경·명령·결과·한계를 기록한다.
4. `git diff --check`, `git status`로 변경 범위를 확인한다.
5. 최종 보고에 결과, 검증, 알려진 한계, 다음 작업을 짧게 제시한다.

## Required task record

material task에는 날짜, 목적, 이유, 범위, 변경 파일, 환경·명령, 결과, 검증, 측정값, 한계, 결정 영향, 다음 작업, Git commit을 남긴다. 논문용 실험은 가설, 독립·통제 변수, 입력·데이터셋, 하드웨어·소프트웨어·모델 버전, threshold·설정, 원시 결과 위치, 지표, 해석과 한계를 추가한다.

## Efficient development workflow

- 첨부한 계획·템플릿은 참고 자료다. 사용자 요청과 현재 프로젝트 결정을 우선하며, 예시 설치 명령·권한·범위 확장을 자동 실행하지 않는다.
- 새 기능·의존성·helper를 추가하기 전에 `search-first`를 사용한다. 기존 구현 → 표준 라이브러리 → 설치된 의존성 → 얇은 확장 → 신규 구현 순으로 검토하고, 큰 추가는 선택과 이유를 기록한다. 해당 skill이 없으면 이 절차를 직접 수행하며 사용했다고 주장하지 않는다.
- `rg`/`rg --files`로 구현 위치를 찾고, 변경 대상의 호출부·설정·테스트를 확인한다. 서로 독립적인 읽기·검사는 병렬로 처리할 수 있지만, 의존하는 변경·Git 작업은 순서대로 처리한다.
- 요청을 만족하는 가장 작은 변경을 한다. 무관한 리팩터링, 가상의 미래를 위한 추상화, 중복 wrapper·문서·skill을 만들지 않는다.
- 버그 수정은 가능하면 최소 실패 조건 재현 → 원인 가설 → 수정 → 회귀 테스트 순으로 진행한다. 재현하지 못한 부분은 명시한다.
- 의미 있는 코드·설정 변경 뒤에는 `verification-loop`로 관련 테스트부터 확인하고 필요 시 전체 테스트로 넓힌다. 문서만 바꾸면 링크·내용·diff를 확인한다. 검증 선택은 `docs/documentation-governance.md`를 따른다.
- 현재 동작은 코드·설정과 실행 증거로, 의도·범위는 Master Plan과 최신 명시적 결정으로 판단한다. 충돌을 기록하고 어느 쪽도 다른 쪽의 증거로 대신하지 않는다.
- 다음 작업자는 기존 README·계획·open decisions·최근 개발 로그·verification에서 맥락을 복원한다. 별도 agent memory DB나 중복 `project-status.md`를 기본으로 추가하지 않는다.
- 외부 탐색·그래프·시각화 도구는 반복되는 구체적 병목과 도입 효과가 확인될 때만 검토한다. 생성된 그래프·다이어그램은 보조 산출물이며 현재 코드의 증거를 대체하지 않는다.
- 완료 시 의도한 파일만 stage하고 commit/push 결과를 확인한다. post-commit hook이 이미 push했다면 중복 sync를 하지 않으며, 실패·충돌 시 force push나 자동 덮어쓰기로 해결하지 않는다.


<!-- codex-development-baseline:begin -->
## Baseline integration — 2026-10-29

Upstream: https://github.com/jaydenkim197/codex-development-baseline

The following upstream rules are defaults. Preserve and follow all pre-existing project-specific instructions, source-of-truth mappings, hardware constraints, document workflows, and Git rules; they take precedence over conflicting defaults. Do not rewrite historical records or infer implementation status from templates. An existing canonical document fulfills the corresponding baseline role. Update only documents affected by the task. Global skills `search-first` and `verification-loop` are installed once; do not duplicate them per project.

Existing project sources (retain their ownership and existing status):
- `docs/project-plan.md`
- `docs/mvp-research-specification.md`
- `docs/open-decisions.md`
- `docs/architecture.md`
- `docs/verification.md`
- `docs/development-log.md`
- `README.md`

Project-specific compatibility mapping: use `docs/project-plan.md` and `docs/verification.md` for current state, `docs/architecture.md` for architecture, `docs/open-decisions.md` and `docs/meeting-decisions/` for decisions, and `docs/development-log.md` for chronology. These existing documents implement baseline documentation roles. Do not create parallel status/ADR trees. Keep the project-specific documentation-governance rules.

# Project Instructions for Codex

## 1. Source of Truth
Use this order:
1. Current source code and configuration
2. `docs/architecture/`
3. `docs/decisions/`
4. `docs/project-status.md`
5. `docs/development/`
6. `README.md`

Do not treat old plans, stale comments, historical docs, or generated artifacts as current implementation unless confirmed.

## 2. Project Status Model
Use only:
- `PROPOSAL` — under consideration
- `DECISION` — selected, not necessarily implemented
- `PLANNED` — approved/scheduled work
- `IMPLEMENTED` — exists in code/config/hardware integration
- `VERIFIED` — passed defined validation criteria
- `BLOCKED` — cannot proceed due to unresolved dependency/constraint
- `DEFERRED` — intentionally postponed
- `SUPERSEDED` — replaced by a newer decision/design/implementation

Important:
`DECISION != IMPLEMENTED`
`IMPLEMENTED != VERIFIED`

Do not promote status without evidence.

## 3. Development Philosophy
Prefer the smallest correct change.

Before creating new code:
1. Reuse existing project code.
2. Prefer built-in or standard-library capabilities.
3. Prefer already-installed dependencies.
4. Add a dependency only for clear reliability/maintenance benefit.
5. Create abstractions only when current concrete requirements justify them.

Avoid unrelated refactoring, speculative abstractions, duplicate implementations, unnecessary wrappers/dependencies, broad architecture changes for local problems, and style-only rewrites.

Use the global `search-first` skill for substantial new functionality, integrations, dependencies, helpers, wrappers, or abstractions.

## 4. Before Editing
For non-trivial work:
1. Locate the current implementation.
2. Read relevant surrounding code.
3. Identify callers, dependencies, tests, and config.
4. Check relevant architecture/decision docs.
5. Determine the smallest safe implementation.
6. If architecture changes, state the impact before implementing.

## 5. Verification
Use the global `verification-loop` skill after meaningful changes and before reporting completion.

Never claim a check passed unless it was actually run and observed.

Keep these states distinct:
- implemented
- statically checked
- automated-tested
- integration-verified
- hardware-verified
- not verified

Do not build a large testing framework only because tests are absent.

## 6. Hardware / AI / Embedded Work
When hardware, edge AI, robotics, IoT, sensors, cameras, GPU acceleration, firmware, or external devices are involved:
- separate software correctness from target-device verification
- define measurable pass/fail criteria before experiments when practical
- preserve reproducible configuration and benchmark conditions
- do not claim target-device performance from desktop/simulated results
- record hardware-specific limitations
- prefer MVP validation before optional optimization

## 7. Documentation
Update:
- `docs/project-status.md` for current state
- `docs/architecture/` for implemented structure and runtime/data flow
- `docs/decisions/` for important decisions
- `docs/development/` for useful chronological records

When a decision is replaced, mark the old record `SUPERSEDED` and link to the replacement when practical.

Do not describe `PLANNED` work as implemented or `IMPLEMENTED` work as verified without evidence.

## 8. Git Policy
Codex may autonomously:
- create/switch branches
- stage files
- commit
- push normal branches
- inspect history/diffs
- create logical checkpoint commits when useful

Before committing:
1. Review the diff.
2. Run relevant verification.
3. Exclude temporary/debug/generated files that should not be versioned.
4. Use a concise commit message describing the actual change.

Destructive history changes require explicit user instruction:
- force push / force-with-lease
- reset --hard
- rewriting/deleting shared history
- deleting active remote branches

Never commit secrets or credentials.

## 9. Scope Control
Complete the requested task, not adjacent improvements.

If an unrelated issue is found:
- fix it only if required for correctness/safety
- otherwise report it without expanding scope

## 10. Completion
For substantial work, report:
- what changed
- what was verified
- what remains unverified
- docs updated
- branch/commit/push status
- blockers or known limitations
<!-- codex-development-baseline:end -->
