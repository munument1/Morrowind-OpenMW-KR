## Windows KR13.2.9 · PFP 5.0.7-kr1.6 (2026-12-21)

[GitHub 릴리즈와 설치 방법](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr13.2.9) · [Windows Nexus](https://www.nexusmods.com/morrowind/mods/60496?tab=files) · [PFP Nexus](https://www.nexusmods.com/morrowind/mods/60826?tab=files)

모운홀드 왕궁에서 **바덴펠로 이동** 토픽을 배우지 못하던 문제를 고쳤습니다. 업데이트 후 기존 저장을 불러와 에프페-테이에게 다시 말을 거세요. Patch for Purists 5.0.7을 쓰는 분은 한국어판 kr1.6도 함께 적용하세요.

본편과 PFP의 다른 대화 연결도 보완했습니다. [토픽 검사 결과와 재현 방법](packaging/korean/reports/2026-12-21_kr1329_topics.md)

## 이슈 #71 후속 배포 (2026-11-16)

- Windows KR13.2, TR/TD/Cyr kr0.5, Sky kr0.4, Rebirth 전용 Cyr/Sky kr0.5, Rebirth 본체 7.2-kr1.3, PFP 5.0.7-kr1.3을 제공합니다. Android는 Nexus 업로드에서만 제외합니다. Android 엔진 수정 및 데이터 후보는 별도 검증합니다.
- 내부 ID와 퀘스트 조건·분기를 유지하면서 토픽 표시명, 인물명, 선택지·알림·음성 자막을 보완했습니다. PFP가 본편 자막을 영문으로 덮어쓰던 경우도 수정했습니다.
- 모드 ZIP은 같은 원본 버전과 아트를 먼저 설치한 뒤 전체 ESM/ESP와 사이드카를 덮어쓰십시오. 기존 로드 순서를 유지하고 일반 Cyr/Sky와 Rebirth 전용본을 동시에 활성화하지 마십시오. Windows는 전체 ZIP의 설치기를 사용합니다.
- [Windows](https://www.nexusmods.com/morrowind/mods/60496?tab=files) · [TR](https://www.nexusmods.com/morrowind/mods/60844?tab=files) · [TD](https://www.nexusmods.com/morrowind/mods/60845?tab=files) · [Cyr](https://www.nexusmods.com/morrowind/mods/60846?tab=files) · [Sky](https://www.nexusmods.com/morrowind/mods/60847?tab=files) · [Rebirth 본체/호환](https://www.nexusmods.com/morrowind/mods/60805?tab=files) · [PFP](https://www.nexusmods.com/morrowind/mods/60826?tab=files)
- [수정·실행 검증과 한계](packaging/korean/reports/2026-11-16_issue71_completion.md). 원본 컴파일 오류는 수정 전후 동일하며, 전체 퀘스트 완주와 사람에 의한 전수 검수를 뜻하지 않습니다.

아래는 이전 배포 기록입니다.

## KR13 / 지역 모드 덮어쓰기 kr0.4.1 · Sky kr0.3.1 (2026-11-11)

- 기존 영어 표시 후보 4,187건은 모두 분류했으며, 실제 소스 대조 표시 필드 1,033건 + FACT 계급명 778건 = **1,811개 표시 필드**를 변경했습니다. 4,187건 모두를 번역한 것은 아닙니다.
- 기본 NPC에서 `AddTopic` 없이 습득한 주제의 지역 NPC 전달, 기존 영어 대화 기록, PFP 5.0.7, Rebirth 7.2와 12구성×2모드 네이티브 검증(24/24 PASS·미검토 링크 손실 0), 격리 OpenMW 0.51 GUI 재검증을 수행했습니다.
- **Windows KR13 전체 ZIP**은 한국어 코어 ESP/TOP·엔진·일치하는 OpenMW 리소스·설치기·GPLv3 대응 소스를 포함합니다. 기존 KR12.9에서 업데이트할 때 전체 ZIP 설치기를 사용하고 개인 저장을 백업하세요.
- **지역 모드 5개 ZIP**은 번역된 전체 ESM/ESP와 대응 TOP/MRK/CEL/JRN을 포함합니다. 같은 버전의 원본 모드와 아트 파일을 먼저 설치하고, 기존 파일을 백업한 뒤 **동일한 파일명·위치에 덮어씁니다.** Python이나 델타 적용 단계는 없습니다. kr0.4.1(Sky kr0.3.1)은 포장 형식 수정이며 게임 데이터는 검증된 KR13과 동일합니다. TR 기준은 26.11.2입니다. [모드 배포 지침](docs/NEXUS_RELEASE.md#지역-모드-배포-형식)
- 표준 Cyr/Sky와 Rebirth 전용 `[For Rebirth]` 대체 ESM을 동시에 활성화하지 마세요. 신문 개발용 템플릿 72건은 영문 자리표시자 상태이며 기본 구성에서 자연 접근 경로는 확인되지 않았습니다. 전 퀘스트·NPC·모드 조합의 플레이 검수 완료를 뜻하지는 않습니다.

[**KR13 다운로드 · 무결성 파일**](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr13) · [검증 기록](packaging/korean/KR13-QA-20261111.md) · [지역 미번역 이슈 #63](https://github.com/munument1/Morrowind-OpenMW-KR/issues/63) · [신규 NPC 대화 이슈 #66](https://github.com/munument1/Morrowind-OpenMW-KR/issues/66)

---
> 이전 Windows 통합판: [KR12.9](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr12.9). 변경된 지역 데이터는 kr0.3, Sky kr0.2 및 Rebirth 본체 7.2-kr1.2는 기존 버전 유지.

# OpenMW 한국어판

OpenMW 0.51.0에서 Morrowind를 한국어로 실행하는 Windows x64 엔진·번역 통합판입니다. 정품 게임과 사용하는 지역 모드의 원본 리소스가 필요합니다.

## KR12.9 / 지역 데이터 kr0.3 — 2026-11-09

- 기존 번역 ESP/ESM 내부를 직접 수정합니다. 추가 플러그인은 없습니다.
- 가입 링크 4곳, 초대·탈로스 교단·애완동물 판매 3곳, 카이우스/쌍둥이 등불 링크 5곳 복구.
- 지역 모드의 AddTopic 인수 19곳 수정. 엔진 실행 파일은 KR12.8과 같습니다.
- **로드 순서: Morrowind.esm → Tribunal.esm → Bloodmoon.esm → 본편 한글 ESP → Tamriel_Data 및 지역 모드 → 사용하는 TR_Factions/Rebirth 모듈.**
- 8개 구성, 597,238 INFO 네이티브 대조 및 관련 자동 검사 통과. 실게임 퀘스트 진행·세이브 검증은 아직 하지 않았습니다.
- [다운로드 및 변경 내역](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr12.9) · [상세 검증](packaging/korean/reports/2026-11-09_direct_topic_fixes.md)

## 이전 정식 배포판 기록 — KR12.6 (2026-11-02)

- [**KR12.6 공식 릴리스 / 검증 보고서**](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr12.6)
- [**Windows x64 통합 ZIP 직접 다운로드**](https://github.com/munument1/Morrowind-OpenMW-KR/releases/download/openmw-0.51.0-kr12.6/Morrowind-Korean-OpenMW-0.51.0-KR12.6-Full.zip)
- 파일명: `Morrowind-Korean-OpenMW-0.51.0-KR12.6-Full.zip`
- 기준 엔진: **OpenMW 0.51.0**. KR12.5에 포함된 Windows 실행 파일과 설치기를 그대로 사용하며, 엔진을 새로 컴파일한 버전은 아닙니다.
- 변경 내용: 본편 `INFO.NAME` **230개 필드**의 명시 토픽 링크 **256개** 클릭 범위 재정렬, 기존 목표 ID 유지를 위한 `.top` 별칭 **86개** 추가.
- 화면에 표시되는 한국어 문장과 기존 퀘스트 조건·스크립트·DIAL/INFO ID는 유지했습니다.
- KR12.5까지의 누적 패치를 포함한 **전체 ZIP**이므로 이전 버전을 먼저 설치할 필요가 없습니다.
- ZIP SHA-256: `2f4bb6b9cfd5916fd9574b6207628e4bb16f8bdc4f1c68fc1ef7581c970989e9`
- [**KR12.6 상세 변경 내역·검증·한계**](packaging/korean/KR12.6.md)

> **검증 범위:** TES3 구조, 대화 표시 문자열 보존, 명시 링크 목표 및 ZIP 무결성을 정적으로 검사했습니다. 게임 내 NPC·퀘스트 단계별 실플레이는 아직 전수 검증하지 않았으며, 클릭 경계 판단이 불확실한 **48개 후보**와 [이슈 #42](https://github.com/munument1/Morrowind-OpenMW-KR/issues/42)의 모든 제보가 해결됐다고 주장하지 않습니다.

## 이전 릴리스 및 변경 내역

### KR12.5

- [KR12.5 이전 통합판](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr12.5): 29개 대사에서 잘못 지정된 명시 링크 31개 정리. KR12.4의 Windows 실행 파일 유지.
- [KR12.5 변경 내역](packaging/korean/KR12.5.md)

### KR12.4 (2026-10-31)

- [**KR12.4 릴리스 및 Windows 통합 ZIP 다운로드**](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr12.4)
- 파일명: `Morrowind-Korean-OpenMW-0.51.0-KR12.4-Full.zip`
- 기준: 공식 `OpenMW/openmw` **0.51.0**, 커밋 `f4bec41444214a7903bebd178389ca22ca13f646` + 한국어 런타임 패치 0001~0016
- 이 저장소의 개발용 master가 OpenMW 0.52 계열 코드를 포함하더라도 **KR12.4 Windows 실행 파일은 0.51.0 기반**입니다.
- **별도 이슈 #42 패치를 설치할 필요가 없습니다.** 기존 KR12.3.1의 누적 업데이트입니다.

#### KR12.4 변경 사항

1. 한국어 조사·서술격·호격·동사 어미에 걸친 토픽 자동 탐색 경계 개선 (`0016-korean-predicative-topic-boundaries.patch`).
2. 잘못된 명시 대사 링크 **79건** 정리 (설원곰·설원늑대 74건 포함).
3. 동일 INFO ID의 영어 원본과 비교한 퀘스트 대사 **12건**에 명시 토픽 링크 추가.
4. 아우데니안 발리우스 관련 `.top` 별칭 **3개**의 잘못된 연결 대상 수정.
5. 나머지 번역 문자열·퀘스트 조건·스크립트·모드 자산은 KR12.3.1을 유지합니다.

[이슈 #42](https://github.com/munument1/Morrowind-OpenMW-KR/issues/42)에서 검사 방법과 알려진 한계를 확인할 수 있습니다. 원본 ESP/TOP SHA, TES3 구조·표시 문자열 보존, 91개 INFO.NAME 및 별칭 3개만 변경한 사실, ZIP 무결성, 네이티브 토픽 회귀 시험 및 Windows 컴파일·OpenMW 테스트를 검증했습니다. [빌드/배포 CI](https://github.com/munument1/Morrowind-OpenMW-KR/actions/runs/41183812834)의 검증 결과 JSON도 릴리스에 첨부되어 있습니다.

> **한계:** 실제 게임에서 모든 NPC와 퀘스트 단계의 토픽 클릭·습득을 플레이하여 검증한 것은 아닙니다. 제보된 219줄/51개 토픽이 모두 해결됐다고 주장하지 않습니다. 의심되는 대사와 퀘스트 단계는 이슈 #42에 제보해 주세요.

## 설치 및 업데이트 (Windows)

1. 공식 **OpenMW 0.51.0 Windows x64**와 정품 Morrowind(필요한 Tribunal/Bloodmoon 원본 데이터 포함)를 준비합니다.
2. 기존 OpenMW 설치 폴더, 사용자 설정 파일과 세이브를 백업합니다.
3. 위의 **KR12.6 Full ZIP**을 별도 폴더에 압축 해제합니다. KR12.4/12.5 패치를 따로 순서대로 설치할 필요는 없습니다.
4. `Install-Korean.bat`을 실행하고 안내에 따라 OpenMW 설치 폴더를 지정합니다. **Morrowind의 `Data Files`가 아니라 `openmw.exe`가 있는 폴더**입니다.
5. 기존 KR12.3.1~KR12.5 사용자도 같은 설치기로 최신 KR12.6으로 업데이트할 수 있습니다. 문제가 생기면 백업에서 복원하고 로그와 설치 버전을 제보해 주세요.

설치기는 한국어 엔진·폰트·번역 모드와 `openmw.cfg`의 한국어 관리 설정을 갱신하며, 기존 파일을 백업합니다. 전역 `encoding=utf8`을 무조건 강제할 필요는 없습니다.

### 베데스다 공식 애드온 8종 한국어화 (선택 설치)

베데스다 **Official Plugins** 8종에 대한 기존 한국어 번역은 본편 KR12.6 Full ZIP과 별도입니다. 해당 애드온을 사용하지 않는다면 설치할 필요가 없습니다.

- **GOG판:** Official Plugins가 기본 제공되므로 별도 다운로드는 필요하지 않습니다. 게임 `Data Files`에 애드온 ESP가 실제로 존재하는지, OpenMW에서 사용할 애드온이 활성화되었는지는 확인하세요.
- **Steam판:** Official Plugins가 포함되지 않습니다. [Bethesda Official Plugins (Nexus #3882)](https://www.nexusmods.com/morrowind/mods/3882?tab=files)에서 원본 애드온 8종을 내려받아 `Data Files`에 설치하고 사용할 플러그인을 활성화하세요. **8개 개별 플러그인과 합본(Official Mods Compilation)을 중복 활성화하지 마세요.**
- **한국어 번역:** [KR12.4 릴리스의 `Morrowind_OfficialAddon_KR.zip`](https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/openmw-0.51.0-kr12.4) 또는 [Nexus Mods #60496의 Optional Files](https://www.nexusmods.com/morrowind/mods/60496?tab=files)에서 별도로 다운로드합니다. KR3에서 제작한 ESP 및 OpenMW용 `.top`/`.mrk`/`.cel` 보조 파일을 그대로 재배포한 것입니다. 원본 애드온 8종이 모두 없으면 번역 ESP를 활성화하지 마세요.
- **로드 순서:** 공식 애드온과 `Morrowind_Korean_ReTranslation.esp` 다음에 `Morrowind_OfficialAddon_KR.esp`를 로드하세요. 보조 파일도 같은 OpenMW 번역 데이터 경로에 둡니다.

이 번역 패치는 원본 Bethesda 애드온 파일을 재배포하지 않습니다. **KR3 번역 ZIP의 무결성(SHA-256 `404dfe169203bdec679ec67d456aa7516421298dbec89620331a6af931bbe79f`)과 파일 구성은 확인했지만 KR12.4~KR12.6 전체 퀘스트/플러그인 조합을 실게임에서 재검증한 것은 아닙니다.**

### 포함 구성

- 한국어 대응 Windows `openmw.exe`
- `Morrowind_Korean_ReTranslation`의 `ESP / CEL / MRK / TOP / JRN / l10n`
- Galmuri11 기반 한국어 글꼴 및 라이선스
- Morrowind 본편 3개와 Bloodmoon 7개, 총 10개 UTF-8 SRT 영상 자막
- `Install-Korean.bat`, PowerShell 설치·환경설정 스크립트

## 모드 번역 데이터 보관 및 배포

모드의 번역 데이터·검수 상태·빌드 도구는 [translations](translations/README.md)에 보관하고, 실제 모드 파일 릴리스는 Nexus Mods에서만 진행합니다. GitHub Releases에는 모드 설치 ZIP을 게시하지 않습니다.

### Project Cyrodiil 한국어 번역 데이터

엔진 통합판과 별도로 사용하는 [Project Cyrodiil 26.09a 한영 대조표·재현 빌드·Nexus 배포 안내](translations/cyr-main/README.md)를 제공합니다. 실제 게임 검증 전 테스트본이며 보류 8개와 기존 번역의 검수 상태를 공개합니다.

### Skyrim: Home of the Nords 한국어 번역 데이터

[Sky_Main 26.09a 한영 대조표·재현 빌드·Nexus 배포 안내](translations/sky-main/README.md)를 제공합니다. 8,279개 대조 행 중 8,202개 필드가 번역 적용되며, 보류 4개와 개발용 마커 73개는 원문을 유지합니다. 실제 게임 검증 전 테스트본입니다.

### Morrowind Rebirth 7.2 지역 확장 모드 호환판 한국어화

[Project Cyrodiil·Skyrim Home of the Nords 호환 ESM kr0.1 번역 데이터 및 검증](translations/openmw-kr/rebirth-compat/7.2/README.md)를 제공합니다. 번역된 동일 이름의 ESM 덮어쓰기 ZIP은 **Nexus의 Morrowind Rebirth 한국어판 Optional Files에 수동 배포**하는 방식이며 GitHub에는 번역 데이터만 저장합니다. **Tamriel Rebuilt와 Morrowind Rebirth 사이의 호환성이 해결된 것은 아닙니다.** 해당 원본 Rebirth 7.2 패키지에는 TR 전용 호환 패치가 없습니다.

## Android 설치 (OpenMW Android 0.51.0-24 이상)

**APK는 [공식 OpenMW Android 0.51.0-24](https://github.com/Andiweli/OpenMW-Android/releases/tag/0.51.0-24) 이상을 사용하세요.** 이 버전부터 APK가 한글 폰트와 OpenMW 자체 메뉴 번역을 제공합니다. 모로윈드의 대사·책·저널 번역과 정품 게임 데이터는 APK에 포함되지 않습니다.

1. 정품 모로윈드 데이터가 있는 폴더를 Android 런처에서 지정합니다.
2. 한국어 통합 ZIP(KR13.2.4 배포 시 해당 ZIP)에서 `payload/mods/Morrowind_Korean_ReTranslation` 폴더 **전체**를 복사하고, OpenMW 데이터 경로로 추가합니다. `.esp`뿐 아니라 같은 폴더의 보조 파일도 함께 둡니다. Windows 실행 파일·설치기·별도 폰트는 복사하지 않습니다.
3. 기존 Android 한패와 중복으로 켜지 말고, `Morrowind_Korean_ReTranslation.esp`를 원본 플러그인 뒤에 활성화합니다.
4. 런처의 **게임 설정 → 고급 → 언어**에서 **Korean game text**를 켜고, **UTF-8 plugins**에서 번역 ESP를 선택합니다. `Morrowind.esm` 등 원본 플러그인의 인코딩은 기존 설정을 유지합니다.

공식 0.51.0-24에서 사용자 실기로 한글 표시를 확인했습니다. KR13.2.4 ZIP의 번역 폴더를 적용한 조합과 전체 대사·책·저널 동작은 별도 실기 검증이 필요합니다. 기존 Android 배포 파일은 구버전 사용자를 위해 그대로 둡니다.

## 개발자: 한국어 OpenMW 패치

`korean/patches`에는 공식 OpenMW 0.51.0 소스에 적용하는 누적 패치가 있습니다.

| 패치 | 기능 |
|---|---|
| 0001 | 한국어/CJK 대화 토픽 탐색 |
| 0002 | UTF-8 BOM 사이드카 파일 |
| 0003 | 혼합 원본 인코딩/UTF-8 레코드 읽기 |
| 0004 | 구형 한국어 저널 복구 |
| 0005 | 원본 영상 외부 SRT 자막 |
| 0006 | 저널 토픽 별칭 |
| 0007 | 한국어 저널 색인 |
| 0008–0011 | 한국어 단어 경계·조사·토픽 습득 개선 |
| 0012 | 음성 시간 동기화 자막 |
| 0013 | 마법 지속 시간 표시 |
| 0014–0015 | 인용형 조사 및 명사형 토픽 연결 |
| 0016 | 한국어 서술격·호격·동사 어미 경계 |

토픽 QA 도구는 `packaging/korean/tooling`에 있습니다. 영어 원본 파일을 로컬에서 대조하려면 [원본 대조 안내](packaging/korean/tooling/ISSUE42_ORIGINAL_MASTER_QA.md)를 참고하세요. **상용 `Morrowind.esm`, `Tribunal.esm`, `Bloodmoon.esm`을 저장소나 CI에 올리지 마세요.**

## 라이선스·상위 프로젝트

OpenMW의 라이선스는 GPLv3입니다. 글꼴과 서드파티 구성 요소는 각 라이선스 고지를 참고하세요.

- [OpenMW 공식 사이트](https://openmw.org/)
- [OpenMW 소스 저장소](https://github.com/OpenMW/openmw)
