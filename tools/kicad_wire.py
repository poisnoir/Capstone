#!/usr/bin/env python3
"""Route a JSON batch of orthogonal pin connections. See kicad_wire.md."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import tempfile
import uuid

import kicad_sch_helper as K


def require(ok, message):
    if not ok:
        raise ValueError(message)


def point(xy, offset=(0, 0)):
    require(isinstance(xy, (tuple, list)) and len(xy) == 2 and
            all(type(v) in (float, int) and math.isfinite(v) and K.grade(v) for v in xy),
            f'expected 1.27 mm grid point, got {xy}')
    return tuple(round(a+b, 6) for a, b in zip(xy, offset))


def edge(a, b):
    require((a[0] == b[0]) != (a[1] == b[1]), f'zero or diagonal segment {a} to {b}')
    return tuple(sorted((a, b)))


def intersection(e, f):
    """Ordered axis-aligned segments or points. Return both limits of overlap."""
    lo = tuple(map(max, e[0], f[0]))
    hi = tuple(map(min, e[1], f[1]))
    if lo[0] <= hi[0] and lo[1] <= hi[1]:
        return lo, hi
    return None


def xy(p):
    return f'{K.fmt(p[0])} {K.fmt(p[1])}'


def wire(e):
    return (f'\t(wire (pts (xy {xy(e[0])}) (xy {xy(e[1])})) '
            f'(stroke (width 0) (type default)) (uuid "{uuid.uuid4()}"))\n')


def parts(e, cuts):
    pts = sorted({*e, *(p for p in cuts if K.on_wire(p, *e))})
    return list(zip(pts, pts[1:]))


class Router:
    def __init__(self, text):
        self.text = text
        root = K.parse(text)
        require(root[0] == 'kicad_sch', 'expected KiCad schematic')
        for kind in ('bus', 'bus_entry', 'bus_alias'):
            require(not K.child(root, kind), f'unsupported {kind} on sheet')
        self.original = {}
        for w in K.wires(root):
            e = edge(w['a'], w['b'])
            require(e not in self.original, f'duplicate wire {e}')
            self.original[e] = w['uuid']
        self.edges = set(self.original)
        self.junctions = set(K.points(root, 'junction'))
        self.nc = set(K.points(root, 'no_connect'))
        self.anchors = defaultdict(list)
        self.names = defaultdict(set)
        self.pins = Counter()
        symbols = {K.child(s, 'uuid')[1]: s for s in K.children(root, 'symbol')}
        power = {s[1] for s in K.children(K.child(root, 'lib_symbols') or [], 'symbol')
                 if K.child(s, 'power')}
        for i in K.instances(root):
            for number, _, x, y in i['pins']:
                p = x, y
                self.pins[p] += 1
                self.anchors[f"{i['ref']}.{number}"].append(p)
                self.anchors[f"{i['ref']}:{i['unit']}.{number}"].append(p)
                if i['lib'] in power and not i['lib'].endswith(':PWR_FLAG'):
                    value = next(prop[2] for prop in K.children(symbols[i['uuid']], 'property')
                                 if prop[1] == 'Value')
                    self.names[p].add(value)
        for sheet, pin, p in K.sheet_pins(root):
            self.anchors[f'@{sheet}.{pin}'].append(p)
            self.pins[p] += 1
        for kind in ('label', 'global_label', 'hierarchical_label'):
            for item in K.labels(root, kind):
                self.anchors['label:' + item['uuid']].append(item['p'])
                self.names[item['p']].add(item['text'])
        self.contacts = self.pins.keys() | self.names.keys() | self.junctions | self.nc
        self.touched = set()

    def anchor(self, token, refs, offset):
        if isinstance(token, dict) and set(token) == {'tap'}:
            p = point(token['tap'], offset)
            hits = [e for e in self.edges if K.on_wire(p, *e)]
            require(hits and (len(hits) == 1 or all(p in e for e in hits)),
                    f'missing or ambiguous wire tap at {p}')
            return p
        require(isinstance(token, str), f'expected pin, label or tap, got {token}')
        ref, sep, pin = token.rpartition('.')
        key = refs.get(ref, ref) + sep + pin
        options = self.anchors.get(key, [])
        require(len(options) == 1, f'{key} resolves to {len(options)} pins')
        return point(options[0])

    def route(self, row, refs, offset):
        require(isinstance(row, list) and len(row) >= 2, f'bad route {row}')
        a = self.anchor(row[0], refs, offset)
        b = self.anchor(row[-1], refs, offset)
        pts = [a, *(point(v, offset) for v in row[1:-1]), b]
        require(len(set(pts)) == len(pts), f'repeated point in {pts}')
        steps = [edge(u, v) for u, v in zip(pts, pts[1:])]
        for index, e in enumerate(steps):
            for j, prev in enumerate(steps[:index]):
                hit = intersection(e, prev)
                require(not hit or (j + 1 == index and hit[0] == hit[1]),
                        f'self intersection at {hit}')
        # Reapplying a route also works after a later branch split its trunk.
        ends = {p for e in self.edges for p in e}
        if all(set(parts(e, ends)) <= self.edges for e in steps):
            return
        for e in steps:
            for p in self.contacts:
                if K.on_wire(p, *e):
                    require(p in (a, b) and p in e and p not in self.nc,
                            f'contact or no-connect at {p} on {e}')
            for old in self.edges:
                hit = intersection(e, old)
                if not hit:
                    continue
                p, q = hit
                require(p == q and p in (a, b) and p in e,
                        f'wire overlap or crossing at {hit} on {e}')
                if p not in old:
                    require(isinstance(row[0 if p == a else -1], dict),
                            f'use an explicit tap at {p}')
        self.touched.update((a, b))
        self.edges = {piece for old in self.edges for piece in parts(old, (a, b))}
        self.edges.update(steps)

    def check_names(self):
        # Propagate labels and power names across connected wire endpoints.
        adj = defaultdict(set)
        for e in self.edges:
            for a, b in parts(e, self.names):
                adj[a].add(b)
                adj[b].add(a)
        seen = set()
        for start in self.touched:
            if start in seen:
                continue
            todo, names = [start], set()
            while todo:
                p = todo.pop()
                if p not in seen:
                    seen.add(p)
                    names.update(self.names.get(p, ()))
                    todo.extend(adj[p])
            require(len(names) <= 1, f'conflicting net names at {start}: {sorted(names)}')

    def render(self):
        self.check_names()
        degree = Counter(p for e in self.edges for p in e)
        new_dots = {p for p in self.touched - self.junctions
                    if degree[p] + self.pins[p] >= 3}
        new = self.edges - self.original.keys()
        patches = []
        for e, uid in self.original.items():
            if e in self.edges:
                continue
            s, t = K.block_span(self.text, uid)
            block = self.text[s:t]
            # Retain the original UUID and stroke on the first piece.
            i, j, _ = K.top_blocks(block, 'pts')[0]
            first = parts(e, self.touched)[0]
            new.remove(first)
            pts = f'(pts (xy {xy(first[0])}) (xy {xy(first[1])}))'
            patches.append((s+i, s+j, pts))
        out = self.text
        for s, t, replacement in sorted(patches, reverse=True):
            out = out[:s] + replacement + out[t:]
        tail = ''.join(wire(e) for e in sorted(new))
        for p in sorted(new_dots):
            tail += (f'\t(junction (at {xy(p)}) (diameter 0) (color 0 0 0 0) '
                     f'(uuid "{uuid.uuid4()}"))\n')
        end = out.rindex(')')
        out = out[:end] + tail + out[end:]
        require({edge(w['a'], w['b']) for w in K.wires(K.parse(out))} == self.edges,
                'wire read-back mismatch')
        return out, f'{len(new)} added wires, {len(patches)} splits, {len(new_dots)} junctions'


def edit(text, plan):
    require(isinstance(plan, dict) and set(plan) <= {'routes', 'copies'} and
            isinstance(plan.get('routes'), list) and plan['routes'], 'expected routes array')
    router = Router(text)
    for copy in [{}] + plan.get('copies', []):
        require(isinstance(copy, dict) and set(copy) <= {'offset', 'refs'}, 'bad copy')
        offset = point(copy.get('offset', [0, 0]))
        refs = copy.get('refs', {})
        for row in plan['routes']:
            router.route(row, refs, offset)
    return router.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheet', type=Path)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    path = args.sheet.resolve()
    try:
        raw = path.read_bytes()
        text = raw.decode('utf-8')
        out, summary = edit(text, json.loads(args.plan.read_text(encoding='utf-8')))
        print(summary)
        if args.apply and out != text:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                tmp = Path(f.name)
                try:
                    f.write(out.encode('utf-8'))
                    f.close()
                    tmp.chmod(path.stat().st_mode)
                    require(path.read_bytes() == raw, 'sheet changed during edit')
                    tmp.replace(path)
                finally:
                    tmp.unlink(missing_ok=True)
            print(f'wrote {path}')
        elif not args.apply:
            print('dry run (add --apply to write)')
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
