"""Offline checks for the manual Windows and PFP Nexus workflow and its pinned targets."""
from pathlib import Path
import json
import re
import unittest
from unittest.mock import patch
import os
import tempfile

import publish_issue71_nexus as nexus

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[3]
ACTION = 'Nexus-Mods/upload-action@c96019556046053aa26044b44396cd38929daf23'


@unittest.skipIf(yaml is None, 'PyYAML required for workflow validation')
class NexusKR13WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / '.github/workflows/publish-kr13-nexus.yml').read_text(encoding='utf-8')
        cls.yml = yaml.safe_load(cls.source)
        cls.events = cls.yml.get('on', cls.yml.get(True))
        cls.job = cls.yml['jobs']['publish']
        cls.matrix = cls.job['strategy']['matrix']['include']
        cls.steps = cls.job['steps']
        cls.pins = json.loads(nexus.PINS.read_text(encoding='utf-8'))['files']

    def step(self, prefix):
        return next(s for s in self.steps if s.get('name', '').startswith(prefix))

    def test_manual_only_and_read_only_permissions(self):
        self.assertEqual(set(self.events), {'workflow_dispatch'})
        self.assertIs(self.events['workflow_dispatch']['inputs']['dry_run']['default'], True)
        self.assertEqual(self.yml['permissions'], {'contents': 'read'})
        self.assertEqual(self.yml['concurrency'], {'group': 'nexus-publish', 'cancel-in-progress': False})
        self.assertEqual(list(self.yml['jobs']), ['publish'])
        self.assertIs(self.steps[0]['with']['persist-credentials'], False)

    def test_pinned_targets_exclude_android(self):
        expected = {(60496, '8110335'), (60844, '8296179'), (60845, '8296167'),
                    (60846, '8296161'), (60847, '8296155'), (60805, '8296377'),
                    (60805, '8257641'), (60826, '8280147')}
        self.assertEqual(nexus.TARGETS, expected)
        self.assertEqual({(r['mod_id'], r['group']) for r in self.pins}, expected)
        self.assertNotIn(nexus.ANDROID_GROUP, {r['group'] for r in self.pins})
        self.assertTrue(all(r['uid'] == str((100 << 32) + r['mod_id']) for r in self.pins))

    def test_matrix_rows_are_pinned_owned_targets(self):
        self.assertEqual(len(self.matrix), 2)
        self.assertEqual({(int(row['mod']), str(row['group'])) for row in self.matrix},
                         {(60496, '8110335'), (60826, '8280147')})
        for row in self.matrix:
            self.assertIn((int(row['mod']), str(row['group'])), nexus.TARGETS)
            self.assertNotEqual(str(row['group']), nexus.ANDROID_GROUP)
            self.assertEqual(row['uid'], str((100 << 32) + int(row['mod'])))
            self.assertRegex(row['sha256'], r'^[0-9a-f]{64}$')
            self.assertGreater(int(row['bytes']), 0)
            self.assertTrue(row['asset'].endswith('.zip'))
            self.assertIn(row['version'], row['asset'])

    def test_download_checks_hash_size_and_zip(self):
        run = self.step('Download and verify')['run']
        self.assertIn('gh release download', run)
        self.assertIn('sha256sum --check', run)
        self.assertIn('stat -c %s', run)
        self.assertIn('python3 -m zipfile --test', run)
        self.assertIn('NEXUS-PUBLICATION-PLAN.json', run)
        self.assertIn('row not in plan', self.step('Verify existing')['run'])

    def test_upload_only_after_gate_and_not_on_dry_run(self):
        uploads = [s for s in self.steps if s.get('uses', '').startswith('Nexus-Mods/')]
        self.assertEqual(len(uploads), 1)
        step = uploads[0]
        self.assertEqual(step['uses'], ACTION)
        self.assertEqual(step['if'], "${{ !inputs.dry_run && steps.gate.outputs.upload == 'true' }}")
        self.assertEqual(step['with']['file_id'], '${{ matrix.group }}')
        self.assertEqual(step['with']['version'], '${{ matrix.version }}')
        self.assertEqual(step['with']['api_key'], '${{ secrets.NEXUSMODS_API_KEY }}')
        gate = next(s for s in self.steps if s.get('id') == 'gate')
        self.assertIn('existing = target(row)', gate['run'])
        self.assertIn('readback(row)', gate['run'])
        self.assertLess(self.steps.index(gate), self.steps.index(step))
        confirm = self.step('Confirm uploaded')
        self.assertEqual(confirm['if'], '${{ !inputs.dry_run }}')
        self.assertIn('readback(row)', confirm['run'])

    def test_rebirth_main_and_optional_flags_are_independent(self):
        for group, category, primary in (('8257641', 'main', 'true'), ('8296377', 'optional', 'false')):
            row = next(r for r in self.pins if r['group'] == group)
            with tempfile.TemporaryDirectory() as folder:
                out = Path(folder) / 'outputs'
                with patch.object(nexus, 'check_archive', return_value=row), \
                     patch.object(nexus, 'target', return_value=[]), \
                     patch.dict(os.environ, {'GITHUB_OUTPUT': str(out)}):
                    nexus.run('gate', Path(folder), row['asset'])
                values = dict(line.split('=', 1) for line in out.read_text().splitlines())
                self.assertEqual(values['group'], group)
                self.assertEqual(values['category'], category)
                self.assertEqual(values['primary'], primary)

    def test_all_embedded_python_compiles(self):
        programs = []
        for job in self.yml['jobs'].values():
            for step in job.get('steps', []):
                programs += re.findall(r"(?ms)^python3 - <<'PY'\n(.*?)^PY$", step.get('run', ''))
        self.assertEqual(len(programs), 2)
        for program in programs:
            compile(program, '<workflow Python>', 'exec')


if __name__ == '__main__':
    unittest.main()
