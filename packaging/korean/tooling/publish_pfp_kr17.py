"""Existing owned PFP mod only; preflight and independent published readback."""
import os,sys,time,json,hashlib,urllib.request,urllib.error
from pathlib import Path
MID='60826'; UID='429496790426'; VERSION='5.0.7-kr1.7'; OLD='5.0.7-kr1.6'; OLD_ID='430496805768'
NOTES='사빌레 이메인 첫 인사말의 특별한 것 토픽 연결 복구 (이슈 #79). INFO 대사 필드 한 건 수정, 다른 데이터 유지. 네이티브 파서 전체 25,152 INFO 및 기존 필수 경로 88개 검증 통과. 실제 게임 플레이 미검증.'
KEY=os.environ.get('NEXUS_KEY','').strip()
assert KEY,'Nexus secret missing'
def api(path,body=None):
    req=urllib.request.Request('https://api.nexusmods.com'+path,data=json.dumps(body,ensure_ascii=False).encode() if body is not None else None,headers={'apikey':KEY,'Accept':'application/json','Content-Type':'application/json','User-Agent':'OpenMW-PFP-kr17'})
    try:
        with urllib.request.urlopen(req,timeout=50) as r:return json.load(r)
    except urllib.error.HTTPError as e:raise RuntimeError(f'{path}: HTTP {e.code}') from None
def mod():
    m=api('/v3/games/morrowind/mods/'+MID)['data']
    assert str(m['id'])==UID and str(m['game_scoped_id'])==MID and m['status']=='published' and m['uploader']['name'].casefold()=='party1noodle' and 'patch for purists' in m['name'].casefold()
    return m
def rows(group):return api('/v3/mod-files/'+group+'/versions')['data']['versions']
def main():
    mode=sys.argv[1];p=Path(sys.argv[2]);size=p.stat().st_size
    assert hashlib.sha256(p.read_bytes()).hexdigest()==Path(str(p)+'.sha256').read_text().split()[0]
    m=mod()
    if mode=='preflight':
        actor=str(api('/v1/users/validate.json')['user_id'])
        owned=api('/v1/games/morrowind/mods/'+MID+'.json')
        assert actor==str(owned['user']['member_id']) and str(owned['uid'])==UID
        groups=api('/v3/mods/'+UID+'/files')['data']['mod_files']
        matches=[]
        for g in groups:
            vs=rows(str(g['id']))
            if any(str(v['id'])==OLD_ID and v['version']==OLD for v in vs):matches.append((g,vs))
        assert len(matches)==1
        group,vs=matches[0];gid=str(group['id']);assert group['is_active']
        new=[v for v in vs if v['version']==VERSION and v['category']!='removed']
        assert len(new)<=1
        if new:assert new[0]['size_in_bytes']==size and m['version']==VERSION
        else:assert m['version']==OLD and str(m['main_file_version']['id'])==OLD_ID
        with open(os.environ['GITHUB_OUTPUT'],'a') as out:out.write(f'group={gid}\nupload={str(not new).lower()}\n')
        print('PFP_GROUP',gid,'existing',bool(new))
    else:
        gid=sys.argv[3];assert gid.isdigit()
        for _ in range(40):
            vs=rows(gid)
            assert any(str(v['id'])==OLD_ID and v['category']!='removed' for v in vs),'Old file missing'
            new=[v for v in vs if v['version']==VERSION and v['category']=='main']
            if len(new)==1:
                v=new[0]; assert v['size_in_bytes']==size and v['is_primary']
                if v['security_scan_status']=='quarantined':raise RuntimeError('Nexus quarantined new file')
                if v['security_scan_status']=='cleared':
                    m=mod()
                    if m['version']==VERSION and str(m['main_file_version']['id'])==str(v['id']) and m['main_file_version']['is_primary']:break
            time.sleep(8)
        else:raise RuntimeError('Nexus scan/default not yet confirmed')
        changes=api('/v3/mods/'+UID+'/changelogs?page=1&page_size=100')['data']
        existing=[c for c in changes if c['version']==VERSION]
        if not existing:api('/v3/mods/'+UID+'/changelogs',{'version':VERSION,'changelog':NOTES})
        changes=api('/v3/mods/'+UID+'/changelogs?page=1&page_size=100')['data']
        assert any(c['version']==VERSION and NOTES in c['entries'] for c in changes)
        print('PFP_NEXUS_PUBLISHED',json.dumps({k:v[k] for k in ('id','game_scoped_id','version','size_in_bytes','security_scan_status','category')},ensure_ascii=False))
if __name__=='__main__':main()
