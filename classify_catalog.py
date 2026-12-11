"""Classify locally downloaded truck photos using a local Ollama vision model."""
import argparse, base64, json, re
from pathlib import Path
from urllib.parse import unquote
import requests
from refresh_catalog import ROOT, PAT

FIELDS = ['body_casting','body_colors','chassis_color','tire_color','rim_color','engine_color',
          'roll_cage_color','finish','theme','series','release_type','variant']
PHYSICAL = FIELDS[:8]
def classify(row, model):
    paths = list(dict.fromkeys([row.get('image')] + row.get('gallery',[])))
    images = []
    for rel in paths:
        if not rel:
            continue
        path = (ROOT/unquote(rel)).resolve()
        if path.is_relative_to(ROOT/'images') and path.is_file():
            images.append(base64.b64encode(path.read_bytes()).decode())
        if len(images)==4:
            break
    if not images:
        return None
    prompt = ('Classify only the visible toy truck, not packaging or real-world reference vehicles. '
              'Return JSON with these keys: '+', '.join(PHYSICAL)+'. '
              'Use lower-case common color names. body_colors is a list of colors, other fields are strings. '
              'Use null when not clearly visible, and for ambiguous multipacks rather than mixing components. '
              'Do not infer unseen parts. Also return confidence (low, medium, high). '
              'Catalog description: '+row['description'])
    res = requests.post('http://localhost:11434/api/generate', json={
        'model':model,'prompt':prompt,'images':images,'format':'json','stream':False}, timeout=180)
    res.raise_for_status()
    data = json.loads(res.json()['response'])
    cleaned = {}
    for f in PHYSICAL:
        v = data.get(f)
        if f=='body_colors' and isinstance(v,list):
            cleaned[f] = list(dict.fromkeys(x.strip().lower() for x in v if isinstance(x,str) and x.strip())) or None
        elif f!='body_colors' and isinstance(v,str) and v.strip().lower() not in ('unknown','null','n/a',''):
            cleaned[f] = v.strip().lower()
        else:
            cleaned[f] = None
    return cleaned, data.get('confidence','unknown')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',required=True,help='Installed Ollama vision model')
    p.add_argument('--years',nargs='+',type=int)
    p.add_argument('--limit',type=int,default=None)
    p.add_argument('--retry',action='store_true',help='Revisit previously classified records without overwriting known values')
    a=p.parse_args()
    path=ROOT/'index.html'
    text=path.read_text(encoding='utf-8')
    rows=json.loads(PAT.search(text)[2])
    count=0
    for row in rows:
        if a.years and row['year'] not in a.years:
            continue
        if row.get('classification') and not a.retry:
            continue
        if a.limit is not None and count>=a.limit:
            break
        try:
            result=classify(row,a.model)
            if result is None:
                continue
            fields, confidence=result
            meta=row.setdefault('metadata',{})
            for k,v in fields.items():
                if not meta.get(k) and v:
                    meta[k]=v
            row['classification']={'source':'local vision model','model':a.model,
                                   'confidence':confidence if confidence in ('low','medium','high') else 'unknown',
                                   'reviewed':False}
            count+=1
            data=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
            temp=path.with_suffix('.tmp')
            temp.write_text(PAT.sub(lambda m:m[1]+data+m[3],text,count=1),encoding='utf-8')
            temp.replace(path)
            print(row['id'],row['classification']['confidence'],flush=True)
        except (requests.RequestException,ValueError,OSError,KeyError) as exc:
            print('Classification stopped; progress saved:',exc)
            return 1
    print(f'{count} classified; review model-generated attributes before relying on them.')
    return 0
if __name__=='__main__':
    raise SystemExit(main())
