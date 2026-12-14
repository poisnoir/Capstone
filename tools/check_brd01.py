#!/usr/bin/env python3
"""Check BRD-01 by physical pin identity. Run with --baseline original.xml for the b7e2428 migration."""
import argparse
import csv
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import kicad_sch_helper as sch

PROJECT = Path(__file__).resolve().parents[1] / 'hardware/brd-01/kicad'


def read(path):
    root = ET.parse(path)
    parts = {c.get('ref'): c for c in root.iter('comp')}
    nets = {(x.get('ref'), x.get('pin')): n.get('name') for n in root.iter('net') for x in n}
    assert len(nets) == sum(1 for _ in root.iter('node'))
    return parts, nets


def check(path, baseline):
    parts, nets = read(path)
    with (PROJECT / 'reference-map.csv').open() as f:
        rows = list(csv.DictReader(f))
    rename = {r['old']: r['new'] for r in rows}
    assert len(rename) == len(rows) == len(parts) and set(rename.values()) == set(parts)
    for row in rows:
        c = parts[row['new']]
        assert int(re.search(r'\d+$', row['new'])[0]) // 100 == int(row['page'])
        assert c.find('sheetpath').get('tstamps') == row['path']
        assert set(c.findtext('tstamps').split()) == set(row['uuids'].split())
        assert c.findtext('value') == row['value']
        assert (c.findtext('footprint') or '') == row['footprint']
    for f in PROJECT.glob('*.kicad_sch'):
        root = sch.parse(f.read_text())
        assert not sch.labels(root, 'global_label'), f
        assert all(l['text'] != 'GND' for l in sch.labels(root, 'label'))
        for sheet in sch.children(root, 'sheet'):
            child = next(p[2] for p in sch.children(sheet, 'property') if p[1]=='Sheetfile')
            sub = sch.parse((PROJECT / child).read_text())
            ports = [p[1] for p in sch.children(sheet, 'pin')]
            labels = [p['text'] for p in sch.labels(sub, 'hierarchical_label')]
            assert sorted(ports) == sorted(labels) and len(set(ports)) == len(ports), child
    reverse = {v:k for k,v in rename.items()}
    n = {(reverse[ref], pin): name for (ref, pin),name in nets.items()}
    for u,cap,res in [('U104','C114','R104')]:
        assert {key for key,val in n.items() if val == n[u,'4']} == {(u,'4'),(cap,'2'),(res,'1')}
    assert [n['D750',p] for p in '123'] == ['/USB_DP','/USB_DM','GND']
    assert n['U147','13'] == n['U144','13'] == '/power/PG_6V'
    assert n['U144','4'] == n['U144','7'] == n['U145','13'] == '/power/PG_1V0'
    assert n['U145','4'] == n['U7','13'] == '/power/PG_1V8'
    assert n['U145','7'] == n['U7','7'] == 'GND'
    assert all(n[ref,'8'] == 'GND' for ref in ('U144','U145','U7'))
    for ref in ('U146', 'U149'):
        assert n[ref,'6'] == n[ref,'10'] == 'GND'
        assert n[ref,'11'].startswith('unconnected-')
    assert {pin for pin, name in nets.items() if name == '/USB_DM'} == {
        ('D601','2'), ('J612','A7'), ('J612','B7'), ('R501','1')}

    assert all(not name.startswith('/power/PG_') for (ref,_),name in n.items() if ref=='U4')
    assert n['U4','R3'] == n['C809','1'] == '/BUCK_SYNC'
    for reg, rset in [('U202','R203'), ('U205','R206')]:
        assert nets[reg,'8'] == nets[rset,'1' if reg=='U202' else '2']
        assert parts[rset].findtext('value') == '120k 0.1%'
        assert nets[reg,'13'] == ('GND' if reg=='U202' else '-15V')
    assert nets['C403','1'] == nets['U403','6'] == nets['U403','43'] == nets['D401','2']
    assert nets['C304','1'] == nets['U303','1']
    assert nets['C403','2'] == nets['C304','2'] == 'GND'
    if baseline:
        old, pins = read(baseline)
        assert set(pins) == set(n) and set(old) == set(rename)
        expected = dict(pins)
        expected['D750','2'] = '/USB_DM'
        for key in [('U104','4'),('C114','2'),('R104','1')]:
            expected[key] = 'Net-(U104-IN-)'
        def groups(netmap):
            bynet = {}
            for pin,name in netmap.items():
                bynet.setdefault(name,set()).add(pin)
            return {frozenset(a) for a in bynet.values()}
        assert groups(expected) == groups(n), 'unexpected split or merge'
        for key,name in expected.items():
            if not name.startswith(('Net-','unconnected-','/driver/Net-')) and not 'Net-(' in name:
                assert n[key] == ('/fpga/'+name if name in ('HOST_RX','HOST_TX') else name), (key,name,n[key])
        values = dict(zip('R190 R191 R193 R194 R806 R807'.split(), '4.99 20 24.9 20 61.9 20'.split()))
        passives = {
            'C203':'22u / 25V X7R', 'C212':'22u / 25V X7R',
            'C204':'100u / 10V X5R', 'C213':'100u / 10V X5R',
            'R201':'0.22', 'R205':'0.22', 'C304':'330n', 'C403':'1u',
            'R203':'120k 0.1%', 'R206':'120k 0.1%',
            'R327':'9.09k 0.1%', 'R328':'1.10k 0.1% 0.25W',
        }
        packages = dict.fromkeys(('C203','C212','C204','C213'), 'Capacitor_SMD:C_1210_3225Metric')
        packages['R328'] = 'Resistor_SMD:R_1206_3216Metric'
        for ref,c in old.items():
            result = parts[rename[ref]]
            assert packages.get(rename[ref], c.findtext('footprint')) == result.findtext('footprint')
            target = values[ref]+'k 0.1%' if ref in values else c.findtext('value')
            assert passives.get(rename[ref],target) == result.findtext('value'), ref
    print(f'PASS {len(parts)} parts, {len(nets)} pins, {len(set(nets.values()))} nets')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable checks')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--register', type=Path, help='Export the checked pin register as CSV')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp)/'current.xml'
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,PROJECT/'brd-01.kicad_sch'],check=True)
        check(xml,args.baseline)

        if args.register:
            root = ET.parse(xml)
            parts, nets = read(xml)
            nodes = {(x.get('ref'), x.get('pin')): x for x in root.iter('node')}
            with args.register.open('w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f, lineterminator='\n')
                writer.writerow(['Sheet','Reference','Value','Pin','Function','Type','Net','Datasheet','Design reference'])
                for (ref, pin), net in sorted(nets.items()):
                    comp, node = parts[ref], nodes[ref, pin]
                    writer.writerow([comp.find('sheetpath').get('names'), ref, comp.findtext('value'), pin,
                                     node.get('pinfunction'), node.get('pintype'), net, comp.findtext('datasheet'),
                                     comp.findtext('fields/field[@name="Design reference"]')])
