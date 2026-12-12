# Issue #74: PFP 5.0.7-kr1.5 topic link repair

Issue #74 reports that the topic `드웨머 애니먼큘라이` ("Dwemer Animunculi") is
missing in KR13.2.3. The core translation is intact: the Korean DIAL keeps all
nine INFOs, the English DIAL is deleted, and the book title, `.top` alias and
native discovery all agree on `드웨머 애니먼큘라이`.

The gap comes from Patch for Purists 5.0.7-kr1.4. Its Greeting 5 INFO
`112031566131150043856` (Edwinna Elbert, after the player gives her the book)
survives the tested load order and reads `"드웨머 애니먼큘리의 비밀"`. The
native `KeywordSearch` does not match `애니먼큘리` to the topic, so the topic is
never learned from that greeting. The reporter quoted this exact spelling.

An audit of all 531 surviving non-journal PFP INFOs against their closest core
INFO found nine more greetings where the PFP wording dropped a core topic link
(lost explicit markup or a different term). kr1.5 restores the core term or
markup in exactly these ten INFO.NAME fields:

| INFO | Speaker | Restored topic | Edit |
| --- | --- | --- | --- |
| 112031566131150043856 | Edwinna Elbert | 드웨머 애니먼큘라이 | 애니먼큘리 → 애니먼큘라이 |
| 719213862036229886 | Listien Bierles | 전부 내 잘못 | restore `@전부 제 잘못이에요.#` |
| 2930717461225830735 | Taros Dral | 민감한 사안 | restore `@민감한#` |
| 30596207802665423297 | Taros Dral | 민감한 사안 | 조심스럽게 처리해야 할 일 → 처리해야 할 `@민감한#` 일 |
| 3172196521357826842 | Rararyn Radarys | 잠든 자들 | restore `@잠든 자들#` |
| 16888146352304711255 | Rararyn Radarys | 제6가문 | 여섯 번째 가문 → 제6가문 |
| 3159687041617427450 | Irarak | 이라라크 경 | 흡혈귀/이라락 → 뱀파이어/이라라크 (core terms) |
| 2008568602009526389 | (vampire greeting) | 뱀파이어 | 흡혈귀 → 뱀파이어 |
| 1475766503070330006 | Korst Wind-Eye | 감염되었다 | restore `@감염된#` |
| 2841823885169347183 | chargen captain | 배경 | 제 사정은 → 제 `@이력은#` |

The other twelve differences were left alone: they were generic or false
positive core matches (for example `말` matching the horses topic), or the
speaker does not know the topic.

`repair_pfp_topic_links_kr15.py` pins the published kr1.4 ZIP
(`ddd15063…5567`) and ESM (`ab7b8b15…333de`), edits only the planned fields
in `translations/openmw-kr/pfp/kr1.5.json` and reads every other subrecord
back byte for byte (91,490 unchanged). The output is a full-ESM overwrite ZIP
with the unchanged TOP/MRK/DSP sidecars, an updated manifest and
`KR1.5-CHANGES.txt`. No commercial master or original mod art is included.

- Output ESM SHA-256: `924434c25c3fb1c6fc0f033c727ae19f8f65b7eb9422d7e1be852cb48dd80ccf`
- Output ZIP SHA-256: `4bb8855f857308cbc04255b1fe99ba9d4f332912dc9930a3f99bfa4b10b94d4d`
  (input file named `PFP_5.0.7-kr1.4_OpenMW-KR13.2.2.zip`; the build is reproducible)

Verification: ZIP CRC and manifest hashes; native discovery with the real
KR13.2.3 `KeywordSearch` and core plus PFP sidecars finds the restored topic
in all ten texts and adds no other topic. In-game rendering has not been
verified, and no Nexus file or GitHub release was changed.
