# OutreCadre · 画框之外

**[在线进入 Passage 711](https://eronwu.github.io/outre-cadre/)**　·　[素材和研究出处](docs/SOURCES.md)　·　[图像生成记录](docs/PROMPTS.md)

网络不稳定时，可用[单文件备用入口](https://eronwu.github.io/outre-cadre/Passage-711.html)。右键将链接另存为 HTML，或在在线版的「操作指南」里下载。约 6.6 MiB，双击即可离线运行。

在卢浮宫 711 厅走近《蒙娜丽莎》，从画家的位置看见丽莎。起身，从她身边走过，沿山路下到石桥，去河对岸读一封信。

![画家视角，丽莎坐在露台与远山之间](docs/screens/arrival.jpg)

## 怎么玩

- 选择「展厅全景」看中央隔墙与两侧通道，再按一次，转向对面的《加纳的婚宴》。
- 回到画前，点击《蒙娜丽莎》或「走入画中」。也可以直接按住 W 走入。
- 入画后，点「起身探索」从丽莎身旁经过，也可以自由走动。点击「画家视角」回到最初的构图。
- 走近画架、桥上的罗盘和柏树林里的信件，阅读手记。三处内容分别为史实、画作观察与原创虚构。阅读进度保存在当前浏览器的本地存储中。
- 在画家位置向后转，可以从金框望见《加纳的婚宴》。朝它走去或点「穿回画框」回到 711 厅。漫游时也随时可以选「返回展厅」。

| 操作 | 键盘和鼠标 |
| --- | --- |
| 行走、快走 | WASD 或方向键、按住 Shift |
| 环视 | 按住鼠标拖动 |
| 入画、起身、阅读 | E 或回车 |
| 切换展厅视角 | T |
| 手记、指南、全屏 | J、H、F |
| 关闭弹窗、返回画前 | Esc 或 B |

手机上拖动场景环视，用屏幕下方的摇杆行走，点击按钮互动。建议使用开启硬件加速、支持 WebGL 2 的现代浏览器。

| 711 厅 | 通往河谷的山路 |
| --- | --- |
| ![711 厅](docs/screens/full-room.jpg) | ![山路与拱桥](docs/screens/valley.jpg) |

## 运行与验证

使用 Node.js 24 和 npm。所有画作、贴图、几何和推理结果随仓库分发。运行体验不需要密钥、Python、外部模型服务或付费接口。

```sh
npm ci
npm run dev
```

`npm run build` 创建适用于静态托管的 dist 目录。推送到 main 后，Pages 工作流运行单元测试并部署。项目采用相对资源路径，支持仓库子路径。

```sh
npm test
npm run standalone
npm run test:browser
npm run test:offline
```

后两项测试默认调用本机 Chrome。也可以运行 `npx playwright install chromium` 后设置 `PW_CHANNEL=chromium`。测试覆盖步行穿画、起身、三个地点、浏览器存档、手机尺寸触控及离线运行。测试截图保存在 test-results。单文件版位于 `release/Passage-711.html`，可直接双击打开，独立于本地服务器。离线版和网页版不共享存档。

下面两条命令用于验证公开站点和从站点实际下载的单文件版。

```sh
PASSAGE_URL=https://eronwu.github.io/outre-cadre/ npm run test:browser
PASSAGE_HTML=test-results/online/Passage-711.html npm run test:offline
```

## 空间从哪里来

1. **展厅**　以米为单位搭建。两幅主画使用馆藏尺寸。厅体、展墙、其他作品位置和灯光按照片与平面图估算，未做全馆测绘。仅《蒙娜丽莎》是可穿越入口。
2. **画与人**　Depth Anything V2 Small 估算画作的相对深度。src/passage.js 用深度场决定远景与人物显露的顺序。src/sitter.js 沿原始视线反投影，并结合手工轮廓、衣裙和背面绘制出静态人物。画家视角优先保留原构图，侧面和背面属于近似补全。
3. **画中世界**　以生成的山谷全景为输入，DA360 Small 估算径向深度，改写 WorldGen 的全景投影，离线烘焙 512 × 256 个三维顶点。浏览器解码后将网格固定在世界坐标中。近处的可行走地形、拱桥、柱廊、河流、植被与碰撞由 Three.js 和 three-mesh-bvh 处理。
4. **范围**　河谷的探索半径约 32 米。远山只供远看。当前版本是离线模型重建与实时三维渲染的混合体验，不会边走边生成新地图。画中空间的地理位置和人物背后的场景属于艺术想象。

### 可选的离线重建

仓库已包含推理结果。若要从现有 WebP 重新生成几何与深度数据，在装有 Git、curl、uv 的 macOS 环境执行以下命令。首次准备依赖和两份约 100 MB 的权重需要网络。脚本固定上游版本，推理前校验 SHA-256，使用 CPU 推理，权重保留在被忽略的 .work 目录。

```sh
./tools/rebuild.sh
npm test
```

DA360 上游构造器会查找作者本机的独立预训练文件并可能输出 `pretrained model is not available`。这里使用完整检查点，随后以严格模式加载模型参数，缺失任何必需参数都会终止构建。
