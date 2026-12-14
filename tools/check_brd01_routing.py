"""Compare a fresh KiCad netlist against every assigned land pattern before PCB handoff."""
from collections import defaultdict
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from check_brd01 import PROJECT, check
from kicad_sch_helper import children, parse

STANDARD = Path(os.environ.get('KICAD10_FOOTPRINT_DIR', '/usr/share/kicad/footprints'))
LOCAL = PROJECT.parents[1]/'kicad/lib/accubot.pretty'


def audit(netlist):
    root = ET.parse(netlist)
    pins = defaultdict(dict)
    indexed = {}
    excluded = set()
    for net in root.iter('net'):
        name = net.get('name')
        nodes = net.findall('node')
        if len(nodes) < 2:
            assert name.startswith('unconnected-'), name
        for node in nodes:
            ref, pin = node.get('ref'), node.get('pin')
            assert pin not in pins[ref], (ref, pin)
            pins[ref][pin] = name
    for part in root.iter('comp'):
        ref = part.get('ref')
        if part.find('property[@name="exclude_from_board"]') is not None:
            excluded.add(ref)
            continue
        footprint = part.findtext('footprint')
        assert footprint, ref
        lib, name = footprint.split(':')
        folder = LOCAL if lib == 'accubot' else STANDARD/(lib+'.pretty')
        if footprint not in indexed:
            doc = parse((folder/(name+'.kicad_mod')).read_text())
            indexed[footprint] = {p[1] for p in children(doc,'pad') if p[1]}
        mechanical = {'MP'} if ref == 'J616' else set()
        assert indexed[footprint] == set(pins[ref]) | mechanical, (ref, footprint, indexed[footprint] ^ set(pins[ref]))
    assert excluded == {'J609','J610','J613','J614'}, excluded
    with (PROJECT/'pin-register.csv').open() as f:
        records = list(csv.DictReader(f))
    flat = {(ref,pin):name for ref,group in pins.items() for pin,name in group.items()}
    assert len(records) == len(flat)
    assert flat == {(r['Reference'],r['Pin']):r['Net'] for r in records}
    print(f'PASS {len(pins)-len(excluded)} on-board references, {len(indexed)} footprints, {len(excluded)} off-board items')
    print('J616 MP is mechanical. Pad names checked, physical assembly still requires review.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    with tempfile.TemporaryDirectory() as folder:
        source = PROJECT/'brd-01.kicad_sch'
        xml = Path(folder)/'layout.xml'
        subprocess.run(['kicad-cli','sch','erc','--exit-code-violations','-o',Path(folder)/'erc.rpt',source],check=True)
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,source],check=True)
        check(xml,None)
        audit(xml)
