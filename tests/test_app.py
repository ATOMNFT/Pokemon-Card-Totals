import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app

class Counts(unittest.TestCase):
    def setUp(self):
        patcher = patch('app.newest_set', return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_unique_ids(self):
        with patch('app.urlopen', return_value=io.BytesIO(b'[{"id":"a"},{"id":"a"},{"id":"b"}]')):
            self.assertEqual(app.count_cards('ja'), 2)
    def test_invalid_list(self):
        for content in (b'[]', b'{}', b'[{"name":"bad"}]'):
            with patch('app.urlopen', return_value=io.BytesIO(content)):
                with self.assertRaises(ValueError): app.count_cards('en')
    def test_partial_failure_keeps_cached_total_and_timestamp(self):
        with tempfile.TemporaryDirectory() as folder, patch('app.CACHE', Path(folder)/'totals.json'):
            app.CACHE.write_text(json.dumps({'languages':{'ja':{'total':23,'updated_at':'old'}}}))
            def fetch(lang):
                if lang=='ja': raise OSError('offline')
                return 45
            with patch('app.count_cards', side_effect=fetch): result=app.refresh()
            self.assertEqual(result['languages']['en']['total'],45)
            self.assertEqual(result['languages']['ja']['total'],23)
            self.assertEqual(result['languages']['ja']['updated_at'],'old')
            self.assertTrue(result['languages']['ja']['error'])
            self.assertEqual(app.read_cache(),result)
            with patch('app.count_cards', return_value=50): result=app.refresh()
            self.assertIsNone(result['languages']['ja']['error'])

if __name__=='__main__': unittest.main()

class Changes(unittest.TestCase):
    def setUp(self):
        patcher = patch('app.newest_set', return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_delta_baselines_and_failures(self):
        with tempfile.TemporaryDirectory() as folder, patch('app.CACHE', Path(folder)/'totals.json'):
            with patch('app.count_cards', return_value=100): result=app.refresh()
            self.assertIsNone(result['languages']['en']['delta'])
            with patch('app.count_cards', return_value=124): result=app.refresh()
            self.assertEqual(result['languages']['en']['delta'],24)
            with patch('app.count_cards', side_effect=OSError()): app.refresh()
            with patch('app.count_cards', return_value=130): result=app.refresh()
            self.assertEqual(result['languages']['en']['delta'],6)
            with patch('app.count_cards', return_value=120): result=app.refresh()
            self.assertEqual(result['languages']['en']['delta'],-10)
            with patch('app.count_cards', return_value=120): result=app.refresh()
            self.assertEqual(result['languages']['en']['delta'],0)

class NewestSet(unittest.TestCase):
    def test_future_missing_date_and_fallback(self):
        responses = [[{'id':'future'},{'id':'bad'},{'id':'M6+'}],
                     {'releaseDate':'2999-01-01','name':'Future'},
                     {'name':'Undated'},
                     {'releaseDate':'2020-01-01','name':'Released','serie':{'id':'M'}}]
        with patch('app.fetch_set_json', side_effect=responses) as fetch:
            result=app.newest_set('ja')
        self.assertEqual(result['code'],'M6+')
        self.assertEqual(result['code_source'],'set_id')
        self.assertEqual(fetch.call_args.args[1],'sets/M6%2B')
    def test_official_abbreviation_and_pocket_exclusion(self):
        responses=[[{'id':'pocket'},{'id':'me06'}],
                   {'releaseDate':'2020-01-02','name':'Pocket','serie':{'id':'tcgp'}},
                   {'releaseDate':'2020-01-01','name':'Expansion','abbreviation':{'official':'DLR'}}]
        with patch('app.fetch_set_json', side_effect=responses):result=app.newest_set('en')
        self.assertEqual(result['code'],'DLR')
        self.assertEqual(result['code_source'],'official')
    def test_set_failure_preserves_badge_and_updates_count(self):
        with tempfile.TemporaryDirectory() as folder, patch('app.CACHE',Path(folder)/'totals.json'):
            app.CACHE.write_text(json.dumps({'languages':{'en':{'total':10,'latest_set':{'code':'OLD'}}}}))
            with patch('app.count_cards',return_value=15),patch('app.newest_set',side_effect=OSError()):result=app.refresh()
            self.assertEqual(result['languages']['en']['total'],15)
            self.assertEqual(result['languages']['en']['latest_set']['code'],'OLD')
            self.assertTrue(result['languages']['en']['set_error'])
