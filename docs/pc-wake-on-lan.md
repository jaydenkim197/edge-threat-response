# PC11~14 원격 접속과 Wake-on-LAN

## 빠른 접속

- **SSH** · Tailscale에 연결한 지정 노트북에서 `ssh pc11` ~ `ssh pc14`로 접속한다.
- **Windows 화면** · 노트북의 `%LOCALAPPDATA%/ETR-RustDesk/RustDesk.exe`를 열고 대상의 `Tailscale IPv4:21118`을 입력한다. 대상 IP는 `ssh -G pc13 | Select-String '^hostname '`에서 확인한다. RustDesk에는 기기별 접속 비밀번호를 쓰고, Windows 로그인에는 해당 PC의 Windows 계정을 쓴다.
- **꺼진 PC 켜기** · 같은 유선 LAN에서 켜져 있는 PC로 매직 패킷을 보낸다. 예를 들어 PC11에서 PC13을 켜려면 `ssh pc11 powershell -NoProfile -ExecutionPolicy Bypass -File C:/Class6/etr-wol/Wake-PC.ps1 pc13`을 실행한다. 대상 PC의 AC 전원과 유선 LAN 연결을 유지한다.
- **검증 결과 · 2026-11-30 KST** · 네 대 모두 완전 종료 후 WoL 기동과 SSH 복귀를 확인했다. 사용자가 네 대 모두 RustDesk 접속, 재시작 후 Windows 로그인 화면 표시, 관리자 권한(UAC) 팝업 표시와 원격 조작을 확인했다.

PC11~14는 기존 자료 확인·이관에 사용한다. [연구실 GPU 서버 운영 가이드](lab-gpu-training-plan.md#pc1114-자료-전달과-검증)

## 완전 종료 후 기동 검증 — 2026-11-30

PC11·PC12의 Windows 빠른 시작을 비활성화했다. 두 대 모두 `shutdown /s /t 0` 후 SSH가 끊긴 상태에서 서로 매직 패킷을 보내 새 부팅과 SSH·RustDesk 서비스 복귀를 확인했다. PC12는 11:06:13 KST, PC11은 11:08:00 KST에 부팅됐다. PC12의 사전 절전 시험에서는 2분 복구 타이머보다 먼저 복귀했고 기존 부팅 시각이 유지됐다. 시험용 예약 작업은 정리했다.

PC13·PC14도 현장에서 다시 켠 뒤 빠른 시작을 비활성화했다. 완전 종료와 SSH 연결 해제를 확인하고 PC11→PC13, PC12→PC14로 매직 패킷을 보냈다. PC13은 11:20:04 KST, PC14는 11:19:59 KST에 새로 부팅됐고 SSH·RustDesk 서비스가 복귀했다. 두 PC는 이전 빠른 시작 설정으로 진행한 종료 시험에서 오프라인 상태가 유지됐다. 종료 후에도 유선 랜카드에 대기 전원이 필요하다. [Windows 전원 상태와 WoL](https://learn.microsoft.com/en-us/windows/win32/power/system-power-states).


## Windows 화면 접속 — 2026-11-30

PC11~14에 관리자 SSH로 RustDesk 1.5.3을 설치했다. 네 PC에서 LocalSystem 서비스 자동 시작, 직접 연결 TCP 21118, 기기별 고정 비밀번호 설정을 확인했다. 호스트 방화벽에는 지정 노트북의 Tailscale 연결만 허용했다. [RustDesk Windows MSI 안내](https://rustdesk.com/docs/en/client/windows/msi/) · [직접 IP 설정](https://rustdesk.com/docs/en/self-host/client-configuration/advanced-settings/).

아래 명령은 노트북에 저장된 기기별 RustDesk 비밀번호를 클립보드에 복사한다. `pc14`를 접속 대상에 맞춰 바꾼다. 비밀번호 파일은 만든 Windows 계정에서 열 수 있다.

```powershell
$entry = Import-Clixml (Join-Path $env:LOCALAPPDATA 'ETR-RustDesk/credentials.clixml') |
    Where-Object UserName -eq 'pc14'
Set-Clipboard -Value ($entry.GetNetworkCredential().Password)
```

노트북에서 네 호스트에 TCP 연결을 확인했다. 별도 PC의 PC11 유선 LAN·Tailscale TCP 연결은 차단됐다.


각 PC의 `C:/Class6/etr-wol/Wake-PC.ps1`로 다른 세 대를 깨울 수 있다. 노트북에서는 켜져 있는 PC에 기존 Tailscale SSH로 명령을 보내면 된다. 예를 들어 PC11에서 PC14를 깨우려면 다음을 실행한다.

```powershell
ssh pc11 powershell -NoProfile -ExecutionPolicy Bypass -File C:/Class6/etr-wol/Wake-PC.ps1 pc14
```

첫 번째 `pc11`은 패킷을 보내는 PC이고 마지막 `pc14`는 대상 PC다. 보내는 PC는 최소 한 대 켜져 있어야 한다. 대상이 부팅된 뒤 평소처럼 SSH에 접속한다. 이 명령의 성공 메시지는 패킷 전송을 의미한다.

서버마다 같은 PowerShell 스크립트와 현장 장비 목록 `targets.json`을 별도로 설치했다. 스크립트는 대상과 자신의 물리 유선 LAN이 같은 /24인지 검사하고, 자신의 Ethernet IPv4에 바인딩해 UDP 9 매직 패킷을 세 번 보낸다. 설치에 상주 서버나 인바운드 포트 추가는 필요하지 않다.

2026-11-26 확인 결과, 네 대 모두 Windows의 `wake_armed` 목록에 유선 랜카드가 있었으며 Magic Packet과 드라이버의 Shutdown Wake-on-LAN이 활성화되어 있었다. SSH와 Tailscale 서비스는 자동 시작으로 확인했고, PC14의 Tailscale 무인 실행을 활성화했다. [Tailscale 무인 실행 문서](https://tailscale.com/docs/how-to/run-unattended).

2026-11-26에는 PktMon으로 유선 패킷을 수집해 12개 방향 모두에서 수신 PC의 MAC과 일치하는 102바이트 매직 패킷을 확인했다. 이때는 Fast Startup 설정을 유지하고 패킷 전달만 시험했다. 완전 종료 뒤 기동은 BIOS/UEFI·랜카드 대기 전원에 따라 달라진다. AC 전원 차단 시에는 LAN으로 켤 수 없다. [Microsoft 전원 상태와 WoL 설명](https://learn.microsoft.com/en-us/windows/win32/power/system-power-states).
