import csv
import unittest
from build import ROOT, OUT, process, month_index
from update import extend


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


class Tests(unittest.TestCase):
    def test_return_and_history(self):
        snapshots = iter([('2022-05', {'a'}), ('2022-06', {'old', '@x/a', '@y/a'}),
                          ('2022-07', {'a','old','c'})])
        first, second = process(snapshots, {'old', 'a'})
        self.assertEqual(first[4:9], [2, 2, 0, 1, 1])
        self.assertEqual(second[4:9], [1, 0, 1, 1, 2])

    def test_missing_boundary(self):
        rows = process(iter([('2025-05', set()), ('2025-07', {'x'}), ('2025-08', {'x'})]), set())
        gap, after = rows
        self.assertEqual(gap[-1], 'missing_boundary')
        self.assertEqual(after[4], 0)

    def test_update(self):
        pins = [dict(boundary='2026-12',published_utc='2026-12-01'),
                dict(boundary='2026-12-27',published_utc='2026-12-27')]
        times = {'2.0.1':'2027-01-01','2.0.2':'2027-01-03'}
        result = extend(pins, {'time':times, 'versions':{v:{'dist':{'integrity':'test'}} for v in times}})
        self.assertEqual([r['boundary'] for r in result], ['2026-12','2027-01','2027-01-03'])

    def test_coverage(self):
        rows = read(OUT/'new_packages_monthly.csv')
        self.assertEqual(rows[0]['month'], '2010-11')
        self.assertEqual(rows[0]['new_packages'], '4')
        for i, row in enumerate(rows):
            self.assertEqual(month_index(row['month']), month_index('2010-11') + i)
            if row['new_packages']:
                self.assertEqual(int(row['new_packages']), int(row['scoped']) + int(row['unscoped']))
            else:
                self.assertEqual(row['status'], 'missing_boundary')
        self.assertEqual([r['month'] for r in rows if not r['new_packages'] and r['month'] < '2026-12'],
                         ['2025-05','2025-06'])

    def test_reconciliation(self):
        manifest = read(ROOT/'snapshots.csv')
        intervals = read(OUT/'intervals.csv')
        monthly = {r['month']:r for r in read(OUT/'new_packages_monthly.csv')}
        self.assertEqual(len(intervals), len(manifest)-1)
        for i, r in enumerate(intervals):
            self.assertEqual([r['start'],r['end']], [m['boundary'] for m in manifest[i:i+2]])
            if i:
                self.assertEqual(r['opening'], intervals[i-1]['closing'])
            self.assertEqual(int(r['closing']) - int(r['opening']),
                             int(r['new_packages']) + int(r['returning']) - int(r['disappeared']))
            if r['status'] != 'missing_boundary':
                for k in ('new_packages','scoped','unscoped','status'):
                    self.assertEqual(r[k], monthly[r['start']][k])


if __name__ == '__main__':
    unittest.main()
