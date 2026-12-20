"""Refresh filtered football news headlines, retaining their source and date."""
import datetime as dt
import email.utils
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from update_disasters import fetch

TEAM_QUERIES = [
 ('Tottenham Hotspur',r'\b(?:tottenham|spurs)\b'),
 ('Wales national football team',r'\b(?:cymru|wales(?:[’\']?s)? (?:national|football|squad|team|manager)|welsh football team|craig bellamy)\b'),
 ('Wrexham AFC',r'\bwrexham\b'),
 ('Napoli football',r'\bnapoli\b'),
 ('Real Betis',r'\b(?:real betis|betis)\b'),
 ('Borussia Dortmund',r'\b(?:borussia dortmund|dortmund|bvb)\b'),
]
# Restrict to official clubs/competitions and established news organisations.
DOMAINS = {'bbc.com','bbc.co.uk','theguardian.com','skysports.com','standard.co.uk','football.london',
 'sportsmole.co.uk','tottenhamhotspur.com','wrexhamafc.co.uk','faw.cymru','uefa.com','sscnapoli.it',
 'realbetisbalompie.es','bvb.de','bundesliga.com','football-italia.net','bulinews.com','theathletic.com',
 'nytimes.com','espn.com','reuters.com','apnews.com','goal.com','sportstar.thehindu.com','sports.yahoo.com',
 'the-independent.com','independent.co.uk','walesonline.co.uk','northwaleschronicle.co.uk','dailypost.co.uk',
 'marca.com','as.com','kicker.de','football-espana.net','laliga.com','legaseriea.it','si.com'}
MEDICAL=re.compile(r'\b(?:injur\w*|suspend\w*|suspension\w*|fitness blow|fitness update|ruled out|sideline\w*|absen\w*|ban(?:ned|s)?)\b',re.I)
BAD=re.compile(r'\b(?:scandal\w*|VAR|own[ -]goal\w*|red card\w*|sent off|penalty controversy|missed penalty|penalty miss|fine[ds]?|points deduction|misconduct|disciplinary|brawl|defeat|beaten|howler|blunder|loses|lost|loss|humiliat\w*)\b',re.I)
EXCLUDE=re.compile(r'\b(?:odds|bet builder|betting tips|prediction|predicted xi|lineups? and odds|rugby|horse racing|basketball)\b',re.I)
def allowed(url):
 host=urllib.parse.urlparse(url).hostname or ''
 return any(host==d or host.endswith('.'+d) for d in DOMAINS)
def collect_team(i, broad=False):
 query,alias=TEAM_QUERIES[i]
 q=query+' when:14d' if broad else query+' (injury OR injured OR suspended OR ban OR scandal OR VAR OR "own goal" OR "red card") when:14d'
 url='https://news.google.com/rss/search?'+urllib.parse.urlencode({'q':q,'hl':'en-GB','gl':'GB','ceid':'GB:en'})
 root=ET.fromstring(fetch(url)); now=dt.datetime.now(dt.timezone.utc); out=[]
 for item in root.findall('.//item'):
  source=item.find('source')
  if source is None or not allowed(source.get('url','')):continue
  title=item.findtext('title') or ''
  name=source.text or ''
  if name and title.endswith(' - '+name):title=title[:-len(name)-3]
  if not re.search(alias,title,re.I) or EXCLUDE.search(title):continue
  link=item.findtext('link') or ''
  if not link.startswith('https://news.google.com/'):continue
  try: published=email.utils.parsedate_to_datetime(item.findtext('pubDate') or '')
  except Exception:continue
  if published.tzinfo is None:published=published.replace(tzinfo=dt.timezone.utc)
  if not now-dt.timedelta(days=21)<=published<=now+dt.timedelta(days=1):continue
  bucket='medical' if MEDICAL.search(title) else 'bad' if BAD.search(title) else 'general' if broad else None
  if not bucket:continue
  out.append({'team':i,'category':bucket,'title':title,'source':name,'link':link,'published':published.isoformat()})
 seen=set(); result=[]
 for row in sorted(out,key=lambda x:x['published'],reverse=True):
  key=re.sub(r'\W+',' ',row['title'].lower()).strip()
  if key not in seen:seen.add(key);result.append(row)
 return result

def refresh_news(previous):
 now=dt.datetime.now(dt.timezone.utc)
 existing=previous.get('items',[]) if isinstance(previous,dict) else []
 buckets=[]; statuses=[]
 # Moderate rate; failed feeds keep previously fetched, dated headlines.
 for i in range(len(TEAM_QUERIES)):
  try:
   rows=collect_team(i)
   try:
    extra=collect_team(i,True)
    seen={re.sub(r'\W+',' ',x['title'].lower()).strip() for x in rows}
    rows.extend(x for x in extra if re.sub(r'\W+',' ',x['title'].lower()).strip() not in seen)
    rows.sort(key=lambda x:x['published'],reverse=True)
   except Exception:
    rows.extend(x for x in existing if x['team']==i and x['category']=='general')
   statuses.append({'team':i,'ok':True,'count':len(rows)})
  except Exception as e:
   rows=[r for r in existing if r['team']==i]
   statuses.append({'team':i,'ok':False,'count':len(rows),'error':str(e)})
  for cat in ('medical','bad','general'):
   buckets.extend([x for x in rows if x['category']==cat][:4])
  time.sleep(0.5)
 return {'checked':now.isoformat(),'sources':statuses,'items':buckets}
