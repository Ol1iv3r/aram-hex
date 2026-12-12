"""Build the static champion index in work/roster.json.

python3 -m pip install pypinyin==0.55.0 opencc-python-reimplemented==0.1.7
python3 scripts/roster.py [DDragon patch]
"""
import json
from pathlib import Path
import re
import subprocess
import sys

from opencc import OpenCC
from pypinyin import lazy_pinyin

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / 'work'
VERSION = sys.argv[1] if len(sys.argv) > 1 else '16.24.1'
CACHE = WORK / 'roster' / VERSION
CACHE.mkdir(parents=True, exist_ok=True)


def read(name, url):
    target = CACHE / name
    if not target.exists():
        subprocess.run(['curl', '--retry', '2', '-fsSL', url, '-o', str(target)], check=True)
    return target.read_text(encoding='utf-8')


def language(lang):
    source = f'https://ddragon.leagueoflegends.com/cdn/{VERSION}/data/{lang}/champion.json'
    return json.loads(read(f'{lang}.json', source))['data']


zh, tw, en = map(language, ['zh_CN', 'zh_TW', 'en_US'])
assert zh.keys() == tw.keys() == en.keys()
custom = {}
for line in (HERE / 'champion-aliases.txt').read_text().splitlines():
    key, *names = line.split()
    assert key in en and key not in custom and names, key
    custom[key] = names
assert not en.keys() - custom.keys(), 'Add aliases for ' + str(en.keys() - custom.keys())

# QQ's keywords include regional nicknames, old titles and romanization variants.
qq = json.loads(read('tencent.json', 'https://game.gtimg.cn/images/lol/act/img/js/heroList/hero_list.js'))
keywords = {int(h['heroId']): h['keywords'].split(',') for h in qq['hero']}

# OP.GG lists frequently played positions. Keep familiar alternative lanes searchable.
page = read('opgg.htm', 'https://op.gg/lol/champions').replace('\\"', '"')
found = re.findall(r'{"key":"[^"]+","id":[0-9]+,"name":"[^"]+","image_url":[^}]*?"positions":\[[^\]]*\]}', page)
lanes = {row['id']: ['bot' if p == 'ADC' else p.lower() for p in row['positions']]
         for row in map(json.loads, found)}
extra = {
    'top': 'Karma Rengar Sejuani Skarner Smolder',
    'jungle': 'Brand Jax Poppy Trundle Teemo',
    'mid': 'Brand Gragas Heimerdinger Jayce Karma Neeko Rumble Seraphine Tristana Ziggs',
    'bot': 'Senna Seraphine',
    'support': 'Annie Heimerdinger Malphite Mel Veigar Zac',
}
s2t, t2s = OpenCC('s2tw'), OpenCC('t2s')


def aliases(k, cid, primary):
    values = {}
    for word in [*custom[k], *primary, tw[k]['title'], *keywords.get(cid, [])]:
        word = word.strip()
        if word in {'', '娃wa', '阿', 'a', '灵', 'wa', '狂'}:
            continue
        values.setdefault(word.lower(), word)
        if re.search(r'[一-鿿]', word):
            simplified = t2s.convert(word)
            for variant in (simplified, s2t.convert(simplified)):
                values.setdefault(variant.lower(), variant)
            syllables = lazy_pinyin(re.sub('[^一-鿿a-z0-9]', '', simplified.lower()))
            for spelling in [''.join(syllables), ''.join(s[0] for s in syllables)]:
                if len(spelling) > 1:
                    values.setdefault(spelling, spelling)
    return [v for i, v in enumerate(values.values()) if not i or v not in primary]


roster = []
for k in sorted(en, key=lambda k: en[k]['name'].casefold()):
    cid = int(en[k]['key'])
    roles = lanes[cid].copy()
    for lane, champions in extra.items():
        if k in champions.split() and lane not in roles:
            roles.append(lane)
    assert roles and set(roles) <= extra.keys(), k
    # DDragon uses the reverse name/title convention in mainland Chinese.
    cn, name = zh[k]['name'].strip(), zh[k]['title'].strip()
    taiwan, english = tw[k]['name'].strip(), en[k]['name'].strip()
    roster.append(dict(id=cid, key=k, cn=cn, name=name, tw=taiwan, en=english,
                       roles=roles, aliases=aliases(k, cid, [cn, name, taiwan, english, k])))

(WORK / 'roster.json').write_text(json.dumps(roster, ensure_ascii=False, indent=2) + '\n')
print(f'{len(roster)} champions indexed for {VERSION}.')
