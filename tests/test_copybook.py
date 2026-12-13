import unittest
from yunguo.copybook import BLOCKED, GAME, MAX_CHARS, compose, parse, units


class CopybookTests(unittest.TestCase):
    def test_examples(self):
        for item, topic, source, hooks in (
            ("辣椒", "孤独", "火锅街", ("坐好咯", "差异化", "鸳鸯锅")),
            ("螃蟹", "令人安心", "两面包夹", ("博士", "左钳", "右钳", "安心")),
            ("菠萝", "流行", "摘桃哥", ("兢兢业业", "摘", "意难平")),
        ):
            together = f"{topic}的{item}"
            self.assertEqual(parse(together, ""), (item, topic))
            stories = compose(together)
            self.assertEqual(stories[:2], compose(item, topic + "的")[:2])
            self.assertIn(source, stories[0].title)
            for hook in hooks:
                self.assertIn(hook, "".join(stories[0].lines))

    def test_bounds_and_relevance(self):
        seen = set()
        for item in ("辣椒", "螃蟹", "菠萝", "官帽椅", "铁矿石", "咖啡", "小花", "🪐星砂"):
            for theme in ("", "孤独", "安心", "流行", "狂暴的辣味", "惊心动魄",
                          "稀有", "昂贵", "复古", "好吃", "跑路", "心动", "清凉", "惊喜",
                          "不合时宜的聚会", "明日方舟", "原神的美食"):
                stories = compose(item, theme)
                self.assertGreaterEqual(len(stories), 10)
                self.assertEqual(len(stories), len(set(stories)))
                for story in stories:
                    seen.add(story.title)
                    self.assertEqual(len(story.lines), 4)
                    self.assertIn(item, "".join(story.lines))
                    for line in story.lines:
                        self.assertTrue(0 < units(line) <= MAX_CHARS, line)
                        self.assertNotRegex(line, GAME)
                        self.assertNotRegex(line, BLOCKED)
                        self.assertNotRegex(line, r"[{}\r\n]|那家|那款")
        self.assertGreaterEqual(len(seen), 45)

    def test_inputs(self):
        self.assertEqual(parse("一只螃蟹", " 安心的 "), ("螃蟹", "安心"))
        self.assertEqual(parse("风的旅人", ""), ("风的旅人", ""))
        self.assertEqual(units("🪐砂"), 3)
        self.assertTrue(compose("苹果", "明日方舟")[0].title.startswith("明日方舟"))
        for bad in ("", "   ", "VX1234567", "米孝子", "q Ｑ", "微信", "苹果\0", "苹果" * 30):
            with self.assertRaises(ValueError, msg=bad):
                compose(bad)
        with self.assertRaises(ValueError):
            compose("鱼", "原批")

    def test_skip_never_split(self):
        item = "星" * 22
        for story in compose(item):
            self.assertEqual(len(story.lines), 4)
            self.assertTrue(all(units(line) <= MAX_CHARS for line in story.lines))
            self.assertTrue(any(item in line for line in story.lines))
