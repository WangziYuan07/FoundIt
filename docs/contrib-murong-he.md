# Murong He 在 FoundIt 里负责的部分

中期报告里你的贡献是这几句（英文原文）：

> Provided the official Yungu campus map of Westlake University, which is now the foundation of the whole spatial interface. Built the inline SVG icon set used across the interface, annotated building positions on the basemap so the four desk markers and the clickable areas land on the right buildings, and adjusted the map and desk page styling across screen widths.

翻译过来是四件事：**提供学校地图、做图标、标注建筑位置、调地图页和柜台页的样式**。下面是对应的文件。

路径都相对 `foundit/`。

---

## 1. 校园底图

`static/svg/campus.svg`，1.2 MB，4065 行。

这张图就是从你给的《（最新）云谷校区地图.pdf》转出来的矢量版。原 PDF 27 MB，
里面还嵌了一张 11 MB 的黑白建筑照片（在左边图例里，跟地图无关），转的时候被删掉了，
左边图例也裁掉了，只留校园本体。

打开 <http://127.0.0.1:8000/> 看到的整张底图就是它。放大到最大也不糊，因为它是矢量不是图片。

## 2. 图标集

`templates/_icons.html`，整个文件 24 行，九个图标。

全部是手写的 SVG path，一个图标一行。页面里用 `<use href="#i-plus"/>` 这样引。
不引图标库、不下载字体，所以完全断网也照样有图标。

九个分别是：定位针、相机、门牌、时钟、加号、关闭、列表、对勾、返回箭头。

## 3. 建筑位置标注

`static/svg/campus.svg` 第 4039–4055 行，`<g id="hits">`。

里面是 13 个透明矩形（`<rect class="bld hit" ...>`），分别盖在下面这些建筑上：

E13 教学中心、PhD 宿舍区、H3、H4 宿舍、学术会堂、图书馆、科研中心、工学楼、
理学楼、生命科学楼、学生活动中心、实验教学楼、体育中心。

每个矩形带一个 `data-desk` 属性（四个柜台那几栋有），用户点这栋楼，地图就缩放到它。

**这些框必须跟底下画好的建筑对得上。** 偏一格就会点到空地上，或者点到隔壁楼。
想检查对不对，把 `.bld.hit` 的 `fill` 改成半透明红色渲染一次就知道了。

第 4056 行是 `<g id="desktags">`，四个柜台的黑色标签（E13 · front desk 那些），
位置也得落在对的楼上。

## 4. 样式

`static/css/app.css` 第 83–91 行：

- `.bld` / `.bld.hit`：建筑和透明热区的样子（悬浮、选中的高亮）
- `.lbl` / `.lbl-sub` / `.lbl-water` / `.lbl-park`：地图上各种文字标签的大小和对齐
- `.lbl-n`：指北针那个 N

---

## 想自己跑起来看

```bat
cd foundit
.venv\Scripts\python.exe seed.py
.venv\Scripts\python.exe app.py --lan
```

打开 <http://127.0.0.1:8000/>，鼠标滚轮或右下角 `+/-` 缩放，点 E13 那些黑标签，
地图会飞到对应的楼上——飞得准不准，就看热区标得对不对。
