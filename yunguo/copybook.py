"""Offline long-form auction scripts. Titles are for the local preview only."""
from .tales import TALES
import re
import unicodedata
from dataclasses import dataclass

MAX_CHARS = 40

# Do not ship or replay the raw archive. Reject unsuitable input instead of
# transforming a slur into a homophone that still targets the same people.
BLOCKED = re.compile(
    r"米孝子|米卫兵|米桑|麻辣仙人|鸡场|混厕|有男不玩|插友|酷狗|库叠|[原粥舟潮崩双归]批|"
    r"傻逼|傻[比币b]|去死|妈的|操你|脑残|废物|"
    r"微信|威信|群号|加群|私聊|代练|代肝|扫码|企鹅号|qq|vx|v信|https?://|www\.|\d{6,}",
    re.I,
)
GAMES = (
    "崩坏：星穹铁道", "星穹铁道", "崩坏3", "崩坏三", "原神", "绝区零", "星布谷地",
    "战双帕弥什", "尘白禁区", "归龙潮", "公主连结", "碧蓝航线", "明日方舟", "少女前线",
    "重返未来1999", "重返未来：1999", "阴阳师", "蔚蓝档案", "鸣潮", "未定事件簿",
    "白荆回廊", "无期迷途", "双生视界", "幻塔", "深空之眼", "白夜极光",
    "千年之旅", "王者荣耀", "库洛游戏", "鹰角网络", "米哈游", "叠纸",
    "永远的7日之都", "塔瑞斯世界", "重装战姬", "苍蓝誓约", "仙剑奇侠传Online",
    "洛克王国", "东方归言录",
)
GAME = re.compile("|".join(GAMES))


@dataclass(frozen=True)
class Story:
    title: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Lot:
    name: str
    item: str
    theme: str


def units(text):
    return len(text.encode("utf-16-le")) // 2


def _safe(text):
    compact = "".join(unicodedata.normalize("NFKC", text).split())
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs") for c in compact):
        raise ValueError("请移除不可见字符。")
    if BLOCKED.search(compact) or GAME.search(compact):
        raise ValueError("请去掉游戏名、黑称、攻击用语或联系方式再试。")


def parse(value):
    name = " ".join((value or "").split()).strip("「」“” ")
    if not name or not any(unicodedata.category(c)[0] in "LNS" for c in name):
        raise ValueError("请填入游戏里的完整题面，或点选一个示例。")
    _safe(name)
    theme, sep, item = name.rpartition("的")
    if not sep or not theme.strip() or not item.strip():
        return Lot(name, name, "")
    return Lot(name, item.strip(), theme.strip())


def _split(line):
    """Prefer the authored line. For longer substitutions cut *without* loss."""
    while units(line) > MAX_CHARS:
        pos = width = 0
        stops = []
        for char in line:
            width += 2 if ord(char) > 0xFFFF else 1
            if width > MAX_CHARS:
                break
            pos += 1
            if char in "，。！？、；：…,.!? " and width >= 10:
                stops.append(pos)
        # Avoid a single dangling punctuation mark or an opening quote at the end.
        boundary = next((i for i in reversed(stops)
                         if len(line) - i >= 4 and line[i] not in "」”），。！？"), None)
        if boundary is None:
            boundary = min(pos, len(line) - 4)
            while boundary > 1 and (line[boundary] in "」”），。！？、；…"
                                    or line[boundary - 1] in "「“（"):
                boundary -= 1
        yield line[:boundary]
        line = line[boundary:]
    if line:
        yield line


def compose(value):
    lot = parse(value)
    # AA is the topic part, BB is the item. If the lot has no “的”, use the
    # complete name for both, then collapse the doubled compounds below.
    aa = lot.theme or lot.name
    bb = lot.item
    props = {"AA": aa, "BB": bb}
    stories = []
    # The mood wins over the object. No keyword is required to unlock a story.
    def score(tale):
        return (bool(re.search(tale.cues, lot.theme)),
                bool(re.search(tale.cues, lot.item)), tale.title.startswith("开放世界"))

    for tale in sorted(TALES, key=score, reverse=True):
        body = tale.body.strip().format_map(props)
        if not lot.theme:
            body = body.replace(f"{aa}的{bb}", lot.name)
            body = body.replace(f"{aa}{bb}", bb)
        _safe(body)
        paragraphs = tuple(line for line in body.splitlines() if line.strip())
        lines = tuple(s for paragraph in paragraphs for s in _split(paragraph))
        stories.append(Story(tale.title, lines))
    return stories
