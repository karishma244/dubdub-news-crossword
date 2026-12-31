"""Check shipped evidence independently of news downloads or model calls."""
from pathlib import Path
import hashlib
import json
import unittest
from news_crossword.creator import CreatorState
from news_crossword.runner import fingerprint,loss
from news_crossword.validation import validate

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless((ROOT/'submission/evaluation.json').exists(),'Generate submission artifacts first')
class ShippedEvidenceTests(unittest.TestCase):
    def test_every_shipped_puzzle_passes_strict_validation(self):
        files=list((ROOT/'submission').glob('final-*.json'))+list((ROOT/'submission/training').glob('*.json'))+list((ROOT/'submission/baseline').glob('*.json'))
        self.assertEqual(len(files),11)
        for path in files:
            with self.subTest(path=path.name): self.assertTrue(validate(json.loads(path.read_text(encoding='utf-8'))))
    def test_learning_chain_and_held_out_freeze(self):
        log=json.loads((ROOT/'submission/improvement_log.json').read_text(encoding='utf-8'))
        report=json.loads((ROOT/'submission/evaluation.json').read_text(encoding='utf-8'))
        self.assertEqual(len(log),5)
        previous=fingerprint(CreatorState().export())
        for i,row in enumerate(log,1):
            self.assertEqual(row['state_before_sha256'],previous)
            checkpoint=json.loads((ROOT/f'submission/checkpoints/round-{i}.json').read_text(encoding='utf-8'))
            self.assertEqual(fingerprint(checkpoint),row['state_after_sha256']); previous=row['state_after_sha256']
        self.assertEqual(previous,report['creator_frozen_sha256'])
        self.assertFalse(set(report['training_dates']) & set(report['final_dates']))
        for i in range(1,4):
            audit=json.loads((ROOT/f'submission/audit/final-{i}.json').read_text(encoding='utf-8'))
            self.assertEqual(audit['creator_state_sha256'],previous)
    def test_metrics_recomputed_from_actual_final_files(self):
        report=json.loads((ROOT/'submission/evaluation.json').read_text(encoding='utf-8'))
        for i,row in enumerate(report['paired_comparison'],1):
            p=json.loads((ROOT/f'submission/final-{i}.json').read_text(encoding='utf-8'))
            scores={x['persona']:x['words_solved'] for x in p['plays']}
            self.assertEqual(scores,row['trained']); self.assertEqual(loss(scores),row['trained_distance'])
    def test_artifact_checksums(self):
        sums=json.loads((ROOT/'submission/SHA256SUMS.json').read_text(encoding='utf-8'))
        for path,expected in sums.items():
            with self.subTest(path=path): self.assertEqual(hashlib.sha256((ROOT/'submission'/path).read_bytes()).hexdigest(),expected)
    def test_robustness_metrics_and_negative_control(self):
        path=ROOT/'submission/robustness_report.json'
        if not path.exists(): self.skipTest('Optional robustness audit is not packaged yet')
        report=json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(report['protocol']['seeds'],[11,42,99])
        self.assertFalse(report['protocol']['fresh_unseen_benchmark'])
        self.assertEqual(len(report['multi_seed']),9)
        for row in report['multi_seed']:
            self.assertAlmostEqual(row['initial_distance'],loss(row['initial']))
            self.assertAlmostEqual(row['trained_distance'],loss(row['trained']))
        hits=sum(5<=value<=6 for row in report['multi_seed'] for value in row['trained'].values())
        self.assertEqual(hits,report['trained_target_hits'])
        self.assertTrue(all(v==0 for r in report['controls'] if r['control']=='no_news_negative_control' for v in r['scores'].values()))

if __name__=='__main__': unittest.main()
