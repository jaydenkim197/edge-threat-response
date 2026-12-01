# PC13 팀 데이터셋 웹 검수

## 검수 사이트 운영 종료 — 2026-11-30

검수 사이트 운영을 종료했다. PC13의 ETR-Team-Review 예약 작업을 중지하고 비활성화했으며, 검수용 Tailscale Funnel 연결을 제거했다. PC13의 검수 포트와 연구실 서버의 검수 서비스가 열려 있지 않음을 확인했다. 아래의 접속·사용법은 과거 운영 기록이다.

연구실 서버의 `~/etr-review-migration-20261130/`는 비공개 오프라인 보관용이다. 서버에서 `final-offline-snapshot/verification.json`으로 DB 검증을, `groups/`와 루트의 `verification.json`으로 정적 자료의 진행과 최종 검증을 확인한다. 중지 후 SQLite 55개를 스냅샷으로 옮기고 무결성 검사와 테이블 167개의 SHA-256을 대조했다. 판정 8,941건, 수정 이력 9,620건, 배정 8,935건이 일치했다. 26개 묶음, 전체 15,974개 파일의 검증을 마쳤다. 검수 표본 12,114개, 이미지 미리보기 2,089장, 구간 클립 1,600개를 포함한다. 운영 종료 후 DB를 배치한 보관 경로에서 표본 목록과 DB 내용·판정·이력을 원본과 재대조했다. 최종 영수증은 루트의 `verification.json`이다. 2026-12-01에 10월 3일 기존 검수 DB를 `early-review-20261003/`에 보존했다. PC13의 원본과 서버 사본의 SHA-256이 일치했고, SQLite 검사와 판정 6건·이력 40건을 확인했다. 원본 ZIP의 보관 위치와 전체 폴더 정리 판단은 [인프라 운영 가이드](lab-gpu-training-plan.md#pc1114-자료-전달과-검증)를 참조한다.

## P430 칼 라벨 최종 점검 — 2026-11-20

**P430 · 칼 라벨 최종 점검**에서 1차 9장과 2차 4장을 다시 확인한다. 칼 없음 판정 중 누락이 의심되는 4장과, 칼 있음 판정 중 박스 위치·크기·경계 또는 물체 식별이 애매한 9장이다. 앞서 점검한 다중 박스 3장은 중복 배정하지 않았다. 판정과 박스 수정은 중앙 50%를 기준으로 하고 점검 DB에 별도로 저장한다.

## P430 박스 2개 이상 점검 — 2026-11-20

일반 후보 목록의 **P430 · 박스 2개 이상 점검**에서 중앙 검수 영역에 박스가 두 개 남는 1차 촬영 사진 3장을 다시 본다. 서로 다른 칼이 둘이면 박스를 유지하고, 같은 칼의 중복 박스라면 하나를 삭제한다. 점검 팩의 판정은 별도 저장되며 기존 1·2차 판정과 학습 내보내기에 자동 반영되지 않는다.

## P430 중앙 검수 범위 고정 — 2026-11-20

1·2차 직접 촬영 모두 **원본 중앙 가로·세로 50%만** 표시한다. 4K 원본의 같은 1920×1080 영역을 휴대폰과 PC 화면에 비율 그대로 맞춰 표시한다. 칼 유무와 박스는 이 영역에만 적용한다. **전체 원본 참고**는 별도 탭이며, 검수 창의 영역은 고정된다. 세부 확대에서 칼 유무를 저장하려 하면 중앙 영역 전체 보기로 돌아가며, 확인 후 같은 버튼을 한 번 더 누르면 저장된다.

열어둔 검수 탭은 새로고침한다. 새 판정에는 `center-50-v1` 범위를 기록한다. 서버는 이전 화면의 저장 요청과 중앙 밖 좌표를 거부한다. 과거 판정은 그대로 보존한다.

## 후보 목록과 박스 편집 — 2026-11-20

일반 후보 목록에서 검수 가능한 자료가 남지 않은 항목을 숨긴다. **P430 직접 촬영 · 칼 검수**는 목록에 유지하며, **P430 2차 촬영 · 칼 검수**는 검수 대상이 남아 있어 계속 표시한다. 기존 영상 연계 프레임은 CCTV로 승인된 구간만 대상으로 계산한다. 관리자는 완료 항목과 저장 기록을 계속 확인할 수 있다.

당시 적용한 박스 편집 수정 이후 P430 검수 범위는 위의 고정 중앙 영역으로 갱신되었다.

## 1차 촬영 미검수 초안 갱신 — 2026-11-19

기존 **P430 직접 촬영 · 칼 검수**에서 미검수 488장만 2차와 같은 OWLv2 Large 방식으로 갱신했다. 195장에 새 초안 박스 261개를 표시했고, 제안이 없는 293장도 칼 유무를 직접 확인한다. 완료된 497장·수정 이력·배정·사진 ID·기존 985장 순서는 유지했다. 새로운 중복 데이터셋 카드로 추가하지 않았다.

**1차 촬영을 열어둔 탭은 새로고침한다.** 이전 초안의 저장 요청은 거부하고 갱신 안내를 표시한다. 칼 없음·박스 맞음·박스 수정 등의 검수 방식과 중앙/전체 보기는 같다. [보존·갱신·검증 기록](../reports/datasets/p430-first-proposal-refresh-2026-11-19/report.md).

## P430 2차 촬영 검수 — 2026-11-19

[기존 검수 사이트](https://pc13.tail37c267.ts.net/)에 **P430 2차 촬영 · 칼 검수** 1,088장을 추가했다. 프로젝트 학습 모델 대신 외부 사전학습 OWLv2 Large를 표본 비교 후 사용했다. 392장에 초안 박스 419개를 제안했고, 제안이 없는 696장도 직접 칼 유무를 확인한다. 전부 검수 대기이며 모델 미검출은 칼 없음 정답이 아니다.

이름·코드 없는 입장과 기존 **칼 없음 / 박스 맞음 / 박스 수정·그리기 / 제외 / 보류** 방식은 같다. 중앙 확대·전체 보기·4K 원본 확인을 유지한다. 기존 1차 촬영·영상 검수의 판정·수정 이력·배정은 보존했다. [원본·모델·준비량·배포 검증](../reports/datasets/p430-second-review-2026-11-19/report.md).

검수의 최신 수량은 [현재 검수 집계](../reports/datasets/team-review-status/report.md)를 확인한다. 사이트 수정·배포 결과는 개발 작업 완료 시 GitHub에 반영하고, 데이터 판정·수정 이력은 관련 작업이나 명시적 조회 요청 때 확인해 집계를 갱신한다. 예약 자동화는 사용자 요청으로 삭제했다. 아래 날짜별 수량은 당시 기록이다. 원시 판정·박스·개인정보와 DB는 PC13에 보존한다. [기록·동기화 규칙](documentation-governance.md#검수-사이트데이터-기록-github-동기화--2026-11-19).

직접 촬영의 박스는 계속 원본 좌표로 저장된다. 현재 화면 표시와 칼 없음 판정의 범위는 위의 고정 중앙 영역을 따른다.

P430 프레임의 기본 표시는 전송량을 줄인 미리보기다. **4K 보기**, 확대, 박스 수정을 선택하면 원본을 불러온다. 박스 좌표와 저장 라벨은 원본 이미지 기준이다. [전송량·지연 측정](../reports/runtime/review-latency-2026-11-18/report.md).

## P430 직접 촬영 검수 — 2026-11-18

기존 주소에서 **P430 직접 촬영 · 칼 검수** 985장을 검수할 수 있다. 칼이 보이면 제안 박스를 확인하거나 수정·추가하고, 칼이 없음을 확인했으면 **칼 없음**을 고른다. 어려운 프레임은 **보류**, 사용할 수 없는 프레임은 **제외**와 사유를 고른다. 원본 4K 이미지를 확대해서 확인할 수 있다. [데이터 준비와 보관 기록](../reports/datasets/p430-capture-review-2026-11-18/report.md).

## 영상 검수 접속 — 2026-11-12

[기존 PC13 주소](https://pc13.tail37c267.ts.net/)를 열면 첫 접속에도 검수 항목이 바로 배정된다. 이름·개인 코드 입력과 검수자 표시 칸은 없다. 같은 브라우저에서는 진행 중인 검수를 이어갈 수 있다. PC13에는 영상 292개에 걸친 대표 구간 1,600개와 연계 프레임 4,800장을 등록하고, 팀 전체 검수 예산은 8,000회로 유지한다.

짧은 미리보기를 본 뒤 **CCTV 구간 사용**, **제외**, **보류**를 고른다. **일부만 사용**을 누르면 시작·끝 장면을 썸네일에서 탭할 수 있다. 제외할 때는 버튼으로 사유를 고른다. 선택이 끝나면 바로 저장하고 다음 항목을 연다. 미리보기에 **요약**이 표시된 구간은 검수할 주요 프레임 전후를 이어 붙인 영상이다.

휴대폰에서는 구간 영상과 대표 사진을 좌우로 밀거나 **영상 / 사진** 버튼으로 바꿔 본다. 판정은 같은 화면 아래에서 누른다. 칼·박스 검수에서는 **칼 없음**, **박스 맞음**, **제외**, **보류**를 바로 선택한다. 새 박스를 그리거나 기존 박스를 바꿀 때만 **박스 그리기 / 박스 수정**을 열고 **박스 저장**을 누른다.

프로젝트 담당자가 기존 공개 주소에서의 영상 검수를 선택했다. 기존 이미지 팩은 사이트에서 내렸으며 원본·판정·배정·수정 이력은 PC13에 보관한다. 영상 검수 순서와 배포 기록은 [영상 프레임 검수 인계](handoffs/2026-11-11-video-frame-review.md)를 참고한다.

## 기존 이미지 검수 운영 기록

아래의 접속 방식과 수량은 이전 이미지 검수 당시의 기록이다.

<!-- review-assignment-timeout-20261106:begin -->
## 미완료 배정 자동 회수 — 2026-11-06

검수 화면을 나가거나15분간활동이없으면미완료배정은자동회수한다. 검수중의클릭·입력·스크롤은화면이보일때서버에반영하며,회수worker는60초마다확인한다. 완료판정·수정이력·완료사진의수정권한은유지한다. 기존화면은배포후새로고침한다.

만료된화면에서는새판정저장을거부하며임시입력은브라우저에보관한다. 하단 **다음 미검수 받기**로새배정을받는다. 같은사진이본인에게다시배정되고저장version이같으면임시입력을복원할수있다. 이미다른사람이검수했다면자동덮어쓰지않는다. 다른사람이아직검수중인사진만남으면그상태와자동회수조건을표시한다.

운영배포완료: 방치 미완료8개를회수했고기존2,673판정과수정이력·완료배정을보존했다. 새로고침후계속검수한다. [배포검증](../reports/runtime/review-assignment-timeout-2026-11-06/report.md).
<!-- review-assignment-timeout-20261106:end -->

<!-- docs-refresh-20261106:begin -->
### 사용법·집계 — 2026-11-06 당시

[검수 사이트](https://pc13.tail37c267.ts.net/)에서 이름과 후보를 선택하고 **장면이 CCTV형인지, 칼 라벨이 정상인지** 두 질문에 답한다. 문제 있음은 메모가 필요하며, 두 답변이 완료되면 자동 저장한다. 일반 검수에 개인 접속 코드는 필요하지 않다.

아래는 **2026-11-06 20:35:57 KST** 읽기 전용 조회 결과다. 각 DB를 따로 읽은 집계이므로 전체 DB를 한순간에 고정한 수치는 아니며 검수 진행에 따라 변한다.

| 후보 | 준비 | 판정 | 정상 | 보류 |
|---|---:|---:|---:|---:|
| SOHAS | 1150 | 1149 | 1114 | 35 |
| DaSCI | 93 | 93 | 93 | 0 |
| Simuletic CCTV | 114 | 113 | 106 | 7 |
| US Mock | 100 | 99 | 83 | 16 |
| Dangerous Items | 400 | 150 | 124 | 26 |
| Open Images | 610 | 30 | 29 | 1 |
| Legacy | 128 | 128 | 123 | 5 |
| Catargiu | 793 | 790 | 734 | 56 |
| Simuletic ATM | 237 | 121 | 121 | 0 |
| 합계 | 3625 | 2673 | 2527 | 146 |

미검수는 952장이다. 정상 판정은 이미지 품질 검수이며 학습 승인·Holding 정답이 아니다. Legacy 128장 검수 완료와 L0 전체 재현 승인은 별개다. Catargiu 793장은 검수 표본으로 원본 전체 수와 다르다. Open Images 추가 train 580장과 Dangerous 추가 250장은 이 조회 시점에 미검수다. ACF는 원본 미확보로 활성 목록에 없다.

이름 선택은 자기신고 방식이다. 신규 제한 자료는 [비공개 접근·사용 조건](research-overview-en.md)을 준비한 뒤 반입한다. 실제 iPhone·Android 홈 화면 실행과 PC13 재부팅 후 자동 복구는 미검증 상태를 유지한다. 아래 과거 URL과 배포량은 당시 기록이며 현재 접속은 위 주소를 따른다.
<!-- docs-refresh-20261106:end -->

<!-- review-hostname-recovery-20261106:begin -->
### 접속 주소 — 2026-11-06 복구 당시

**[검수 사이트 열기](https://pc13.tail37c267.ts.net/)**. Tailscale 장치 주소와 예전 Funnel/app 설정의 불일치를 수정했다. 사용자는 새 주소 유지를 선택했다. 기존 자료3,625개·저장판정2,673개(복구 snapshot)·배정·수정이력·계정은 보존됐다. 예전 `yu-desktop-97msr1i…` 주소의 즐겨찾기/홈 화면 아이콘은 새 주소로 교체한다. 새 주소에서 본인 이름을 선택하면 이어갈 수 있다.

아래 날짜별 기록의 예전 주소는 당시 운영 이력이다. PC13 장치명 변경 시 실제 DNSName·Funnel·app public_url·공유 링크를 함께 확인한다. [원인·백업·실제 HTTPS/mobile 검증](../reports/runtime/review-hostname-recovery-2026-11-06/report.md).
<!-- review-hostname-recovery-20261106:end -->

## 이전 배포 기록 — 2026-11-05 당시 상태

**SOHAS 800장·Dangerous Items 250장·별도 Open Images train 580장을 추가했다. 전체 준비량은 3,625장**이며 SOHAS 1,150 / Dangerous 400 / Open Images 610장이다. 아래 과거 수량은 각 기록 시점의 값이다. 신규 1,630개는 검수 대기이며, 주석상 knife 0인 300개도 확정 음성이 아니다. 기존 메뉴 9개·이름 선택·공통 두 질문·미검수량 정렬·기존 ID/판정/배정/이력은 유지한다. 열린 탭에서 새 자료가 보이지 않으면 후보 목록을 다시 열거나 새로고침한다.

현재 RAW 학습 queue와 train/val/test를 변경하지 않았다. 이번 추가 중 작은 칼 선정 기준에 해당하는 것은 92장이며 나머지 양성은 appearance 보강 후보다. 모두 고정형 CCTV 자료라고 간주하지 않는다. [선정·보존·배포 검증](../reports/datasets/review-expansion-2026-11-05/report.md).

상태: PC13 공개 이름 선택·공통 두 질문·모바일 화면·홈 화면 추가 metadata `VERIFIED`(외부 HTTPS·browser). Chrome/Android 화면 및 WebKit/iPhone 화면의 합성 fixture 저장·재접속·이어하기 `VERIFIED`; 실제 휴대폰 홈 화면 설치와 PC13 재부팅 복구는 미검증이다. 표본 검수 자체와 데이터 채택은 별도다.

## 이전 이미지 검수 사용법

### 2026-10-26 신규 후보304장 추가

[검수 사이트](https://yu-desktop-97msr1i.tail37c267.ts.net/)에서 이름 선택 후 기존 두 질문으로 진행한다. **Catargiu17장 / Simuletic ATM 합성237장 / Dangerous Items 추가50장**, 전체1,219장이다. Catargiu와 ATM은 후보 선택 화면에 따로 표시되고, Dangerous는 기존100장 뒤에 이어진다(화면101–150). CSV 작성이나 새 질문은 없다.

Catargiu는 확보75장 중 보호/중복 proxy 후보38장과 제품 모음·게임/도해 등20장을 이번 배치에서 제외한 **사람·칼 동반 후보17장**이다. 전부 CCTV 시점이라는 뜻은 아니며 첫 질문에서 판단한다. ATM의 `knife` 파일명 이미지3장에는 knife 라벨이 없다. 빨간 박스가 없어도 칼이 보이면 `문제 있음`+메모, 애매하면 `모르겠음`으로 기록한다. 총기 장면도 확정 knife-negative로 간주하지 않는다. 전체304장은 검수 대기·학습 미승인이다.

변경 전 DB/config 백업, 기존 판정·ID·배정·history의 row count/hash 보존, 격리 DB의 저장·재접속·이어가기·모바일 QA 및 공개 HTTPS를 확인했다. [확보·선별·중복·검증 상세](../reports/datasets/additional-review-2026-10-26/report.md). 원본·큰 파일은 PC13에 보관하며 기존 val/test와 학습 승인은 바꾸지 않았다.

### 2026-10-26 추가 검수150장 배포

기존 SOHAS 안에서 바로 이어서 검수한다. 이름 선택과 공통 두 질문은 같고 CSV 작성/추가 질문은 없다. 기존 탭은 `자동 저장됨` 확인 후 새로고침하면350장을 볼 수 있다.

| 추가 배치 | 수량 | 내부 global ID | 화면 번호 |
|---|---:|---|---|
| `20261026-small-positive-v1` | 100 | 200–299 | 201–300 |
| `20261026-negative-mined-v1` | 50 | 300–349 | 301–350 |

SOHAS는200→350장, 전체 준비량은765→915장이다. 작은 knife bbox 후보100장과 모델 혼동 후보50장은 모두 검수 대기이며 학습 승인되지 않았다. **칼 라벨0개는 확정 음성이 아니다.** 실제 칼이 보이거나 라벨이 누락됐다면 `문제 있음`과 메모, 애매하면 `모르겠음`을 선택한다. 모델 예측 bbox로 원본 라벨을 바꾸지 않으며 기존 raw overlay를 확인한다. 원 좌표 의미와 camera/session 독립성은 미검증이다.

- 준비 근거: source commit `9563fba`, PC13 `data/review/sohas-gap-20261026-v1/README.md`·`summary.json`·`selection.jsonl`, [개발 오류 분석](../reports/training/development-error-analysis-2026-10-26/report.md). 이미 준비된 각 하위 pack을 원위치에서 연결했고 기존 input bytes를 보존했다.
- 배포 직전 검증: 현재 catalog 전체765개 이미지의 실제 hash와 신규150개 image/XML/source bytes·dimension·raw bbox를 대조했다. cross-pack exact hash 중복0·신규 내부 중복0·재계산한 protected val/test proxy group 교차0이다. 이것은 실제 recording session 독립성의 증명이 아니다.
- 보존/백업: 기존 image ID0–199·fingerprint·판정/version/history·계정·배정 불변을 row count/hash로 확인했다. 기존 registry8행은 유지하고2행만 추가했다. PC13 `data/review/sohas-gap-deployment-20261026/before-deploy-backup/`에 변경 전 DB/config/status의 consistent backup이 있다. 같은 PC 디스크 백업이며 오프사이트 보관을 뜻하지 않는다. 새 판정이 생긴 뒤 과거 DB를 자동 복원하지 않는다.
- 검증: PC13 전체138 tests·compileall·관리자/후보/배치별 image smoke 통과. 별도 복제 DB QA에서 신규 양성·음성 ID의 저장/재접속/최근 이어가기/필수 메모/충돌409를 검증했다. Edge Chromium 모바일412/390px 프로필에서 overflow0·질문2개·버튼46px를 확인했다. 공개 HTTPS normal form 이름 선택·새/기존 이미지 표시도 통과했고 production 테스트 판정/배정은0건이다. 이번 iPhone 크기 검증은 Chromium이며 실제 Safari/WebKit/실물 설치 검증은 아니다.
- 배포 직후 snapshot: 전체915장·466판정·재확인34, SOHAS350장·199판정·history268·재확인16이며 새150장 판정0이다. 실제 진행률은 사이트에서 확인한다. 원본 pack/DB·개인정보는 GitHub에 올리지 않는다. 기존23장 val/23장 test 목록·학습 승인·기존 split은 변경하지 않았다.

원시 audit/보존 비교/최종 상태는 PC13 ignored `data/review/sohas-gap-deployment-20261026/`, 모바일 browser 결과는 개발 PC의 같은 ignored 경로에 보관한다. 배포 후 검수 완료와 source/recipe 승인·후속 학습은 각각 별도 단계다.

1. [팀 검수 사이트](https://pc13.tail37c267.ts.net/)에 접속한다.
2. 드롭다운에서 본인 이름을 선택하고 `검수 시작`을 누른다. 비밀번호·개인 코드는 필요 없다. 이름 선택은 브라우저에 30일간 유지하며, 쿠키를 삭제하거나 새 브라우저를 쓰면 다시 선택한다. 이름을 바꾸려면 후보 목록의 `이름 바꾸기`를 누른다.
3. 어떤 후보든 **같은 두 질문**에 답한다: `CCTV형 / 그 외 / 모르겠음`, `라벨 정상 / 문제 있음 / 모르겠음`. `문제 있음`일 때 메모 칸이 나타나며 한 줄을 쓴다. 검수자 이름은 선택한 이름으로 자동 입력된다.
4. 두 답을 고르면 자동 저장된다. `자동 저장됨`을 확인하고 `다음 미검수 받기`를 누른다. 후보를 열면 첫 미검수 이미지가 자동 배정된다. 배정은 PC13에서 관리하므로 같은 미검수 이미지를 여러 팀원에게 나눠주지 않는다. CSV 제출·별도 파일 업로드는 필요 없다.

2026-10-04 사용자 결정으로 **공개 링크 → 이름 선택** 방식을 채택했다. 이름 선택은 본인 인증이 아니며 링크를 아는 사람이 등록된 이름을 선택할 수 있다. 검수 이력의 이름은 self-declared identity다. 이름·계정 DB는 ignored runtime에만 두고 Git에 기록하지 않는다.

관리자는 `/admin/login`에서 기존 관리자 코드를 사용한다(**ignored** `secrets/team-review-admin.txt`). 관리자 API·팀원 등록/사용 중지는 이름 선택만으로 접근할 수 없고 관리자 세션은 8시간 뒤 만료된다. 본인의 검수는 본인 이름으로 시작한다. 이전 개인 코드는 현재 이름 선택 화면에서 사용하지 않는다. 기존 계정·배정·판정 DB는 그대로 유지한다.

## 휴대폰 홈 화면에서 시작하기

- **아이폰**: Safari로 사이트를 열고 `공유 → 홈 화면에 추가 → 추가`. `웹 앱으로 열기`가 있으면 켠다. [Apple 공식 안내](https://support.apple.com/en-eg/guide/iphone/iphea86e5236/ios)
- **안드로이드**: Chrome의 `⋮ → 홈 화면에 추가` 또는 `설치 및 바로가기 만들기 → 설치`. 브라우저가 설치 가능하다고 판단하면 사이트의 설치 버튼도 표시된다. [Chrome 공식 안내](https://support.google.com/chrome/answer/9658361?co=GENIE.Platform%3DAndroid&hl=en)
- 아이콘으로 열면 해당 브라우저에 기록된 최근 검수 후보로 이동하고 남은 담당 이미지부터 이어간다. 첫 실행·쿠키 삭제 시 이름을 선택한다. 설치된 웹 앱과 기존 Safari 탭의 저장 공간이 분리되는 환경에서는 각각 한 번 선택할 수 있다.
- 작은 칼은 확대/원본 보기로 확인한다. 두 질문·확대·다음 버튼은 휴대폰에서 누르기 쉽게 배치하며 메모는 문제 판정 때만 요구한다. 후보 설명과 출처는 `데이터셋 정보`를 펼쳐 본다.
- PC13과 인터넷 연결이 필요하다. 판정의 완료 여부는 `자동 저장됨`으로 확인한다. 미완성 입력은 브라우저 임시 보관본이며 서버의 완료 판정이 아니다. 원본·판정용 오프라인 캐시나 service worker는 추가하지 않았다.
- manifest는 HTTPS·192/512 PNG icon·standalone·start URL을 제공한다. Chrome의 설치 UI에는 브라우저의 이용 조건이 적용된다. [Chrome 설치 기준](https://web.dev/articles/install-criteria)

팀원에게 Python, Tailscale, 원본 파일, CSV나 GitHub 계정이 필요하지 않다. 원본 이미지·판정·수정 이력은 PC13에 저장된다. HTTPS 역방향 전달 중 요청한 이미지가 팀원의 브라우저로 전송되는 것은 사이트 기능의 일부다.

## 과거 후보 준비량과 한계

아래표는초기배포시점수량이다. 현재누적량은맨위snapshot표를따른다.

| 후보 | 현재 웹 검수 표본 | 용도·현재 제한 |
|---|---:|---|
| SOHAS | 350 | 기존200장+작은 칼100장+모델 혼동 후보50장. 판정·history·배정 보존. 50장은 확정 음성이 아니며 원본 좌표·negative 진위·source gate 확인 필요 |
| DaSCI unique | 93 | SOHAS와 byte-identical 1,985장은 제외. Near-duplicate와 권리 gate는 남음 |
| Simuletic | 114 | 합성 CCTV 시점. 실사 성능 증거가 아님 |
| US Mock Attack | 100 | Cam1/Cam5/Cam7 및 knife annotation 유무 층화. 연속 영상의 사건 정답을 대신하지 않음 |
| Open Images | 30 | validation metadata에서 knife positive만. 원본 개별 이미지 권리·라벨 완전성 재검수 필요 |
| Legacy MIDAS | 128 | 팀원의 독립 L0 검수 표본. 신규 source 승인과 별개 |
| Dangerous Items | 150 | 기존100장+공식 VOC의 작은 칼50장. 동일 이미지55장의 기존 overlay가 VOC Knife와 일치했고 클래스별5쌍씩25개 실제 YOLO–VOC 라벨로5개 map을 대조했다. 전체 라벨·실제 session·학습 승인은 별도이며 새50장은 semantic Knife 이름을 직접 사용 |
| Catargiu | 17 | 작은 knife·사람 동반 후보. v11+저자 수정 라벨. 보호 proxy/유사 후보38장 격리, domain mismatch20장 이번 배치 제외. 연구용 notice 차이·CCTV 적합성·학습 승인 별도 |
| Simuletic ATM | 237 | 합성 ATM 시점.116장에 knife annotation,121장은 knife annotation0. `knife` 파일명3장은 누락 후보. 확정 음성·실사 평가 자료가 아님 |
| ACF Knife | 접근 대기 | 논문이 가리킨 원 저장소가 404. 제3자 재배포본을 원본으로 대체하지 않음 |

현재 **10후보 중9개 표본 준비**, ACF는 공식 원 저장소404로 잠겨 있다. 첫 표본은 검수 작업량이며 전체 source 채택·학습 승인이 아니다. Dangerous `raw ID1`은 최초 visual probe에서 시작했으나2026-10-26 원본 VOC와 대응 라벨25쌍으로 지지됐고, source YAML과 전체 YOLO archive checksum은 여전히 미확인이다.2024 VOC 원본357.8MB archive는 제공자 checksum을 검증했다. 원본·인벤토리·백업은 PC13 `data/review/`, `data/source-audit/`에 보관한다. 최초2025 YOLO 표본은 bounded HTTP Range로 준비했으며 원래 random split을 연구 최종 분할로 사용하지 않는다.

## PC13 운영

### 표본 확대와 이력 보존 — 2026-10-04

SOHAS 신규 `20261004-b01` 100장을 준비했다. 기존 100장과 별도 immutable pack이며 knife-positive 76 / annotation-negative-unverified 24, 원본 train 48 / test 52, 30,987,546 image bytes다. 원본 commit은 `48860b990e4d4f57fe100248887fceb248475dc8`, seed는 `20261004`다. 기존 7후보 665개 고유 SHA-256과 중복 0, image Git blob·XML hash·원 split·filename group proxy·selection/audit hash를 보존했다. raw bbox area 구간은 표본 선정용이며 좌표 convention·세션 독립성·negative 진위·학습 승인이 아니다. 실제 배포 여부와 관찰 시점 판정 수는 아래 후속 배포 기록으로 구분한다.

2026-10-04에 실제 PC13과 외부 HTTPS에 배포했다(구현 `88067d3`, legacy 집계 보완 `f046520`). 전체107 tests가 개발 PC/PC13에서 통과했고, Chrome/Android와 WebKit/iPhone native form 접속·기존/추가 이미지 표시·두 질문·overflow0을 확인했다. 합성 fixture에서 추가 ID의 저장/재접속을 검증했고 production QA 판정/배정은0건이다. 서비스 정지 최종 백업은 `data/review/team-server/backups/before-expansion-deploy-20261004/`, 집계 보완 직전은 `backups/before-count-fix-20261004/`다. 기존 모든 reviews/history/metadata/users/assignments의 전후 테이블 hash가 동일했고 registry8행만 추가했다. 옛 상세 정상 판정2건의 held 집계는 payload 수정 없이 UI와 같은 규칙으로 바로잡았다.

| 후보 | 준비량 | 판정 저장 | 그중 재확인 |
|---|---:|---:|---:|
| SOHAS | 200 | 98 | 14 |
| DaSCI unique | 93 | 71 | 0 |
| Simuletic | 114 | 42 | 6 |
| US Mock Attack | 100 | 25 | 4 |
| Dangerous Items | 100 | 30 | 6 |
| Open Images | 30 | 17 | 1 |
| Legacy | 128 | 24 | 1 |
| ACF | 0 | 0 | 원본 대기 |
| 합계 | 765 | 307 | 32 |

이 표는 배포 직후 snapshot이며 실시간 수치는 사이트를 따른다. 판정 저장은 `문제 있음/모르겠음`도 포함한다. 새100장은 아직 판정0이며 정상 판정/학습 승인을 뜻하지 않는다. 원시 보존 비교·최종 상태는 PC13 ignored `data/review/expansion-work-20261004/`, 모바일 fixture/외부 QA는 개발 PC ignored `data/review/expansion-qa-20261004/`다. 실제 물리 휴대폰의 홈 화면 설치와 재부팅 복구는 이번 범위에서 미검증이다.

- 기존 CSV/evidence/images와 `human-review.sqlite3`는 덧붙이거나 재생성하지 않는다. config의 같은 후보에 `review_batches: [{"id": "20261004-b01", "review_dir": "<new immutable pack>"}]`를 추가한다. 기본 pack ID 0~99는 그대로이고 새 pack은 100~199로 연결된다.
- 최초 시작 시 team DB에 batch registry만 추가한다. 계정·배정·기존 판정/version/history는 그대로다. 이후 배치 목록의 재정렬·삭제·fingerprint/offset 변경은 startup에서 거부한다. 각각의 pack은 자기 DB를 사용하며 periodic SQLite backup은 모든 배치를 포함한다.
- 같은 데이터셋 선택·같은 두 질문으로 검수한다. 새 batch 때문에 후보 카드나 질문을 추가하지 않는다. 진행 중 탭의 기존 판정 저장은 유지한다. **기존에 열어둔 탭은 저장 완료를 확인하고 한 번 새로고침**하면 확대량을 볼 수 있다. 신규 client는 stale 목록이면 자동 갱신한다. 서버 판정과 원래 draft 키·ID는 유지한다.
- `tools/configure_team_review.py`를 다시 실행해도 등록된 batches를 보존한다. registry와 어긋난 catalog를 자동으로 초기화하지 않는다.
- 확대 준비: `tools/expand_sohas_review.py --config ... --audit .../voc-candidates.jsonl --source .../sohas-upstream-byte-exact --output <new-pack> --proposed-config <new-config> --batch-id <id> --count 100 --fetch-images`. 기존 non-cone sparse checkout에 선택 image만 추가하고 실제 config는 수정하지 않는다. SHA-256·Git blob으로 기존 source의 같은 이미지와 새 배치 내부 중복을 막는다. near-duplicate와 동일 촬영 group 판단은 별도다.
- 상태/백업: `tools/team_review_status.py --config ... --backup <new-backup-dir> --output <snapshot.json>`. app를 만들지 않고 읽기 전용으로 counts·verdict 집계·테이블 hash·quick_check를 관찰하며 SQLite backup API로 config/DB/snapshot을 보관한다. 출력에는 이름·접속 코드·판정 메모를 포함하지 않는다. DB간 시점을 정확히 고정할 최종 백업은 서비스의 짧은 정지 구간에 수행한다.
- 첫 준비 전 consistent backup: PC13 `data/review/team-server/backups/before-expansion-preparation-20261004/`. 관찰 시점 준비/완료는 SOHAS 100/98, DaSCI 93/71, Simuletic 114/42, Mock 100/25, Dangerous 100/30, Open Images 30/17, Legacy 128/24(합계 665/307). 이 수치는 실시간 진행률이 아닌 당시 snapshot이다.
- Dangerous는 임시 class-map 해소 전 확대 보류, Open Images는 validation 30장을 train으로 옮기지 않고 별도 train subset/권리 확인 뒤 확대, DaSCI/Simuletic은 확보한 고유/공개 표본 전체 유지, Legacy는 현재 L0 결과 뒤 gap 기준 추가, Mock은 외부 평가 역할과 sequence 독립성을 유지, ACF는 공식 원본 대기다. 인력 여유가 있다는 이유로 중복·출처 미확인 자료를 재배정하지 않는다.

되돌림은 이전 코드·config와 backup 위치를 먼저 확인하고 수행한다. 새 판정이 생긴 뒤 예전 DB를 복원하면 새 이력을 잃으므로 **자동 rollback/registry 삭제를 하지 않는다**. 실패한 준비 산출물은 catalog에 연결하지 않고 보존한다. 이번 첫 rendering 시 CSV presence 열 누락과 Git `add` 옵션 오류를 수정했고 정상 완성 pack은 `data/review/sohas-expansion-20261004-b01-final/`이다.

- 코드 checkout: `C:\Class6\edge-threat-response`. 원본 아카이브·검수 pack·DB는 ignored `data/`; 모델은 ignored `runs/`/`*.pt`에 둔다. GitHub에는 코드와 사용법만 올라간다.
- 인증 앱: `edge_threat_response.dataset.team_review`, Flask 3.1.3 + Waitress 3.0.2. PC13 `127.0.0.1:8770`만 listen한다. Tailscale Funnel은 HTTPS를 앞단에서 종료한다. 공용 포트포워딩과 LAN bind는 필요 없다.
- Windows 작업 스케줄러 `ETR-Team-Review`: 부팅 시 사용자 PC13 계정의 S4U 제한 권한으로 앱을 재시작한다. 2026-10-04 수동 작업 시작·로컬 로그인 HTTP 200을 확인했다. 실제 재부팅 시험은 아직 하지 않았다.
- PC13 `tailscale set --unattended=true` 적용. 2026-10-04 tailnet 관리자가 Funnel을 승인했고 `tailscale funnel --bg --yes 8770`로 HTTPS 주소를 활성화했다. `tailscale funnel status`에서 백그라운드 proxy를 확인했다. 실제 재부팅 후 Funnel·앱 복구는 아직 시험하지 않았다.
- 설정·비밀값: ignored `data/review/team-server/config.json`, `secrets/team-review-session.key`, `secrets/team-review-admin.txt`. README나 명령 로그에 코드 값을 넣지 않는다. `tools/configure_team_review.py --public-url https://<actual-host> --reviewer-login name`은 기존 사용자·세션 secret·검수 DB를 덮어쓰지 않고 catalog·접속 방식을 갱신한다. 이후 모드를 생략하면 이전 접속 방식을 유지한다. 서버는 변경된 설정을 재시작 후 읽는다.
- DB: `data/review/team-server/team.sqlite3`는 계정/배정, 각 pack의 `human-review.sqlite3`는 판정/이력이다. 30분마다 SQLite backup API로 `data/review/team-server/backups/`에 일관된 사본을 추가한다. **같은 PC 디스크의 백업은 디스크 고장 대비가 아니다.** 승인된 별도 저장소에 주기적으로 복사하는 운영 절차는 아직 미설정이다.
- 기존 SOHAS 이전은 `tools/migrate_review_db.py`로만 한다. 같은 pack hash와 비어 있는 목적지 DB를 검사하고 version/history를 그대로 옮기며, 어느 한쪽에도 판정이 있으면 자동 병합하지 않는다. 이 기록 이후 노트북의 이전 SOHAS URL에 새로 쓰면 PC13과 판정이 갈라진다. 중앙 사이트를 사용하기 시작하면 기존 로컬 URL은 사용하지 않는다.
- 서비스 변경·재시작 후 PC13 저장소에서 `$env:PYTHONPATH="src"; .\.venv-ml\Scripts\python.exe tools\check_team_review.py`를 실행하면 **실제 pack 각각**의 관리자 로그인·목록·첫 이미지 로딩을 판정 변경 없이 점검하고 건수만 출력한다. 접속 코드는 출력하지 않는다. 이는 PC13 내부 앱 테스트이지 외부 HTTPS 브라우저 검증을 대체하지 않는다.

## 배포·검증 기록

- PC13 Tailscale v1.102.4, C 여유 약 144.5 GiB(작업 전 관찰). Windows Python 3.12.4, RTX 3060 학습 venv의 optional review-server dependencies를 설치했다. 검수 자체는 GPU를 사용하지 않는다.
- PC13 local `GET /login` 200, 인증 없는 `GET /api/catalog` 및 SOHAS/Dangerous 이미지 URL 401. 7/8 후보 pack으로 다시 설정하고 시작 작업을 재실행했다. 읽기 전용 실제 config smoke는 **관리자 로그인→7개 pack 목록/첫 이미지 200**과 SOHAS 기존 판정 6건을 확인했고, 판정·계정은 변경하지 않았다. 노트북과 PC13에서 team tests 4개, 전체 로컬 테스트 83개 통과. Session cookie, Host/Origin/CSRF, role·배정 충돌, history/backup을 fixture에서 검증했다.
- Funnel 승인 후 외부 `GET /login` 200, 비인증 catalog·Dangerous 이미지 401, 관리자 HTTPS 로그인 후 catalog의 준비 후보 7개와 Dangerous 첫 이미지 200/79,893 bytes를 확인했다. 관리자 로그인은 판정을 쓰지 않는다. 팀원 개인 계정의 실제 첫 판정 저장·새로고침/재접속은 첫 검수자가 수행할 때 확인해야 한다.
- 2026-10-04 개인 계정 5개를 PC13에 발급하고 관리자 노트북의 ignored `secrets/`에 코드 사본을 옮겼다. 새 서비스로 재시작 후 **공개 HTTPS에서 5/5 계정 로그인·본인 이름 표시**, 첫 계정으로 7개 준비 후보의 공통 `simple-v2` schema·계정 연동을 읽기 전용으로 확인했다. 개발 PC 전체 84 tests, PC13 관련 5 tests와 JS 문법 검사를 통과했다. 이 확인에서 새 판정 0건. 실제 팀원 브라우저의 저장·재개는 미검증이다.
- 원본 권리·좌표·중복/session gate, 사람 검수, 학습 채택은 별개다. 후보마다 질문을 추가하지 않고 공통 `simple-v2` 두 질문을 유지한다. 공유 브라우저의 저장 전 임시 입력은 로그인한 검수자별로 분리한다. 웹 검수 표본의 판정은 source 승인이나 최종 학습 채택이 아니다.
- 이름 선택 변경의 개발 검증: 검수 관련 21 tests, JS 문법·compileall 통과. 합성 fixture에서 Pixel 7/Chrome(412px)과 iPhone 13/WebKit(390px)의 native form 접속·자동 저장·다음·이름 선택 유지·최근 후보 이어하기·미완성 문제 메모 복원을 확인했다. 버튼 높이 46px·가로 overflow 0. 지속형 Chrome profile의 manifest/설치 가능성 검사 오류 0. QA 기록은 로컬 ignored `data/review/mobile-qa-20261004/`에 둔다. 실제 팀원의 판정은 이 테스트에서 쓰지 않았다. 실제 iOS/Android 설치·PC13 재부팅은 미검증이다.
- PC13에 구현 commit `26af97f`를 배포하고 전체 88 tests를 통과했다. 전환 전 SQLite consistent backup을 `data/review/team-server/backups/before-name-login-20261004/`에 작성한 뒤 `reviewer_login=name`으로 전환·시작 작업을 재실행했다. 관리자 actual-config smoke의 전후 SOHAS 판정 6건 및 다른 pack 0건이 일치했다. 외부 HTTPS native form으로 5/5 이름 선택·7개 준비 후보를 확인하고, 본인 계정으로 Chrome/Android·WebKit/iPhone의 실제 SOHAS 화면·이미지를 열었다. 이 과정은 본인의 미검수 배정 1건을 이어받으며 실제 판정은 0건이다. 외부 HTTPS의 Chrome manifest/설치 가능성 오류도 0건이었다. 실제 휴대폰의 설치 UI·홈 화면 아이콘 실행은 아직 확인하지 않았다.
