"""Generate local Mayhem augment search aliases after stats.py and dictionary.py."""
import json
from pathlib import Path
import re

from opencc import OpenCC
from pypinyin import lazy_pinyin

WORK = Path(__file__).resolve().parents[1] / "work"
SIMP = OpenCC("t2s")
TRAD = OpenCC("s2t")
TAIWAN = OpenCC("s2tw")

# Nicknames and regional variants. IDs distinguish augments with similar names.
EXTRA = {
    1001: "泰坦 泰坦坚决", 1002: "发明家 装备急速", 1004: "回归基本 基本功",
    1005: "救护车", 1006: "老剑姬 剑姬大招 剑舞", 1011: "大招免伤",
    1018: "巨像 巨像勇气 巨象", 1019: "位移急速", 1020: "黎明 黎明使者",
    1022: "攻速", 1025: "自爆", 1029: "虚幻 技能特效", 1030: "尤里加",
    1034: "法术盾", 1036: "普攻灼烧", 1037: "急救包", 1041: "歌利亚 歌利娅 大巨人",
    1045: "炼狱 导管 灼烧", 1046: "火龙魂 火龙", 1048: "珠光 法爆 法暴 技能暴击 法术暴击 宝石护手",
    1054: "双修", 1057: "土龙魂 土龙", 1058: "秘术拳 冲拳", 1060: "水龙魂 水龙",
    1061: "回旋镖 回力镖 hlokb", 1068: "循环 技能急速", 1071: "金瞄准镜 金瞄准 金射程 金镜",
    1077: "暴击吸血", 1079: "交响乐 致命节奏 征服者", 1081: "踢踏",
    1084: "双穿 穿针", 1088: "双大 双大招 双R 大招刷新 刷新大招",
    1104: "召唤物 召唤大师 仆从", 1112: "大招免控", 1113: "狙神 老练 狙击手",
    1115: "彩瞄准镜 彩瞄准 彩射程 彩镜", 1129: "神射",
    1133: "飞弹 魔法导弹 魔法飞弹 魔法飞彈 飞弹流", 1138: "全能吸血",
    1152: "心之钢 心钢 心刚 钢化 钢化之心", 1156: "大帽子 巫师帽 金身帽",
    1170: "银瞄准镜 银瞄准 银射程 银镜", 1181: "重击手", 1194: "变羊",
    1195: "巨杀", 1205: "AD转AP 物转法", 1206: "AP转AD 法转物",
    1211: "杀戮时间", 1214: "旋转 旋转制胜 旋转致胜", 1225: "双刀",
    12317: "潘多拉 潘多拉的盒子", 1237: "银转金", 1238: "金转彩 棱镜",
    1318: "金身 升级金身 沙漏", 1319: "日炎", 1320: "收集 收藏家",
    1322: "金克丝被动", 1328: "暴击攻速", 1329: "大雪球 雪球",
    1336: "无尽 IE 升级无尽", 1343: "鞋子 鞋王", 1348: "双闪 双闪现",
    1353: "坦克引擎 大引擎", 1358: "tanqiu tq tanzhutai tzt",
    1372: "猫咪找妈妈", 1373: "小引擎", 1389: "大龙 巴龙", 1390: "小法被动 叠法强",
    1414: "水豚 卡皮巴拉", 1416: "科技龙魂 电龙魂 电龙", 1420: "琴女 琴女光环",
    1424: "问号 三个问号 敌人消失 信号 ping", 1996: "耀光 咒刃",
    2003: "魄罗王 poluozhiwangdetantiao plzwdtt", 2010: "双发 szmz shuangzhongmingzhong",
    2031: "安妮熊 提伯斯", 2042: "草丛", 2104: "元气弹", 2109: "复位技能 回到原位",
    2111: "棒 当头棒喝", 2119: "大炮 回城炮", 2126: "重装 重新装填 zhongxinzairu zxzr", 2132: "果汁盒",
    2140: "贪九 贪欲九头蛇", 2141: "终极九头", 2157: "死舞 升级死舞",
    3004: "金克丝大招 火箭", 3016: "三环", 3048: "tantiaomifeng ttmf",
    3051: "蓝盾 法力盾", 3055: "大招急速 大招冷却 大招循环",
    3078: "鼓声 低音", 3085: "linghunyueliu lhyl", 3086: "蜂巢 蜜蜂 小蜜蜂",
    3116: "放倒 将他们放倒", 3118: "公理 公理圆弧", 3123: "小法爆 珠光镯 金珠光",
    3150: "风暴 风暴狂涌 雷霆风暴", 3163: "蝴蝶", 3176: "技能强化 强化技能",
}


def aliases(key, names):
    primary = [names[lang] for lang in ("cn", "tw", "en")]
    excluded = {v.lower() for v in primary}
    values = set()
    for name in [*primary[:2], *EXTRA.get(int(key), "").split()]:
        word = re.sub(r"[^一-鿿a-z0-9]", "", SIMP.convert(name).lower())
        if not word:
            continue
        values.update([word, TRAD.convert(word), TAIWAN.convert(word)])
        if re.search("[一-鿿]", word):
            syllables = lazy_pinyin(word)
            values.add("".join(syllables))
            values.add("".join(s[0] for s in syllables))
    return sorted(v for v in values if v and v.lower() not in excluded)


if __name__ == "__main__":
    pool = json.loads((WORK / "stats-augs.json").read_text())
    dictionary = json.loads((WORK / "dictionary.json").read_text())["augments"]
    # Two selectable augments have no OP.GG popularity row this patch.
    ids = set(pool) | {"2109", "2126"}
    index = {key: aliases(key, dictionary[key]) for key in sorted(ids, key=int)}
    assert all(index.values())
    (WORK / "aug-search.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    print(len(index), "augments,", sum(map(len, index.values())), "search aliases")
