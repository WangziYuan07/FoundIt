# Wangzi Yuan 在 FoundIt 里负责的部分

中期报告里你的贡献是这几句（英文原文）：

> Team coordination and system design. Wrote parts of the program, including the automatic expiry rule that archives items collected more than 30 days ago and the photo purge routine that deletes old images while keeping the text record. Built the campus basemap, converting the university PDF into the vector SVG the map is drawn from. Wrote and maintained the automated test suite.

拆成四块：**自动归档、清旧照片、转换校园底图、测试套件**。

路径都相对 `foundit/`。

---

## 1. 自动归档

`models/items.py` 第 198–223 行，`archive_stale()`。

找出状态是 `collected`、并且取走时间超过 `ARCHIVE_AFTER_DAYS`（30 天，写在 `config.py` 第 40 行）
的条目，把状态改成 `archived`，同时往 `events` 表写一条记录。归档之后地图上不再显示，
但数据还在库里，随时能查。

管理端 <http://127.0.0.1:8000/admin/queue> 底部有个按钮能手动触发。

## 2. 清理旧照片

`models/items.py` 第 224–265 行，`purge_photos()`。

把归档条目的照片文件从 `uploads/`（公开图）和 `private_uploads/`（卡和钥匙的私密图）里删掉，
**只删文件，数据库里的文字记录保留**。这样一年的旧数据不会把硬盘吃满，但「某某东西某天被捡到、
送到哪个柜台、什么时候被取走」这条记录永远查得到。

## 3. 校园底图转换

`static/svg/campus.svg`，1.2 MB。

从学校官方的《（最新）云谷校区地图.pdf》转出来。原 PDF 27 MB，里面有：

- 3243 条矢量路径（真的地图内容）
- 一张 11 MB 的内嵌黑白建筑照（图例里的装饰图，跟地图无关）

处理过程：裁掉左边占 38% 宽度的图例 → 删掉那张照片 → 坐标精度压到一位小数 →
等比缩进 1000×1000 的画布。27 MB → 1.2 MB，浏览器才拉得动。

关键是它**是矢量不是位图**：放大到最大也不糊，而且不需要任何地图 API 或瓦片服务器。

## 4. 测试套件

`tests/` 目录，六个文件：

| 文件 | 行数 | 测什么 |
|---|---|---|
| `test_api.py` | 65 | 发帖接口、参数校验、认领码 |
| `test_lifecycle.py` | 168 | 状态机全流程、归档、清图 |
| `test_images.py` | 60 | 图片尺寸生成、元数据清理、敏感分类不公开 |
| `test_private_photos.py` | 94 | 私密照片只有本柜台和 admin 能看 |
| `test_admin.py` | 199 | 登录、举报队列、下架 |
| `test_offline.py` | 56 | 全仓扫描，出现任何外链就 fail |

跑法：

```bat
cd foundit
.venv\Scripts\python.exe -m pytest -q
```

现在 60 个用例全过。

`test_offline.py` 那个值得单独说：它扫描 `templates/` 和 `static/` 下的每个 html、css、js、svg，
只要找到 `http://` 或 `https://` 开头的引用（除了 XML 命名空间）就报错。
这样「这个网站真的能离线跑」不是靠人记着，是靠测试守着。

---

## 其他

团队协调、系统设计、PPT 制作、idea 讨论这几项报告里也写了，没有对应文件。
