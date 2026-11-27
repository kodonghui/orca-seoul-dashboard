"""Validate the state-row format required by the NEXUS screen drawer."""
import re
import unittest
from pathlib import Path


class ScreenStatesTests(unittest.TestCase):
    def test_state_rows_have_one_id_and_three_cells(self):
        for path in sorted(Path('docs/08-screens').glob('SCR-*.md')):
            lines = path.read_text().splitlines()
            start = next(i for i, line in enumerate(lines) if re.match(r'\| SCR-\d+#', line))
            for line in lines[start:]:
                if not line.startswith('|'):
                    break
                cells = line.strip().strip('|').split('|')
                self.assertEqual(len(cells), 3, (path, line))
                self.assertRegex(cells[0].strip(), r'^SCR-\d+#[a-z][a-z0-9_-]{0,30}$', (path, line))
