"""Local checks for the source ledger and timeline. Requires ffprobe."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from plan import read_plan, inventory

ART = Path(__file__).resolve().parents[1]/'assets'/'example'


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.testfile=Path(self.tmp.name)/'test.json'
        self.case=json.loads((ART/'card.json').read_text(encoding='utf8'))
        for part in ['cover','letter','closing']:
            self.case[part]['media']=str(ART/self.case[part]['media'])
        for pg in self.case['pages']:
            pg['media']=[str(ART/(f if isinstance(f,str) else f['path'])) for f in pg['media']]

    def load(self):
        self.testfile.write_text(json.dumps(self.case),encoding='utf8')
        return read_plan(self.testfile)

    def test_known_duration(self):
        self.assertEqual(self.load()['total'],480)
        self.assertTrue(all(m.get('duration') is None for m in inventory(ART)))

    def test_inexact(self):
        self.case['pages'][0]['lines'][-1]=self.case['pages'][0]['lines'][-1].rstrip('。')+'！'
        with self.assertRaisesRegex(ValueError,'连续原文'):
            self.load()

    def test_title_and_unverified_body(self):
        for key,value in [('kind','title'),('checked',False)]:
            old=self.case['sources'][0][key]
            self.case['sources'][0][key]=value
            with self.assertRaisesRegex(ValueError,'人工核对'):
                self.load()
            self.case['sources'][0][key]=old

    def test_strict_limit(self):
        self.case['limit']=20
        with self.assertRaisesRegex(ValueError,'短于'):
            self.load()

    def test_year(self):
        self.case['annual']=True
        self.case['pages']=[dict(deepcopy(self.case['pages'][0]),month=i) for i in range(1,13)]
        self.assertEqual(len(self.load()['pages']),12)
        self.case['pages'].pop(2)
        with self.assertRaisesRegex(ValueError,'缺月份'):
            self.load()

    def test_role_boundary(self):
        self.case['pages'][0].update(lines=['一段赠言'],role='sender',source=None)
        with self.assertRaisesRegex(ValueError,'原文模式'):
            self.load()
        personal=read_plan(ART/'partner.json')
        self.assertTrue(all(not p['quote'] for p in personal['pages']))
        self.case['pages'][0].update(lines=[],role='silent')
        self.case['require_quotes']=True
        with self.assertRaisesRegex(ValueError,'补齐'):
            self.load()


if __name__=='__main__':
    unittest.main()
