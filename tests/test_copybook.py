import unittest
from yunguo.copybook import BLOCKED, GAME, MAX_CHARS, _split, compose, parse, units
from yunguo.tales import TALES


class CopybookTests(unittest.TestCase):
    def test_single_field(self):
        for subject, mood, item in (("孤独的辣椒", "孤独", "辣椒"),
                                    ("令人安心的螃蟹", "令人安心", "螃蟹"),
                                    ("流行的菠萝", "流行", "菠萝"),
                                    ("星期一才发光的月光石", "星期一才发光", "月光石"),
                                    ("超大的蓝色的钟", "超大的蓝色", "钟"),
                                    ("南瓜汤", "", "南瓜汤")):
            lot = parse(subject)
            self.assertEqual((lot.name, lot.theme, lot.item), (subject, mood, item))

    def test_catalog(self):
        self.assertEqual(len(TALES), 16)
        self.assertEqual(len({t.title for t in TALES}), 16)
        self.assertEqual(len({t.question for t in TALES}), 16)
        for tale in TALES:
            self.assertIn("真拿你没办法，坐好咯。", tale.body)
            self.assertTrue(tale.body.strip().endswith("无价之宝！"))
            self.assertIn("{AA}", tale.body)
            self.assertIn("{BB}", tale.body)

    def test_story_and_bible_markers(self):
        cases = (
            ("孤独的辣椒", "火锅店", ("差异化", "如鲠在喉", "无价之宝！")),
            ("回魂的咖啡", "救了我一命", ("抑郁症", "八斤六两", "无价之宝！")),
            ("一毫米的门", "艺术品", ("头皮发麻", "艺术品", "无价之宝！")),
            ("会跑路的行李箱", "不会跑路", ("团队很年轻", "无价之宝！")),
            ("失而复得的邮件", "一万黑卡", ("多打了一个零", "无价之宝！")),
            ("会醉的芝士", "两面包夹", ("我们联合", "无价之宝！")),
            ("不会凋零的纸页", "长夏", ("永不凋零", "无价之宝！")),
            ("让人踏实的存钱罐", "经济下行", ("踏实", "无价之宝！")),
            ("懂你的抱枕", "想要怎样的父母", ("都知道", "无价之宝！")),
            ("可以坐的椅子", "椅子能坐", ("是可以", "无价之宝！")),
            ("自由旅行的地图", "你说的对", ("自主研发", "无价之宝！")),
            ("会爬源码的硬盘", "C语言大佬", ("爬出来", "无价之宝！")),
            ("被摘走的桃子", "摘桃", ("意难平", "无价之宝！")),
            ("一按就启动的开关", "启动", ("启动", "无价之宝！")),
            ("烧脑的拼图", "智斗巅峰", ("汗流浃背", "无价之宝！")),
            ("读到一半的剧本", "跳过剧情", ("跳过", "无价之宝！")),
        )
        for subject, title, markers in cases:
            story = compose(subject)[0]
            self.assertIn(title, story.title)
            text = "".join(story.lines)
            for marker in markers:
                self.assertIn(marker, text)
            self.assertNotIn("爷爷，能再讲讲", text)
            self.assertNotIn("起拍", text)
            self.assertNotIn("这个价，我报低了", text)

    def test_internal_fill_is_used(self):
        hotpot = "".join(compose("稀有的行李箱")[0].lines)
        self.assertIn("稀有的行李箱", hotpot)
        self.assertIn("稀有行李箱店", hotpot)
        self.assertNotIn("麻辣火锅", hotpot)
        art = "".join(compose("一毫米的门")[0].lines)
        self.assertIn("一毫米", art)
        self.assertNotIn("绝区零", art)

    def test_full_length_and_all_tales_for_unknown_lots(self):
        for subject in ("苹果", "孤独的辣椒", "令人安心的螃蟹", "流行的菠萝",
                        "文艺复兴的三角衣架", "从月球出差回来的量角器", "🪐星砂",
                        "会背九九乘法表的" + "闪亮" * 16 + "蓝宝石", "冷掉的茶", "手工折纸"):
            stories = compose(subject)
            self.assertEqual(len(stories), len(TALES))
            self.assertEqual(len({s.title for s in stories}), len(TALES))
            for story in stories:
                text = "".join(story.lines)
                self.assertTrue(text.startswith("真拿你没办法，坐好咯。"))
                self.assertTrue(text.endswith("无价之宝！"))
                self.assertEqual(text.count("真拿你没办法，坐好咯。"), 1)
                self.assertEqual(text.count("无价之宝！"), 1)
                self.assertGreaterEqual(text.count(subject), 1, story.title)
                self.assertGreaterEqual(len(story.lines), 6)
                self.assertNotRegex(text, GAME)
                self.assertNotRegex(text, BLOCKED)
                self.assertNotRegex(text, r"[{}\r\n]")
                for line in story.lines:
                    self.assertTrue(0 < units(line) <= MAX_CHARS, line)

    def test_no_theme_fallback_does_not_double(self):
        for subject in ("苹果", "南瓜汤"):
            for story in compose(subject):
                text = "".join(story.lines)
                self.assertNotIn(subject + subject, text)
                self.assertNotIn(subject + "的" + subject, text)

    def test_lossless_segmentation(self):
        for size in range(1, 120):
            s = "爷爷，能再讲讲「" + "🪐月" * size + "」的故事吗？"
            chunks = tuple(_split(s))
            self.assertEqual("".join(chunks), s)
            self.assertTrue(all(0 < units(line) <= 40 for line in chunks))
        self.assertEqual(units("🪐砂"), 3)

    def test_filter_and_literal_input(self):
        for bad in ("", "   ", "VX1234567", "米孝子", "q Ｑ", "微信", "苹果\0",
                    "辣椒\u200b", "原神", "加 群", "https://example.org"):
            with self.assertRaises(ValueError, msg=bad):
                compose(bad)
        text = "".join(compose("奇怪的{name}")[0].lines)
        self.assertIn("{name}", text)

    def test_repeatable(self):
        self.assertEqual(compose("过期的魔法"), compose("过期的魔法"))
