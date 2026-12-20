# Lewen Xiong 在 FoundIt 里负责的部分

中期报告里你的贡献是这几句（英文原文）：

> Reviewed the web front end at phone, tablet and desktop widths and reported where layout, wording and interaction flow broke down; those reports drove several revisions, including the fixed zoom controls and the card layout on small screens. Wrote the list and item detail page templates, and the empty-state and error copy.

翻译过来就是三件事：**过前端、写列表页和详情页模板、写空状态和报错文案**。下面是对应的文件。

路径都相对 `foundit/`。

---

## 1. 列表页模板

`templates/list.html`，整个文件 45 行。

这是地图的降级视图——不想看地图的人用列表找东西。里面有：

- 第 15 行：搜索框，按标题和备注搜
- 第 16–21 行：分类下拉（Cards / Phones / Bags / Keys / Other）
- 第 25–40 行：卡片网格，每条一张卡，有图有标题有柜台名
- 第 42 行：什么都没搜到的时候显示的那句话

页面长这样：<http://127.0.0.1:8000/list>

## 2. 单品详情页模板

`templates/item.html`，整个文件 77 行。

点开一条失物之后看到的页面：大图、标题、分类、在哪个柜台、现在什么状态、举报按钮。
发给别人看的链接就是这一页。

## 3. 空状态和报错文案

| 在哪 | 什么文案 |
|---|---|
| `templates/list.html` 第 42 行 | "Nothing waiting here right now."（列表空了） |
| `static/js/post.js` 第 30 行 | "That is not an image."（上传的不是图） |
| `static/js/post.js` 第 31 行 | "That photo is over 8 MB."（图太大） |
| `static/js/post.js` 第 212 行 | "Add a photo of the item first."（没传图就提交） |
| `static/js/post.js` 第 213 行 | "Give the item a short name."（没写名字就提交） |
| `static/js/post.js` 第 214 行 | "Tap the map to mark where you found it."（没打点就提交） |
| `static/js/post.js` 第 245 行 | "Network problem. Is the server still running?"（请求失败） |

## 4. 缩放按钮和小屏布局

| 在哪 | 什么 |
|---|---|
| `templates/post.html` 第 42–46 行 | 发帖页小地图右下角的 `+` `−` `⌂` 三个按钮 |
| `static/css/app.css` 第 113–121 行 | 这三个按钮的样式（`.mapctl`） |
| `static/css/app.css` 第 358 行往后 | 手机屏幕的断点，管卡片怎么排、按钮多大 |

手机上原来只能用一个指头拖，缩不了，打点只能粗粗地点。现在有按钮，也能双指捏合。

---

## 想自己跑起来看

```bat
cd foundit
.venv\Scripts\python.exe seed.py
.venv\Scripts\python.exe app.py --lan
```

打开 <http://127.0.0.1:8000/list> 就是你写的列表页，
<http://127.0.0.1:8000/post> 是发帖页（缩放按钮在那），
点任意一条卡片进的就是详情页。
