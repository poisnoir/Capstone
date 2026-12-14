"""Standard library regression tests for wiring. Run python3 tools/test_kicad_wire.py."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kicad_sch_helper as K
import kicad_wire as W


def sheet(extra=''):
    return f'''(kicad_sch (lib_symbols)
    (sheet (uuid "s") (property "Sheetname" "S")
      (pin "L" input (at 0 0 0)) (pin "R" output (at 10.16 0 0))
      (pin "B" input (at 5.08 5.08 0)) (pin "T" output (at 5.08 -5.08 0)))
    {extra})'''


TRUNK = ['@S.L', '@S.R']
BRANCH = ['@S.B', {'tap': [5.08, 0]}]


class Wiring(unittest.TestCase):
    def test_branch_and_replay(self):
        plan = {'routes': [TRUNK, BRANCH]}
        out, _ = W.edit(sheet(), plan)
        self.assertEqual(len(K.wires(K.parse(out))), 3)
        self.assertEqual(K.points(K.parse(out), 'junction'), [(5.08, 0)])
        self.assertEqual(W.edit(out, plan)[0], out)
        trunk, _ = W.edit(sheet(), {'routes': [TRUNK]})
        uid = K.wires(K.parse(trunk))[0]['uuid']
        split, _ = W.edit(trunk, {'routes': [BRANCH]})
        self.assertIn(uid, [w['uuid'] for w in K.wires(K.parse(split))])
        self.assertEqual(W.edit(split, plan)[0], split)

    def test_repeat(self):
        text = sheet('''(sheet (uuid "t") (property "Sheetname" "Y")
          (pin "L" input (at 0 12.7 0)) (pin "B" input (at 5.08 17.78 0)))''')
        plan = {'routes': [['@S.L', [0, 5.08], '@S.B']],
                'copies': [{'refs': {'@S': '@Y'}, 'offset': [0, 12.7]}]}
        out, _ = W.edit(text, plan)
        self.assertEqual(len(K.wires(K.parse(out))), 4)
        self.assertEqual(W.edit(out, plan)[0], out)

    def test_refuse(self):
        for extra, routes in [
            ('', [TRUNK, ['@S.B', '@S.T']]),
            ('', [['@S.B', '@S.L']]),
            ('', [['@S.B', [0, 1.2], '@S.L']]),
            ('', [BRANCH]),
            ('', [['bad.1', '@S.R']]),
            ('(no_connect (at 0 0))', [TRUNK]),
            ('(label "N" (uuid "u") (at 5.08 0 0))', [TRUNK]),
            ('(label "A" (uuid "u") (at 0 0 0)) (label "B" (uuid "v") (at 10.16 0 0))',
             [TRUNK]),
        ]:
            with self.subTest(routes=routes, extra=extra), self.assertRaises(ValueError):
                W.edit(sheet(extra), {'routes': routes})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            path, plan = Path(d)/'demo.kicad_sch', Path(d)/'routes.json'
            path.write_text(sheet())
            cmd = [sys.executable, W.__file__, path, plan]
            plan.write_text(json.dumps({'routes': [TRUNK, ['@S.T', '@S.B']]}))
            self.assertNotEqual(subprocess.run(cmd+['--apply'], capture_output=True).returncode, 0)
            self.assertEqual(path.read_text(), sheet())
            plan.write_text(json.dumps({'routes': [TRUNK, BRANCH]}))
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(path.read_text(), sheet())
            subprocess.run(cmd+['--apply'], check=True, capture_output=True)
            with contextlib.redirect_stdout(io.StringIO()) as report:
                K.cmd_audit(path, None)
            self.assertIn('sheet S.T', report.getvalue())
            self.assertIn('total 1', report.getvalue())
            self.assertIn('hanging wire ends:\n\nlabels', report.getvalue())

    def test_geometry(self):
        def pin(n):
            return f'(pin passive line (number "{n}") (at 1.27 2.54 0))'
        root = K.parse(f'''(kicad_sch (lib_symbols (symbol "X"
          (symbol "X_0_0" {pin(1)}) (symbol "X_1_2" {pin(2)})
          (symbol "X_2_1" {pin(3)}) (symbol "X_2_2" {pin(4)} {pin(5)})))
          (symbol (lib_id "X") (at 0 0 90) (mirror x) (uuid "q")
          (unit 2) (body_style 2) (pin "1") (pin "2") (pin "3") (pin "4")))''')
        self.assertEqual(K.instances(root)[0]['pins'],
                         [('1', '', -2.54, 1.27), ('4', '', -2.54, 1.27)])
        self.assertEqual(K.rotate(1, 2, 270, 'y'), (-2, -1))

    def test_boundaries(self):
        text = sheet('(text "unmatched )" (uuid "u"))(text "(" (uuid "v"))')
        a, b = K.block_span(text, 'u')
        self.assertEqual(text[a:b], '(text "unmatched )" (uuid "u"))')
        with self.assertRaises(ValueError):
            K.parse(text[:-1])


if __name__ == '__main__':
    unittest.main()
