#!/usr/bin/env python3
"""Check BRD-01 by physical pin identity. Run with --baseline original.xml for the b7e2428 or 2276f53 migration."""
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
    # The supply order is different on the dual-output TRACO SIP.
    branch = {
        'U203': ['GND','Net-(U203-+VIN)',None,'unconnected-(U203-NC-Pad5)','+15V','GND','-15V'],
        'F202': ['+15V_FUSED','Net-(U203-+VIN)'],
        'U409': ['GND','/receiver/REF_VALID','+5VA'],
        'U410': ['/receiver/REF_BUF','GND','GND','Net-(U410-COM)','+5VA','/receiver/REF_VALID'],
        'R402': ['Net-(U410-COM)','/receiver/ADC_REF'],
        **{f'C{i}': ['+5VA','GND'] for i in range(451,455)},
    }
    desired = {}
    for ref, names in branch.items():
        numbers = '1235678' if ref == 'U203' else '123456'[:len(names)]
        for pin, name in zip(numbers,names):
            desired[ref,pin] = name or 'unconnected-(U203-CTRL-Pad3)'
    desired.update({('C401','1'):'+5VA', ('U401','2'):'+5VA', ('U402','5'):'+5VA',
                    ('U402','1'):'/receiver/REF_BUF', ('U402','4'):'/receiver/REF_BUF'})
    for i in range(7,15):
        for suffix in ('03','17'):
            desired[f'R{i}{suffix}','1'] = f'/FG{i-7}_RETURN'
            desired[f'R{i}{suffix}','2'] = '/driver/VMID_7V5'
        desired[f'U{i}02','5'] = desired[f'C{i}08','1'] = '+15V'
        desired[f'U{i}02','2'] = '-12VA'
        desired[f'U{i}03','7'] = '+15V_FUSED'
    for pin in '13578':
        kind = 'DNC' if pin == '8' else 'NIC'
        desired['U401',pin] = f'unconnected-(U401-{kind}-Pad{pin})'
    for key, name in desired.items():
        assert nets[key] == name, (key,nets[key],name)
    assert nets['U401','6'] == nets['U402','3'] == nets['C402','1']
    assert nets['U403','6'] == '/receiver/ADC_REF'
    assert nets['R209','1'] == '+6V23' and '+6V' not in nets.values()
    assert nets['R209','2'] == nets['R216','1'] == nets['U207','10']
    with (PROJECT.parents[1]/'bom/BRD-01_revision_stock.csv').open() as f:
        for item in csv.DictReader(f):
            refs = item['References'].split()
            assert len(refs) == int(item['Required']) <= int(item['Listed units (snapshot)'])
            for ref in refs:
                assert parts[ref].findtext('fields/field[@name="MPN"]') == item['MPN'], ref
    if baseline:
        old, pins = read(baseline)
        if 'R444' in old:
            assert old['R444'].findtext('value') == '47'
            del old['R444']
            pins = {p:n for p,n in pins.items() if p[0]!='R444'}
        legacy = 'U144' in old
        mapping = {r:rename[r] if legacy else r for r in old}
        assert set(mapping.values()) in (set(parts), set(parts)-{f'R{i}17' for i in range(7,15)}, {r for k,r in rename.items() if not k.startswith('new-')})
        expected = {(mapping[ref],pin):name for (ref,pin),name in pins.items()}
        if legacy:
            expected['D601','2'] = '/USB_DM'
            for key in [('U404','4'),('C425','2'),('R413','1')]:
                expected[key] = 'Net-(U104-IN-)'
        for key in [('C403','1'),('C404','1'),('U403','6'),('U403','43'),('D401','2')]:
            expected[key] = '/receiver/ADC_REF'
        expected = {p: '+6V23' if v == '+6V' else v for p,v in expected.items()}
        expected.update(desired)
        assert set(expected) == set(nets)
        def groups(netmap):
            bynet = {}
            for pin,name in netmap.items():
                bynet.setdefault(name,set()).add(pin)
            return {frozenset(a) for a in bynet.values()}
        assert groups(expected) == groups(nets), 'unexpected split or merge'
        for key,name in expected.items():
            if not name.startswith(('Net-','unconnected-','/driver/Net-')) and not 'Net-(' in name:
                assert nets[key] == ('/fpga/'+name if name in ('HOST_RX','HOST_TX') else name), (key,name,nets[key])
        values = dict(zip('R190 R191 R193 R194 R806 R807'.split(), '4.99 20 24.9 20 61.9 20'.split())) if legacy else {}
        passives = {
            'C206':'47u / 10V X7R', 'C215':'47u / 10V X7R',
            'C203':'22u / 25V X7R', 'C212':'22u / 25V X7R',
            'C204':'100u / 10V X5R', 'C213':'100u / 10V X5R',
            'R201':'0.22', 'R205':'0.22', 'C304':'330n', 'C403':'1u',
            'R203':'120k 0.1%', 'R206':'120k 0.1%',
            'R327':'9.09k 0.1%', 'R328':'1.10k 0.1% 0.25W',
        }
        packages = dict.fromkeys(('C203','C212','C204','C213'), 'Capacitor_SMD:C_1210_3225Metric')
        packages.update({f'R{i}03':'Resistor_SMD:R_1206_3216Metric' for i in range(7,15)})
        packages['R328'] = 'Resistor_SMD:R_1206_3216Metric'
        passives.update({'R209':'52.3k 0.1%', 'R204':'1.50k 0.1%', 'R207':'19.6k 0.1%',
                         'U203':'TMR 6-2423WI', 'U401':'ADR4540BRZ', 'C401':'1u','C402':'1u','C404':'1u','R402':'22',
                         **{f'R{i}01':'11.8k 0.1%' for i in range(7,15)},
                         **{f'R{i}03':'2 0.1% 0.25W' for i in range(7,15)},
                         **{f'R{i}10':'6.8k' for i in range(7,15)},
                         **{f'R{i}11':'1.58k 0.1%' for i in range(7,15)}})
        packages.update({**dict.fromkeys(['C401','C402','C403','C404'], 'Capacitor_SMD:C_0805_2012Metric'),
                         'R402':'Resistor_SMD:R_1206_3216Metric',
                         'U203':'accubot:TRACO_TMR_6-2423WI_SIP'})
        for ref,c in old.items():
            result = parts[mapping[ref]]
            assert packages.get(mapping[ref], c.findtext('footprint')) == result.findtext('footprint')
            target = values[ref]+'k 0.1%' if ref in values else c.findtext('value')
            assert passives.get(mapping[ref],target) == result.findtext('value'), ref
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
