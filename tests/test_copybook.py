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

    def test_story_and_prop_match(self):
        for subject, title, markers in (
            ("孤独的辣椒", "火锅街", ("差异化", "一根", "奶奶", "靠窗")),
            ("令人安心的螃蟹", "代理指挥", ("博士", "左钳", "右钳", "两面包夹", "八小时")),
            ("流行的菠萝", "摘桃", ("盐水", "专属", "意难平", "楼主一直都在")),
            ("惊心动魄的辣椒", "智斗", ("契约", "全身都是汗", "账单")),
        ):
            story = compose(subject)[0]
            self.assertIn(title, story.title)
            for text in markers:
                self.assertIn(text, "".join(story.lines))

    def test_full_length_and_all_tales_for_unknown_lots(self):
        self.assertGreaterEqual(len(TALES), 12)
        for subject in ("苹果", "孤独的辣椒", "令人安心的螃蟹", "流行的菠萝",
                        "文艺复兴的三角衣架", "从月球出差回来的量角器", "🪐星砂",
                        "会背九九乘法表的" + "闪亮" * 16 + "蓝宝石", "冷掉的茶", "手工折纸"):
            stories = compose(subject)
            self.assertEqual(len(stories), len(TALES))
            self.assertEqual(len({s.title for s in stories}), len(TALES))
            for story in stories:
                text = "".join(story.lines)
                self.assertTrue(text.startswith("爷爷，能再讲讲"))
                self.assertEqual(text.count("真拿你没办法，坐好咯。"), 1)
                self.assertGreaterEqual(text.count(subject), 2, story.title)
                self.assertGreaterEqual(len(story.lines), 30)
                self.assertGreaterEqual(len(text), 700)
                self.assertIn("阿莱", text)
                self.assertNotIn(story.title, text)
                self.assertNotRegex(text, GAME)
                self.assertNotRegex(text, BLOCKED)
                self.assertNotRegex(text, r"[{}\r\n]")
                for line in story.lines:
                    self.assertTrue(0 < units(line) <= MAX_CHARS, line)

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
        self.assertIn("{name}", compose("奇怪的{name}")[0].lines[0])

    def test_repeatable(self):
        self.assertEqual(compose("过期的魔法"), compose("过期的魔法"))
        self.assertEqual(len(set(t.question for t in TALES)), len(TALES))
