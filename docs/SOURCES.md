# Passage 711 · Art and software credits

[Rights and scope](RIGHTS.md) · [Image generation record](PROMPTS.md)

## The room and the paintings

- The [Louvre’s introduction to Room 711](https://www.louvre.fr/en/explore/the-palace/from-the-mona-lisa-to-the-wedding-feast-at-cana) and the [2019 renovation announcement](https://presse.louvre.fr/reouverture-denbspbr-la-salle-des-etats-renoveebr-emla-joconde-em-retrouve-sa-placebr/?lang=fr) document the facing paintings, blue walls and free-standing partition.
- The museum record for Leonardo da Vinci’s [Mona Lisa](https://collections.louvre.fr/en/ark%3A/53355/cl010062370) gives a width of 0.534 m and height of 0.794 m, or 0.77 × 1.01 m including accessories. The historical note uses this catalogue record. Paolo Veronese’s [The Wedding Feast at Cana](https://collections.louvre.fr/ark%3A/53355/cl010064382) measures 9.94 × 6.77 m.
- Other visual references include [Shonagon’s CC0 room photograph](https://commons.wikimedia.org/wiki/File:Salle_des_%C3%89tats_-_salle_de_la_Joconde_-_Mona_Lisa_room_-_after_2109_renovation.jpg), the [Goppion display case](https://www.goppion.com/projects/mus%C3%A9e-du-louvre-salle-des-etats-showcase-for-mona-lisa) and [Figure 3 on p. 139 of the VRIC 2020 proceedings](https://ijvr.eu/article/download/3316/10872#page=139). The case door reference is 2.2 × 3.5 m. No architectural files, site photos or plans are embedded in the game.
- The estimated room is 20 × 36 m. Other artworks, side walls, lights, doorways and the protective case are simplified. The queue barriers have been omitted to allow walking. The [downloadable room study](https://sketchfab.com/3d-models/louvre-salle-des-etat-fd64c35b3ff54779ad7c5d0c8406a556) was a research lead only.
- The [Louvre’s VR project](https://www.louvre.fr/en/explore/life-at-the-museum/the-mona-lisa-in-virtual-reality-in-your-own-home) also explores a possible terrace. Our seat, sitter’s back, bridge, paths, landscape and letter are independent interpretations. The perspective is registered to the painting and cannot establish where Leonardo actually sat.

## Painting textures

Reproductions from Wikimedia Commons have been resized and converted to WebP. The gallery and portal use Leonardo’s panel. It also supplies the reference for the depth field, facial proportions and visual tests. The two Veronese paintings in addition to Cana are *La Belle Nani* and *The Supper at Emmaus*. Other gallery works include Tintoretto’s *Paradise* and paintings by Titian.

| public/art | Wikimedia Commons record |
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

## Environment materials

[Poly Haven](https://polyhaven.com/license) supplies the following CC0 diffuse maps. The assets were converted to WebP and scaled and tinted in the renderer.

| Texture | Creator |
| --- | --- |
| [diagonal_parquet](https://polyhaven.com/a/diagonal_parquet) | Jenelle van Heerden、Sergej Majboroda |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | Rob Tuytel |
| [stone_wall_02](https://polyhaven.com/a/stone_wall_02) | Dario Barresi、Charlotte Baglioni |
| [sparse_grass](https://polyhaven.com/a/sparse_grass) | Amal Kumar |
| [stony_dirt_path](https://polyhaven.com/a/stony_dirt_path) | eye-candy.xyz |
| [stone_tiles](https://polyhaven.com/a/stone_tiles) | Christopher Melani |

## Original studies

The valley and trees were made with built-in ImageGen. The [prompt record](PROMPTS.md) gives the input references.

The [bridge sketch, compass rose and wax seal](../src/studies.js) were drawn and modelled for this game. The sketch depicts the three arches of the playable bridge. These props are fictional. The [swallows](../src/swallows.js), [grasses and reeds](../src/breeze.js) and [ripples](../src/river.js) use original geometry and procedural animation.

## Music

Four original instrumental pieces were created with OpenAI Sound for this chapter. Each develops through contrasting sections. The edits balance their levels, shape their entrances and endings and use 32 kHz mono MP3 for delivery. The music is a contemporary interpretation of each setting.

| Location | File | Loop duration |
| --- | --- | --- |
| Room 711 | [Piano, strings and harp](../public/music/room-711.mp3) | 78 s |
| Facing Veronese’s banquet | [Dance of the recorders and viols](../public/music/feast.mp3) | 72 s |
| Leonardo’s terrace | [Viol, lute and flute](../public/music/terrace.mp3) | 108 s |
| River, bridge and cypresses | [A pastoral dialogue](../public/music/river.mp3) | 114 s |

## The sculpted sitter

The neutral head, neck and hand topology comes from Dan Ulrich’s [Human Base Meshes](https://www.blender.org/download/demo-files/) for Blender Studio, released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The source is version 1.4.1 of the [asset bundle](https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip) with SHA-256 `811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515`.

[`anatomy.npz`](../tools/anatomy.npz) stores only neutral positions in metres and polygon indices. The head and neck come from `GEO-body_female_realistic` above 1.198 m and within 0.149 m of the centre plane. Both hands use the same independent realistic hand mesh. The archive contains no photographs, materials or rigs.

The painting serves as a reference for proportions, pose and colour. Comparisons with the view from the easel guided the placement of the eyes, the curve of the smile and the colour washes on the face, neck and hands. [Glazes](../tools/glazes.csv) records the centre and spread of each wash in millimetres and the adjustment to each colour channel. The figure build uses these values and the neutral mesh, with no image inputs. The eyes, lids, lashes, hair, veil, clothing and chair have their own geometry.

The comparison in the README shows a crop of the painting next to the WebGL sculpture on a neutral background. Its camera matches the game’s easel. The profile, the back of the head and hidden parts of the hands and clothes are interpretations.

The sitter’s glances, blinks, smile and small changes of posture are original interpretations for this chapter. The [movement sequence](../src/gesture.js) drives the sculpted eyelids, lashes, eyes and cheeks. The hair and silk veil follow the head and shoulders with a slight delay in the lower locks. The [Blender build](../tools/studio.py) samples the same movements into editable keyframes.

For the profile study we checked the transition from the nasal bones to cartilage and soft tissue against [Anatomy of the nasal profile](https://pmc.ncbi.nlm.nih.gov/articles/PMC2526105/). We used the landmarks described by [Sforza and colleagues](https://www.sciencedirect.com/science/article/pii/S0379073810003762) to estimate the angle at the root between the base and the tip. The sculpt uses surface extrema as approximations. Population measurements provide context and cannot identify this sitter’s actual profile.

## Software and models

- [Three.js](https://github.com/mrdoob/three.js) provides rendering, GLB loading, batching and reflections. [three-mesh-bvh](https://github.com/gkjohnson/three-mesh-bvh) accelerates terrain queries. [meshoptimizer](https://github.com/zeux/meshoptimizer) compresses the geometry for delivery. All three use the MIT license. Their [notices](../public/third-party-notices.txt) ship with the viewer.
- [WorldGen](https://github.com/ZiYang-xie/WorldGen/blob/7ce7b2767fdf31e2727b69a2e61e2e950e3a017f/src/worldgen/utils/general_utils.py) by Ziyang Xie, [Apache 2.0](licenses/WorldGen.txt). The panorama rays and RGB-D backprojection in tools/reconstruct.py adapt this code for CPU calculation, negative Z forward, quantized positions, shared UV topology and seam closure. The viewer builds the terrain mesh without CUDA or Open3D. The FLUX pipeline and weights are unused.
- [DA360](https://github.com/antigravity-tech/DA360/tree/a0e9d33d9bcfabd6842b255e4ce0ba728db52853) by the Insta360 Research Team, [MIT](licenses/DA360.txt), supplies build-time network definitions. [DA360 Small](https://huggingface.co/hljiang/DA360) and [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small) use Apache 2.0 checkpoints. Only inference outputs are committed. The tools directory lists the revisions and hashes.
- [Blender](https://www.blender.org/) 4.5 LTS is used to sculpt the sitter, model the chair, compute ambient shadows and export the GLB. See the [authoring scripts’ GPL notice](RIGHTS.md).
- [Musée de Monde](https://github.com/galileo-ml/marble-hackathon), [Painted Worlds](https://github.com/akumar94/painted-worlds) and [汴河入画](https://github.com/zhengrui0207-png/qingming-game) are related projects. The viewer does not use their code, assets or remote services.
