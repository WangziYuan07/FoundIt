# FoundIt — 校园失物招领（雏形）

一个把校园地图当索引的失物招领：捡到东西的人**拍照 → 在地图上打一个点 → 选择送到哪个前台**；
丢东西的人在**地图上点那些点**看信息，取走后由前台**把点删掉**。
丢了东西的人也可以在发布页切换到 **I lost an item**，在地图上打一个寻物点，写上描述、
照片可选，不经过柜台（`items.kind = 'lost'`，地图上是蓝色 pin）。

前端资源自包含：底图是学校云谷校区地图转出的矢量 SVG，图标是内联 SVG，不依赖外部地图 API、CDN 或字体。
（`tests/test_offline.py` 会检查模板和静态文件，出现外链就失败。）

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
差别只有一个 `admin` 变量 —— 用户版页面里连 "Take down" 四个字都不存在（由自动化测试检查）。

> 现在的 `key` 是演示口令，写在 `config.py` 的 `ADMIN_KEY`。打开 `/admin` 会先到登录页，
> 输一次口令就记住（session cookie），之后工具条、队列、四个柜台都不用再带 key。
> 老链接 `/admin?key=admin-demo` 照样能用。以后接学校统一认证，只改
> `routes/admin.py` 里的 `is_admin()` 一个函数，别处不用动。

## 运行

需要 Python 3.10 或更高版本。

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install flask pillow pytest
.venv\Scripts\python.exe seed.py      :: 可选：重建演示数据库和样例照片
.venv\Scripts\python.exe app.py --lan
```

打开 <http://127.0.0.1:8000>。`seed.py` 会清空当前数据库和 `uploads/`，已有数据请先备份。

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
| 描图工具（开发辅助） | http://127.0.0.1:8000/tools/trace |

深链：`/?item=41` 直接打开某个 pin。

## 局域网访问（可选）

运行 `python app.py --lan`，启动信息会给出本机地址和局域网地址。
同一 Wi-Fi 下的手机等设备打开局域网地址；`127.0.0.1` 只供本机访问。

如果其他设备无法连接，请检查 Windows 防火墙是否允许 TCP 8000 端口（管理员身份执行）：

```powershell
New-NetFirewallRule -DisplayName "FoundIt 8000" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8000
```

## 源码怎么读

先看 **[docs/SOURCE.md](docs/SOURCE.md)**。其中说明了各文件职责、请求流程、常见修改入口和实现注意事项。

## 代码仓库

完整提交历史见 <https://github.com/WangziYuan07/FoundIt>。版本控制不包含虚拟环境、数据库、上传文件、日志和本地凭据。

## 目录

```
app.py                    入口（--lan 监听 0.0.0.0）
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
tests/                    83 个 Python 用例 + 1 个 Node 交互检查
docs/SOURCE.md            详细的源码导读与修改入口
```

## 三条规则

1. **collected 的 pin 从地图消失**，但数据库里那一行还在（软删除 + 事件日志）。
2. **证件、钥匙不公开照片**：放大 `private_uploads/`，公开接口里 `photo` 字段就是 `null`。
3. **照片里的元数据全部清掉**，公开记录只保留用户在地图上选定的位置。

`pytest -q` → 83 passed。`node tests/report.test.cjs` → Report interaction checks passed。

## 还没做的

- 手动填时间（照片没 EXIF 时）
- 归档改成定时任务（现在是队列页一个按钮）
- 稳定的公网部署与长期托管
- 学校统一身份认证（`_check()` 已留好口子）
