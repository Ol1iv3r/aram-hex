"""Build a trilingual lookup from Riot client files mirrored at CommunityDragon.

Run with python3 scripts/dictionary.py [16.24]. The CN descriptions are private
reference text for writing strategies. They contain no numerical scaling values.
"""
import json
import re
import subprocess
import sys
from html import unescape
from pathlib import Path

PATCH = sys.argv[1] if len(sys.argv) > 1 else "16.24"
if not re.fullmatch(r"\d+\.\d+", PATCH):
    raise SystemExit("Use a CDragon patch number such as 16.24")
WORK = Path(__file__).resolve().parents[1] / "work"
CACHE = WORK / "dict" / PATCH
CACHE.mkdir(parents=True, exist_ok=True)
BASE = f"https://raw.communitydragon.org/{PATCH}/"
CLIENT = "plugins/rcp-be-lol-game-data/global/"
LANGS = {"en": "default", "tw": "zh_tw", "cn": "zh_cn"}
RARITY = {"kSilver": 1, "kGold": 2, "kPrismatic": 3}


def load(path):
    cache = CACHE / path.replace("/", "_")
    if not cache.exists():
        temp = cache.with_suffix(".part")
        subprocess.run(["curl", "--retry", "3", "--max-time", "120", "-fsSL",
                        BASE + path, "-o", str(temp)], check=True)
        json.loads(temp.read_bytes())
        temp.replace(cache)
    return json.loads(cache.read_bytes())


def localized(filename):
    result = {}
    for lang, locale in LANGS.items():
        data = load(f"{CLIENT}{locale}/v1/{filename}.json")
        result[lang] = {entry["id"]: entry for entry in data}
        assert len(data) == len(result[lang]), (filename, locale, "duplicate ID")
        assert set(result["en"]) == set(result[lang]), (filename, locale, "ID mismatch")
    return result


def image(path):
    root = "/lol-game-data/assets/"
    assert path.startswith(root), path
    return BASE + CLIENT + "default/" + path[len(root):].lower()


# Some augments kept an older internal localization key after their rename.
ALIASES = {
    1313: "kiwi_cheating_summary",
    2046: "kiwi_augment_porocharge_summary",
    2063: "kiwi_augment_dimensionshift_summary",
    2148: "aram_augment_doublestrike_description",
    1208: "{025e37c1d4}",
    1409: "kiwi_poro_blaster_summary",
    1414: "kiwi_augment_droppybara_summary",
    2089: "kiwi_ouchmycoins_summary",
    1340: "{09adc3b42b}",
    3176: "kiwi_goh_pentakillaug_generic_tooltip",
    1005: "kiwi_augment_weeewooweewoo_summary",
    2055: "multishot_quest_desc",
    2064: "kiwi_augment_vanguard_desc",
    2065: "kiwi_aram_augment_terror_desc",
    2073: "aram_augment_sustainingstrike_desc",
    2080: "kiwi_alonetime_summary",
    2100: "augment_specializedrecursion_desc",
    2102: "kiwi_burnbabyburn_desc",
    2143: "upgradesunderedsky_description",
    2157: "upgradedeathdance_description",
    **{i: "kiwi_goh_pentakillaug_generic_tooltip" for i in range(3170, 3174)},
}


def description(aug, strings):
    key = aug["augmentNameId"].lower()
    short = key.removeprefix("aram_")
    candidates = [ALIASES.get(aug["id"])]
    for prefix in ("kiwi_aram_", "kiwi_", "kiwi_augment_", "augment_", "", "cherry_"):
        for name in dict.fromkeys((key, short)):
            for suffix in ("summary", "desc", "description", "tooltip", "tooltipsummary",
                           "tooltipdescription", "tooltipextended"):
                candidates.append(f"{prefix}{name}_{suffix}")
    for name in candidates:
        if name not in strings:
            continue
        text = strings[name]
        for _ in range(3):
            text = re.sub(r"{{([^{}]+)}}", lambda m: strings.get(m[1].strip().lower(), m[0]), text)
        text = re.sub(r"<(flavorText|rules)>.*?</\1>", "", text, flags=re.S)
        text = re.sub(r"(<br>)+(?:当前|已|本回合|触发次数|总计|额外伤害：).*", "", text)
        text = re.sub(r"(<br>)+", " ", text)
        text = re.sub(r"<[^>]+>|%i:[^%]+%", "", text)
        text = re.sub(r"{{SpellName}}|@SpellName@", "指定", text)
        text = re.sub(r"{{.*?}}|@[^@]+@%?", "", text)
        clean = " ".join(unescape(text).split())
        if clean:
            return clean
    return ""


def main():
    items = localized("items")
    augs = localized("cherry-augments")
    mode = next(row for row in load(f"{CLIENT}default/v1/augment-lists.json")
                if row["modeName"] == "KIWI")
    names_in_mode = {entry.split("/")[-1] for entry in mode["augmentList"]}
    kiwi = [i for i, row in augs["en"].items() if row["augmentNameId"] in names_in_mode]
    assert len(kiwi) == len(names_in_mode)
    (WORK / "kiwi.json").write_text(json.dumps(kiwi))
    strings = load("game/zh_cn/data/menu/en_us/lol.stringtable.json")["entries"]
    output = {"items": {}, "augments": {}}
    for i, row in items["en"].items():
        names = {lang: data[i]["name"].strip() for lang, data in items.items()}
        if all(names.values()):
            output["items"][i] = dict(names, icon=image(row["iconPath"]))
    for i, row in augs["en"].items():
        # Include archived non-event IDs too. Match data may span mode-specific
        # lists, and the selection screen's KIWI list alone omits played IDs.
        if row["rarity"] not in RARITY or i < 1000:
            continue
        names = {lang: data[i]["nameTRA"].strip() for lang, data in augs.items()}
        if i == 3176 and not any(names.values()):
            # Dynamic slot for the Pentakill guest. Client uses a blank name
            # until a spell is assigned. Label the generic action accordingly.
            names = {"en": "Empower!", "cn": "强化！", "tw": "強化！"}
        assert all(names.values()), (i, names)
        output["augments"][i] = dict(names, icon=image(row["augmentLargeIconPath"]),
                                      tier=RARITY[row["rarity"]], desc=description(row, strings))
    (WORK / "dictionary.json").write_text(json.dumps(output, ensure_ascii=False,
                                          indent=2) + "\n", encoding="utf-8")
    print(PATCH, len(output["items"]), "items,", len(output["augments"]), "augments")
    print("No reference text:", [i for i, row in output["augments"].items() if not row["desc"]])


if __name__ == "__main__":
    main()
