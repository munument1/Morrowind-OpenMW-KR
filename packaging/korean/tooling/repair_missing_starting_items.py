"""Restore two missing item names using the user's original Morrowind master."""
import argparse
import hashlib
import struct
import zipfile
from pathlib import Path

ZIP_SHA = '7ed63bac9031f48f3c8bef9d01d7a5659294dc420115efc7f69f44e29fd1c895'
MASTER_SHA = '5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647'
MEMBER = 'payload/mods/Morrowind_Korean_ReTranslation/Morrowind_Korean_ReTranslation.esp'
ITEMS = {(b'WEAP', b'chitin shortsword'): ('Chitin Shortsword', '키틴 소검'),
         (b'CLOT', b'common_shoes_01'): ('Common Shoes', '평범한 신발')}


def records(raw):
    pos = 0
    while pos < len(raw):
        if pos + 16 > len(raw):
            raise ValueError('Truncated record')
        size = struct.unpack_from('<I', raw, pos + 4)[0]
        end = pos + 16 + size
        if end > len(raw):
            raise ValueError('Truncated record body')
        yield raw[pos:end]
        pos = end


def fields(record):
    pos = 16
    while pos < len(record):
        if pos + 8 > len(record):
            raise ValueError('Truncated field')
        tag, size = struct.unpack_from('<4sI', record, pos)
        end = pos + 8 + size
        if end > len(record):
            raise ValueError('Truncated field body')
        yield tag, record[pos + 8:end]
        pos = end


def patch(esp, master):
    existing = set()
    for record in records(esp):
        if record[:4] in (b'WEAP', b'CLOT'):
            existing.add((record[:4], dict(fields(record)).get(b'NAME', b'').rstrip(b'\0').lower()))
    if existing & ITEMS.keys():
        raise ValueError('Item already overridden by translation ESP')
    found = {}
    for record in records(master):
        if record[:4] not in (b'WEAP', b'CLOT'):
            continue
        fs = list(fields(record))
        ident = dict(fs).get(b'NAME', b'').rstrip(b'\0').lower()
        key = (record[:4], ident)
        if key not in ITEMS:
            continue
        if key in found or sum(t == b'FNAM' for t, _ in fs) != 1:
            raise ValueError('Ambiguous source item')
        english, korean = ITEMS[key]
        name = dict(fs)[b'FNAM']
        if name.rstrip(b'\0') != english.encode('ascii'):
            raise ValueError('Unexpected original item name')
        replacement = korean.encode('utf-8') + (b'\0' if name.endswith(b'\0') else b'')
        body = b''.join(t + struct.pack('<I', len(replacement if t == b'FNAM' else value))
                        + (replacement if t == b'FNAM' else value) for t, value in fs)
        found[key] = record[:4] + struct.pack('<I', len(body)) + record[8:16] + body
    if found.keys() != ITEMS.keys():
        raise ValueError('Source item missing')
    parts = list(records(esp))
    if parts[0][:4] != b'TES3':
        raise ValueError('Missing TES3 header')
    head = bytearray(parts[0])
    hedr = next((v for t, v in fields(head) if t == b'HEDR'), None)
    if hedr is None or len(hedr) != 300 or head[16:20] != b'HEDR':
        raise ValueError('Unexpected TES3 header')
    count = struct.unpack_from('<I', head, 24 + 296)[0]
    if count != len(parts) - 1:
        raise ValueError('Unexpected record count')
    struct.pack_into('<I', head, 24 + 296, count + len(found))
    return bytes(head) + b''.join(parts[1:]) + b''.join(found[k] for k in ITEMS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', type=Path)
    ap.add_argument('master', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != ZIP_SHA:
        raise ValueError('Unexpected release ZIP')
    master = args.master.read_bytes()
    if hashlib.sha256(master).hexdigest() != MASTER_SHA:
        raise ValueError('Unexpected Morrowind master')
    with zipfile.ZipFile(args.source) as src, zipfile.ZipFile(args.output, 'x') as dst:
        updated = patch(src.read(MEMBER), master)
        for info in src.infolist():
            data = updated if info.filename == MEMBER else src.read(info)
            if info.filename in ('install-korean.ps1', 'README-KOREAN.txt'):
                if b'KR13.2.2' not in data:
                    raise ValueError('Expected version marker missing')
                data = data.replace(b'KR13.2.2', b'KR13.2.3').replace(b'kr13.2.2', b'kr13.2.3')
            dst.writestr(info, data)
        dst.writestr('KR13.2.3-CHANGES-KO.txt',
                     'KR13.2.3: 키틴 소검과 평범한 신발의 한국어 이름을 복구했습니다.\r\n'
                     'KR13.2.2 블러드문 수정과 PFP 5.0.7-kr1.4 호환을 유지합니다.\r\n'.encode('utf-8-sig'))
    with zipfile.ZipFile(args.output) as result:
        if result.testzip() or result.read(MEMBER) != updated:
            raise ValueError('Output ZIP verification failed')
    print('Created', args.output)


if __name__ == '__main__':
    main()
