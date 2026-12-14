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
    def other(node, *skip):
        found = [(ref,net(ref,3-int(pin))) for (ref,pin),p in pins.items()
                 if p['Net']==node and ref.startswith('R') and ref not in skip]
        assert len(found)==1, (node,found)
        return found[0]

    for i in range(8):
        shunt = f'R{7+i}03'
        ret = f'/FG{i}_RETURN'
        assert net(shunt,1)==ret and net(shunt,2)==mid
        second = f'R{7+i}17'
        assert net(second,1)==ret and net(second,2)==mid
        deck.append(f'{second} t{i} mid {value(second)}')
        r1,pos = other(ret,shunt,second)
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
        assert net(l,1)=='+6V23' and net(l,2)==net(cin,1)==net(rd,1)==net(u,15)==net(u,16)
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
    print('channel,Hz,path_Vpk,DAC_Vpk,margin_V,estimated_peak_counts,default_peak_counts')
    rows=[]
    for i in range(8):
        prefix=str(7+i)
        for part,expected in [('R01','11.8k'),('R03','2'),('R17','2'),('R09','10k'),('R10','6.8k'),('R12','15k'),('R11','1.58k'),
                              ('R13','10M'),('R14','330k'),('C01','22u'),('C02','1u'),
                              ('C06','100n'),('C07','150p')]:
            assert value(part[0]+prefix+part[1:])==expected
        assert net(f'R{prefix}01',1)=='+15V_FUSED'
        assert net(f'R{prefix}01',2)==net(f'U{prefix}03',2)
        assert net(f'U{prefix}02',5)==net(f'C{prefix}08',1)=='+15V'
        f=20000+2000*i
        s=2j*pi*f
        z=3.9+s*79e-6+1/(s*22e-6)
        a=1/(1/1e7+1/(330000+1/(s*150e-12)))/(6800+1/(s*100e-9))
        k=1580/(11580+1/(s*1e-6))
        peak=.150*sqrt(2)
        dac=peak*abs((z+a)/(1+a)/k)*sqrt(1+(f/59950)**8)
        x=pi*f/(32768000/164)
        dac*=x/sin(x)
        # 16-bit DAC, 0–5 V range. No uncalibrated nonzero startup command.
        count=int(dac*65536/5)
        assert 3933 <= 32113-count <= 32113+count <= 60293
        rows.append([i,f,round(peak*abs(z),5),round(dac,6),round(2.15-dac,6),count,0])
        print(*rows[-1],sep=',')
        assert dac < 2.15
    return rows


def power_checks(strict=False):
    # LMH6321 eqs. 3–4. Symmetric midpoint, resistor tolerance only.
    assert 8.25/(11800*.999) < 750e-6
    assert 400*7.5/11800 > .150*sqrt(2)
    assert value('C206') == value('C215') == '47u'
    assert net('C206',1) == net('U409',3) == '+5VA'
    assert value('R209')=='52.3k' and value('R216')=='10.0k'
    assert value('R204')=='1.50k' and value('R207')=='19.6k'
    assert net('U410',3)=='GND' and value('R402')=='22'
    assert net('R402',1)==net('U410',4)
    assert net('R402',2)==net('C403',1)==net('C404',1)
    assert value('C403')=='1u' and value('C404')=='1u'
    low=.99*(1+5.23*.999/1.001)
    high=1.01*(1+5.23*1.001/.999)
    assert 6 < low < high < 7
    print(f'U207 {low:.4f} to {high:.4f} V before ripple and losses')
    assert 4.63*1.02*1.015 < 4.875
    # Engineering screen only. The supervisor delay is specified at 10% overdrive.
    # Allow 20% C, 1% R and 3 ohms for the switch. Bound operation down to 1.65 V.
    from math import exp
    trip=4.63*.98
    tau=(22*1.01+3)*2e-6*1.2
    assert 4.10/(22*.99)<.2
    for slew in (1,2,5,10):
        t=(.9*trip-1.65)/(slew*1000)
        remaining=4.1*exp(-max(0,t-51e-6)/tau)
        print(f'Linear fall {slew} V/ms, REF at 1.65 V supply: {remaining:.4f} V')
        before = 4.1-(.9*trip-slew*1000*51e-6)
        print(f'  Pre-switch REF minus AVDD1 if held: {before:.4f} V')
        if before > .3:
            print('OPEN: fall outside 5 V/ms design envelope, check AVDD1 + 0.3 V')
            if strict and slew <= 5:
                raise SystemExit('Pre-switch ADC reference allowance exceeded')
        if remaining >= .3:
            print('OPEN: stored REF exceeds 0.3 V screening allowance at switch cutoff')
            if slew <= 5 and strict:
                raise SystemExit('5 V/ms shutdown reserve not demonstrated')



if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    midpoint()
    input_filter()
    import sys
    power_checks(strict="--strict" in sys.argv)
    rows=tones()
    if '--write' in sys.argv:
        with (ROOT/'hardware/brd-01/kicad/dds-operating-points.csv').open('w', newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['channel','Hz','path_Vpk','DAC_Vpk','margin_V','estimated_peak_counts','default_peak_counts'])
            writer.writerows(rows)
