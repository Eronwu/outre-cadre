# Rights and scope

OutreCadre is a free, independently produced art experience with no advertising or sponsorship. It has no affiliation with or endorsement by the Musée du Louvre. The following describes the sources and intended use of Passage 711. It does not grant rights in third-party material.

## Paintings and photographs

The gallery contains ten reproductions of works by Leonardo da Vinci, Paolo Veronese, Titian and Tintoretto. [The asset ledger](SOURCES.md) links the individual Wikimedia Commons file records. Nine records identify the reproduction as public domain. For *The Supper at Emmaus*, the photographer also supplied a [CC0 dedication](https://commons.wikimedia.org/wiki/File:Les_P%C3%A8lerins_d%27Emma%C3%BCs_-_Paolo_Veronese_-_Mus%C3%A9e_du_Louvre_Peintures_INV_146_%3B_MR_385.jpg). The files have been resized and encoded in WebP. The gallery uses no photograph downloaded from the Louvre collections portal.

The works predate the normal French term of protection in [Article L123-1](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006278937). Under [Article 14 of EU Directive 2019/790](https://eur-lex.europa.eu/eli/dir/2019/790/oj/eng), reproducing a public-domain work of visual art does not by itself create new copyright or related rights. A reproduction with its own original creative contribution can be protected. Rights in photography and contractual terms can vary by source and country.

The project credits artists and distinguishes the original paintings from its own reconstructions. French moral rights continue under [Article L121-1](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006278891). Articles 22 and 23 of the [Copyright Law of the People’s Republic of China](https://wb.flk.npc.gov.cn/flfg/PDF/3d00c03d87cf4863878081a3e1b54638.pdf) distinguish continuing authorship, modification and integrity protections from economic terms.

## Museum and interpretation

“Louvre” and “Salle des États” identify the setting. The project has its own name, mark and interface. It does not use the museum logo, claim approval, import its VR experience or reproduce the Pyramid. Museum pages and the research plan serve as factual and visual references. The [museum website terms](https://www.louvre.fr/en/legal-information-and-terms-of-use) and [collections terms](https://collections.louvre.fr/page/cgu) govern their own materials.

The Louvre and Tuileries form a French national estate under [Article R621-98](https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000049595401/2026-05-07). [Article L621-42](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032857919/) addresses commercial use of images of national-estate buildings and includes exceptions for purposes such as art, culture and education. Reassess the planned use before paid distribution, promotional partnerships or reproducing contemporary exhibition designs more closely. The article does not confer a blanket right to copy designs, photographs or branding.

Room 711 is an independent approximation. Its two principal paintings use catalogue dimensions. The painter’s seat, landscape and three-dimensional surfaces outside the image are interpretations. No historical likeness or surveyed architectural accuracy is asserted. The note signed by no one is an original fiction. The [production prompts](PROMPTS.md) identify the generated studies.

## Engineering

- The [Three.js, three-mesh-bvh and meshoptimizer MIT notices](../public/third-party-notices.txt) ship with both editions. The GLB loader and meshoptimizer decoder ship with Three.js.
- The [anatomical base meshes](SOURCES.md#the-sculpted-sitter) by Dan Ulrich come from Blender Studio’s CC0 Human Base Meshes bundle.
- [Poly Haven](https://polyhaven.com/license) publishes the six material textures under CC0. The asset ledger lists the individual artists.
- The reconstruction code identifies the adapted WorldGen operations and includes the [Apache 2.0 text](licenses/WorldGen.txt). DA360 is an optional [MIT-licensed dependency](licenses/DA360.txt). The [DA360](https://huggingface.co/hljiang/DA360) and [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small) checkpoint pages list Apache 2.0. Only the derived data ships with the game.
- Following [Blender’s published guidance](https://www.blender.org/about/license/), the authoring scripts [panel.py](../tools/panel.py), [sculpt.py](../tools/sculpt.py) and [studio.py](../tools/studio.py) are licensed under [GPL-3.0-or-later](licenses/GPL-3.0.txt). The browser does not load Blender or these Python scripts. The license grant for those scripts does not extend to the viewer, models, other assets or documentation.

No blanket reuse license is granted for the rest of the project. Existing third-party licenses and public-domain status remain unchanged.
