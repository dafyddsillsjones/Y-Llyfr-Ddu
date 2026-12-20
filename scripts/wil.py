"""Generate the Welsh daily bulletin with Bangor University's Piper voice (speaker 2)."""
import csv, io, json, os, subprocess, tempfile
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
from update_disasters import fetch, ROOT, FILE
TEAMS=[('ENG_1_premier-league',['Spurs','Tottenham','Tottenham Hotspur']),('ENG_2_championship',['Wrexham','Wrexham AFC']),('ITA_1_serie-a',['Napoli','SSC Napoli']),('ESP_1_la-liga',['Real Betis','Real Betis Balompié']),('GER_1_bundesliga',['Borussia Dortmund','Dortmund'])]
def latest(spec):
 league,aliases=spec
 try:
  rows=list(csv.DictReader(io.StringIO(fetch('https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/'+league+'/results_2627.csv').decode('utf-8-sig'))))
  rows=[r for r in rows if r['home'] in aliases or r['away'] in aliases]
  rows=[r for r in rows if r['ft_home'].isdigit() and r['ft_away'].isdigit()]
  r=max(rows,key=lambda r:(r['date'],r['time']))
  side='home' if r['home'] in aliases else 'away'
  return [int(r[side+'_'+k]) if r[side+'_'+k].isdigit() else None for k in ('yellow','red','fouls')],r['date']
 except Exception as e:print(league,e);return None
def main():
 day=datetime.now(ZoneInfo('Pacific/Auckland')).date().isoformat()
 data=json.loads(FILE.read_text())
 if data.get('wil',{}).get('day')==day and (ROOT/'wil.mp3').exists():return
 with ThreadPoolExecutor(max_workers=5) as pool: matches=[m for m in pool.map(latest,TEAMS) if m]
 if not matches:
  print('No verified CSV data; retain dated bulletin');return
 sums=[sum(m[0][i] for m in matches if m[0][i] is not None) for i in range(3)]
 counts=[sum(m[0][i] is not None for m in matches) for i in range(3)]
 cy='Wil Williams yma. Croeso i’r Llyfr Du. '
 en='Wil Williams here. Welcome to the Black Book. '
 for i,(c,e) in enumerate([('cardiau melyn','yellow cards'),('cardiau coch','red cards'),('camweddau','fouls')]):
  if counts[i]:cy+=f'{sums[i]} o ran {c}, yng ngemau diweddaraf {counts[i]} o’r clybiau. ';en+=f'{sums[i]} {e} across the latest recorded matches of {counts[i]} clubs. '
 cy+='Wel, bois bach, mae gan y dyfarnwyr ddigon i’w wneud. Nadolig llawen i Oban!'
 en+='Well, lads, the referees have plenty to do. Merry Christmas, Oban!'
 model=os.environ['WIL_MODEL']
 with tempfile.TemporaryDirectory() as tmp:
  wav=Path(tmp)/'wil.wav'; mp3=Path(tmp)/'wil.mp3'
  subprocess.run(['python','-m','piper','-m',model,'-s','2','--length-scale','1.05','--sentence-silence','0.2','-f',str(wav)],input=cy,text=True,check=True)
  subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-b:a','64k',str(mp3)],check=True)
  (ROOT/'wil.mp3').write_bytes(mp3.read_bytes())
 data['wil']=dict(day=day,cy=cy,en=en,coverage=len(matches),latest=max(m[1] for m in matches))
 FILE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
