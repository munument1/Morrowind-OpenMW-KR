"""Publish the stable KR14 Windows archive to its existing Nexus mod using v3."""
import hashlib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
BASE="https://api.nexusmods.com/v3"
MOD_ID="429496790096"
VERSION="0.52.0-KR14"
NAME="Morrowind Korean OpenMW KR14 Windows"
ZIPNAME="Morrowind-Korean-OpenMW-0.52.0-KR14-Full.zip"
TAG="openmw-0.52.0-kr14"
MARK="[b]OpenMW 0.52.0 Windows KR14 정식판[/b]"
CHANGELOG="공식 OpenMW 0.52.0 기반으로 Windows 한국어 엔진 패치 19개를 이식했습니다. 새 설정 문구 31개 추가 및 2개 수정, KR13.2.9 번역 데이터·PFP kr1.6 유지. 네이티브 대화 회귀와 Windows 빌드/패키지 검사 통과. 실제 게임 플레이는 미검증입니다. 0.51.0과 저장 포맷이 다르므로 별도 설치 및 프로필을 사용하세요."
FILE_NOTE="공식 OpenMW 0.52.0 Windows x64용 KR14. 한글 엔진·번역 데이터·설정 UI·글꼴·자막 포함. 0.51 구버전에 설치하지 마세요. 별도 KR14 프로필을 사용하며 기존 저장은 백업 후 복사하세요. 실제 게임 플레이 미검증."
KEY=(os.environ.get("NEXUSMODS_API_KEY") or "").strip()
assert KEY,"NEXUSMODS_API_KEY is not configured in this repository"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
opener=urllib.request.build_opener(NoRedirect())
def api(method,path,payload=None):
    assert path.startswith("/") and not path.startswith("//")
    req=urllib.request.Request(BASE+path,
        data=json.dumps(payload,ensure_ascii=False).encode() if payload is not None else None,
        method=method,headers={"apikey":KEY,"Accept":"application/json","Content-Type":"application/json","User-Agent":"OpenMW-KR14-Publisher/1.0"})
    try:
        with opener.open(req,timeout=60) as res:
            raw=res.read()
            print(method,path,res.status,flush=True)
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        # No credentials, response headers or presigned URLs printed.
        raise RuntimeError(f"{method} {path}: HTTP {e.code}") from None
def mod():
    m=api("GET","/games/morrowind/mods/60496")["data"]
    assert str(m["id"])==MOD_ID and str(m["game_scoped_id"])=="60496"
    assert (m["uploader"]["name"] or "").casefold()=="party1noodle"
    assert m["status"]=="published" and "openmw" in m["name"].casefold()
    return m
def rows():
    result=[]
    for g in api("GET",f"/mods/{MOD_ID}/files")["data"]["mod_files"]:
        for v in api("GET",f"/mod-files/{g['id']}/versions")["data"]["versions"]:
            print("FILE",g["id"],v["id"],v["name"],v["version"],v["category"],v["security_scan_status"],flush=True)
            result.append(v)
    return result
def match(values,size):
    found=[v for v in values if v["version"]==VERSION]
    if found:
        assert len(found)==1 and found[0]["name"]==NAME and found[0]["size_in_bytes"]==size,"Conflicting existing version; stopped"
        return found[0]
    return None
def upload(content):
    session=api("POST","/uploads/multipart",{"size_bytes":str(len(content)),"filename":ZIPNAME})["data"]
    uid=session["id"];urls=session["part_presigned_urls"];part_size=int(session["part_size_bytes"])
    assert len(urls)==(len(content)+part_size-1)//part_size
    def transfer(method,url,data,content_type):
        assert urllib.parse.urlparse(url).scheme=="https"
        req=urllib.request.Request(url,data=data,method=method,headers={"Content-Type":content_type,"Content-Length":str(len(data))})
        try:
            with opener.open(req,timeout=120) as res:
                print("Archive transfer",method,res.status,flush=True)
                return res.headers.get("ETag"),res.read()
        except urllib.error.HTTPError as e:
            try:
                code=ET.fromstring(e.read(8192)).findtext("Code") or "unknown"
                code=code if re.fullmatch("[A-Za-z0-9_]{1,80}",code) else "unknown"
            except Exception: code="unknown"
            raise RuntimeError(f"Archive transfer {method} HTTP {e.code} ({code})") from None
    root=ET.Element("CompleteMultipartUpload")
    for i,url in enumerate(urls):
        part=content[i*part_size:(i+1)*part_size]
        etag,_=transfer("PUT",url,part,"application/octet-stream"); assert etag
        elem=ET.SubElement(root,"Part")
        ET.SubElement(elem,"PartNumber").text=str(i+1)
        ET.SubElement(elem,"ETag").text=etag.strip('"')
    _,body=transfer("POST",session["complete_presigned_url"],ET.tostring(root,encoding="utf-8"),"application/xml")
    if body:
        try: assert not ET.fromstring(body).tag.endswith("Error"),"Storage completion error"
        except ET.ParseError: pass
    api("POST",f"/uploads/{uid}/finalise")
    for _ in range(30):
        if api("GET",f"/uploads/{uid}")["data"]["state"]=="available": return uid
        time.sleep(4)
    raise RuntimeError("Upload not available; stopped")
def norm(desc):
    return html.unescape(desc.replace("\n<br />","\n").replace("<br />","\n"))
def main():
    path=Path(sys.argv[1]); assert path.name==ZIPNAME
    content=path.read_bytes(); size=len(content)
    expected=path.with_suffix(".zip.sha256").read_text().split()[0]
    assert hashlib.sha256(content).hexdigest()==expected
    m=mod(); initial=rows(); v=match(initial,size)
    old_desc=m["description"]
    assert isinstance(old_desc,str) and len(old_desc)>100
    if not v:
        assert m["version"]=="0.51.0-KR13.2.9","Unexpected existing mod version; stopped"
        assert any(x["category"]=="main" and x["version"]=="0.51.0-KR13.2.9" for x in initial)
        uid=upload(content)
        api("POST","/mod-files",{"upload_id":uid,"mod_id":MOD_ID,"name":NAME,"version":VERSION,
            "description":FILE_NOTE,"file_category":"main","primary_mod_manager_download":True,
            "allow_mod_manager_download":True,"update_mod_version":True,"show_requirements_pop_up":False})
        v=match(rows(),size); assert v
    assert v["is_primary"] and v["category"]=="main"
    m=mod(); assert m["version"]==VERSION
    if MARK not in m["description"]:
        assert m["description"]==old_desc,"Concurrent description change; stopped"
        current=norm(old_desc)
        new=(MARK+"\n\n"
            "정식 OpenMW 0.52.0 기반 Windows x64 한국어판입니다. 기존 KR13.2.9 본편 번역, 대화 토픽, 글꼴 및 자막을 유지하고 새 카메라·조명·그림자 설정 31개를 번역했으며 기존 설정 문구 2개를 수정했습니다.\n\n"
            "[b]설치 안내[/b]\n"
            "1. 기존 0.51.0 설치 폴더, 설정 및 세이브를 백업하고 공식 0.52.0 Windows x64를 별도 폴더에 설치하세요.\n"
            "2. 새 설치 폴더에 KR14-Profile 폴더를 만들고 기존 openmw.cfg를 복사합니다. 데이터 경로를 확인하고 필요하면 settings.cfg도 복사하세요.\n"
            "3. KR14 ZIP을 풀어 Install-Korean.bat을 실행하고 새 0.52.0 폴더를 지정합니다.\n"
            "4. 설치 폴더의 Launch-Korean-KR14.bat을 사용하세요. KR14-Profile/UserData에서 별도 저장을 사용합니다.\n\n"
            "[b]주의:[/b] 0.52 저장 형식은 0.51과 호환되지 않습니다. 기존 세이브를 사용할 때는 복사본만 새 프로필에 넣으세요.\n"
            "Patch for Purists 5.0.7 사용자는 기존 한글판 kr1.6을 유지하세요. 이번에는 Android 및 지역 모드 파일을 변경하지 않았습니다.\n\n"
            "19개 소스 패치 재적용, 필수 대화 토픽 본편 43개 및 PFP 45개, Windows 컴파일·ZIP 검사 통과. 전체 게임 플레이와 모든 모드 호환성은 미검증입니다.\n"
            "[url=https://github.com/munument1/Morrowind-OpenMW-KR/releases/tag/"+TAG+"]KR14 GitHub 정식판 및 체크섬[/url]\n\n"
            "[size=4][b]이전 0.51.0 / Android 버전 참고 안내[/b][/size]\n"
            "아래 안내는 이전판의 기록입니다. KR14 설치는 위 절차를 따르세요.\n\n"+current)
        api("PATCH",f"/mods/{MOD_ID}",{"description":new})
        assert norm(mod()["description"]).strip()==new.strip(),"Description formatting mismatch"
    assert "&lt;br" not in mod()["description"]
    changes=api("GET",f"/mods/{MOD_ID}/changelogs?page=1&page_size=100")["data"]
    existing=[c for c in changes if c["version"]==VERSION]
    if not existing: api("POST",f"/mods/{MOD_ID}/changelogs",{"version":VERSION,"changelog":CHANGELOG})
    elif not any(CHANGELOG in c["entries"] for c in existing): raise RuntimeError("Conflicting changelog")
    changes=api("GET",f"/mods/{MOD_ID}/changelogs?page=1&page_size=100")["data"]
    assert any(c["version"]==VERSION and CHANGELOG in c["entries"] for c in changes)
    for _ in range(24):
        final=rows();v=match(final,size);assert v and v["is_primary"] and v["category"]=="main"
        assert {str(x["id"]) for x in initial} <= {str(x["id"]) for x in final},"Legacy file missing"
        if v["security_scan_status"]=="cleared":break
        if v["security_scan_status"]=="quarantined":raise RuntimeError("New file quarantined")
        time.sleep(10)
    m=mod();assert m["version"]==VERSION and MARK in m["description"]
    print("NEXUS_PUBLISHED",json.dumps({k:v[k] for k in ("id","game_scoped_id","name","version","category","size_in_bytes","security_scan_status")},ensure_ascii=False),flush=True)
    if v["security_scan_status"]=="cleared":
        assert str(m["main_file_version"]["id"])==str(v["id"]) and m["main_file_version"]["is_primary"]
        print("NEXUS_DEFAULT_AND_SCAN_VERIFIED",flush=True)
    else:
        print("NEXUS_SECURITY_SCAN_NOT_YET_CLEARED",flush=True)
if __name__=="__main__": main()
