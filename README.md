# FoundIt — 校园失物招领（雏形）

一个把校园地图当索引的失物招领：捡到东西的人**拍照 → 在地图上打一个点 → 选择送到哪个前台**；
丢东西的人在**地图上点那些点**看信息，取走后由前台**把点删掉**。
丢了东西的人也可以在发布页切换到 **I lost an item**，在地图上打一个寻物点，写上描述、
照片可选，不经过柜台（`items.kind = 'lost'`，地图上是蓝色 pin）。

全部离线：底图是学校云谷校区地图转出的矢量 SVG，图标是内联 SVG，没有任何地图 API、CDN、外链字体。
（`tests/test_offline.py` 会扫描全仓，出现外链就 fail。）

---

## 两套界面

| | 用户版 | 管理版 |
|---|---|---|
| 入口 | `/` | `/admin`（口令 `admin-demo`） |
| 看地图、看卡片 | ✅ | ✅ |
| 发新 pin | ✅ | ✅ |
| 举报 | ✅ | ✅（不给按钮） |
| 移除 pin | ❌ | ✅ 卡片里的 Take down |
| 处理举报队列 | ❌ | ✅ `/admin/queue` |
| 四个柜台 | ❌ | ✅ 工具条一键切 |
| 归档过期 pin | ❌ | ✅ |

管理版就是用户版那张地图，顶上加一条 `ADMIN` 工具条。两套界面共用同一个模板，
差别只有一个 `admin` 变量 —— 用户版页面里连 "Take down" 四个字都不存在（有测试守着）。

> 现在的 `key` 是演示口令，写在 `config.py` 的 `ADMIN_KEY`。打开 `/admin` 会先到登录页，
> 输一次口令就记住（session cookie），之后工具条、队列、四个柜台都不用再带 key。
> 老链接 `/admin?key=admin-demo` 照样能用。以后接学校统一认证，只改
> `routes/admin.py` 里的 `is_admin()` 一个函数，别处不用动。

## 跑起来

```bat
cd foundit
.venv\Scripts\python.exe seed.py      :: 生成 60 条演示数据 + 插画照片
.venv\Scripts\python.exe app.py --lan :: 手机也能连
```

打开 <http://127.0.0.1:8000>（或双击 `run.cmd`）

## 常驻（开机就起）

已经装好了：启动文件夹里有一个 `FoundIt.vbs`，每次登录 Windows 会悄悄拉起来：

```
foundit-start.vbs   →  supervise.py  →  sync_dns.py  →  app.py --lan
```

- `supervise.py` 是看门狗：先同步 DuckDNS，再起服务；服务挂了 5 秒后自己重启；
  8000 端口已经有服务时它直接退出，不会起第二份。
- 全静默，没有黑窗口。日志两份：`logs/foundit.log`（服务输出）和 `logs/supervise.log`（看门狗记录，含地址变化），超过 5MB 自动轮转成 `.log.1`。
- 换 Wi-Fi 或换网段时会自动把 DuckDNS 推到新地址（看门狗每 60 秒查一次），不用重启。
- 想关掉：双击 `stop-foundit.cmd`（它先写 `stop.flag` 让看门狗别再拉起来，再杀进程）。
- 想重新开：双击 `foundit-start.vbs`。

## 入口

| 页面 | 地址 |
|---|---|
| 用户版地图 | http://127.0.0.1:8000/ |
| 发布 | http://127.0.0.1:8000/post |
| 列表 / 降级视图 | http://127.0.0.1:8000/list |
| **管理版地图** | http://127.0.0.1:8000/admin （口令 `admin-demo`） |
| **举报队列 + 归档** | http://127.0.0.1:8000/admin/queue |
| E13 柜台 | http://127.0.0.1:8000/desk/e13?key=e13-demo |
| H3 柜台 | http://127.0.0.1:8000/desk/h3?key=h3-demo |
| H4 柜台 | http://127.0.0.1:8000/desk/h4?key=h4-demo |
| PhD 宿舍柜台 | http://127.0.0.1:8000/desk/phd?key=phd-demo |
| 描图工具（A 用） | http://127.0.0.1:8000/tools/trace |

深链：`/?item=41` 直接打开某个 pin。

## 手机连内网

1. 电脑和手机连**同一个 wifi**；
2. `python app.py --lan` 启动时会打印两个地址：
   ```
   this computer : http://127.0.0.1:8000
   phones on wifi: http://10.17.128.125:8000
   ```
3. 手机浏览器打开第二个。

连不上九成是防火墙。**管理员身份**开 PowerShell 跑一次：

```powershell
New-NetFirewallRule -DisplayName "FoundIt 8000" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8000
```

## 源码怎么读

先看 **[docs/SOURCE.md](docs/SOURCE.md)**：每个文件干什么、一次请求怎么走、
改什么东西该动哪一行、以及我读代码时发现的几个坑。

## 版本管理

仓库已经建好（`.git`），基线提交 `fe31179`。`.gitignore` 排除了 `.venv/`、`foundit.db`、
`uploads/`、`private_uploads/`、`logs/`、`duckdns.token`——数据、密钥、虚拟环境都不进库。

```bat
git status               :: 看改了什么
git add -A
git commit -m "改了什么"
git diff HEAD~1          :: 看上一次提交的改动
```

Git 装在 `C:\Program Files\Git\cmd\git.exe`，**新开的终端**里才有 `git` 命令。

## 目录

```
app.py                    入口（--lan 监听 0.0.0.0）
supervise.py              看门狗：开机常驻、同步 DNS、挂了重启
foundit-start.vbs         启动器（启动文件夹里放一份，指向 supervise.py）
stop-foundit.cmd          彻底停掉
config.py                 四个柜台、类别、上限、ADMIN_KEY、SECRET_KEY
db.py / schema.sql        SQLite，一个文件就是一个库
models/items.py           状态机：found → at_desk → collected → archived；lost → collected → archived
services/images.py        校验 / EXIF 时间 / 三种尺寸 / 去元数据 / 敏感占位
routes/pages.py           用户版页面（地图、发布、详情、列表）
routes/admin.py           管理版（地图 + 队列 + 移除接口）
routes/desk.py            四个柜台
templates/                map / post / item / list / desk / admin_login / admin_queue / trace
static/svg/campus.svg     底图，学校云谷校区地图 PDF 转出的矢量图，viewBox 0 0 1000 1000
static/js/map.js          点击换算、拖动、缩放、pin 渲染、Take down
tests/                    70 个用例
```

## 已经守住的三条规则

1. **collected 的 pin 从地图消失**，但数据库里那一行还在（软删除 + 事件日志）。
2. **证件、钥匙不公开照片**：放大 `private_uploads/`，公开接口里 `photo` 字段就是 `null`。
3. **照片里的元数据全部清掉**，对外只留你亲手打的点。

`pytest -q` → 70 passed。

## 还没做的

- 手动填时间（照片没 EXIF 时）
- 归档改成定时任务（现在是队列页一个按钮）
- 真机手感微调
- 学校统一身份认证（`_check()` 已留好口子）
