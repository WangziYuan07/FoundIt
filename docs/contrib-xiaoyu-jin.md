# Xiaoyu Jin 在 FoundIt 里负责的部分

中期报告里你的贡献是这几句（英文原文）：

> Wrote part of the program, including the filtering on the item list page that narrows the list by category and by desk, the receive and hand-over button logic on the desk console, and the claim-code display shown once an item is posted. Collected feedback from classmates and summarised it for the team.

翻译过来是三件事：**列表页的筛选、柜台页那两个按钮、认领码的显示**。下面是对应的文件。

路径都相对 `foundit/`。

---

## 1. 列表页的筛选

三处配合：

| 文件 | 行号 | 干什么 |
|---|---|---|
| `routes/pages.py` | 62–76 | `list_page()` 从 URL 读 `cat` / `desk` / `q` 三个参数 |
| `models/items.py` | 69–85 | `list_live()` 按这三个参数拼 SQL 的 WHERE |
| `templates/list.html` | 14–23 | 搜索框和分类下拉 |

实际效果：打开 <http://127.0.0.1:8000/list?cat=card> 只看到卡类的东西，
`?desk=h3` 只看到送到 H3 柜台的，`?q=umbrella` 按关键词搜。
分类下拉在页面上有；柜台筛选目前只认 URL 参数，页面上还没有下拉框。

## 2. 柜台页的两个按钮

`static/js/desk.js`，整个文件 74 行。

四个柜台页（E13 / H3 / H4 / PhD）上都有。每个条目右边一个按钮：

- **收到**（receive）：条目从「在途」搬到「在架上」，数据库里状态 `found → at_desk`
- **已取走**（handover）：条目从列表消失，**地图上那个点也一起没了**，
  但数据库里的行还留着（`at_desk → collected`）

两件事都是先 POST 到 `/api/desk/<柜台>/<动作>/<条目>`，服务端回 `{"ok": true}` 了才动页面，
失败了弹一句提示、按钮恢复可点。所以网络断了不会出现「界面上没了、数据库里还在」的错位。

## 3. 认领码的显示

| 文件 | 行号 | 干什么 |
|---|---|---|
| `templates/post.html` | 74–83 | 发帖成功那一屏，中间那串大号码 |
| `static/js/post.js` | 237 | 把服务端返回的码填进去 |

认领码是发帖那一刻生成的 6 位数字，**只显示这一次**。数据库里不存明文，只存加盐的哈希
（`models/items.py` 第 25–31 行 `make_code()` 和 `hash_code()`，那部分不是我写的，但看懂它有助理解为什么看不见明文）。
丢东西的人凭这串码证明东西是他的。

---

## 想自己跑起来看

```bat
cd foundit
.venv\Scripts\python.exe seed.py
.venv\Scripts\python.exe app.py --lan
```

柜台页（四个都行）：

| 柜台 | 地址 |
|---|---|
| E13 | <http://127.0.0.1:8000/desk/e13?key=e13-demo> |
| H3 | <http://127.0.0.1:8000/desk/h3?key=h3-demo> |
| H4 | <http://127.0.0.1:8000/desk/h4?key=h4-demo> |
| PhD | <http://127.0.0.1:8000/desk/phd?key=phd-demo> |

进去点「收到」，条目会从「在途」跳到「在架上」，再回地图页看，那个点还在；
点「已取走」，回地图页看，点没了。这就是这段逻辑在干的事。
