# 海克斯大乱斗一图流

[打开网站](https://ol1iv3r.github.io/aram-hex/) · 26.24 · 173 位英雄 · 346 套玩法

默认使用台服名称。用英雄别称、两岸译名、英文、拼音、头像或分路查找英雄。「热门玩法」展示两套出装和海克斯搭配，点海克斯图标可以直接带入「实战选海克斯」。也可以在实战页逐轮输入游戏里的实际选择。输入 SFKS 或 SCMZ 就能找到双发快射／雙重命中。电脑按 / 聚焦搜索，回车选中第一项。

## 数据与推荐方法

- [台服 26.24 版本说明](https://www.leagueoflegends.com/zh-tw/news/game-updates/league-of-legends-patch-26-24-notes/)对应客户端数据 16.24。英雄与原画来自 [Riot Data Dragon](https://developer.riotgames.com/docs/lol)，装备、模式列表、增幅装置与图标来自 [CommunityDragon 16.24](https://raw.communitydragon.org/16.24/)。分路参考 [OP.GG](https://op.gg/lol/champions)，英雄别称结合[腾讯英雄列表](https://game.gtimg.cn/images/lol/act/img/js/heroList/hero_list.js)和手工补充。
- 参考 OP.GG 的全球海克斯大乱斗[装备组合](https://op.gg/lol/modes/aram-mayhem/ahri/items)及[英雄强化推荐](https://op.gg/lol/modes/aram-mayhem/ahri/augments)。伊芙琳、克烈、约里克、厄加特和沃里克的核心样本有限，另参考 [METAsrc 26.24](https://www.metasrc.com/lol/mayhem/champions/kled/build)。每套的六件装备、四个首选和收益说明经过编辑搭配，数字代表阅读顺序。组合没有独立的胜率或选取率统计。
- 实战池按客户端 KIWI 名单收录 244 项。只有对应英雄有选用记录的海克斯才进入后续推荐。每轮根据两套玩法的匹配度、对应品质内排名和已选效果的联动，分别选出六个。排除已选项、已知效果冲突及缺少对应装备的升级项。没有匹配依据时优先第一套。结果用于判断取舍，游戏实际给出的品质和候选由游戏决定。动态技能强化 3176 使用通用名称“强化！”。
- 网页只记录本机上次选择的英雄和服务器。对局选择可以重选，换英雄或刷新页面会清空。

## 维护

纯静态页面，GitHub Pages 从 main 分支的 docs 目录发布。下载后可以直接打开 docs/index.html。本地验证运行 `node scripts/test.cjs`。

版本更新由人工触发。生成脚本需要 Python 3.9+、Node.js 22、curl、sharp、pypinyin 和 opencc-python-reimplemented。升级前检查数据源版本及结构，核对新英雄、物品和海克斯效果。数据抓取结果缓存在 work 目录，仅页面快照入库。

```sh
python3 -m pip install pypinyin==0.55.0 opencc-python-reimplemented==0.1.7
npm install --no-save --no-package-lock sharp
python3 scripts/roster.py 16.24.1
python3 scripts/dictionary.py 16.24
python3 scripts/stats.py --version 16.24.1
python3 scripts/aug_search.py
python3 scripts/compile.py
node scripts/assets.cjs --heroes --gear
node scripts/test.cjs
```

编译前更新 builds 下的逐英雄文本、scripts/synergy.json 以及补丁号。每行由竖线分隔英雄键、玩法、装备 ID、海克斯 ID 和说明。前四项是攻略首选，后四项是推荐系统的同品质参考项。说明中 @ 和 # 分别替换成前两项在当前服务器的名称。旧图标如有变化，资源脚本可以加 `--force`。历史版本页面可能被统计网站覆盖，快照本身无需联网抓取数据。

本项目为玩家制作，与 Riot Games 无隶属关系，未获其背书。League of Legends 及相关名称、原画与游戏图标属于 Riot Games, Inc.
