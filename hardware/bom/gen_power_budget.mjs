// Run from repository root with Node and @oai/artifact-tool. Set SKILL_TOOLS to
// the Spreadsheet skill's container_tools directory for the saved-file checks.
import fs from 'node:fs/promises'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool'
const base = 'hardware/bom/BRD-01_Power_and_Current_Budget'
const tones = (await fs.readFile('hardware/brd-01/kicad/dds-operating-points.csv', 'utf8')).trim().split('\n').slice(1).map(row=>Number(row.split(',')[3]))
assert(tones.length===8 && tones.every(x=>x>0 && x<2.15))
const w = Workbook.create()
const tabs = ['Summary','Rails','Loads','Drivers','Regulators','Verification']
const [s,r,l,d,g,v] = tabs.map(n=>w.worksheets.add(n))
const limits = {}
function table(sheet,title,widths,rows,headers=[5]){
  const last=String.fromCharCode(65+widths.length)
  const end=rows.length+4
  const range=addr=>sheet.getRange(addr)
  limits[sheet.name]=[last,end]
  sheet.showGridLines=false
  const body=range('A2:'+last+end)
  body.format.font={name:'Helvetica Neue',size:10,color:'#1E3547'}
  body.format.verticalAlignment='center'
  body.format.rowHeight=14
  range('A2').format.columnWidth=2.83203125
  widths.forEach((width,i)=>sheet.getCell(1,i+1).format.columnWidth=width)
  range('B2').values=[[title]]
  range('B2').format.font={name:'Helvetica Neue',size:14,bold:true,color:'#154960'}
  range('B2').format.rowHeight=24
  range('B2:'+last+'2').format.borders={bottom:{style:'thin',color:'#8CB4C2'}}
  range('B3').values=[[sheet.name]]
  rows.forEach((row,i)=>{
    const y=i+5
    if(!row.length)return
    const line=sheet.getRangeByIndexes(y-1,1,1,row.length)
    line.write([row])
    if(headers.includes(y)){
      range('A'+y).values=[['x']]
      range('A'+y).format.font.color='#BEC8CF'
      line.format.fill='#F2F2F2'
      line.format.font.bold=true
      line.format.horizontalAlignment='center'
    }else row.forEach((value,j)=>{
      const cell=sheet.getCell(y-1,j+1)
      if(typeof value==='number'){
        cell.format.fill='#FFF3CF'
        cell.format.font.color='#173DB7'
      }
      if(String(value).startsWith('=')){
        cell.format.font.color=String(value).includes('!')?'#08734E':'#111111'
        cell.setNumberFormat('#,##0.00')
      }
    })
  })
}
table(l,'Component currents by supply',[18,33,11,14,14,15,15,44],[
 ['Supply','Consumer','Count','Typ mA/ea','High mA/ea','Typ mA','High mA','Basis in design estimates'],
 ...[
 ['+5VA','U403 AVDD1',1,18.2,20.3,'Input precharge, fast mode'],
 ['+5VA','U403 AVDD2',1,18.8,20.3,'Fast mode'],
 ['+5VA','U405 and U407',4,1.25,1.38,'Four ADA4940 amplifier channels'],
 ['+5VA','ADC input drive',1,1,2,'Estimated aggregate'],
 ['+5VA','AVDD1 alternative',1,28.8,32.5,'Replaces row 6 with reference buffers'],
 ['+5V_EXC','U303 DAC80508',1,5,6,'Internal reference enabled'],
 ['+5V_EXC','DAC output drive',1,2,4,'Estimated aggregate'],
 ['+5V_EXC','U701 to U1401, step 100',8,10.5,17,'LTC1563-2 high speed at 4.75 V'],
 ['+5V_EXC','Filter outputs',1,4,8,'Estimated aggregate'],
 ['+3.3V','U403 IOVDD',1,null,46.8,'Fast mode, wideband'],
 ['+3.3V','U503 VCCO',1,15,30,'Running estimate'],
 ['+3.3V','U501 FT231X',1,null,8.4,'VCC and VCCIO'],
 ['+3.3V','U502 and Y501',1,null,40,'Flash and clock estimate'],
 ['+3.3V','Logic and pull-ups',1,null,5,'Retains legacy design allowance'],
 ['+3.3V','U503 startup VCCO',1,null,164,'Replaces running VCCO at startup'],
 ['+1V0_FPGA','U503 core and BRAM',1,370,800,'Design allowance before synthesis'],
 ['+1V8_FPGA','U503 auxiliary',1,100,200,'Design allowance before synthesis'],
 ['+15 V raw','Amplifiers on +12VA',1,39,46.8,'Excludes eight U702–U1402 positive supplies'],
 ['−15 V raw','Amplifiers on −12VA',1,47,56.4,'BOM ledger, fully populated'],
 ['+15 V raw','U202 LT3045-1',1,2.3,null,'BOM ledger, nominal operating current'],
 ['−15 V raw','U205 LT3093',1,2.35,null,'BOM ledger, nominal operating current'],
 ['+5VA','U401 ADR4540',1,0.7,0.95,'ADR4540 Table 5'],
 ['+5VA','U402 OPA192',1,1,1.2,'OPA192 quiescent current'],
 ['+5VA','Reference supply reserve',1,0.1,3,'U409, U410 and steady reference drive allowance'],
 ['+15 V raw','U702 to U1402, step 100',8,1,1.2,'PI amplifiers on U203 positive output']
 ].map(([rail,name,n,a,b,note],i)=>[rail,name,n,a,b,a===null?null:'=D'+(i+6)+'*E'+(i+6),b===null?null:'=D'+(i+6)+'*F'+(i+6),note]),
 [],['Blank current cells indicate unavailable figures. Ch3 U408 stays unpopulated on the first build.'],
 ['The isolated supply screen retains all three INA163 loads and excludes signal drive.']
])
l.freezePanes.freezeRows(5)
table(r,'Rail demand and conversion losses',[24,14,15,15,16,17,17,48],[
 ['Output','V','Typical mA','Budget mA','Typical W','Budget W','Capacity mA','Basis in design estimates'],
 ...[
 ['+1V0_FPGA',1,'=Loads!G21','=Loads!H21',3000,'U208 core and BRAM'],
 ['+1V8_FPGA',1.8,'=Loads!G22','=Loads!H22',3000,'U209 auxiliary'],
 ['+3.3V',3.3,130,400,3000,'U206 design allowance, see rows 19–20'],
 ['+5V_EXC',5,'=SUM(Loads!G11:G14)',190,1000,'U204 includes reserve above 154 mA'],
 ['+5VA',5,'=SUM(Loads!G6:G9)+SUM(Loads!G27:G29)',80,1000,'U201 includes reserve above 60.32 mA']
 ].map(([name,volts,typ,high,cap,note],i)=>[name,volts,typ,high,'=C'+(6+i)+'*D'+(6+i)+'/1000','=C'+(6+i)+'*E'+(6+i)+'/1000',cap,note]),
 [],['Buck efficiency',0.85],['Buck output W',null,null,null,'=SUM(F6:F8)','=SUM(G6:G8)'],
 ['+6V23','=Regulators!F6','=F13/$C$12/C14*1000+SUM(D9:D10)','=G13/$C$12/C14*1000+SUM(E9:E10)','=C14*D14/1000','=C14*E14/1000',4000,'U207 feeds three bucks and both LDOs'],
 [],['Component check','Unit','Typical','High','Budget','Spare',null,'Interpretation'],
 ['Receiver','mA','=SUM(Loads!G6:G9)+SUM(Loads!G27:G29)','=SUM(Loads!H7:H10)+SUM(Loads!H27:H29)','=E10','=F17-E17',null,'High includes reference buffers'],
 ['Excitation','mA','=D9','=SUM(Loads!H11:H14)','=E9','=F18-E18'],
 ['Digital running','mA',null,'=SUM(Loads!H15:H19)','=E8','=F19-E19'],
 ['Digital startup','mA',null,'=E19-Loads!H16+Loads!H20','=E8','=F20-E20'],
 [],['U203 raw output','Unit','Typical','Screen','Rating','Residual',null,'BOM ledger, ±12VA load check'],
 ['Positive','mA','=Loads!G23+Loads!G25+Loads!G30','=Loads!H23+Loads!G25+Loads!H30',200,'=F23-E23',null,'Excludes dynamic loads'],
 ['Negative','mA','=Loads!G24+Loads!G26','=Loads!H24+Loads!G26','=F23','=F24-E24',null,'Both LDO currents are nominal'],
 [],['Excitation LDO loss','W',null,'=(C14-C9)*E9/1000'],['Receiver LDO loss','W',null,'=(C14-C10)*E10/1000'],
 ['U207 input estimate','mA',150,350,null,null,null,'15 V source current for U207 only, §3']
],[5,16,22])
r.getRange('C12').setNumberFormat('0%')
r.getRange('G17:G24').conditionalFormats.add('cellIs',{operator:'lessThan',formula:0,format:{fill:'#FFDADA'}})
table(d,'Eight-channel sine drive and adapter estimate',[23,16,18,20,21,16,16,17,18],[
 ['Parameter','Value','Unit','Source'],
 ['Adapter',15,'V','System schematic §2, ME60A1503F01'],
 ['Adapter rating',60,'W','System schematic §2'],
 ['Channels',8,'channels','U703 to U1403 in steps of 100'],
 ['Other circuits',6,'W','System schematic §2, approximate aggregate'],
 ['Loss allowance',3,'W','System schematic §2, estimated'],
 ['Coil resistance',2.9,'Ω','System schematic, one-channel load test'],
 ['Shunt resistance',1,'Ω','Two parallel 2 Ω parts per channel'],
 ['Trip note',252.665,'mA peak','Nominal positive crossing with sense offset network'],
 ['Clamp note',254.237,'mA peak','11.8 kΩ, 7.5 V nominal programming voltage'],
 [],['Comparison','RMS mA','Peak mA','Driver W','Board W','Input A','Spare W','Coil W/ea','Shunt W/ea'],
 ...[['Operating target',150,'=C17*SQRT(2)'],['Half drive','=C17/2','=C18*SQRT(2)'],['Drive off',0,0]].map(([name,rms,peak],i)=>{
 const y=i+17
 return [name,rms,peak,'=C'+y+'*$C$8*$C$6/1000','=E'+y+'+SUM($C$9:$C$10)','=F'+y+'/$C$6','=$C$7-F'+y,'=(C'+y+'/1000)^2*$C$11','=(C'+y+'/1000)^2*$C$12']
 }),
 [],['The source uses rail voltage times coil RMS current as a planning proxy. Actual input current and junction heat require measurement.'],
 ['The aggregate allowances already cover auxiliary circuits and losses. Do not add the rail subtotals a second time.'],
 ['Only the 150 mA RMS case is the design target. Lower levels show the planning proxy before driver idle current.'],
 ['The 100 mm cube is a test target. Field strength, tracking error and temperature require measurements.'],
 [],['Peak comparison','Peak mA','Trip gap mA','Clamp gap mA','Fuse gap A'],
 ...[17,18,19].map(y=>['=B'+y,'=D'+y,'=$C$13-D'+y,'=$C$14-D'+y,'=$C$31-G'+y]),
 [],['Fuse insert A',3.15,'F201','BOM ledger, PROT. Static difference only. Check inrush and time-current behavior.']
 ,[],['Tone kHz','R Ω','L µH','Series µF','Path Ω','Path Vpk','DAC Vpk','Margin V','Shunt Ω'],
 ...Array.from({length:8},(_,i)=>{
 const y=i+34
 return [20+2*i,'=$C$11',79,22,'=SQRT((C'+y+'+J'+y+')^2+(2*PI()*B'+y+'*D'+y+'/1000-1000/(2*PI()*B'+y+'*E'+y+'))^2)','=F'+y+'*$D$17/1000','=$C$17/150*'+tones[i],'=2.15-H'+y,'=$C$12']
 }),
 [],['Ideal DAC estimate includes sample hold and scales the model from tools/check_brd01_analog.py. R, L and C edits affect only path columns.']
],[5,16,26,33])
d.getRange('D27:F29').conditionalFormats.add('cellIs',{operator:'lessThan',formula:0,format:{fill:'#FFDADA'}})
table(g,'Regulator setpoints, startup and ripple',[25,17,17,17,17,18,56],[
 ['Regulator','Ref V','Upper kΩ','Lower kΩ','Output V','MHz','Power tree v2 §4'],
 ['U207 TPSM63604',1,52.3,10,'=C6*(1+D6/E6)',1.024,'Synchronized after FPGA configuration'],
 ['U208 TPS62130A',0.8,4.99,20,'=C7*(1+D7/E7)',1.25,'Starts at 2.5 MHz until PG_1V0 rises'],
 ['U209 TPS62130A','=C7',24.9,20,'=C8*(1+D8/E8)',2.5,'Enabled by PG_1V0'],
 ['U206 TPS62130A','=C7',61.9,20,'=C9*(1+D9/E9)','=G8','Enabled by PG_1V8'],
 ['U207 UVLO rise',1.263,1000,118,'=C10*(1+D10/E10)',null,'Input threshold'],
 ['U207 UVLO fall',0.91,'=D10','=E10','=C11*(1+D11/E11)'],
 ['R335 and R337',3.3,52.3,10,'=C12*E12/(D12+E12)',null,'TRIP_REF divider, see §9'],
 [],['Startup','C nF','V','Charge µA','Ramp ms','Elapsed ms','Power tree v2 §5'],
 ['PG_6V',null,null,null,null,6,'Approximate first power-good event'],
 ['PG_1V0',3.3,1.25,2.5,'=C16*D16/E16','=G15+0.05+0.95*F16','50 µs delay plus 95% ramp'],
 ['PG_1V8',null,null,null,'=F16','=G16+0.05+0.95*F17'],
 ['3.3 V good',null,null,null,'=F16','=G17+0.05+0.95*F18'],
 [],['Ripple propagation','Input µV pp','Gain dB','Output µV pp',null,null,'Power tree v2 §6 at 1.024 MHz'],
 ['Damped LC',10000,-59.18,'=C21*10^(D21/20)',null,null,'Ideal filter only, 22 µF and 100 µF'],
 ['TPS7A4701','=E21',-55,'=C22*10^(D22/20)',null,null,'Excludes magnetic and ground coupling']
],[5,14,20])
g.getRange('F6:F12').setNumberFormat('0.000')
table(v,'Open measurements and rejected alternatives',[26,89,38],[
 ['Topic','Review item','Design record'],
 ['Input protection','F201 holds a separate 3.15 A time-delay 0001.2509 insert. Verify inrush and derating.','BOM ledger, PROT'],
 ['Surge','Test D201 clamp and F202 branch fuse coordination at 15 V.','BOM ledger, PROT'],
 ['Current protection','Verify LMH6321 clamp and comparator. Calibrate each tone from zero.','Power tree §9'],
 ['ADC reference','Check U409 and U410. Measure REF minus AVDD1 on every power edge. Maximum +0.3 V.','Power tree §7 C7'],
 ['Isolated converter','Measure both outputs at idle, startup and eight-tone drive. Check converter spurs.','Power tree §7 C5'],
 ['Thermal','Measure each LMH6321 and board temperature. Verify capacitor ripple and heating.','Driver requirements §6'],
 ['Startup','Confirm U207 lock after 2048 cycles and check all three FPGA rail ramps.','Power tree §§5–7'],
 ['FPGA','Update the estimates after synthesis. The Pico draws no power from BRD-01.','Power tree §3 and #37'],
 ['TPSM53604','Rejected because light-load bursts may enter the 20–34 kHz band.','Power tree §2'],
 ['5.3 V excitation','Rejected for DAC headroom. Retain 5 V and the 0.3–4.6 V tone limits.','Power tree §7 D2'],
 ['TPS62132','Fixed 3.3 V option. Keeping TPS62130A avoids another part number.','Power tree §4'],
 [],['Design record','Repository source'],
 ['Electrical revision','docs/phase2/brd01_150mA.md'],
 ['BOM ledger','hardware/brd-01/kicad/bom-to-cad.md'],
 ['System schematic','docs/phase2/system_schematic.md'],
 ['Driver requirements','docs/phase2/driver_power_requirements.md'],
 ['Current references','hardware/brd-01/kicad/reference-map.csv'],
 ['First build','hardware/bom/BOM_BRD-01.csv, U408 excluded under decision #35']
],[5,18])
table(s,'BRD-01    150 mA RMS per coil    100 × 100 × 100 mm',[24,17,17,16,16,16,18,20],[
 ['Drive case','RMS mA/ch','Peak mA/ch','Driver W','Board W','Input A','Adapter W','Spare W'],
 ...[17,18,19].map(y=>['=Drivers!B'+y,'=Drivers!C'+y,'=Drivers!D'+y,'=Drivers!E'+y,'=Drivers!F'+y,'=Drivers!G'+y,'=Drivers!C7','=Drivers!H'+y]),
 [],['The adapter figures are estimates. Verify trip current, clamp and temperatures before continuous operation.'],
 ['Ch3 is unpopulated on the first build. The isolated supply screen below assumes all receiver paths are fitted.'],
 [],['Rail','Nominal V','Typical mA','Budget mA','Typical W','Budget W','Capacity mA','Regulator'],
 ...[6,7,8,9,10,14].map((y,i)=>[...'BCDEFGH'].map(c=>'=Rails!'+c+y).concat(['U208','U209','U206','U204','U201','U207'][i])),
 [],['U203 raw output','Screen mA','Rating mA','Residual mA'],
 ['Positive','=Rails!E23','=Rails!F23','=Rails!G23'],
 ['Negative','=Rails!E24','=Rails!F24','=Rails!G24'],
 [],['Raw converter margin only. U202 and U205 limit near 100 mA. Verify startup, ripple and thermal performance.'],
 ['The 6.23 V rail supplies the five rows above it. Its budget includes buck conversion losses.'],
 ['LDO capacity is the device rating. Verify thermal and dropout limits. See Rails rows 17 and 18 for budget margins.']
],[5,13,21])
s.getRange('B6:I6').format.font.bold=true
s.getRange('B6:I6').format.fill='#E1F0F1'
s.getRange('B19:I19').format.font.bold=true
s.getRange('B19:I19').format.fill='#E1F0F1'
for(const sheet of [s,r,l,d,g,v])sheet.getRange('B5:B'+limits[sheet.name][1]).format.horizontalAlignment='left'
for(const n of [160,150]){
 d.getRange('C17').values=[[n]]
 w.recalculate()
 assert(Math.abs(s.getRange('F6').values[0][0]-(n*0.12+9))<1e-6)
 assert(Math.abs(s.getRange('E22').values[0][0]-141.3)<1e-6)
}
assert(Math.abs(d.getRange('G41').values[0][0]-3.63043)<0.001)
assert(Math.abs(d.getRange('F27').values[0][0]-1.35)<1e-6)
console.log((await w.inspect({kind:'table',range:'Summary!B5:I8',include:'values,formulas'})).ndjson)
console.log((await w.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!',options:{useRegex:true,maxResults:20}})).ndjson)
const roles=[], checks=[]
for(const name of tabs){
 const [last,end]=limits[name]
 roles.push('--print-output',name)
 checks.push('--title',name+'!B2:'+last+'2','--gutter',name+'!A')
 if(process.env.PREVIEW){
 const blob=await w.render({sheetName:name,range:'A1:'+last+end,scale:0.85,format:'png'})
 await fs.writeFile(process.env.PREVIEW+'/'+name+'.png',new Uint8Array(await blob.arrayBuffer()))
 }
}
const out=await SpreadsheetFile.exportXlsx(w)
await out.save(base+'.xlsx')
await fs.rm(base+'.xlsx.inspect.ndjson',{force:true})
const rows=s.getRange('B5:I27').values
await fs.writeFile(base+'.csv',rows.map(row=>row.map(x=>x==null?'':typeof x==='number'?+x.toFixed(5):JSON.stringify(x)).join(',')).join('\n')+'\n')
if(process.env.SKILL_TOOLS){
 const check=(cmd,...args)=>execFileSync('python3',[process.env.SKILL_TOOLS+'/'+cmd+'.py',base+'.xlsx',...args],{stdio:'inherit'})
 check('set_default_font','--middle',...roles)
 check('check_style','--middle',...roles,...checks)
 check('check_formulas','--direct-link','Summary!B6:I8')
}
