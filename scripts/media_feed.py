"""Refresh public podcast and video metadata, plus attributed football gossip."""
import datetime as dt, email.utils, re, urllib.parse, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from update_disasters import fetch, NS, ID
from news_feed import allowed, EXCLUDE
PODS=[
 ('coridor','Y Coridor Ansicrwydd','https://podcasts.files.bbci.co.uk/p07jh2vj.rss','https://www.bbc.co.uk/programmes/p07jh2vj'),
 ('rest','The Rest Is Football','https://feeds.megaphone.fm/GLT8847082992','https://www.therestisfootball.com/')]
def iso(value):
 return email.utils.parsedate_to_datetime(value).isoformat()
def https(url):
 return url.replace('http://','https://',1) if url.startswith('http://') else url
def podcast(spec):
 key,name,url,site=spec
 root=ET.fromstring(fetch(url))
 items=[]
 for x in root.findall('./channel/item')[:4]:
  enc=x.find('enclosure')
  if enc is None:continue
  audio=https(enc.get('url',''))
  if not audio.startswith('https://'):continue
  link=https(x.findtext('link') or site)
  items.append(dict(title=x.findtext('title'),published=iso(x.findtext('pubDate')),audio=audio,link=link if link.startswith('https://') else site))
 if not items:raise ValueError('No episodes')
 return dict(name=name,site=site,items=items)
def chrismd():
 root=ET.fromstring(fetch('https://www.youtube.com/feeds/videos.xml?channel_id=UCQ-YJstgVdAiCT52TiBWDbg'))
 rows=[]
 for x in root.findall('a:entry',NS)[:6]:
  vid=x.findtext('yt:videoId',namespaces=NS)
  if vid and ID.fullmatch(vid):rows.append(dict(id=vid,title=x.findtext('a:title',namespaces=NS),published=x.findtext('a:published',namespaces=NS)))
 if not rows:raise ValueError('No videos')
 return dict(name='ChrisMD',site='https://www.youtube.com/@chrismd10',items=rows)
def gossip():
 url='https://news.google.com/rss/search?'+urllib.parse.urlencode(dict(q='football (transfer rumours OR transfer gossip OR dressing room rumours OR manager speculation) when:7d',hl='en-GB',gl='GB',ceid='GB:en'))
 root=ET.fromstring(fetch(url))
 rows=[]; seen=set()
 for x in root.findall('.//item'):
  s=x.find('source'); title=x.findtext('title') or ''; link=x.findtext('link') or ''
  if s is None or not allowed(s.get('url','')) or EXCLUDE.search(title) or not link.startswith('https://news.google.com/'):continue
  name=s.text or ''
  if title.endswith(' - '+name):title=title[:-len(name)-3]
  # Explicitly speculative sport-related headlines, not private-life allegations.
  if not re.search(r'\b(?:transfer|rumou?rs?|gossip|linked|eyeing|keen|target|interest|could|reportedly)\b',title,re.I): continue
  if re.search(r'\b(?:arrest|rape|assault|abuse|criminal|affair|divorce|drug|sex|death|died)\b',title,re.I):continue
  key=re.sub(r'\W+',' ',title.lower())
  if key in seen:continue
  try:pub=iso(x.findtext('pubDate'))
  except Exception:continue
  seen.add(key);rows.append(dict(title=title,link=link,source=name,published=pub))
 return dict(name='Google News',items=sorted(rows,key=lambda x:x['published'],reverse=True)[:12])
def refresh_media(previous):
 now=dt.datetime.now(dt.timezone.utc).isoformat()
 results={}
 jobs={'coridor':lambda:podcast(PODS[0]),'rest':lambda:podcast(PODS[1]),'chrismd':chrismd,'gossip':gossip}
 def run(key):
  try:return key,dict(jobs[key](),ok=True,checked=now)
  except Exception as e:return key,dict(previous.get(key,{}),ok=False,attempted=now,error=str(e))
 with ThreadPoolExecutor(max_workers=4) as ex:results=dict(ex.map(run,jobs))
 for k,v in results.items():print(k,v.get('ok'),len(v.get('items',[])),v.get('error',''))
 return results
