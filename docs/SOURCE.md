# FoundIt 源码导读

本文件面向维护者：说明每个文件负责什么、一次请求如何流转、常见修改入口和维护注意事项。

---

## 1. 先看这三件事

1. **两套界面是同一个页面。** `/` 和 `/admin` 都渲染 `templates/map.html`，区别只有一个 `admin=True`
   的开关：多一条工具条、pin 卡片里多一个 Take down 按钮、`window.ADMIN = true`。
   没有第二套地图代码。
2. **东西从不真删。** 「下架 / 被人取走」只是把 `items.state` 改成 `collected`，行还在，`events` 里留一笔。
   「归档」是再改成 `archived`。
3. **前端资源自包含。** 底图是 `static/svg/campus.svg`（学校云谷校区地图 PDF 转出的矢量图，viewBox 0 0 1000 1000），图标是内联 `<use>`，
   不依赖外部地图 API、CDN 或字体。`tests/test_offline.py` 会检查模板和静态文件，出现外链就失败。

---

## 2. 一次请求怎么走

### 用户版：看地图

```
浏览器 GET /
  └─ routes/pages.py      map_page()
       ├─ items.list_live()            查 state in (found, at_desk, lost)
       ├─ svg_text()                   读 static/svg/campus.svg，内联进页面
       └─ templates/map.html
             └─ static/js/map.js       在 SVG 里画 pin、拖动、缩放、点开卡片
```

### 用户版：发一条失物

```
templates/post.html
  └─ static/js/post.js  顶部切换 found / lost；选图（lost 时可空）→ 地图上打点
                        found 还要选柜台；lost 不经过柜台
       └─ POST /api/items (multipart)
            └─ routes/api.py  create_item()
                 ├─ 校验标题/分类/kind/坐标；kind=found 才校验柜台
                 ├─ services/images.py  store()      校验图片、读 EXIF、生成 3 个尺寸、剥掉元数据
                 └─ models/items.py     create()     写 items 一行 + events 一笔，生成 6 位认领码
                     返回 {id, code, url}
```

### admin 版：进后台

```
GET /admin
  └─ routes/admin.py  console()
       ├─ _check() → is_admin()   没登录就 302 到 /admin/login
       ├─ items.counts()          顶部统计
       └─ templates/map.html (admin=True)
            └─ map.js  window.ADMIN=true → pin 卡片里出现 Take down
                 └─ POST /api/admin/remove/<id>   routes/admin.py  api_remove()
```

---

## 3. 文件表

### 根目录

| 文件 | 干什么 | 什么时候动 |
|---|---|---|
| `app.py` | 应用工厂 + 启动参数（`--lan` 监听 0.0.0.0）。注册 4 个 blueprint，注入模板全局变量 | 加 blueprint、改启动方式 |
| `config.py` | **唯一的配置出口**：四个柜台、分类、敏感分类、上传上限、图片尺寸、归档天数、admin 口令、`SECRET_KEY` | 改数据就改这里，别去代码里找 |
| `db.py` | SQLite 连接（每请求一个，`g` 里存）、首次运行建表 | 几乎不用动 |
| `schema.sql` | 三张表：`items` / `events` / `reports` | 加字段时要连带 `models/items.py` 一起改 |
| `models/items.py` | **业务核心**：状态机、增删改查、统计、归档、清图；`kind` 分 found（捡到）/ lost（失主寻物） | 改流程逻辑 |
| `seed.py` | 造 60 条演示数据 + Pillow 画的插画照片（不联网） | 想重置演示库时跑一次 |
| `supervise.py` | 可选的本机长期运行脚本：同步 DNS 并看护服务进程；课程演示直接用 `app.py` 即可 | 改长期运行行为 |
| `sync_dns.py` | 可选：把 DuckDNS 记录指向本机当前的局域网 IP | 改域名 |
| `run.cmd` / `foundit-start.vbs` / `stop-foundit.cmd` / `sync-dns.cmd` / `allow-lan.cmd` | 可选的 Windows 启动、停止、DNS 与防火墙辅助脚本 | 偶尔 |

### `routes/`（按 URL 分的 4 个蓝图）

| 文件 | 负责的 URL | 说明 |
|---|---|---|
| `pages.py` | `/` `/post` `/item/<id>` `/list` `/uploads/<name>` `/tools/trace` `/health` | 用户版页面；`map_context()` 是地图页的公共装配函数，admin 也用它 |
| `api.py` | `/api/items`（GET/POST）、`/api/items/<id>`（GET/PATCH）、`/api/items/<id>/report`、`/api/stats` | 表单校验、图片入库、认领码校验 |
| `desk.py` | `/desk/<desk_id>`、`/private/<name>`、`/api/desk/<id>/receive|handover|archive` | 四个柜台的控制台：确认到货、确认领走；`/private/` 放敏感分类的照片，先查物品归哪个柜台再决定给不给看 |
| `admin.py` | `/admin` `/admin/login` `/admin/logout` `/admin/queue` `/admin/act` `/api/admin/remove/<id>` | 登录（session）、举报队列、下架、归档、清图 |

### `services/`

| 文件 | 干什么 |
|---|---|
| `images.py` | 图片流水线：校验格式和大小 → 读 EXIF 拍摄时间 → 按 1600/800/300 生成三张 JPEG → 剥掉 EXIF/ICC。**敏感分类（card、key）写进 `private_uploads/`，公开接口里 `photo = null`** |

### `templates/`

| 模板 | 谁用 | 说明 |
|---|---|---|
| `base.html` | 全部 | HTML 骨架、引两个 css、引 `_icons.html`、注入 `window.DESKS / window.CATEGORIES` |
| `map.html` | `/` 和 `/admin` | 地图页。`{% if admin %}` 那块就是 admin 工具条；底部把 pins 以 JSON 塞进 `<script id="pins-data">` |
| `post.html` | `/post` | 发帖：顶部切换 found / lost；拖图、小地图打点、选分类，found 还要选柜台；`?kind=lost` 直接开寻物模式 |
| `item.html` | `/item/<id>` | 单品详情 + 状态说明 + 举报按钮；从列表进入时返回原筛选结果，到柜台后才显示领取说明 |
| `list.html` | `/list` | 卡片列表 + 关键词/分类/柜台筛选（地图的降级视图）+ 空结果提示 |
| `desk.html` | `/desk/<id>` | 柜台：Arriving（还没到）/ Shelf（在架上），两个按钮 |
| `admin_login.html` | `/admin/login` | 口令页 |
| `admin_queue.html` | `/admin/queue` | 举报队列（Keep / Take down）+ 归档 + 清理旧照片 |
| `trace.html` | `/tools/trace` | 描图小工具：点地图拿坐标，用来改 `config.py` 里柜台坐标 / 改 SVG |
| `_icons.html` | 被 base 引用 | 全部 SVG 图标定义（`#i-plus`、`#i-list`、`#i-arrow`） |

### `static/`

| 文件 | 干什么 |
|---|---|
| `svg/campus.svg` | 底图。学校云谷校区地图 PDF 转出的矢量图（1.2 MB，已裁掉原图左侧图例）。`<rect class="bld hit" data-desk="e13">` 是**透明热区**盖在画好的楼上，把楼和柜台绑起来，点楼会缩放并筛选；`#desktags` 里是四个柜台标签。旧的手绘图留在 `svg/campus-handdrawn-old.svg` |
| `js/map.js` | 地图页全部行为：viewBox 缩放平移、画 pin、卡片、筛选、admin 下架 |
| `js/post.js` | 发帖页：预览图、小地图打点、表单提交 |
| `js/desk.js` | 柜台页：receive / handover 两个按钮，成功后搬行 |
| `js/item-report.js` | 单品页举报按钮：请求期间锁定、12 秒超时、失败后可重试 |
| `css/app.css` | 全部样式（变量在 `:root`，改配色改这里） |
| `css/admin.css` | 只给 admin 工具条和 `.btn.danger` 用 |

### `tests/`

| 文件 | 测什么 |
|---|---|
| `conftest.py` | 临时库 + 测试客户端 + 一张假 JPEG |
| `test_api.py` | 发帖校验、坐标范围、列表过滤 |
| `test_admin.py` | 登录、四个柜台、下架、举报队列、统计 |
| `test_lifecycle.py` | 状态机：found → at_desk → collected → archived、清图 |
| `test_images.py` | 图片：尺寸生成、元数据清空、敏感分类不公开 |
| `test_private_photos.py` | 敏感照片：落库、公开接口不泄露、只有本柜台/admin 能开、清图清到私有目录 |
| `test_lost.py` | 失主寻物 pin：无照片/无柜台、不进柜台页、可下架、归档、旧库自动加 kind 列 |
| `test_offline.py` | 全仓不许有外链 |
| `test_browse.py` | 列表参数规范化与无效值回退、搜索排序、从详情返回原结果、不同状态的领取说明、空结果提示、详情缓存头 |
| `report.test.cjs` | Node 检查：举报按钮防重复提交、超时/失败后重试（`node tests/report.test.cjs`） |

---

## 4. 数据

### 状态机

```
found ──receive()──► at_desk ──handover()──► collected ──archive_stale()──► archived
  │                    │                        ▲
  └────────────────────┴──────admin_remove()────┘

lost  ──────────────────────────────admin_remove()──► collected ──archive_stale()──► archived

地图上只显示 found / at_desk / lost；lost 没有柜台，不经过 receive / handover
```

- `receive`：柜台确认东西到了。只能由该柜台的 key（或 admin）调。
- `handover`：柜台确认失主领走。pin 从所有地图消失，行保留。
- `admin_remove`：admin 手动下架，效果同 handover（都进 `collected`）。
- `archive_stale`：两种入口——没领走的 30 天，或者已领走的 30 天。
- `purge_photos`：把归档满 30 天的图片文件删掉，行和文字保留。

### 三张表

- `items`：一条失物或寻物。`kind` = found（捡到）/ lost（失主寻物）；`x,y` 是 0..1000 的地图坐标；`photo` 是文件名前缀（NULL = 没图）；`photo_hidden` = 1 表示敏感分类，公开页看不到，只有本柜台和 admin 能看图；`code_salt/code_hash` 是 6 位认领码的加盐哈希（明文只在发帖成功那一刻返回给发帖人）。
- `events`：审计流水。`kind` = posted / received / collected / archived / reported / edited / reviewed / photo purged。
- `reports`：每条举报一行带 reason；`items.report_count` 是冗余计数，给队列和角标用。

---

## 5. 路由总表

| 方法 | URL | 函数 | 文件 | 权限 |
|---|---|---|---|---|
| GET | `/` | `map_page` | pages.py | 公开 |
| GET | `/post` | `post_page` | pages.py | 公开 |
| GET | `/item/<id>` | `item_page` | pages.py | 公开 |
| GET | `/list` | `list_page` | pages.py | 公开 |
| GET | `/uploads/<name>` | `uploads` | pages.py | 公开（只公开目录） |
| GET | `/private/<name>` | `private_file` | desk.py | 该物品所属柜台的 key，或 admin |
| GET | `/tools/trace` | `trace_page` | pages.py | 公开 |
| GET | `/health` | `health` | pages.py | 公开 |
| GET | `/api/items` | `list_items` | api.py | 公开 |
| POST | `/api/items` | `create_item` | api.py | 公开 |
| GET | `/api/items/<id>` | `get_item` | api.py | 公开 |
| PATCH | `/api/items/<id>` | `edit_item` | api.py | 认领码 + 12 小时窗口 |
| POST | `/api/items/<id>/report` | `report_item` | api.py | 公开 |
| GET | `/api/stats` | `stats` | api.py | 公开 |
| GET | `/desk/<desk_id>` | `console` | desk.py | 该柜台 key 或 admin |
| POST | `/api/desk/<id>/receive/<item>` | `receive` | desk.py | 同上 |
| POST | `/api/desk/<id>/handover/<item>` | `handover` | desk.py | 同上 |
| POST | `/api/desk/<id>/archive` | `archive` | desk.py | 同上 |
| GET | `/admin` | `console` | admin.py | admin session |
| GET/POST | `/admin/login` | `login` / `login_submit` | admin.py | 公开（口令页） |
| GET | `/admin/logout` | `logout` | admin.py | 登录后 |
| GET | `/admin/queue` | `queue` | admin.py | admin session |
| POST | `/admin/act` | `act` | admin.py | admin session |
| POST | `/api/admin/remove/<id>` | `api_remove` | admin.py | admin session |

> admin 的权限只有一个函数：`routes/admin.py` 的 `is_admin()`。
> 接学校 SSO 时改它，其余代码不用动。

---

## 6. 想改 X，动哪里

| 想改 | 动这里 |
|---|---|
| 柜台名字 / 开放时间 / 地图坐标 | `config.py` 的 `DESKS`（坐标用 `/tools/trace` 量） |
| 柜台口令 | `config.py` 的 `DESKS[*]["key"]` |
| 分类 | `config.py` 的 `CATEGORIES`（键要跟 `post.js` 对得上，模板会自动遍历） |
| 哪些分类不公开照片 | `config.py` 的 `SENSITIVE` |
| 上传大小 / 图片尺寸 / 归档天数 | `config.py` |
| admin 口令 | `config.py` 的 `ADMIN_KEY` |
| 换成学校统一认证 | `routes/admin.py` 的 `is_admin()` |
| 页面文案 | 对应 `templates/*.html` |
| 配色 | `static/css/app.css` 的 `:root` 变量 |
| 地图上的楼、路、湖 | `static/svg/campus.svg`（viewBox 0 0 1000 1000，学校地图 PDF 转出的矢量图） |
| pin 长什么样 | `static/js/map.js` 的 `renderPins()` |
| 加一个页面 | `routes/pages.py` 加路由 + `templates/` 加模板 |
| 加一个接口 | `routes/api.py`；业务写在 `models/items.py` |
| 可选的常驻/自启行为 | `supervise.py`、`foundit-start.vbs` |

---

## 7. 用户版 vs admin 版

| | 用户版 | admin 版 |
|---|---|---|
| 入口 | `/` | `/admin`（口令 `admin-demo`） |
| 模板 | `map.html`（`admin=False`） | 同一个 `map.html`（`admin=True`） |
| 样式 | `app.css` | `app.css` + `admin.css` |
| JS | `map.js`（`window.ADMIN=false`） | 同一个 `map.js`（`window.ADMIN=true`，`window.ADMIN_KEY`） |
| pin 卡片按钮 | Report | Take down |
| 顶部 | 品牌 + 列表按钮 + 计数 | 多一条工具条：四个柜台、举报队列（带角标）、计数、Sign out |
| 额外页面 | 无 | `/admin/login`、`/admin/queue` |
| 权限 | 无 | `is_admin()`：session 或 `?key=` |

两套界面共用 `map_context()`、`map.html`、`map.js`，靠一个布尔值分叉。加功能时先想清楚
它属于「所有访客都能做」还是「只有 admin 能做」，不要复制一份页面。

---

## 8. 实现记录与已知限制

**这次修掉的（`fe31179` 这个提交）：**

1. **编辑窗口不再写死。** `models/items.py` 的 `can_edit()` 现在读 `current_app.config["EDIT_WINDOW_HOURS"]`，
   改 `config.py` 立刻生效。测试在 `test_api.py::test_the_edit_window_is_read_from_config`。
2. **敏感分类的照片落库了。** `routes/api.py` 现在总是把文件名写进 `items.photo`，用 `photo_hidden=1`
   区分能不能公开。新增 `/private/<name>` 路由：先按文件名前缀找到物品，再要求请求方是这个柜台的
   key 或 admin，否则 403。柜台页和举报队列都能看到这张图，公开页仍然看不到。
3. **清图现在扫两个目录。** `purge_photos(days, upload_dir, private_dir)`，`private_uploads/` 也会清。
4. `photo_from_exif` 改成按 EXIF 时间判断，不再被 hidden 带偏。

**修不回来的：** 11-24 之前发的 card / key 条目，`items.photo` 还是 NULL。文件在
`private_uploads/` 里躺着，但数据库没记文件名，对不上是哪条。新发的才有记录。

**还留着的：**

- `PATCH /api/items/<id>` 前端没有入口。接口能用（带认领码、12 小时窗口），界面上没做编辑表单。
- `map.js` 下架请求仍然带 `?key=`，session 登录后是空串，实际靠 cookie 生效。能跑，但容易看糊涂。

---

## 9. 跑测试、调试

```bat
cd foundit
.venv\Scripts\python.exe -m pytest -q          :: 现在 83 passed
node tests/report.test.cjs                     :: 举报按钮交互检查
.venv\Scripts\python.exe app.py --lan          :: 前台跑，看日志
```

- 测试用临时数据库（`tests/conftest.py` 建在临时目录），不会碰 `foundit.db`。
- 加一个测试：在 `tests/test_*.py` 里拿 `client` fixture 发请求，断言状态码和数据。
- 举报按钮的前端行为用 Node 单独检查，不需要启动服务或安装 npm 包。
- 使用可选的本机长期运行脚本时，日志在 `logs/foundit.log`（服务输出）和 `logs/supervise.log`（看门狗记录）。排障时先看 `supervise.log`，它记录启动、地址变化和重启原因。两份不能合并——子进程继承的 stdout 句柄会覆盖之后追加的行。
- 想重置演示数据：删掉 `foundit.db`、`uploads/`、`private_uploads/`，再跑 `python seed.py`。

---

## 10. 图

- `docs/legacy/admin-queue-old.html`：上一版的后台队列页，已被 `admin_queue.html` 取代，
  没有任何路由引用它，留着只为对照。
