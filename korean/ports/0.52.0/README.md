# OpenMW 0.52.0 Windows Korean port — candidate only

- Official stable source: OpenMW/openmw commit `6624b6b9355a58d3f6f79a629c9694d904dc1b3c` (tag `openmw-0.52.0`).
- Korean patch baseline: exact 19 patches bundled with Windows KR13.2.9, verified against the release ZIP SHA-256 `4d265820b399a0dcbd2f1d890334b79a610287d039643159c2991990d9bed7a9`. The legacy `korean/patches` directory stays unchanged.
- Adaptations: patch 0005 retains the upstream new `VideoWidget::commitFrame()`; patch 0018 adapts to the 0.52 string-only list callback, storing the original topic ID as widget user data (copy before callback) and retaining display-only Korean captions. The new rendering headers are preserved.
- All 19 patches replay cleanly against fresh 0.52 source, reconstructing the same tree; local native C++ topic parser compiled from that source. Using pinned published KR13.2.9/PFP kr1.6 data, base required routes 43/43 and PFP required routes 45/45 (including script-target checks) passed.
- `l10n-052.json` contains 31 new game UI translations (2 camera / 29 engine) and two changed meaningful settings descriptions. Apply to the existing KR13.2.9 Korean YAML; do not alter the gameplay ESP or sidecars.
- Candidate build is a Windows x64 runtime artifact, not a GitHub or Nexus release. Full Windows build and actual in-game checks remain to be verified. Use only matching 0.52 resources/dependencies.
- Save format 41 is newer than 0.51.0 save format 37; preserve the old install, config and saves. Use isolated config and user-data plus a copied test save. Recheck the Mournhold `effe_tei` → 바덴펠로 이동 path and PFP separately. Do not auto-upgrade a personal profile.
