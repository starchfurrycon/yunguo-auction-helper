"""Offline long-form auction stories. Titles are for the local preview only."""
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


def _props(lot):
    """Write the physical action and build to match the item, independent of mood."""
    item = lot.item
    props = dict(
        pot=f"我把{item}摆在对面那张空椅子上，替头一个进门的人占了座。",
        shift=f"屏幕上闪了一下，{item}刚好挡在那张排班表前面。",
        guard=f"就在这时，{item}的技能图标亮了。周围八格，全部停工。",
        build=f"他把{item}从主位撤下，换到全队等级最低的那个角色身上。",
        meta=f"昨天还拿{item}垫仓库，今天已经有人排队等着给它补满命。",
        relay=f"大家一路护着{item}，连外头那张薄薄的纸签都没碰皱。",
        clue=f"那张纸角上有个小小的记号，和{item}的寄卖签一模一样。",
    )
    if re.search("辣椒|朝天椒|小米椒|青椒|红椒", item):
        props.update(
            pot=f"我捏着那根{item}，迟迟没舍得撒手。整条街就剩这一根了。",
            shift=f"博士打了个喷嚏。{item}炸开的那点辣味，把催班的人都呛跑了。",
            guard="红油从灶上漫到蓝门前。辣度叠满的那一刻，全场开始找水。",
            build="他一直忍着没交大招，等锅底一开，才把那根辣椒掰成两截。",
            meta="配队攻略从此多了一栏，带不带牛奶，能不能吃辣。",
            relay=f"怕碰掉一粒籽，他们给那根{item}单独做了个巴掌大的软垫。",
            clue="那枚红彤彤的火漆印里，压着一颗小小的辣椒籽。",
        )
    elif "蟹" in item:
        props.update(
            pot=f"我往桌边放了张菜单。{item}横着挪过来，用钳子把它夹住了。",
            shift=f"咔嚓一声。{item}左钳剪了排班表，右钳按掉了闹钟。",
            guard="八条腿同时发力，它横过身子，两只钳子各守住一边。",
            build="他把地图转了九十度。只会横着走的家伙，突然成了全队最快的先锋。",
            meta="大家争了一个版本，究竟该给左钳升专精，还是给右钳加攻速。",
            relay="它本来能自己走，奈何大家都在往前跑，只有它在往左。",
            clue="两道小小的钳印，一左一右，正好夹住了那个不起眼的数字。",
        )
    elif re.search("菠萝|凤梨", item):
        props.update(
            pot=f"我把{item}切成了薄片。头一位进门的，手里还端着碗盐水。",
            shift=f"一阵清甜的香味飘过，{item}头上的绿叶刚好挡住了摄像头。",
            guard="那一圈扎手的尖刺全都朝外转了过去，中心留给博士的那一格，软得很。",
            build=f"他没给{item}上专属，只带了一碗盐水。入队，浸泡，切人。",
            meta="零命扎嘴，二命去皮，满命自动泡盐水。全街人手一个，就我还在捞盐水。",
            relay="怕那一身小刺扎手，大家给它织了件毛衣，只露出头顶那撮绿叶。",
            clue="有一圈浅黄色的果汁印。那是当年我削第一只菠萝的时候留下的。",
        )
    elif re.search("椅|凳|沙发", item):
        props.update(pot=f"我把{item}挪到炉火边。那晚路过的人，谁都想坐一会儿。",
                     build="他开局原地坐下，队友轮流休息，整场没花一瓶体力药。",
                     guard="它往门口一横，刚好把两扇门全卡住了。")
    return props


def _motif(lot):
    label = lot.theme or lot.name
    # These callbacks appear at different turns of the story, not in an appendix.
    parts = dict(
        question=f"那时候大家还在争，凭什么把「{label}」这几个字留给它。",
        pot_end=f"每到冬至，总有人推门问，今晚还有没有那桌「{label}」？",
        memory=f"当年我们给这一幕起的名字，正是你念的那句「{lot.name}」。",
        wish=f"那天我把「{lot.name}」工工整整地写在了愿望栏第一行。",
    )
    if re.search("孤独|寂寞|孤单|落单|独处", label):
        parts.update(
            question="按理说，越是人多的地方，就越轮不到它孤独。可偏偏是那一年。",
            pot_end="牌子底下添了一行小字，一个人来也没关系，这里从来不收单人桌的钱。",
            memory="他怕我一个人太孤单，特意把寄件日期定在了第二年的除夕。",
            wish="我怕一个人等得太孤单，把闹钟定在大家都在线的中午。",
        )
    elif re.search("安心|放心|可靠|温柔|安稳|守护|安全|踏实", label):
        parts.update(
            question="有人问过我，能叫一整座城的人都安心，究竟得有多大的本事？",
            pot_end="那以后，最后一桌客人总能安心吃完。我们再也没催过人打烊。",
            memory="只要看见他名字旁边那盏小灯亮着，我就觉得安心。那会儿真容易满足。",
            wish="睡前听见一声熟悉的上线提示，我才肯安心把手机放下。",
        )
    elif re.search("流行|人气|热门|潮流|火爆|时尚", label):
        parts.update(
            question="你现在走两步就能碰见一个同款。要说它当年有多不受待见，你可别不信。",
            pot_end="后来全城都流行起拼桌。再也没人笑话我这张长得离谱的饭桌了。",
            memory="那年最流行的头像就是它。后来大家都换掉了，只有他一直没换。",
            wish="我从没见过那么多人用同一张头像。那年夏天，连头像框都跟着流行起来。",
        )
    return parts


def compose(value):
    lot = parse(value)
    props = dict(name=lot.name, item=lot.item, **_props(lot), **_motif(lot))
    stories = []
    # The mood wins over the object. No keyword is required to unlock a story.
    def score(tale):
        return (bool(re.search(tale.cues, lot.theme)),
                bool(re.search(tale.cues, lot.item)), tale.title.startswith("开放世界"))

    for tale in sorted(TALES, key=score, reverse=True):
        opening = (f"爷爷，能再讲讲「{lot.name}」{tale.question}的故事吗？",
                   "真拿你没办法，坐好咯。", props["question"])
        body = tale.body.strip().format_map(props)
        paragraphs = (*opening, *body.splitlines())
        _safe("".join(paragraphs))
        lines = tuple(s for paragraph in paragraphs for s in _split(paragraph))
        stories.append(Story(tale.title, lines))
    return stories

