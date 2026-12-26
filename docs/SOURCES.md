# Passage 711 素材与依据

## 展厅和作品

- [卢浮宫 711 厅介绍](https://www.louvre.fr/en/explore/the-palace/from-the-mona-lisa-to-the-wedding-feast-at-cana)和[2019 年翻修公告](https://presse.louvre.fr/reouverture-denbspbr-la-salle-des-etats-renoveebr-emla-joconde-em-retrouve-sa-placebr/?lang=fr)用于核对两幅主画相对陈列、深蓝墙面与展墙。
- 卢浮宫登记的[《蒙娜丽莎》](https://collections.louvre.fr/en/ark%3A/53355/cl010062370)尺寸为宽 0.534、高 0.794 米。带附件宽 0.77、高 1.01 米。第一篇手记中的人物、年代和材质以此为据。[《加纳的婚宴》](https://collections.louvre.fr/ark%3A/53355/cl010064382)宽 9.94、高 6.77 米。
- 现场参考包括 [Shonagon 的厅内照片（CC0）](https://commons.wikimedia.org/wiki/File:Salle_des_%C3%89tats_-_salle_de_la_Joconde_-_Mona_Lisa_room_-_after_2109_renovation.jpg)、[Goppion 展柜资料](https://www.goppion.com/projects/mus%C3%A9e-du-louvre-salle-des-etats-showcase-for-mona-lisa)和 [VRIC 2020 论文集第 139 页图 3](https://ijvr.eu/article/download/3316/10872#page=139)。展柜门参考值为 2.2 × 3.5 米。现场照片、平面图及第三方建模文件均未打包进场景。
- 展厅采用约 20 × 36 米的比例推算，中央隔墙和侧通道参照图 3。侧墙选画、尺寸、灯光、展柜细节与出入口均有简化。为自由通行省略了人群和蛇形队列。
- [卢浮宫的 VR 项目](https://www.louvre.fr/en/explore/life-at-the-museum/the-mona-lisa-in-virtual-reality-in-your-own-home)也讨论了露台的可能性。这里的座位、人物背面、河谷、石桥位置、树木、信件和故事均为独立艺术演绎。画家视角采用画幅反投影，无法据此断定达·芬奇的真实坐标。

### 画作贴图

以下为 Wikimedia Commons 的公版绘画复制图，原始出处和权利说明见各文件页。项目将图像缩放并转为 WebP。丽莎正面及其相对深度场使用同一份原画复制图。

| public/art | Wikimedia Commons 文件 |
| --- | --- |
| lisa.webp | [Mona Lisa, by Leonardo da Vinci, from C2RMF retouched.jpg](https://commons.wikimedia.org/wiki/File:Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg) |
| cana.webp | [Paolo Veronese, The Wedding at Cana.JPG](https://commons.wikimedia.org/wiki/File:Paolo_Veronese%2C_The_Wedding_at_Cana.JPG) |
| paradise.webp | [Jacopo Tintoretto - Paradise - WGA22642.jpg](https://commons.wikimedia.org/wiki/File:Jacopo_Tintoretto_-_Paradise_-_WGA22642.jpg) |
| glove.webp | [Titien-homme-au-gant-Louvre.jpg](https://commons.wikimedia.org/wiki/File:Titien-homme-au-gant-Louvre.jpg) |
| nani.webp | [Veronese - Une patricienne de Venise, dit La Belle Nani, vers 1560, RF 2111.jpg](https://commons.wikimedia.org/wiki/File:Veronese_-_Une_patricienne_de_Venise%2C_dit_La_Belle_Nani%2C_vers_1560%2C_RF_2111.jpg) |
| emmaus.webp | [Les Pèlerins d'Emmaüs - Paolo Veronese - Musée du Louvre Peintures INV 146 ; MR 385.jpg](https://commons.wikimedia.org/wiki/File:Les_P%C3%A8lerins_d%27Emma%C3%BCs_-_Paolo_Veronese_-_Mus%C3%A9e_du_Louvre_Peintures_INV_146_%3B_MR_385.jpg) |
| man.webp | [Titian 131.jpg](https://commons.wikimedia.org/wiki/File:Titian_131.jpg) |
| rabbit.webp | [Tizian 018.jpg](https://commons.wikimedia.org/wiki/File:Tizian_018.jpg) |
| tomb.webp | [Département des Peintures du Louvre-LA MISE EN TOMBEAU - circa 1525.jpg](https://commons.wikimedia.org/wiki/File:D%C3%A9partement_des_Peintures_du_Louvre-LA_MISE_EN_TOMBEAU_-_circa_1525.jpg) |
| thorns.webp | [Titian - Crowning with Thorns - WGA22806.jpg](https://commons.wikimedia.org/wiki/File:Titian_-_Crowning_with_Thorns_-_WGA22806.jpg) |

### 环境材质

以下材质来自 [Poly Haven（CC0）](https://polyhaven.com/license)。使用 1K 漫反射贴图，转为 WebP。颜色和铺设比例在渲染时调整。

| 材质 | 作者 |
| --- | --- |
| [diagonal_parquet](https://polyhaven.com/a/diagonal_parquet) | Jenelle van Heerden、Sergej Majboroda |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | Rob Tuytel |
| [stone_wall_02](https://polyhaven.com/a/stone_wall_02) | Dario Barresi、Charlotte Baglioni |
| [sparse_grass](https://polyhaven.com/a/sparse_grass) | Amal Kumar |
| [stony_dirt_path](https://polyhaven.com/a/stony_dirt_path) | eye-candy.xyz |
| [stone_tiles](https://polyhaven.com/a/stone_tiles) | Christopher Melani |

画中环境、植被和丽莎背面使用内置 ImageGen 工具制作。见[生成提示词](PROMPTS.md)。

## 软件与模型复用

- [Three.js](https://github.com/mrdoob/three.js) 提供浏览器渲染、合批和水面反射。[three-mesh-bvh](https://github.com/gkjohnson/three-mesh-bvh) 用于沿地表的快速碰撞查询。两者均为 MIT，发布文件附 [许可声明](../public/third-party-notices.txt)。
- [WorldGen](https://github.com/ZiYang-xie/WorldGen/blob/7ce7b2767fdf31e2727b69a2e61e2e950e3a017f/src/worldgen/utils/general_utils.py)（Ziyang Xie，[Apache-2.0](licenses/WorldGen.txt)）。在 tools/reconstruct.py 中改写全景射线及 RGB-D 回投部分。改为 CPU 计算、负 Z 前向、坐标量化、共享 UV 拓扑和接缝闭合。在浏览器内创建网格，无需 Open3D 或 CUDA。没有使用该项目的 FLUX 权重或完整扩散流程。
- [Insta360 Research Team 的 DA360](https://github.com/antigravity-tech/DA360/tree/a0e9d33d9bcfabd6842b255e4ce0ba728db52853)（[MIT](licenses/DA360.txt)）在构建阶段提供网络结构，搭配 [DA360 Small](https://huggingface.co/hljiang/DA360) 和 [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small) 的 Apache-2.0 权重。项目只包含推理结果，不分发预训练权重。具体版本、下载设备要求及校验值见 tools。
- [Musée de Monde](https://github.com/galileo-ml/marble-hackathon)、[Painted Worlds](https://github.com/akumar94/painted-worlds) 和 [汴河入画](https://github.com/zhengrui0207-png/qingming-game) 为调研参考。未采用这些项目的源码、素材或远程服务。
