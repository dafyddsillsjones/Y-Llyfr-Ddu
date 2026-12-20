"""Collect official YouTube feeds without an API key. Keep verified archive and daily choices."""
import datetime as dt
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / 'disasters.json'
SOURCES = {
 'Premier League':'UCG5qGWdu8nIRZqJ_GgDwQ-w',
 'MLS':'UCSZbXT5TLLW_i-5W8FZpFsg',
 'Bundesliga':'UC6UL29enLNe4mqwTfAyeNuw',
 'Sky Sports Football':'UCZ7wY7MRDSygp63HIEfdQZA',
 'Serie A':'UCBJeMCIeLQos7wacox4hmLQ',
 'LALIGA':'UCTv-XvfzLX3i4IGWAm4sbmA',
}
NS = {'a':'http://www.w3.org/2005/Atom','yt':'http://www.youtube.com/xml/schemas/2015'}
PATTERN = re.compile(r'\b(own[ -]goals?|howlers?|blunders?|missed penalt(?:y|ies)|penalty miss(?:es)?|open goal miss(?:es)?|goalkeeper errors?|red cards?|autogol(?:es)?|autogolpe|gol en propia puerta|autogol|eigentor(?:e)?)\b', re.I)
ID = re.compile(r'^[A-Za-z0-9_-]{11}$')

def fetch(url):
    request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (Y Llyfr Du; public video feeds)'})
    with urllib.request.urlopen(request,timeout=18) as response:
        return response.read()

def metadata(video_id):
    try:
        result=json.loads(fetch('https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v='+video_id+'&format=json'))
        return result.get('type')=='video'
    except Exception:
        return False

def collect(source):
    name,cid=source
    try:
        root=ET.fromstring(fetch('https://www.youtube.com/feeds/videos.xml?channel_id='+cid))
        items=root.findall('a:entry',NS)
        if not items: raise ValueError('no entries')
        candidates=[]
        for item in items:
            title=item.findtext('a:title',namespaces=NS) or ''
            vid=item.findtext('yt:videoId',namespaces=NS) or ''
            published=item.findtext('a:published',namespaces=NS) or ''
            if ID.fullmatch(vid) and PATTERN.search(title) and metadata(vid):
                candidates.append({'id':vid,'cy':title,'en':title,'source':name,'published':published,'kind':'feed','format':'highlights' if 'highlight' in title.lower() else 'clip'})
        return {'name':name,'count':len(items),'matches':len(candidates),'ok':True},candidates
    except Exception as exc:
        return {'name':name,'ok':False,'error':str(exc)},[]

def choose(data,day):
    if day in data['daily']: return
    # Never reuse a clip until every available clip has appeared. New uploads get priority.
    clips=data['clips']; previous=list(data['daily'].values())
    used=set(previous); unused=[c for c in clips if c['id'] not in used]
    if unused:
        current=sorted([c for c in unused if c['kind']=='feed'],key=lambda c:c.get('published',''),reverse=True)
        picked=(current or unused)[0]
    else:
        last={v:i for i,v in enumerate(previous)}
        picked=min(clips,key=lambda c:last.get(c['id'],-1))
    data['daily'][day]=picked['id']

def main():
    data=json.loads(FILE.read_text())
    now=dt.datetime.now(dt.timezone.utc)
    day=now.astimezone(ZoneInfo('Pacific/Auckland')).date().isoformat()
    with ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(collect,SOURCES.items()))
    existing={c['id']:c for c in data['clips']}
    for status, clips in results:
        print(status)
        for clip in clips: existing.setdefault(clip['id'],clip)
    data['clips']=list(existing.values())
    data['sources']=[s for s,_ in results]
    data['checked']=now.isoformat()
    choose(data,day)
    from news_feed import refresh_news
    data['news']=refresh_news(data.get('news',{}))
    print('News sources:',data['news']['sources'],'items:',len(data['news']['items']))
    from media_feed import refresh_media
    data['media']=refresh_media(data.get('media',{}))
    FILE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print('Archive:',len(data['clips']),'daily:',day,data['daily'][day])
if __name__=='__main__': main()
