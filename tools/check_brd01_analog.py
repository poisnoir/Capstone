"""Run nominal BRD-01 circuit screens. Requires ngspice and the current checked pin register."""
import csv
from math import pi, sqrt, log10, sin
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with (ROOT/'hardware/brd-01/kicad/pin-register.csv').open() as stream:
    pins = {(r['Reference'], r['Pin']): r for r in csv.DictReader(stream)}


def net(ref, pin):
    return pins[ref, str(pin)]['Net']


def value(ref):
    return pins[ref, '1']['Value'].split()[0]


def midpoint():
    """Extract the eight sense stages by net adjacency. Include op amp feedback and shunt loading."""
    mid = '/driver/VMID_7V5'
    deck = ['Loaded return, finite DC open-loop gain, no offset or leakage',
            'Vs raw 0 15', 'R328 raw mid '+value('R328'), 'R327 mid 0 '+value('R327')]
    assert net('R328',1)=='+15V_FUSED' and net('R328',2)==net('R327',1)==mid and net('R327',2)=='GND'
    def other(node, skip):
        found = [(ref,net(ref,3-int(pin))) for (ref,pin),p in pins.items()
                 if p['Net']==node and ref.startswith('R') and ref!=skip]
        assert len(found)==1, (node,found)
        return found[0]

    for i in range(8):
        shunt = f'R{7+i}03'
        ret = f'/FG{i}_RETURN'
        assert net(shunt,1)==ret and net(shunt,2)==mid
        r1,pos = other(ret,shunt)
        r2,gnd = other(pos,r1)
        assert gnd=='GND'
        amp,pp = next((ref,pin) for (ref,pin),p in pins.items()
                      if p['Net']==pos and p['Value'].startswith('OPA2192'))
        neg,out = {'3':(2,1),'5':(6,7)}[pp]
        assert net(amp,out)==f'/driver/I_SENSE{i}'
        pairs = {net(ref,3-int(pin)):ref for (ref,pin),p in pins.items()
                 if p['Net']==net(amp,neg) and ref.startswith('R')}
        rn,rf = pairs[mid],pairs[net(amp,out)]
        assert all(value(r)=='10k' for r in (r1,r2,rn,rf))
        deck.extend([f'{shunt} t{i} mid {value(shunt)}',f'{r1} t{i} p{i} {value(r1)}',
                     f'{r2} p{i} 0 {value(r2)}',f'{rn} mid n{i} {value(rn)}',
                     f'{rf} n{i} o{i} {value(rf)}',f'E{i} o{i} 0 p{i} n{i} 1e6'])
    with tempfile.TemporaryDirectory() as tmp:
        circuit = Path(tmp)/'sense.cir'
        circuit.write_text('\n'.join(deck+['.control','op','wrdata result v(mid)','quit','.endc','.end','']))
        subprocess.run(['ngspice','-b',circuit], cwd=tmp,check=True,capture_output=True)
        voltage = float((Path(tmp)/'result').read_text().split()[-1])
        print(f'Loaded return {voltage:.5f} V at 15 V')
        assert abs(voltage-7.5)<0.01


def input_filter():
    for u,l,cin,rd,cd in [('U201','L202','C203','R201','C204'),('U204','L204','C212','R205','C213')]:
        assert net(l,1)=='+6V' and net(l,2)==net(cin,1)==net(rd,1)==net(u,15)==net(u,16)
        assert net(rd,2)==net(cd,1) and net(cd,2)==net(cin,2)=='GND'
        assert (value(cin),value(rd),value(cd))==('22u','0.22','100u')
        assert pins[l,'1']['Value'].endswith(' 1u')
    def gain(f,c,d,r):
        s=2j*pi*f
        return abs(1/(1+s*1e-6*(s*c*1e-6+1/(r+1/(s*d*1e-6)))))
    for spec in [(2.2,10,.68),(22,100,.22),(10,45,.22),(22,45,.22)]:
        peak=max(gain(10**(3+i/1000),*spec) for i in range(4001))
        print(f'LC {spec} (uF,uF,ohm) peak {peak:.3f}x, 1.024 MHz {20*log10(gain(1024000,*spec)):.2f} dB')


def tones():
    print('kHz,coil path Vpeak,DAC Vpeak with ZOH,margin V,proposed 1.58k DAC Vpeak')
    for i in range(8):
        prefix=str(7+i)
        for part,expected in [('R03','1.00'),('R09','10k'),('R10','10k'),('R11','1.40k'),
                              ('R13','10M'),('R14','330k'),('C01','22u'),('C02','1u'),
                              ('C06','100n'),('C07','150p')]:
            assert value(part[0]+prefix+part[1:])==expected
        f=20000+2000*i
        s=2j*pi*f
        z=3.9+s*79e-6+1/(s*22e-6)
        a=1/(1/1e7+1/(330000+1/(s*150e-12)))/(10000+1/(s*100e-9))
        k=1400/(11400+1/(s*1e-6))
        peak=.150*sqrt(2)
        dac=peak*abs((z+a)/(1+a)/k)*sqrt(1+(f/59950)**8)
        x=pi*f/(32768000/164)
        dac*=x/sin(x)
        alternative=dac*abs(k/(1580/(11580+1/(s*1e-6))))
        print(f'{f/1000:.0f},{peak*abs(z):.3f},{dac:.6f},{2.15-dac:.4f},{alternative:.4f}')
        assert dac < 2.15


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    midpoint()
    input_filter()
    tones()
