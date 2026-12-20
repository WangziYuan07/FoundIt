# FoundIt 单文件离线演示（pre demo）

给老师用的 `foundit-demo.html` 是一个自包含的静态快照：地图 SVG、样式、
图片、10 个 live pin 和 24 条历史记录全部内嵌在一个文件里，双击打开即可，
不依赖 Python、Flask、网络或主机。

主色取西湖大学校徽：蓝 `#014A8F`、橙 `#F08F04`（`app.css` 的根变量）。

10 个 live pin 是 8 个捡到物品 + 2 个失主示例，全部落在 `campus.svg` 的建筑热区内；
`KEEP_LIVE` / `PIN_SPOTS` 在 `make_demo.py` 里。其余 live 数据不会进快照，但 collected /
archived 记录会保留，供管理页和柜台页展示历史。

## 页面

顶部 DEMO 菜单提供 Map / List / Post / Desks / Admin / Queue / Reset。
- Post 可在 found / lost 间切换；lost 照片可选、不选柜台。
- Desks 的 Received / Handed over、Admin 的 Take down、Queue 的 Keep / Take down、
  归档和清旧照片都是前端模拟。
- 状态只存在当前页面内存里，刷新即恢复初始数据。

## 重新生成

需要一份带演示数据的 SQLite 库（`items` 表）和 `uploads/` 目录。示例：

```bat
cd "C:\Users\34389\Desktop\26 Fall Python\foundit"
.venv\Scripts\python.exe docs\pre-demo\make_demo.py ^
    --db path\to\foundit.db --uploads path\to\uploads ^
    --out "C:\Users\34389\Desktop\FoundIt-Pre\foundit-demo.html"
```

- 脚本从项目读取当前的 `static/css/app.css`、`admin.css`、
  `static/svg/campus.svg`、`templates/_icons.html` 和 `config.py` 的柜台/分类。
- 失主示例 pin 是 `make_demo.py` 里的 `LOST_PINS`（2 条）；照片从 `--uploads`（找不到时看
  `--private` 或 `uploads` 同级 `private_uploads`）按 `<base>-800.jpg` / `-300.jpg` 读取。
- 测试数据来源：桌面 `FoundIt-2026-11-29\foundit-2026-11-29.zip` 里的 `foundit.db` 和 `uploads/`。
