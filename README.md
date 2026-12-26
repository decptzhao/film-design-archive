# Film Design Archive 胶卷设计档案

**简体中文** · [English](README.en.md)

我一直很喜欢老胶卷盒的设计。在有限的包装空间里，过去的设计师通过文字、色彩和图形做出了很多有趣的设计，其中不少思路今天依然值得借鉴。

随着胶卷逐渐淡出日常生活，我不希望这些包装设计也被遗忘。所以做了这个项目，希望为它们留下一份可以浏览、查找和回顾的数字档案。

项目目前以 **135 胶卷的合拢纸盒** 为核心，保留刀板、印刷图稿、复原过程和可交互模型。还原真实纸张厚度、圆润折角和随观察角度变化的光照，而非简单立方体。旧盒磨损可进行克制修复，不凭空重绘未知信息。胶卷暗盒流程暂时搁置。

![原创虚构示例纸盒](docs/demo/hero.jpg)

[交互式离线示例](docs/demo/index.html)（下载后在本地打开）。

## 仓库内容

本仓库包含原创复原工具、中性 Blender 摄影棚、合成示例及离线 WebGL 查看器生成器。历史收藏图像与原包装图稿 **不在本仓库中分发**。请参阅[素材权利政策](NOTICE.md)。

## 快速开始

Linux 参考环境：Python 3.11+、Node.js 20+、Blender 4.3+、Mesa EGL/GLES 3、ImageMagick 7、DejaVu Sans 字体。

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
python examples/make_demo.py
python film.py examples/input --round 1 --check
python film.py examples/input --round 1 --jobs 4
python inspect_faces.py film-work/R01-new.json
```

合成示例为虚构工程校验纸盒。输入采用明确的 300×360 配准网格以及十张独立原始扫描图。详见[输入规范与工作流](docs/WORKFLOW.md)。档案存于本地；外部存储及 Figma 连接需要单独授权。

## 项目结构

| 路径 | 用途 |
| --- | --- |
| engine/ | 几何、UV、油墨复原、灯光、Blender、WebGL 与技术验收 |
| examples/ | 原创合成校验样例生成器 |
| film.py | 单品缓存、预检及十款纸盒独立批处理 |
| sync.py | 成品包校验与本地 Figma 暂存 |
| checkpoint.py | 持久化批次记录与断点恢复 |
| docs/ | 输入规范、验收及贡献指南 |
| catalog.json | 空白公开目录；私有生产目录另存 |
| private/ 与 film-work/ | 本地数据，Git 已忽略 |

## 设计与复原标准

- 保留真实包装设计，明确区分修复与复原。
- 原始素材不可变，保留印刷图、刀板、UV 等中间过程。
- 物理折角有弧度，保留纸板厚度，避免非结构性分割线。
- 透视稳定，光照随视角变化，关闭地面投影。
- 单品技术验收不等于历史身份、视觉审核或公开素材授权。
- 每轮十款不同版本；重复使用已核实输入，不重复计数。

## 当前状态

工程预览阶段。Linux 参考环境中的十款合成纸盒已通过 340 个技术视图、Blender/GLB 重新打开和本地断点检查。目前仅实现合拢纸盒这一结构家族；其他刀板结构需独立校准。即便技术检查通过，也必须明确进行视觉与权利审核。

代码许可：[MIT + NO CLAUDE (MITNC-1.0)](LICENSE)，属于源码可用许可，而非 OSI 认可的开源许可。[最初 MIT 许可版本](https://github.com/decptzhao/film-design-archive/tree/755f1765df6a0b2e6f670dd677b81384e44e2c2b) 仍按其原许可提供。第三方商标及图稿仍由其权利人保有，详见 [NOTICE.md](NOTICE.md)。
