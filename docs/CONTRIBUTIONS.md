# 谁做了什么，代码在哪

这份是给组员看的：中期报告里每个人名后面写的那串贡献，对应的代码和文件都列在这里。
报告是英文写的，这里逐条对到实际文件，打开就能看见东西。

所有路径都是相对 `foundit/` 的。

---

## Wangzi Yuan（袁王梓）

| 报告里写的 | 文件 | 行号 |
|---|---|---|
| 自动归档：取走超过 30 天的条目自动进归档 | `models/items.py` | 198–223 `archive_stale()` |
| 清理旧照片：删图留文字 | `models/items.py` | 224–265 `purge_photos()` |
| 校园底图：学校 PDF 转成矢量 SVG | `static/svg/campus.svg` | 全文件 |
| 自动化测试 | `tests/` 六个文件 | 共 642 行 |

`archive_stale()` 干的事：找出 `state='collected'` 且取走时间超过 `ARCHIVE_AFTER_DAYS`（30 天，在 `config.py`）
的条目，把状态改成 `archived`，同时写一条事件记录。归档之后地图上不再显示，但数据还在。

`purge_photos()` 干的事：把这些归档条目的照片文件从 `uploads/` 和 `private_uploads/` 删掉，
只留数据库里的文字记录。管理端的队列页有个按钮能触发它。

底图那件事：原来的手绘图是占位用的，后来换成从学校官方《（最新）云谷校区地图.pdf》导出的矢量图。
原 PDF 27 MB（里面还嵌了一张 11 MB 的建筑照片，跟地图无关），压到 1.2 MB 之后浏览器才吃得下。

测试：跑 `.venv\Scripts\python.exe -m pytest -q`，现在 60 个用例全过。

---

## Lewen Xiong（熊乐雯）

| 报告里写的 | 文件 | 行号 |
|---|---|---|
| 列表页模板 | `templates/list.html` | 全文件，45 行 |
| 单品详情页模板 | `templates/item.html` | 全文件，77 行 |
| 空状态文案 | `templates/list.html` | 42 |
| 报错文案 | `static/js/post.js` | 30、31、212、213、214、245 |
| 缩放按钮 | `templates/post.html` | 42–46 |
| 缩放按钮样式 | `static/css/app.css` | 113–121 `.mapctl` |
| 小屏卡片布局 | `static/css/app.css` | 358 `@media (max-width:719px)` |

`list.html` 是地图的降级视图：地图打不开或者不想看地图的人，用这个页面按列表找东西。
里面有搜索框、分类下拉、卡片网格，还有"什么都没找到"时候的那句话。

`item.html` 是点开一条失物之后看到的页面：大图、标题、分类、在哪个柜台、什么状态、举报按钮。

小屏那个断点在 `app.css` 第 358 行往后，管的是手机上卡片怎么排、按钮多大。

---

## Murong He（何沐蓉）

| 报告里写的 | 文件 | 行号 |
|---|---|---|
| 提供学校官方的云谷校区地图 | `static/svg/campus.svg` | 全文件 |
| 内联 SVG 图标集 | `templates/_icons.html` | 全文件，24 行，9 个图标 |
| 建筑位置标注（柜台标记 + 可点热区落到对的楼上） | `static/svg/campus.svg` | 4039–4055 |
| 地图页和柜台页的样式调整 | `static/css/app.css` | 83–91 |

`_icons.html` 里是九个图标，全部是手写的 SVG path，不引任何图标库、不下载字体。
页面里用 `<use href="#i-plus"/>` 这样引，所以离线也不会缺图。

`campus.svg` 第 4039 行往后是 `<g id="hits">`，里面 13 个透明矩形，分别盖在 E13、图书馆、
学术会堂、工学楼、学生活动中心、体育中心这些建筑上。用户点哪栋楼，地图就缩放到那栋楼。
它们必须跟底下画好的建筑对得上，偏了就会点到空气。

第 4056 行是 `<g id="desktags">`，四个柜台的黑色标签。

`app.css` 第 83–91 行管建筑、文字标签、水面和绿地标签的样式。

---

## Xiaoyu Jin（金啸宇）

| 报告里写的 | 文件 | 行号 |
|---|---|---|
| 列表页按分类 / 柜台筛选 | `routes/pages.py` | 62–76 `list_page()` |
| 筛选的查询逻辑 | `models/items.py` | 69–85 `list_live()` |
| 柜台页的 receive / handover 按钮 | `static/js/desk.js` | 全文件，74 行 |
| 认领码展示 | `templates/post.html` | 74–83 |
| 认领码显示逻辑 | `static/js/post.js` | 237 |

`list_page()` 从 URL 里读三个参数（`cat`、`desk`、`q`），交给 `list_live()` 拼 SQL 的 WHERE 条件，
再把结果交给模板渲染。分类下拉在页面上，柜台筛选目前只认 URL 参数 `?desk=h3` 这种。

`desk.js` 是柜台页那两个按钮：点「收到」条目从"在途"搬到"在架上"，点「已取走」条目从列表消失、
地图上那个点也一起没了。都是先 POST 到 `/api/desk/<柜台>/<动作>/<条目>`，成功了再动 DOM。

认领码是发帖成功那一刻生成的一次性 6 位码，只在这一页显示一次，数据库里只存加盐哈希。
`post.html` 第 79 行那个 `<div class="code" id="codeBox">` 就是显示它的地方。

---

## 想自己跑起来看

```bat
cd foundit
.venv\Scripts\python.exe seed.py                  :: 造 60 条演示数据
.venv\Scripts\python.exe app.py --lan
```

然后开 <http://127.0.0.1:8000/>。四个柜台：

| 柜台 | 地址 |
|---|---|
| E13 | http://127.0.0.1:8000/desk/e13?key=e13-demo |
| H3 | http://127.0.0.1:8000/desk/h3?key=h3-demo |
| H4 | http://127.0.0.1:8000/desk/h4?key=h4-demo |
| PhD | http://127.0.0.1:8000/desk/phd?key=phd-demo |

管理版 <http://127.0.0.1:8000/admin>，口令 `admin-demo`。
列表页 <http://127.0.0.1:8000/list>。
