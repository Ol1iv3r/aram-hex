"""Compile a snapshot. No external network or runtime dependencies on the site."""
import json
import sys
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
load=lambda key:json.loads((root / 'work' / (key+'.json')).read_text())
roster, dictionary, stats=map(load,['roster','dictionary','stats'])
output={'patch':'26.24','heroes':roster,'items':{},'augments':{}}
pool=set(load('kiwi'))
aliases = load('aug-search') if (root/'work/aug-search.json').exists() else {}
output['augments']={str(i):{**{k:dictionary['augments'][str(i)][k] for k in ('en','tw','cn','tier')},
                           'aliases':aliases.get(str(i),[])} for i in sorted(pool)}
by_key=defaultdict(list)
preview='--preview' in sys.argv
for path in sorted((root/'builds').glob('*.txt')):
    for n,line in enumerate(path.read_text().splitlines(),1):
        if not line.strip(): continue
        key,title,gear,augs,tip=line.split('|')
        items=list(map(int,gear.split()))
        augments=list(map(int,augs.split()))
        msg=f'{path.name} {n} {key} {title}'
        assert len(items)==len(set(items))==6 and len(augments)==len(set(augments))==8,msg
        assert tip.count('@')==1 and tip.count('#')==1,msg
        tiers=[dictionary['augments'][str(i)]['tier'] for i in augments]
        assert tiers[:4]==tiers[4:] and set(tiers)=={1,2,3},msg
        upgrades={1318:3157,1320:6676,1336:3031,2140:3074,2143:6610,2157:6333,3150:4646}
        assert all(upgrades[a] in items for a in augments if a in upgrades), msg
        assert len(set(items)&{3006,3008,3009,3020,3047,3111,3158})==(0 if key == 'Yuumi' else 1),msg
        assert set(augments) <= pool,msg
        for i in items:
            detail=dictionary['items'][str(i)]
            assert detail['tw'] and detail['cn'],msg
            output['items'][str(i)]={k:detail[k] for k in ('tw','cn')}
        missing=set(augments)-{x['id'] for x in stats[key]['augs']}
        if missing:
            print(msg,missing)
            assert preview
        by_key[key].append(dict(title=title,items=items,augments=augments,tip=tip))
for hero in roster:
    bs=by_key[hero['key']]
    if not preview:
        assert len(bs)==2 and bs[0]['title']!=bs[1]['title'] and bs[0]['items']!=bs[1]['items'] and bs[0]['augments'][0]!=bs[1]['augments'][0],hero['key']
    hero['builds']=bs
    # OP.GG orders by recommendation tier and popularity. Only retain
    # in-mode picks for this hero. Empty weights don't count as played.
    hero['rank']=[a['id'] for a in stats[hero['key']]['augs'] if a['id'] in pool and a['popular']>0]
    for tier in (1,2,3):
        assert sum(output['augments'][str(i)]['tier']==tier for i in hero['rank'])>=12
synergy=root/'scripts/synergy.json'
if synergy.exists(): output['synergy']=json.loads(synergy.read_text())
if not preview:
    assert 'synergy' in output and all(str(i) in aliases for i in pool)
if not preview: assert len(roster)==len(stats)==len(by_key) and set(by_key)==set(stats)
(root/'docs/data.js').write_text('window.ARAM = '+json.dumps(output,separators=(',',':'),ensure_ascii=False)+'\n')
print(len(roster),'heroes',sum(len(x) for x in by_key.values()),'builds',len(output['items']),'items',len(output['augments']),'augments')
