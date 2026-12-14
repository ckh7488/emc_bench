"""Create an offline comparison from exported numerical results. No original vendor data is embedded."""
from pathlib import Path
import json,csv,sys
def rows(file):
 with (Path('out')/(file+'.csv')).open() as stream:return list(csv.DictReader(stream))
def table():
 data={}
 for name,fields in [('paired_curves',['MHz','ohm','deg','loss_dB']),('paired_ae_curves',['kHz','ohm','deg','loss_dB'])]:
  for row in rows(name):
   if name=='paired_ae_curves' and (row['case']=='baseline_damped' or row['mode']!='D4'):continue
   if name=='paired_curves' and (float(row['MHz'])>80 or (row['mode'].startswith('S')and float(row['MHz'])>30)):continue
   key=row['mode']+row.get('case','')+('a' if row['model']=='S4P'else 'b')
   data.setdefault(key,[]).append([round(float(row[t]),5)for t in fields])
 for k in ['D4','D2','S4','S2','D4rc','D4baseline','D4rc_damped']:
  assert [r[0] for r in data[k+'a']]==[r[0]for r in data[k+'b']]
 return data
if __name__=='__main__':
 src=Path('model_lab.html.in').read_text()
 html=src.replace('<!--SERIES-->',json.dumps(table(),separators=(',',':')))
 Path(sys.argv[1]if len(sys.argv)>1 else 'work/ISN_M8_Models.html').write_text(html,encoding='utf-8')
