"""Check data integrity and failure behavior of the scheduled calendar refresh."""
from copy import deepcopy
from datetime import date, timedelta
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import xml.etree.ElementTree as ET

import contribution_fish as fish


def calendar():
    days = []
    start = date(2025, 12, 7)
    for i in range(368):
        d = start + timedelta(days=i)
        days.append({'date': d.isoformat(), 'weekday': (d.weekday() + 1) % 7,
                     'contributionCount': i % 5, 'contributionLevel': fish.LEVELS[i % 5]})
    return {'data': {'user': {'contributionsCollection': {'contributionCalendar': {
        'weeks': [{'contributionDays': days[i:i+7]} for i in range(0, len(days), 7)]}}}}}


class CalendarTests(unittest.TestCase):
    def test_padded_year_preserves_every_day_and_count(self):
        weeks, days = fish.validate(calendar())
        for dark in (True, False):
            root = ET.fromstring(fish.render(weeks, days, dark))
            titles = root.findall('.//{*}rect/{*}title')
            self.assertEqual(len(titles), len(days))
            self.assertEqual(titles[-1].text, f'{days[-1]["date"]}: {days[-1]["contributionCount"]} contributions')
            self.assertIn(str(sum(d['contributionCount'] for d in days)), root.find('{*}desc').text)

    def test_rejects_corrupted_days(self):
        for key, value in [('date', '2025-12-09'), ('weekday', 5),
                           ('contributionCount', -1), ('contributionLevel', 'FAKE')]:
            with self.subTest(key=key):
                payload = deepcopy(calendar())
                payload['data']['user']['contributionsCollection']['contributionCalendar']['weeks'][0]['contributionDays'][0][key] = value
                with self.assertRaises(ValueError):
                    fish.validate(payload)

    def test_api_failure_keeps_existing_images(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'assets').mkdir()
            targets = [root / 'assets' / f'contributions-{theme}.svg' for theme in ('light', 'dark')]
            for target in targets:
                target.write_text('previous image')
            with patch.object(fish, 'ROOT', root), patch.object(fish, 'fetch', return_value={'errors': [{}]}), patch('sys.argv', ['contribution_fish.py']):
                with self.assertRaises(ValueError):
                    fish.main()
            self.assertTrue(all(p.read_text() == 'previous image' for p in targets))


if __name__ == '__main__':
    unittest.main()
