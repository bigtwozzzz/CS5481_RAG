"""Mixed correct/incorrect facts keep fact-level citation accounting."""
import csv
import tempfile
import unittest
from pathlib import Path
from scripts.m6_evaluation.check_answer_scores import check_row, load_gold
from scripts.m6_evaluation.summarize_run import summarize_scores

class FactErrorCitationTests(unittest.TestCase):
    def row(self):
        root = Path(__file__).resolve().parents[1]
        with (root / 'data/evaluation/answer_score_sheet.csv').open() as f:
            row = next(r for r in csv.DictReader(f) if r['id'] == 'm5_dev_013')
        row.update(case_role='scored', run_id='regression/G1', protocol='G1',
            system_status='ANSWERED', system_failure='NO', explicit_refusal='NO',
            invented_missing_slot='NO', mixed_unanswerable_slot='NO',
            fact_marks='m5_dev_013_f1=CONTRADICTED;m5_dev_013_f2=PRESENT',
            citation_support='FULL', fact_citation_marks='m5_dev_013_f2=CITED',
            irrelevant_fact_count='0', primary_label='FACTUAL_ERROR', partial_reason='',
            refusal_label='NOT_APPLICABLE', reviewer='test', disputed='NO')
        return row

    def test_error_with_cited_remaining_fact_is_valid_and_counted(self):
        row = self.row()
        self.assertEqual(check_row(row, load_gold(), 2)[2], 'FACTUAL_ERROR')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scores.csv'
            with path.open('w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader(); w.writerow(row)
            s = summarize_scores(path)
        self.assertEqual(s['fact_coverage_excluding_error']['text'], '1/2')
        self.assertEqual(s['fact_contradiction_excluding_error']['text'], '1/2')
        self.assertEqual(s['citation_coverage_excluding_error']['text'], '1/1')

    def test_full_still_rejects_uncited_present_fact(self):
        row = self.row(); row['fact_citation_marks'] = 'm5_dev_013_f2=UNCITED'
        self.assertIsInstance(check_row(row, load_gold(), 2)[2], list)
