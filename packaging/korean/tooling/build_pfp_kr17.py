"""Issue #79: reproduce and repair the PFP greeting topic in the exact kr1.6 archive."""
import argparse, hashlib, json, zipfile
from pathlib import Path
from build_kr5_data import records, fields, pack_fields, pack_record
from audit_core_topic_routes import Data

OLD_SHA='bf51ec958fc1647494725bf582977efaa3a8b2edfb07b6a39692999e375f7a09'
CORE_SHA='4d265820b399a0dcbd2f1d890334b79a610287d039643159c2991990d9bed7a9'
ARCHIVE='PFP_5.0.7-kr1.7_OpenMW-KR14.zip'
KEY=('greeting 5','899813931117748491')
TOPIC='특별한 것'
PLUGIN='Patch for Purists.esm'
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for name in ('core','pfp','runner','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(); assert sha(a.pfp.read_bytes())==OLD_SHA and sha(a.core.read_bytes())==CORE_SHA
    a.out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.pfp) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        old={n:z.read(n) for n in z.namelist()}
        infos=z.infolist()
    manifest=json.loads(old['INSTALL-MANIFEST.json'])
    assert manifest['version']=='5.0.7-kr1.6'
    assert all(sha(old[n])==digest for n,digest in manifest['files'].items())
    def string(b):return b.rstrip(b'\0').decode('utf-8')
    parent=None; changes=0; replacement=[]
    for tag,body,u,f in records(old[PLUGIN]):
        fs=list(fields(body)); d=dict(fs)
        if tag==b'DIAL':parent=string(d[b'NAME']).lower()
        if tag==b'INFO' and (parent,string(d[b'INAM']))==KEY:
            assert string(d[b'ONAM']).lower()=='savile imayn'
            before=d[b'NAME']; needle='특별한 걸'.encode(); target='@특별한# 걸'.encode()
            assert before.count(needle)==1 and target not in before
            fs=[(k,v.replace(needle,target) if k==b'NAME' else v) for k,v in fs]
            assert len(fs)==len(list(fields(body)))
            body=pack_fields(fs)
            changes+=1
        replacement.append(pack_record(tag,body,u,f))
    assert changes==1
    new=dict(old); new[PLUGIN]=b''.join(replacement)
    assert len(new[PLUGIN])==len(old[PLUGIN])+2
    oldrows=list(records(old[PLUGIN])); newrows=list(records(new[PLUGIN]))
    assert len(oldrows)==len(newrows)
    delta=[(o,n) for o,n in zip(oldrows,newrows) if o!=n]
    assert len(delta)==1
    o,n=delta[0];assert o[0]==n[0]==b'INFO' and o[2:]==n[2:]
    changes_fields=[(x,y) for x,y in zip(fields(o[1]),fields(n[1])) if x!=y]
    assert len(changes_fields)==1 and changes_fields[0][0][0]==changes_fields[0][1][0]==b'NAME'
    assert changes_fields[0][1][1].replace(b'@',b'',1).replace(b'#',b'',1)==changes_fields[0][0][1]
    readme=old['README_KO.md'].decode('utf-8')
    readme=readme.replace('한국어판 kr1.6','한국어판 kr1.7',1).replace('본편 Windows KR13.2.9와 함께 사용하는 OpenMW 전용 파일입니다.','본편 Windows KR14(0.52.0) 또는 KR13.2.9(0.51.0)와 함께 사용하는 OpenMW 전용 파일입니다.',1)
    readme=readme.replace('PFP가 덮어쓰는 인사말의 토픽 연결을 보완했습니다.', '이슈 #79: 사빌레 이메인의 첫 인사말에서 특별한 것 토픽 연결 표시를 복구했습니다.\r\n기존 kr1.6의 수정도 포함합니다. 실제 게임 플레이는 미검증입니다.\r\n\r\nPFP가 덮어쓰는 인사말의 토픽 연결을 보완했습니다.',1)
    new['README_KO.md']=readme.encode('utf-8')
    new['KR1.7-CHANGES.txt']=('5.0.7-kr1.7 — issue #79\n사빌레 이메인 Greeting 5 INFO 899813931117748491: 특별한 것 토픽 명시 연결 복구.\nINFO NAME 필드 한 건만 수정. 나머지 레코드, 퀘스트 조건, 스크립트, TOP/MRK/DSP 유지.\n실제 게임 플레이는 미검증입니다. 기존 세이브를 백업하고 업데이트 후 다시 대화하세요.\n').encode()
    manifest.update(source_archive='PFP_5.0.7-kr1.6_OpenMW-KR13.2.9.zip',version='5.0.7-kr1.7',openmw_kr='KR14 / KR13.2.9',issue79_followup=True)
    manifest['files']={k:sha(v) for k,v in new.items() if k!='INSTALL-MANIFEST.json'}
    new['INSTALL-MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
    dest=a.out/ARCHIVE
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for info in infos:z.writestr(info,new[info.filename])
        extra=zipfile.ZipInfo('KR1.7-CHANGES.txt',(2026,12,29,0,0,0));extra.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(extra,new[extra.filename])
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==new
    core=Data();core.package(a.core); before=Data();before.package(a.core);before.package(a.pfp,True)
    after=Data();after.package(a.core);after.package(dest,True)
    runner=str(a.runner.resolve())
    c=core.discover(runner);b=before.discover(runner);r=after.discover(runner)
    assert TOPIC in c[KEY] and TOPIC not in b[KEY] and TOPIC in r[KEY]
    assert b.keys()==r.keys()
    assert [k for k in b if b[k]!=r[k]]==[KEY]
    assert r[KEY]-b[KEY]=={TOPIC} and not b[KEY]-r[KEY]
    assert after.infos[('something special','17711726492724879')].journal==before.infos[('something special','17711726492724879')].journal
    print('PFP_RECORD_DIFF=1 NAME only; topic restored, no lost discoveries; compared',len(b),'INFO rows')
    digest=sha(dest.read_bytes())
    (a.out/(ARCHIVE+'.sha256')).write_text(digest+'  '+ARCHIVE+'\n')
    (a.out/'NEXUS-PUBLICATION-PLAN.json').write_text(json.dumps({'managed':True,'mod_id':60826,'version':'5.0.7-kr1.7','asset':ARCHIVE,'sha256':digest},indent=2)+'\n')
    print('PFP_KR17',dest.stat().st_size,digest)
if __name__=='__main__':main()
