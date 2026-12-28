"""Build the stable Windows 0.52 Korean release from the exact prior data and new runtime."""
import argparse, copy, hashlib, json, re, struct, zipfile
from pathlib import Path
import yaml

BASE_SHA = "4d265820b399a0dcbd2f1d890334b79a610287d039643159c2991990d9bed7a9"
UPSTREAM = "6624b6b9355a58d3f6f79a629c9694d904dc1b3c"
LABEL = "0.52.0-KR14"
MOD = "payload/mods/Morrowind_Korean_ReTranslation/"
README = """OpenMW 0.52.0 한국어판 — Windows x64 KR14 정식판

이 패키지는 공식 OpenMW 0.52.0 위에 한국어 런타임 패치 19개를 적용한 실행 파일과
KR13.2.9 번역 데이터, 새 0.52 게임 설정 UI 한국어 문구를 포함합니다.
정식 0.52.0 Windows x64가 먼저 설치되어 있어야 합니다. 0.51.0에는 설치하지 마세요.
이전 본편 ESP, TOP/MRK/CEL/JRN/DSP, 자막은 변경하지 않았습니다.
새 카메라·조명·그림자 등 설정 문구 31개를 번역하고 기존 문구 2개를 수정했습니다.
Patch for Purists 5.0.7은 기존 한국어판 kr1.6을 사용합니다.

설치 (기존 설치/설정/저장 파일 보존):
1. 기존 0.51.0 설치 폴더와 설정, 세이브를 별도로 백업하세요.
2. 공식 OpenMW 0.52.0을 기존 설치와 다른 쓰기 가능한 폴더에 설치합니다.
   기존 폴더를 덮어쓰지 마세요. 공식 설치기를 사용할 경우 설치 경로를 반드시 확인하세요.
3. 새 설치 폴더 안에 KR14-Profile 폴더를 만들고 기존 openmw.cfg를
   그곳에 복사합니다. 복사본에서 데이터 경로가 실제 게임 폴더를 가리키는지 확인하세요.
   필요하면 settings.cfg도 복사합니다. 실제 개인 저장 폴더는 건드리지 않습니다.
4. 이 ZIP을 별도 폴더에 풀고 Install-Korean.bat을 실행합니다.
   새 0.52.0 폴더를 직접 지정하세요. 설치기는 위 복사본 설정만 수정합니다.
5. 새 0.52.0 폴더에 생성된 Launch-Korean-KR14.bat으로 실행합니다.
   일반 런처나 openmw.exe로 실행하면 기존 사용자 설정/세이브를 읽을 수 있으므로
   0.51.0과 병행 사용 중에는 반드시 이 배치 파일을 사용하세요.
6. 필요한 경우 사용할 기존 세이브의 복사본만 KR14-Profile/UserData/saves 아래에 넣으세요.
   0.52.0의 저장 포맷은 41로, 0.51.0 기반 게임에서 다시 불러올 수 없습니다.

한국어 데이터 로드 순서:
Morrowind.esm, Tribunal.esm, Bloodmoon.esm, 본편 한국어 ESP, (선택) PFP 한국어판.
지역 모드는 별도로 설치합니다. 기존 모드/원본 리소스와 공식 0.52 호환성은 별도 확인이 필요합니다.

검증: 19개 패치 재적용, 0.52 네이티브 토픽 검사기 본편 43/43 및 PFP 45/45,
Windows 엔진 빌드, 버전·파일 무결성 검사. 실제 게임 플레이·전체 모드 조합 호환성은 미검증입니다.
공식 소스 커밋과 포함 패치, 빌드 기록: SOURCE-PROVENANCE.json / CORRESPONDING-SOURCE.txt.
GPLv3 및 Galmuri11 OFL-1.1 고지는 그대로 유지됩니다.
"""
def sha(raw): return hashlib.sha256(raw).hexdigest()
def apply_ui(raw, edits, en_path):
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    original = yaml.load(text, Loader=yaml.BaseLoader)
    english = yaml.load(en_path.read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
    assert set(edits) <= set(english)
    assert set(english)-set(original) <= set(edits)
    lines = []
    seen = set()
    for line in text.splitlines():
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*):', line)
        key = m[1] if m else None
        if key in edits:
            assert key not in seen
            seen.add(key)
            line = key+': '+json.dumps(edits[key],ensure_ascii=False)
        lines.append(line)
    for key,value in edits.items():
        assert sorted(re.findall(r'\{[^{}]+\}',english[key])) == sorted(re.findall(r'\{[^{}]+\}',value)), key
        if key not in seen:
            assert key not in original
            lines.append(key+': '+json.dumps(value,ensure_ascii=False))
    result = '\n'.join(lines)+'\n'
    assert yaml.load(result,Loader=yaml.BaseLoader) == original|edits
    return result.encode('utf-8-sig' if bom else 'utf-8')

def isolated_installer(raw):
    s=raw.decode('utf-8-sig').replace('\r\n','\n')
    a=s.index('if ([string]::IsNullOrWhiteSpace($OpenMWPath)) {\n    $candidates')
    b=s.index('$backupDir =',a)
    s=s[:a]+r'''if ([string]::IsNullOrWhiteSpace($OpenMWPath)) {
    $OpenMWPath = Read-Host "New, separate official OpenMW 0.52.0 installation folder"
}
$OpenMWPath = [System.IO.Path]::GetFullPath($OpenMWPath)
if (-not (Test-OpenMWInstall $OpenMWPath)) {
    throw "OpenMW installation not found: $OpenMWPath"
}
$versionFile = Join-Path $OpenMWPath "resources\version"
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf) -or
    (Get-Content -LiteralPath $versionFile -TotalCount 1).Trim() -ne "0.52.0") {
    throw "Only a separate official OpenMW 0.52.0 installation is supported. No files changed."
}
$profilePath = Join-Path $OpenMWPath "KR14-Profile"
$expectedConfig = Join-Path $profilePath "openmw.cfg"
if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
    $ConfigPath = $expectedConfig
}
$ConfigPath = [System.IO.Path]::GetFullPath($ConfigPath)
if ($ConfigPath -ine $expectedConfig -or -not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
    throw "Copy your original openmw.cfg to $expectedConfig first. No files changed."
}
$defaultConfig = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "My Games\OpenMW\openmw.cfg"
if ($ConfigPath -ieq $defaultConfig) { throw "Refusing to modify the live user config." }
if ((Get-Item -LiteralPath $profilePath).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
    throw "The KR14 profile cannot be a junction or symbolic link."
}
if ((Get-Item -LiteralPath $ConfigPath).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
    throw "The KR14 config must be a real copied file, not a link."
}

$isolatedUserData = Join-Path $profilePath "UserData"
if (Test-Path -LiteralPath $isolatedUserData) {
    if ((Get-Item -LiteralPath $isolatedUserData).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
        throw "The KR14 UserData directory cannot be a link. No files changed."
    }
}
'''+s[b:]
    s=s.replace('0.51.0 Korean Support KR13.2.9','0.52.0 Korean Support KR14').replace('korean-kr13.2.9-backup-','korean-kr14-backup-').replace('OPENMW-KOREAN-KR13.2.9.txt','OPENMW-KOREAN-KR14.txt').replace('Korean OpenMW KR13.2.9 installation completed.','Korean OpenMW 0.52.0 KR14 installation completed.')
    a=s.index('$marker = @"')
    s=s[:a]+r'''New-Item -ItemType Directory -Path $isolatedUserData -Force | Out-Null
$launcher = @'
@echo off
cd /d "%~dp0"
"%~dp0openmw.exe" --replace config --config "%~dp0KR14-Profile" --user-data "%~dp0KR14-Profile\UserData"
'@
Set-Content -LiteralPath (Join-Path $OpenMWPath "Launch-Korean-KR14.bat") -Value $launcher -Encoding ASCII

'''+s[a:]
    return s.replace('\n','\r\n').encode('utf-8-sig')
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--base',type=Path,required=True)
    ap.add_argument('--runtime',type=Path,required=True)
    ap.add_argument('--port',type=Path,required=True,help='directory with patches-052, l10n-052.json, and the workflow')
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--commit',required=True)
    ap.add_argument('--run',required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    assert sha(a.base.read_bytes())==BASE_SHA
    binary=(a.runtime/'openmw.exe').read_bytes()
    ver=(a.runtime/'resources/version').read_bytes()
    expected_hash=(a.runtime/'openmw.exe.sha256').read_text(encoding='utf-8-sig').split()[0].lower()
    assert sha(binary)==expected_hash
    pe=struct.unpack_from('<I',binary,0x3c)[0]
    assert binary[:2]==b'MZ' and binary[pe:pe+4]==b'PE\0\0' and struct.unpack_from('<H',binary,pe+4)[0]==0x8664
    assert ver.decode('utf-8-sig').splitlines()[0]=='0.52.0'
    assert UPSTREAM in ver.decode('utf-8-sig'), 'resource commit mismatch'
    patch_dir=a.port/'patches-052'
    workflow_path=a.port/'build-openmw-052-korean-candidate.yml'
    if not patch_dir.is_dir():
        patch_dir=a.port/'patches'
        workflow_path=a.port.parents[2]/'.github/workflows/build-openmw-052-korean-candidate.yml'
    patches=sorted(patch_dir.glob('*.patch'))
    assert len(patches)==19
    workflow=workflow_path.read_bytes()
    mapping=json.loads((a.port/'l10n-052.json').read_text())
    with zipfile.ZipFile(a.base) as old:
        assert old.testzip() is None and len(old.namelist())==len(set(old.namelist()))
        changes={'payload/openmw.exe':binary,'payload/resources/version':ver,
                 'README-KOREAN.txt':README.replace('\n','\r\n').encode('utf-8-sig'),
                 'install-korean.ps1':isolated_installer(old.read('install-korean.ps1')),
                 'Install-Korean.bat':b'@echo off\r\npowershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-korean.ps1" %*\r\nset EXITCODE=%ERRORLEVEL%\r\nif not "%EXITCODE%"=="0" echo Installation failed.\r\npause\r\nexit /b %EXITCODE%\r\n',
                 'source/build/windows.yml':workflow}
        for context,edits in mapping.items():
            member=MOD+'l10n/'+context+'/ko.yaml'
            changes[member]=apply_ui(old.read(member),edits,a.source/'files/data/l10n'/context/'en.yaml')
        for p in patches: changes['source/patches/'+p.name]=p.read_bytes()
        provenance={'schema':'openmw_052_kr14_release_v1','upstream_source':{'repository':'OpenMW/openmw','commit':UPSTREAM},
                    'korean_port_commit':a.commit,'ci_run_url':a.run,'binary_sha256':sha(binary),'resources_version_sha256':sha(ver),
                    'source_base_kr1329_zip_sha256':BASE_SHA,'included_patch_count':len(patches),
                    'patches':[{'member':'source/patches/'+p.name,'sha256':sha(p.read_bytes())} for p in patches],
                    'windows_build_workflow_sha256':sha(workflow),'unchanged_data_sha256':{n:sha(old.read(n)) for n in old.namelist() if n.startswith(MOD) and not n.endswith('/') and n not in changes},
                    'ui_updated_files':[n for n in changes if '/l10n/' in n],
                    'native_routes':{'core':43,'pfp':45},'in_game_verified':False}
        changes['SOURCE-PROVENANCE.json']=(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n').encode()
        changes['CORRESPONDING-SOURCE.txt']=(f'OpenMW 0.52.0 Korean KR14, GNU GPLv3\nUpstream exact source: https://github.com/OpenMW/openmw/tree/{UPSTREAM}\nSource archive: https://github.com/OpenMW/openmw/archive/{UPSTREAM}.zip\nApply included 19 patches in source/patches in numerical order.\nWindows build definition: source/build/windows.yml\nKorean port commit: https://github.com/munument1/Morrowind-OpenMW-KR/tree/{a.commit}\nBuild run: {a.run}\nExact source and runtime SHA-256 entries: SOURCE-PROVENANCE.json\nFonts: included Galmuri11 OFL 1.1 notice; original data not bundled.\n').encode()
        assert set(changes)<=set(old.namelist())
        new_files={'source/build/package_052_release.py':Path(__file__).read_bytes(),
                   'source/build/l10n-052.json':(a.port/'l10n-052.json').read_bytes()}
        assert not (set(new_files)&set(old.namelist()))
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(a.out,'x',compression=zipfile.ZIP_DEFLATED) as dest:
            for m in old.infolist():
                dest.writestr(copy.copy(m),changes[m.filename] if m.filename in changes else old.read(m))
            for name,raw in new_files.items():
                info=zipfile.ZipInfo(name,(2026,12,29,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                dest.writestr(info,raw)
        with zipfile.ZipFile(a.out) as dest:
            assert dest.testzip() is None and dest.namelist()==old.namelist()+list(new_files)
            assert all(dest.read(n)==(changes[n] if n in changes else old.read(n)) for n in old.namelist())
            assert all(dest.read(n)==raw for n,raw in new_files.items())
            assert all(dest.read(n)==old.read(n) for n in provenance['unchanged_data_sha256'])
    digest=sha(a.out.read_bytes())
    a.out.with_suffix('.zip.sha256').write_text(f'{digest}  {a.out.name}\n')
    print(json.dumps({'zip':a.out.name,'bytes':a.out.stat().st_size,'sha256':digest,'binary_sha256':sha(binary),'gameplay_verified':False},ensure_ascii=False))
if __name__=='__main__': main()
