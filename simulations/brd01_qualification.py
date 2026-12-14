"""BRD-01 analytical screening only. See docs/phase2/brd01_qualification.md."""
import csv
import hashlib
from itertools import product
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
import field_jacobian as fg

ROOT = Path(__file__).resolve().parents[1]
KICAD = ROOT / 'hardware/brd-01/kicad'
I = .150


def electrical():
    # Outer current loop with closed local compensation and sense amplifier.
    # OPA192 single-pole approximation, ideal AC ground at both midpoints.
    def transfer(f, r, l, c, ro):
        s = 2j*np.pi*f
        a = 2*np.pi*10e6/s
        z = ro+r+1+s*l+1/(s*c)
        g = 1/(1/1e7+1/(330000+1/(s*150e-12)))/(6800+1/(s*100e-9))
        local = a/(a+1+g)
        buf = 1/(1+15000*(1/250000+s*3.5e-12))
        sense = a/(a+2)
        loop = local*g*buf*sense/z
        cmd = 1580/(11580+1/(s*1e-6))
        current = cmd*(1+g)*local*buf/z/(1+loop)*np.sinc(f/(32768000/164))/np.sqrt(1+(f/59950)**8)
        return loop, current

    f = np.geomspace(1, 1e7, 50000)
    rows = list(csv.DictReader((KICAD/'dds-operating-points.csv').open()))
    tones = np.array([float(row['Hz']) for row in rows])
    drive = np.array([float(row['DAC_Vpk']) for row in rows])
    assert len(tones) == 8 and all(int(r['default_peak_counts']) == 0 for r in rows)
    assert np.array_equal(tones, np.arange(20000,34001,2000))
    results = []
    # Calibrated RMS per tone from the current-sense ADC. No open-loop turn-on.
    # A half-tolerance offset leaves room for 16-bit quantization below 150 mA.
    calibrated = []
    peaks = []
    target = I*.9995
    for r, l, c, ro in product([2.32, 2.9, 3.48], [63.2, 79, 94.8], [11, 22], [0, 5]):
        args = r, l*1e-6, c*1e-6, ro
        loop, _ = transfer(f, *args)
        crossings = np.flatnonzero(np.diff((abs(loop)>1).astype(int)) == -1)
        assert len(crossings) == 1
        j = crossings[0]
        pm = 180+np.angle(loop[j], deg=True)
        _, gain = transfer(tones, *args)
        current = drive*abs(gain)/np.sqrt(2)
        required = I*np.sqrt(2)/abs(gain)
        _, hot = transfer(tones, r*1.0393, *args[1:])
        drift = 100*max(abs(abs(hot/gain)-1))
        for plant in (gain, hot):
            # One ratio update from a measured, nonzero low-current test tone.
            test_counts = 1024
            measured = test_counts*5/65536*abs(plant)/np.sqrt(2)
            counts = np.rint(test_counts*target/measured)
            assert np.all((counts > 0) & (counts*5/65536 < 2.15))
            calibrated.extend(counts*measured/test_counts)
        results.append([pm, f[j]/1000, 1000*min(current), 1000*max(current), max(required), drift])
        if args[0] == 2.9 and l == 79 and c == 22:
            print('Ro', ro, 'ohm, PM deg, crossover kHz, min/max mA, max Vpk, max drift %', np.round(results[-1], 4))
            print('Per-tone mA', np.round(current*1000, 3))
            vmax = 7.5+I*np.sqrt(2)*abs(3.9+ro+2j*np.pi*34000*l*1e-6+1/(2j*np.pi*34000*c*1e-6))*1.06
            print('Estimated U702 peak V at 34 kHz',round(vmax,4))
        # 16.5 V driver supply, nominal regulated +15 V at -5% as a stress case.
        zmax = abs(1+r*1.0393+ro+2j*np.pi*34000*args[1]+1/(2j*np.pi*34000*args[2]))
        peaks.append(8.25+I*np.sqrt(2)*zmax*1.061)
        assert peaks[-1] < 14.25-.5
        assert pm >= 45 and max(required)<2.15
    print('Worst modeled PI output V',round(max(peaks),4))
    print('Ideal feedback, recalibrated for each plant, mA',np.round([min(calibrated)*1000,max(calibrated)*1000],5))
    assert I*.999 <= min(calibrated) <= max(calibrated) <= I
    print('36 cases, column minima/maxima', np.round([np.min(results,0), np.max(results,0)], 4))
    for v, iq in [(15,.011),(15,.0149),(16.5,.0205)]:
        power = v*(I*np.sqrt(2)/np.pi+iq)-I**2*3.9
        print('Supply, W/buffer, W/8, Tj at 28 C reference board', np.round([v,power,8*power,28+37.8*power],3))


def traces():
    archive = ROOT/'reference-cache/Anser-RevC.zip'
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == '3f31de32ceb03cd8888a0f66cf14c6844c175d9fc00e3a9d8ea786c779d3dc0d'

    def extract(layer, depth):
        # Only this exact plot. Modal inch coordinates and D14 winding.
        data = z.read('spiral_coil_stackable_Rev_C - '+layer+' Copper.gbr').decode().splitlines()
        x = y = 0
        paths = []
        selected = False
        for line in data:
            if line == 'D14*':
                selected = True
            if selected and line == 'D02*':
                break
            if not line.startswith(('X','Y')):
                continue
            for axis, val in re.findall(r'([XY])(\d+)',line):
                if axis == 'X':
                    x = int(val)
                else:
                    y = int(val)
            if not selected:
                prev = (x,y,depth)
                continue
            if 'D02' in line:
                paths.append([])
            elif not paths:
                paths.append([prev])
            paths[-1].append((x,y,depth))
        return paths

    with ZipFile(archive) as z:
        end, start = extract('Top',0)
        bottom, = extract('Bottom',-1.6e-3)
    assert start[0][:2] == bottom[0][:2] == (2857,81)
    assert bottom[-1][:2] == end[0][:2] == (465,2473)
    winding = np.array(start[::-1]+bottom+end)
    winding[:,:2] = (winding[:,:2]-1469)*25.4e-6
    # Same centres and square orientations as fSysSetup.m and fg.build_coils.
    coils = []
    for i,(x,y) in enumerate([(-93.543,93.543),(0,68.55),(93.543,93.543),
                              (-68.55,0),(68.55,0),(-93.543,-93.543),(0,-68.55),(93.543,-93.543)]):
        angle = -np.pi/4 if i in (1,3,4,6) else 0
        a,b = np.cos(angle),np.sin(angle)
        points = winding @ np.array([[a,b,0],[-b,a,0],[0,0,1]]) + [x*.001,y*.001,0]
        coils.append(tuple(points.T))
    return coils


def field():
    # Jaeger (3.17–18) via field_jacobian. Tangent coordinates avoid a polar singularity.
    fg.COILS = traces()
    def B(p):
        return I*fg.b_field(*p)
    normals = []
    for pitch,yaw in product(np.deg2rad([-45,-22.5,0,22.5,45]), repeat=2):
        n = np.array([np.sin(yaw)*np.cos(pitch),-np.sin(pitch),np.cos(yaw)*np.cos(pitch)])
        t = np.array([np.cos(yaw),0,-np.sin(yaw)])
        normals.append((n,t,np.cross(n,t)))
    sigmas = []
    peak = 0
    for p in product(np.linspace(-.05,.05,7),np.linspace(-.05,.05,7),np.linspace(.0856,.1856,7)):
        b = B(p)
        peak = max(peak,np.linalg.norm(b,axis=1).sum())
        deriv = [(B(p+d)-B(p-d))/.0004 for d in np.eye(3)*.0002]
        for n,t,u in normals:
            jac = np.column_stack([d@n for d in deriv]+[b@t,b@u])
            assert np.linalg.matrix_rank(jac)==5
            cov = np.linalg.inv(jac.T@jac)*1e-24
            sigmas.append([1000*np.sqrt(np.trace(cov[:3,:3])),np.rad2deg(np.sqrt(np.trace(cov[3:,3:])))])
    print('Full rank', len(sigmas),'cube peak uT', round(peak*1e6,4))
    print('pT allowed at p95 for 0.15 mm and 0.1 deg',np.round([.15,.1]/np.percentile(sigmas,95,axis=0),3))
    for height in (.057,.0856,.152):
        grid = np.linspace(-.15,.15,61)
        peak,x,y = max((np.linalg.norm(B((x,y,height)),axis=1).sum(),x,y) for x,y in product(grid,grid))
        print('z mm, max sum uT, x/y mm',np.round([height*1000,peak*1e6,x*1000,y*1000],4))


if __name__ == '__main__':
    electrical()
    field()
