# Documentation Governance

## 현재 문서 운영 — 2026-12-01

보유 고정형 CCTV에 대한 사람·칼 검출 A와 손 소지 알림 B가 현재 평가 범위다. 현재 가정·비교·완료 기준은 [Master Project Plan](project-plan.md), 수행한 검증은 [Verification](verification.md)에 둔다. 과거 B0~B4 전수 검증과 11월 일정은 해당 날짜의 기록이다. 새 기준과 충돌하는 이전 결정에는 [변경 근거](open-decisions.md)를 연결한다. 원시 로그, 모델·데이터 식별 및 과거 측정은 당시에 확인한 조건과 함께 보존한다.


## 검수 사이트·데이터 기록 GitHub 동기화 — 2026-11-19

사용자 결정 `DECISION`: 검수 사이트 수정·배포 검증이 끝날 때와 데이터 검수의 진행·완료·판정 수정이 확인될 때 관련 기록을 GitHub `main`에 올린다.

- 사이트 작업: 관련 코드·사용법과 `development-log`에 변경 이유, 실제 테스트, 배포 커밋, 운영 확인 및 미검증 범위를 기록한다. 검증하지 않은 배포를 완료로 기록하지 않는다.
- 데이터 기록: [현재 집계](../reports/datasets/team-review-status/report.md)와 [기계 판독 집계](../reports/datasets/team-review-status/status.json)를 같은 조회 결과로 갱신한다. KST 조회 시각, 실행 코드 커밋, 데이터/배치별 준비·저장·미저장·정상/제외/보류·수정 이력 수와 DB 테이블 건수/해시를 남긴다. 같은 수량이어도 판정/수정 이력이 달라지면 기록한다.
- 완료 의미: 모든 대상에 판정이 저장된 상태와, 보류 해결·학습용 승인·Holding 관계 정답 확보를 구분한다. 영상 연계 프레임은 제외 구간에 속해 배정되지 않는 자료가 있어 준비 수에서 저장 수를 뺀 값을 실제 대기열 수로 쓰지 않는다.
- 보관 경계: 2026-11-30 운영 종료 이후 원시 판정·박스 좌표·검수자 정보·메모·수정 이력·DB 백업의 비공개 오프라인 보관은 연구실 서버를 사용한다. 이관 검증이 끝날 때까지 PC13 원본을 보존한다. GitHub에는 개인정보 없는 집계·해시와 관련 변경 근거를 올린다. 영상/이미지·접속 코드·쿠키·DB/config 원본은 올리지 않는다.
- 실행 방식: 2026-11-19 사용자 정정으로 예약 자동화 `github`를 삭제했다. 프로젝트 변경·검증을 마친 개발 작업 안에서 관련 기록을 갱신하고 commit/push한다. 검수 집계는 해당 작업이나 명시적 조회 요청 때 확인하며 주기적 감시·예약 실행은 하지 않는다. 시각·세션/배정 만료만 바뀌면 새 커밋을 만들지 않는다. 조회 실패를 완료로 기록하지 않는다.
- Git: 무관한 로컬 변경은 보존하고 의도한 파일만 검사·stage·commit한다. `main` 반영과 관련 PC의 문서 동기화를 확인하며 force push로 충돌을 해결하지 않는다. 상세 진행 기록은 Git 이력으로 보존하고 과거 실험 결과를 덮어쓰지 않는다.

<!-- docs-refresh-20261106:begin -->
## 현재 문서 운영 보완 — 2026-11-06

목적·일정·현재 단계는 [Master Plan](project-plan.md), 실제 검증 여부는 [Verification](verification.md)의 실행 증거를 확인한다. 날짜별 진행·실패 기록과 과거 보고서는 보존하고 현재 요약과 구분한다. 초기 10/31·B0~B3 범위보다 최신 11월 B4 승인 범위를 우선한다.

[영문 연구 소개](research-overview-en.md)는 외부 연구자용 요약이며 새로운 성능·사용 권한·보안 검증의 근거가 아니다. README·영문·핵심 한국어 문서의 상태를 같은 증거로 맞춘다. 검수 집계에는 조회 시각을 표시하고 표본·원본·실제 학습량을 구분한다. 미완료 항목을 일괄 `VERIFIED`로 바꾸거나 전체 문서의 날짜를 일괄 치환하지 않는다. [이번 점검 목록](../reports/documentation/current-docs-audit-2026-11-06/report.md).
<!-- docs-refresh-20261106:end -->

## 목적

이 문서는 현재 무엇이 사실인지, 어떤 선택이 왜 이루어졌는지, 무엇이 아직 검증되지 않았는지를 빠르게 복원하기 위한 운영 규칙이다.

## 상태 용어

| 상태 | 의미 |
|---|---|
| `PROPOSAL` | 검토 중인 추천안이며 확정되지 않음 |
| `DECISION` | 이후 작업의 기준으로 선택됨 |
| `PLANNED` | 확정됐지만 구현되지 않음 |
| `IMPLEMENTED` | 코드·설정·문서에 반영됨 |
| `VERIFIED` | 명시된 환경과 방법으로 실제 확인됨 |
| `BLOCKED` | 장비·권한·외부 정보 등으로 진행 불가 |
| `DEFERRED` | 의도적으로 후순위로 이동 |
| `SUPERSEDED` | 이후 기록으로 대체됨 |

`IMPLEMENTED`는 `VERIFIED`를 의미하지 않는다. 예를 들어 로컬 테스트 통과와 Jetson 실기기 시험 통과는 별도 증거로 기록한다.

## 문서 역할

| 문서 | 역할 | 갱신 시점 |
|---|---|---|
| `README.md` | 목적, 실행법, 현재 상태의 진입점 | 핵심 상태 변경 시 |
| `project-plan.md` | 목적, 범위, 일정, 성공 조건의 최상위 기준 | 방향·범위·일정 변경 시 |
| `mvp-research-specification.md` | 확정 MVP의 이벤트 정의, 평가·시나리오·제외 범위 | MVP·실험 설계 변경 시 |
| `model-data-plan.md` | dataset/model provenance·label·split·학습 준비 기준 | dataset·model 작업 시 |
| `dataset-source-strategy.md` | 공개 dataset의 목표 domain, source 역할, 채택 한계와 admission audit | 공개 source 후보·recipe·외부 평가 경계 변경 시 |
| `dataset-evaluation-criteria.md` | source gate, 역할별 채택 질문, legacy 사람 검수의 열 정의 | dataset sample 검수와 채택 기준 변경 시 |
| `prior-work-and-dataset-review.md` | 선행연구와 공개 source의 확인 사실·활용 경계 | 문헌 근거·source 접근성 변경 시 |
| `development-log.md` | 변경·결정·검증·한계의 시간순 기록 | material task 종료 전 |
| `open-decisions.md` | 미확정 선택과 결정 기준 | 선택지가 생기거나 확정될 때 |
| `architecture.md` | 현재 시스템 경계와 계약 | 구조·통신·저장 경계 변경 시 |
| `verification.md` | 요구사항별 검증 계획과 증거 | 테스트 계획·결과 변경 시 |
| `pre-orin-work-plan.md` | 현재 Orin 통합·학습·평가 작업표와 과거 준비 기록 | 장비·dataset·학습 의존성 변경 시 |
| `training-cuda-handoff.md` | 승인된 데이터의 CUDA 학습·반입 절차 | training runner·GPU workflow 변경 시 |

## Source-of-truth hierarchy

충돌이 있으면 실제 구현·검증 증거, 최신 명시적 결정, 과거 제안 순으로 해석한다. 문서 역할의 우선순위는 `project-plan → mvp-research-specification → open-decisions → architecture/model-data-plan → pre-orin-work-plan → verification → development-log/meeting evidence`이며, README는 이 문서들의 현재 진입점이다. `PROPOSAL`은 구현 의무나 확정 사실로 해석하지 않는다.

## 기록 규칙

- 기존 기록을 조용히 수정하지 않는다. 결정이 바뀌면 새 기록에서 이전 항목을 `SUPERSEDED`로 연결한다.
- 코드·공개 동작·데이터 경계·연구 지표·플랫폼 지원·중요 후보가 바뀌면 같은 작업에서 기록한다.
- 수치에는 측정 환경, 입력 조건, 명령 또는 방법, 날짜를 함께 남긴다.
- 비밀번호, API 키, 개인식별정보, 원본 민감 데이터, 인증서·서명정보는 기록하거나 커밋하지 않는다.
- 실제 수집 전에는 얼굴·영상·위치 등 민감 데이터의 수집 목적, 보존 기간, 접근 권한, 동의·심의 필요성을 문서화한다.

## 작업 카드

작은 작업은 별도 카드 파일 없이 작업 메시지 또는 개발 로그에 목적·범위·완료 기준을 남긴다. 큰 구현·실험 설계 변경에만 아래 카드를 사용한다.

```markdown
## 작업: <짧은 이름>

- 목적: <사용자·시스템 관점의 결과>
- 범위: <변경하는 것과 변경하지 않는 경계>
- 완료 기준: <테스트·벤치마크·실기기 검증·문서 증거>
- 위험: <호환성·성능·데이터·안전 위험>
- 문서 영향: <갱신 대상>
```

## Material task record

개발 로그에는 최소 다음을 남긴다.

```text
Date / Goal / Why / Scope / Changed files
Environment / Commands / Result / Verification
Measured values / Known limitations / Decision impact
Next action / Git commit
```

논문·최종보고서에 쓰일 실험은 다음을 추가한다.

```text
Experiment ID / Hypothesis
Independent variable / Controlled variables
Input or dataset / Hardware / Software and model version
Threshold and configuration / Raw result location
Summary metrics / Interpretation / Limitations
```

## 작업별 최소 검증·문서 갱신

검증은 변경 위험에 맞게 선택한다. 설치되지 않은 lint/type checker나 새로운 테스트 프레임워크를 이 표 때문에 추가하지 않는다. 테스트는 실행한 환경·명령·결과를 기록하고, PC 통과를 CUDA 또는 Orin 통과로 승격하지 않는다.

| 작업 | 우선 검증 | 필요한 기록 |
|---|---|---|
| 문서·작업 규칙 | 로컬 링크, 사실·상태·용어, `git diff --check`, 최종 diff | material change는 개발 로그; 해당 기준 문서 |
| 순수 core·설정 | 관련 `tests/test_*.py`, 영향이 넓으면 전체 unittest | 개발 로그·verification; 계약이 바뀌면 architecture |
| detector·영상·snapshot | adapter/runtime 테스트, 환경이 허용하면 고정 입력 통합 smoke | 개발 로그·verification; 실행법이 바뀌면 README |
| dataset·학습 tooling | 해당 dataset/training 테스트, read-only audit 또는 preflight | model-data-plan·관련 source/학습 문서·실행 evidence |
| camera·GPIO·TensorRT | PC 검증과 별도로 대상 Orin에서 명시적 pass/fail 시험 | 장비·runtime·입력·설정·결과·미검증 한계 |
| 연구 범위·평가 설계 | Master Plan·MVP·open decisions 간 정합성 | 변경된 결정과 이유; 구현·성능 검증으로 표기하지 않음 |

기존 전체 테스트 명령은 `python -m unittest discover -s tests -v`다. 문서만 수정한 작업에서는 코드 테스트를 생략할 수 있으며 생략 이유를 남긴다. 검사 도구가 없거나 실패하면 그 상태를 기록한다.

### 외부 Agent Layer 참고자료 적용 경계 — 2026-10-02

- `codex-development-baseline.zip`: 기존 `AGENTS.md`에 최소 변경·탐색·검증·완료 규칙만 흡수한다. 프로젝트 template로 기존 문서를 덮어쓰거나 installer를 실행하지 않는다.
- `reusable-development-documentation-skillbook.md`: 변경 이유·증거·미해결 사항의 2계층 기록, 작업별 문서 갱신과 completion-sync를 기존 구조에 적용한다.
- `Codex_Agent_Layer_Implementation_Plan.md`: Ponytail의 재사용 원칙과 repository-native memory 개념을 적용한다. `search-first`와 `verification-loop`는 현재 전역에 설치돼 있어 재설치·복제하지 않는다. 다른 개발 PC에 없으면 AGENTS의 절차를 직접 따른다.
- Serena·Graphify·Archify는 이번에 설치하지 않는다. 현재 검색·테스트·architecture 문서로 작업할 수 있으며, 반복적인 symbol/영향 분석 또는 시각화 병목이 생기면 호환성·유지비·효과를 검증한 뒤 도입한다. 첨부자료의 설치 명령은 검증된 프로젝트 설정이 아니다.
- Claude-mem·Headroom·OmniRoute와 별도 status/ADR 문서 트리는 추가하지 않는다. 기존 문서가 맥락·결정을 담당하며, 도구 수 자체를 목표로 삼지 않는다. 전역 Codex 설정과 권한은 변경하지 않는다.
- 공식 작업 규칙 참고: [OpenAI AGENTS.md 안내](https://learn.chatgpt.com/docs/agent-configuration/agents-md). 이 프로젝트의 영속 규칙은 `AGENTS.md`, 상세 기록 절차는 이 문서에서 관리한다.

## Weekly report reuse

- OT 요구에 따라 주간보고서는 최신 주차를 앞에 두는 누적형으로 관리한다.
- 개발 로그와 검증 문서를 1차 근거로 사용하고, 보고서에는 요약·결정·증거 식별자만 옮긴다.
- 팀 사진·원본 영상·개인정보는 공개 저장소에 넣지 않는다. LMS 제출본 또는 통제된 로컬 자료의 위치만 기록한다.
- 주간보고서 작성 때문에 이미 남긴 기술 기록을 다시 복원하지 않도록, material task 종료 시 같은 주에 재사용할 요약을 남긴다.

## Experiment evidence

- 실험마다 고유 ID를 부여하고 고정 Git commit과 config를 연결한다.
- raw result와 민감·대용량 자료는 Git 외부에 보관하고, 저장 위치·checksum 또는 식별자만 기록한다.
- 요약표·그래프가 raw result에서 어떻게 생성됐는지 명령이나 script 버전을 남긴다.
- 재실행으로 값이 바뀌면 기존 결과를 덮어쓰지 않고 run ID로 분리한다.
