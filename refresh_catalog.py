"""Refresh releases and download images locally. Run from any directory."""
import argparse, hashlib, json, re, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, quote
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
PAT = re.compile(r'(<script id="catalog-data" type="application/json">\s*)(.*?)(\s*</script>)', re.S)
def filename(u):
    return unquote(urlsplit(u).path.rsplit('/', 1)[-1])
def key(u):
    return filename(u).casefold()
def get(u):
    if urlsplit(u).hostname not in ('brianzpatton.com','www.brianzpatton.com'):
        raise ValueError('Unexpected host')
    time.sleep(.25)
    r = requests.get(u, timeout=45)
    r.raise_for_status()
    return r
def discover(page, year):
    soup = BeautifulSoup(get(page).text, 'html.parser')
    found = {}
    for img in soup.find_all('img', src=True):
        u = urljoin(page, img['src'])
        if not re.match(rf'SM[-_ ]*{year}[-_ ].*\.(jpg|jpeg|png|webp)$', filename(u), re.I):
            continue
        cell = img.find_parent('td')
        lines = list(cell.stripped_strings) if cell else []
        desc = ' • '.join(lines) or img.get('alt') or Path(filename(u)).stem
        found.setdefault(key(u), (u, lines[0] if lines else desc, desc))
    return found
def merge(rows, year, releases, page):
    known = {key(r.get('image') or ''): r for r in rows if r['year']==year and r.get('image')}
    added = 0
    for k, (u, title, desc) in releases.items():
        r = known.get(k)
        if r is None:
            for old in rows:
                words = {'2025_fire_ice_dragon_zombie': ('fire','ice','dragon','zombie'),
                         '2025_fire_ice_grave_digger_w_whiplash': ('fire','ice','grave','digger','whiplash')}.get(old['id'])
                if year==2025 and words and not old.get('image') and all(w in desc.lower() for w in words):
                    r = old
                    break
        if r is None:
            r = dict(id=f'{year}_source_'+hashlib.sha256(k.encode()).hexdigest()[:20], year=year,
                     name=title, description=desc, gallery=[], metadata={})
            rows.append(r)
            added += 1
        r['image'] = r.get('image') or quote(f'images/{year}/{filename(u)}', safe='/')
        r['gallery'] = list(dict.fromkeys([r['image']] + r.get('gallery',[])))
        r['source_url'], r['source_image'] = page, u
        known[k] = r
    return added
def main():
    p = argparse.ArgumentParser()
    p.add_argument('--years', nargs='+', type=int, default=[2025,2026])
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--catalog-only', action='store_true')
    a = p.parse_args()
    path = ROOT/'index.html'
    text = path.read_text(encoding='utf-8')
    rows = json.loads(PAT.search(text)[2])
    failures = 0
    for year in sorted(set(a.years)):
        page = f'https://brianzpatton.com/SpinMaster/{year}/index.html'
        try:
            found = discover(page, year)
            if not found:
                raise ValueError('No matching thumbnails; source layout may have changed')
            print(year, len(found), 'found;', merge(rows,year,found,page), 'new')
        except (requests.RequestException, ValueError) as e:
            print(year,e)
            failures += 1
            continue
        if not (a.dry_run or a.catalog_only):
            for r in rows:
                if r['year']!=year or not r.get('source_image'):
                    continue
                try:
                    dest = (ROOT/unquote(r['image'])).resolve()
                    if not dest.is_relative_to(ROOT/'images'):
                        raise ValueError('Invalid image path')
                    if dest.is_file() and dest.stat().st_size:
                        continue
                    response = get(r['source_image'])
                    if not response.headers.get('Content-Type','').startswith('image/'):
                        raise ValueError('Not an image')
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    tmp = dest.with_suffix(dest.suffix+'.part')
                    tmp.write_bytes(response.content)
                    tmp.replace(dest)
                except (requests.RequestException, ValueError, OSError) as e:
                    failures += 1
                    print(r['id'],e)
    if not a.dry_run:
        assert len({r['id'] for r in rows})==len(rows)
        rows.sort(key=lambda r:r['year'])
        data=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
        tmp=path.with_suffix('.tmp')
        tmp.write_text(PAT.sub(lambda m:m[1]+data+m[3],text,count=1),encoding='utf-8')
        tmp.replace(path)
    return int(bool(failures))
if __name__=='__main__':
    raise SystemExit(main())
