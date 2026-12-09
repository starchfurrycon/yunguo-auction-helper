# 云果拍卖助手 · 星布谷地「梗力收购」圣经连发

> 填物品与话题 → 话题挑圣经 → 一条圣经按原文逐句发出 → 发完自动接下一条 → 只按 Ctrl+V，直到点「停」。

![icon](assets/yunguo.png)

> 图标为《星布谷地》官方公开的云果 Q 版头像（取自星布谷地 BWIKI，`assets/avatar.png` 为原始素材），版权归 miHoYo 所有，此处仅作个人工具标识使用。

---

## 1. 它做什么

1. 填「物品」「话题」，点 **开始**；
2. 首句进剪贴板，窗口自动收起；
3. 回游戏按 **Ctrl+V**：粘出这一句，同时剪贴板已换成下一句；
4. 一直按，一直有新句；点 **停** 结束。

不截图、不识别、不联网、不写盘、不读 cookie。

## 2. 状态机

```
开始 → 载入队列(按话题打分排序) → 取第一条圣经 → 逐句发出
     ↑                                        ↓ 本条发完
     └──────── 一轮发完则重洗队列 ←──── 自动换下一条圣经
```

- 队列：话题命中的圣经排前面（带联想词：惊心动魄→悬疑/智斗），其余打散
- 每条圣经按其**原文顺序**逐句输出，句间逻辑连贯
- 句中只把约定名词换成物品名（火锅店→物品、椅子→物品、黑卡→物品…），不改虚词
- 同一句不会重复发（跨条去重）
- 队列耗尽自动重洗，可无限连发

## 3. 语料

`yunguo/bible.json`：**308 条 / 33 款游戏**。

收录标准（严格）：**只收能在来源页面上逐字读到的完整原文**。

- `verify` 字段：`FULL`（全文命中来源页）、`FULL_HEADLESS`（无头浏览器渲染后命中）
- 分句命中（PARTIAL）、找不到原页、早期转述的条目**一律不收**
- 每条都带 `url`、`src`（谁/何时/什么事件）、`tags`

被剔除的包括：只在搜索摘要里见过的、来源页已删的、我自己早期按印象写的转述。

## 4. 过审处理

1. 单句硬上限 **40 字**，超长按标点切分
2. 竞品/其它游戏名遮蔽：原神→那款开放世界、鸣潮→隔壁那款、尘白禁区→那家火锅店…（29 条映射）
3. 辱骂型词面净化 + 黑称谐音巧称（麻辣仙人→麻辣鲜人、库叠→库跌）
4. 联系方式类（群号/加群/微信/代肝）直接替换，避免禁言
5. 过滤日期、版本号、公告抬头等不适合发言的行

## 5. 使用

只有两个按钮：**开始** / **停**。开始后窗口收起，之后只按 Ctrl+V。

## 6. 目录

```
yunguo/app.py        主程序（界面 + 剪贴板 + 状态机 + 语料处理）
yunguo/bible.json    圣经语料（308 条，全部带 verify 与来源）
assets/              图标素材与构建产物
tools/embed.py       把语料与图标内嵌进 app_build.py
tools/make_icon.py   由官方头像生成 ico/png
tools/merge.py       合并新增条目（去重）
tools/verify.py      批量回访来源页核对原文
tools/verify_headless.py  反爬页面的无头浏览器复核（可带登录态）
```

## 7. 构建

```powershell
python -m pip install pillow pyinstaller ttkbootstrap
python tools/make_icon.py
python tools/embed.py
python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --icon "assets/yunguo.ico" --name "云果拍卖助手" `
  --collect-all ttkbootstrap --exclude-module numpy yunguo/app_build.py
```

自测：

```powershell
python yunguo/app_build.py --dump 辣椒 --topic 狂暴的辣味 --n 10
python yunguo/app_build.py --uitest 辣椒 --topic 狂暴的辣味
```

## 8. 免责

仅供游戏内娱乐发言与文本研究。请在《星布谷地》用户协议允许范围内使用，账号风险自负。本项目不收集、不上传任何数据。

MIT License.
