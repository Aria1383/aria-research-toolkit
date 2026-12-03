"""Check import arithmetic, rejection behavior, privacy, and CLI transactions."""
import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from import_angles import import_angle_rows
from researchkit import analyze_angles, read_csv

ROOT = Path(__file__).resolve().parent


class ImportTests(unittest.TestCase):
    def parse(self, data, **kwargs):
        options = dict(time_column="t", angle_column="a", time_unit="s", angle_unit="deg")
        options.update(kwargs)
        return import_angle_rows(io.StringIO(data), **options)

    def test_ms_radians_known_arithmetic_and_unselected_fields(self):
        rows, ignored = self.parse("note,a,t\nPRIVATE,3.141592653589793,0\nPRIVATE,1.5707963267948966,500\nPRIVATE,3.141592653589793,2000\n", time_unit="ms", angle_unit="rad")
        self.assertEqual(rows, [{"time_s": 0, "angle_deg": 180}, {"time_s": .5, "angle_deg": 90}, {"time_s": 2, "angle_deg": 180}])
        self.assertEqual(ignored, 1)
        result = analyze_angles([r['time_s'] for r in rows], [r['angle_deg'] for r in rows])
        self.assertEqual(result['peak_absolute_velocity_deg_s'], 180)
        self.assertEqual(result['signed_velocity_range_deg_s'], 240)

    def test_supported_delimiters_bom_and_quoted_headers(self):
        for delimiter in (',', ';', '\t'):
            b=io.StringIO(newline='');w=csv.writer(b, delimiter=delimiter)
            w.writerows([['\ufefft', 'angle, value', 'ignored'], [0, 180, ''], [1, 90, '']])
            rows, ignored=self.parse(b.getvalue(), angle_column='angle, value', delimiter=delimiter)
            self.assertEqual(rows[1]['angle_deg'], 90);self.assertEqual(ignored, 1)

    def test_microseconds_conversion(self):
        rows,_=self.parse('t,a\n1000000,90\n1500000,120\n',time_unit='us')
        self.assertEqual([r['time_s'] for r in rows], [1,1.5])

    def test_invalid_headers_and_mapping(self):
        for data in ('t,a,a\n0,1,2\n1,2,3','t,,a\n0,x,90\n1,x,90','wrong,a\n0,90\n1,90',''):
            with self.subTest(data=data), self.assertRaises(ValueError):self.parse(data)
        for kw in ({'angle_column':'t'}, {'angle_unit':'guess'}, {'time_unit':'frames'}, {'delimiter':'|'}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):self.parse('t,a\n0,90\n1,90',**kw)

    def test_rows_never_silently_dropped_or_sorted(self):
        for data in ('t,a\n0,90\n\n1,90','t,a\n0,90\n1,','t,a\n0,90\n1,90,x','t,a\n0,90','t,a\n1,90\n0,90','t,a\n0,90\n0,90','t,a\n0,90\n1,"unterminated'):
            with self.subTest(data=data), self.assertRaises(ValueError):self.parse(data)

    def test_invalid_selected_values_do_not_leak_contents(self):
        for role in ('time','angle'):
            for value in ('PRIVATE_VALUE', 'NaN', 'inf', '-inf', ''):
                data=f't,a\n0,90\n{value if role=="time" else 1},{value if role=="angle" else 90}\n'
                with self.subTest(role=role,value=value),self.assertRaises(ValueError) as e:self.parse(data)
                self.assertNotIn('PRIVATE_VALUE',str(e.exception))

    def test_reject_angle_convention_and_overflow(self):
        for data,kw in [('t,a\n0,-1\n1,90',{}),('t,a\n0,181\n1,90',{}),('t,a\n0,1e308\n1,1',{'angle_unit':'rad'}),('t,a\n-1e308,0\n1e308,90',{})]:
            with self.subTest(data=data),self.assertRaises(ValueError):self.parse(data,**kw)

    def run_cli(self, *args):
        return subprocess.run([sys.executable,str(ROOT/'import_angles.py'),str(ROOT/'synthetic_export.csv'),'--time-column','Elapsed_ms','--angle-column','Elbow_rad','--time-unit','ms','--angle-unit','rad',*map(str,args)],capture_output=True,text=True)

    def test_complete_cli_export_report_and_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            out,report=Path(d)/'angles.csv',Path(d)/'report.html'
            p=self.run_cli('--output-csv',out,'--html-report',report,'--synthetic')
            self.assertEqual(p.returncode,0,p.stderr)
            result=json.loads(p.stdout);self.assertEqual(result['import']['discarded_column_count'],2)
            with out.open(newline='') as stream:rows=read_csv(stream,'angles')
            self.assertEqual(len(rows),3)
            for token in ('Unused_note','invented A','Elapsed_ms'):
                self.assertNotIn(token,out.read_text()+report.read_text(encoding='utf-8')+p.stdout)
            self.assertIn('Synthetic demonstration',report.read_text(encoding='utf-8'))

    def test_existing_report_rolls_back_only_new_csv(self):
        with tempfile.TemporaryDirectory() as d:
            out,report=Path(d)/'angles.csv',Path(d)/'report.html';report.write_text('KEEP')
            p=self.run_cli('--output-csv',out,'--html-report',report)
            self.assertNotEqual(p.returncode,0);self.assertFalse(out.exists());self.assertEqual(report.read_text(),'KEEP')

    def test_existing_csv_and_same_output_are_protected(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'angles.csv';out.write_text('KEEP')
            p=self.run_cli('--output-csv',out);self.assertNotEqual(p.returncode,0);self.assertEqual(out.read_text(),'KEEP')
            new=Path(d)/'new.csv';p=self.run_cli('--output-csv',new,'--html-report',new)
            self.assertNotEqual(p.returncode,0);self.assertFalse(new.exists())

    def test_check_only_does_not_write_and_rejects_output_options(self):
        p=self.run_cli('--check-only');self.assertEqual(p.returncode,0,p.stderr)
        self.assertTrue(json.loads(p.stdout)['import']['check_only'])
        self.assertNotEqual(self.run_cli().returncode,0)
        self.assertNotEqual(self.run_cli('--check-only','--output-csv','unused.csv').returncode,0)


if __name__ == '__main__':unittest.main()
