# OutreCadre · Passage 711

[Play in English](https://eronwu.github.io/outre-cadre/?lang=en)　·　[Jouer en français](https://eronwu.github.io/outre-cadre/?lang=fr)　·　[中文试玩](https://eronwu.github.io/outre-cadre/?lang=zh)　·　[Single-file edition](https://eronwu.github.io/outre-cadre/Passage-711.html)

Walk into Leonardo’s *Mona Lisa* from Room 711 at the Louvre. Begin at the painter’s seat. Look back through the frame at Veronese’s *The Wedding Feast at Cana*, then follow the path down to the stone bridge. Three notes are hidden along the way.

![View from the easel with the original portrait, the terrace and the valley](docs/screens/arrival.jpg)

This is a free, independent art project with no ads, sponsorship or affiliation with the Musée du Louvre. The room is an approximation. The valley, sitter’s back, seat and story are artistic interpretations. [Art and software credits](docs/SOURCES.md) · [Rights and scope](docs/RIGHTS.md) · [ImageGen prompts](docs/PROMPTS.md)

## Visit

Use **Step inside** or walk straight ahead. Select **Stand and explore** to step around the sitter. Approach the easel, compass and sealed letter for a historical note, a close look at the painting and an original fictional story. Choose **Painter’s view** to return to the initial composition, or **Back to the gallery** to leave.

The same seated figure remains in the scene throughout your visit. Her face, hands, clothing and veil use the painting itself as a texture. At the painter’s seat they line up with Leonardo’s composition. Walk around the chair to see an imagined view of the back of her veil and dress. The sitter is still.

| Control | Action |
| --- | --- |
| WASD, physical ZQSD on AZERTY, or arrow keys | Walk |
| Shift | Walk faster |
| Drag the scene | Look around |
| E or Enter | Enter, rise, read or return through the frame |
| T | Switch between the portrait, the room and Veronese’s painting |
| J, H, F | Field notes, guide, full screen |
| Esc or B | Close a note or return to the gallery |

On touchscreens use the joystick to move and drag elsewhere to look around. English is the default. Switch between English, French and Simplified Chinese without changing the scene or position. The browser saves your journal and language choice when storage is available.

| Salle des États | Toward the bridge |
| --- | --- |
| ![Room 711](docs/screens/full-room.jpg) | ![The path and the bridge](docs/screens/valley.jpg) |

## Run locally

Use a WebGL 2 browser with hardware acceleration. For the offline edition, right-click the single-file link above and save the linked HTML file, or use **Visitor guide → Download the offline edition**. Open it directly from disk. No server or model service is needed. Browser storage for the local file is separate from the hosted game.

Development uses Node.js 24 and npm.

```sh
npm ci
npm run dev
```

`npm run build` produces the Pages site under `dist/` and a portable `release/Passage-711.html`. Pushing to main runs the tests and deploys through GitHub Actions. Relative paths support repository subdirectories.

```sh
npm test
npm run build
npm run test:browser
npm run test:offline
```

Browser tests use installed Chrome. To use bundled Chromium, run `npx playwright install chromium` and set `PW_CHANNEL=chromium`. Coverage includes the three languages, the return to the painter’s seat, both passage directions, walking, journal persistence, touch joystick, interrupted loads, download and offline use.

To check an actual deployment and the file downloaded by that visit, run the following.

```sh
PASSAGE_URL=https://eronwu.github.io/outre-cadre/ npm run test:browser
PASSAGE_HTML=test-results/online/Passage-711.html npm run test:offline
```

## How the world is built

- **Museum.** One scene unit represents one metre. The two main paintings use their catalogue dimensions. The room, side walls, lighting, position of other paintings and case are estimates from references. Only the *Mona Lisa* can be entered in this chapter.
- **Portrait.** Depth Anything V2 Small supplies the panel’s relative depth. The portal uses it during the transition. A separate Blender mesh aligns the painted front to the easel camera, with independent geometry for the other side, a pleated skirt and a walnut chair. The registration test measures the projection of the front vertices in source pixels. It says nothing about the historical accuracy of the unseen surfaces.
- **Valley.** DA360 Small estimates depth from a painted panorama. An adapted WorldGen projection bakes 512 × 256 world-space vertices. Three.js and three-mesh-bvh handle terrain, collisions, buildings, water, vegetation and the bridge. The playable area has a radius of about 32 metres. The distant mountains are scenery. This is offline reconstruction with real-time rendering. There is no live generation, API key, paid inference or model download during play.

### Optional model builds

The committed meshes, textures and depth outputs are sufficient for the game. Authoring uses Git, curl, uv and Python 3.11. Tested on Apple silicon. The depth step fetches two pinned checkpoints of about 100 MB each, checks SHA-256 and runs on CPU. The figure step uses an isolated Blender 4.5 LTS Python environment. It can run independently with the committed depth files.

```sh
./tools/rebuild.sh
./tools/build-figures.sh
npm test
```

The Blender project is saved as `release/La-Joconde.blend` with packed images. The viewer connects the material slots in `public/world/portrait.glb` to local WebP textures. The GPL-3.0-or-later notice applies to the Blender scripts listed in [Rights and scope](docs/RIGHTS.md).

The upstream DA360 constructor may report that its separate pretraining file is missing. The reconstruction then loads the complete checkpoint and fails if a required parameter is absent.
