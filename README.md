# OutreCadre · Passage 711

[Play in English](https://eronwu.github.io/outre-cadre/?lang=en)　·　[Jouer en français](https://eronwu.github.io/outre-cadre/?lang=fr)　·　[中文试玩](https://eronwu.github.io/outre-cadre/?lang=zh)　·　[Single-file edition](https://eronwu.github.io/outre-cadre/Passage-711.html)

Walk into Leonardo’s *Mona Lisa* from Room 711 at the Louvre. Begin at the painter’s seat. Look back through the frame at Veronese’s *The Wedding Feast at Cana*, then follow the path down to the stone bridge. Three notes are hidden along the way.

![A seated 3D reconstruction viewed from the easel, with the valley behind her](docs/screens/arrival.jpg)

This is a free, independent art project with no ads, sponsorship or affiliation with the Musée du Louvre. The room is an approximation. The sitter, seat, valley and unsigned letter are artistic interpretations. [Art and software credits](docs/SOURCES.md) · [Rights and scope](docs/RIGHTS.md) · [ImageGen prompts](docs/PROMPTS.md)

## Visit

Use **Step inside** or walk straight ahead. Select **Stand and explore** to step around the sitter. Approach the easel, compass and sealed letter for a historical note, a close look at the painting and an original fictional story. Choose **Painter’s view** to return to the initial composition, or **Back to the gallery** to leave.

You can also start on foot at any of the three stops. At the bridge, watch the compass needle settle and two swallows dip to the river. Click or tap the water to send out a ripple. Select **Read** to open the local note.

| [Easel](https://eronwu.github.io/outre-cadre/?view=easel) | [Stone bridge](https://eronwu.github.io/outre-cadre/?view=bridge) | [Cypress grove](https://eronwu.github.io/outre-cadre/?view=grove) |
| --- | --- | --- |
| ![Wind lifts one corner of the drawing](docs/screens/easel.jpg) | ![A swallow leaves a ring on the river](docs/screens/swallow.jpg) | ![The corner of the letter curls beside its wax seal](docs/screens/grove.jpg) |

Press **H** to open the **Visitor guide**. You can set **Mona Lisa’s movements** and **Ambient motion** independently to **System**, **On** or **Off**. Both start on **System** and follow your device’s reduced motion setting. Movement pauses while you read a note, open the guide or switch tabs. The gallery remembers each choice.

Select the **speaker** or press **M** to hear the music. Press **T** twice from the starting position to face *The Wedding Feast at Cana* and hear the banquet music. You can also turn toward Veronese as you walk. Hold the view for a moment to change the music.

Press **T** once more to return to Leonardo. Cross the frame to hear the terrace theme and descend toward the bridge for the river music. Each piece resumes where you left it during this visit. On future visits, the gallery remembers your choice of sound on or off. Playback waits for your first interaction.

[**Open the close-up**](https://eronwu.github.io/outre-cadre/?view=orbit) to see the face from the painter’s position. Watch for the first blink about two seconds in. Her gaze shifts a little before her head turns, and the corners of her mouth lift. Set **Mona Lisa’s movements** to **Off** to hold the original pose for comparison.

![The 3D sitter at rest, blinking and turning with a slight smile](docs/screens/movements.jpg)

Choosing **View in 3D** from [**Painter’s view**](https://eronwu.github.io/outre-cadre/?view=portrait) starts at an angle so you can see the depth of the face. Drag to orbit the chair. Scroll, pinch or use the zoom buttons to study the eyelids, crossed fingers and folds of the veil. Press **O** or **Esc** to return to the easel.

| At the easel and in the studio | Behind the sitter |
| --- | --- |
| ![Detail of the original painting on the left and the Blender sculpture on the right](docs/screens/comparison.jpg) | ![View behind the sitter in the game](docs/screens/reverse.jpg) |

The comparison pairs a detail of Leonardo’s panel on the left with a render of the game’s sculpture from the easel on the right. Tests check eye positions, perspective and colour differences around the eyes, mouth, jaw and hands. A single painting leaves the depth of the face, the profile, the back of the head and the hidden folds open to interpretation.

![Both profiles and the painter’s view of the same sculpture in neutral surroundings](docs/screens/profiles.jpg)

Inspect the model from [the painter’s left](https://eronwu.github.io/outre-cadre/?view=orbit&angle=-103), [the painter’s right](https://eronwu.github.io/outre-cadre/?view=orbit&angle=70) or [a quarter turn from the easel](https://eronwu.github.io/outre-cadre/?view=orbit&angle=90). The optional `angle` parameter sets the initial camera bearing in degrees. You can still orbit freely.

| Control | Action |
| --- | --- |
| WASD, physical ZQSD on AZERTY, or arrow keys | Walk |
| Shift | Walk faster |
| O at the easel | Start or end inspection |
| Drag or left and right arrows during inspection | Circle the chair |
| Scroll, pinch, + / − or up and down arrows during inspection | Zoom |
| Drag the scene | Look around |
| Click or tap the river while walking | Make ripples |
| E or Enter | Enter, rise, read or return through the frame |
| T | Switch between the portrait, the room and Veronese’s painting |
| M | Turn music on or off |
| J, H, F | Field notes, guide, full screen |
| Esc or B | Close a note, end inspection or return to the gallery |

On touchscreens use the joystick to move and drag elsewhere to look around. English is the default. Switch between English, French and Simplified Chinese without changing the scene or position. The browser saves your journal and language choice when storage is available.

| Salle des États | Toward the bridge |
| --- | --- |
| ![Room 711](docs/screens/full-room.jpg) | ![The path and the bridge](docs/screens/valley.jpg) |

## Run locally

Use a WebGL 2 browser with hardware acceleration. For the offline edition, right-click the single-file link above and save the linked HTML file, or use **Visitor guide → Download the offline edition**. Open it directly from disk. No server or model service is needed. Browser storage for the local file is separate from the hosted game.

The online gallery loads about 2.67 MB of resources before HTTP compression. The first crossing loads the 4.90 MB sculpture and the valley. Select the progress button again to stay in the room while they finish loading. A direct link into the painting loads both scenes immediately. Music loads one track at a time when enabled. The single-file edition includes all four tracks and both scenes in about 15.6 MB.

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

Browser tests use installed Chrome. To use bundled Chromium, run `npx playwright install chromium` and set `PW_CHANNEL=chromium`. Coverage includes the three languages, comparison with the painting, orbiting, touch zoom, the return to the painter’s seat, both passage directions, walking, journal persistence, touch joystick, interrupted loads, download and offline use. Tests also visit all three stops directly and check motion preferences and taps on the river.

To check an actual deployment and the file downloaded by that visit, run the following.

```sh
PASSAGE_URL=https://eronwu.github.io/outre-cadre/ npm run test:browser
PASSAGE_HTML=test-results/online/Passage-711.html npm run test:offline
```

## How the world is built

- **Museum.** One scene unit represents one metre. The two main paintings use their catalogue dimensions. The room, side walls, lighting, position of other paintings and case are estimates from references. Only the *Mona Lisa* can be entered in this chapter.
- **Painting and portal.** Depth Anything V2 Small supplies a relative depth field for the transition through the painting. The gallery and portal use the reproduction of Leonardo’s panel.
- **Sculpture.** Blender fits a subdivided head to landmarks measured on the painting, then shapes the eyelids, nose, smile and jaw in three dimensions. The eyes, lashes, hair, veil, clothes, hands and chair have their own geometry. Each row of [glazes.csv](tools/glazes.csv) defines a wash of colour by its centre, spread in three dimensions and change in pigment. Blender applies these washes to the vertices and traces short shadow rays between nearby surfaces. At close range the game uses the live scene’s colour and depth to soften edges and add fine cracks that follow the surface. The [editable GLB](public/world/joconde-3d.glb) contains no images or texture coordinates. The same figure stays in the world when you walk away from the easel.
- **Valley.** DA360 Small estimates depth from a painted panorama. An adapted WorldGen projection bakes 512 × 256 world-space vertices. Three.js and three-mesh-bvh handle terrain, collisions, buildings, water, vegetation and the bridge. The playable area has a radius of about 32 metres. The distant mountains are scenery. This is offline reconstruction with real-time rendering. There is no live generation, API key, paid inference or model download during play.
- **Sitter’s movements.** A [52-second sequence](src/gesture.js) controls the eyelids, gaze and smile through Blender shape keys. The head turns slightly and the torso shifts with each breath. The roots of the hair follow the head while the lower curls and veil settle more slowly against the shoulders. The forearms and chair stay in place. The browser computes each pose from the same sequence used to animate the Blender file.
- **Ambient motion.** The [wind](src/breeze.js) moves through the grass and reeds and lifts the corners of the [sketch and letter](src/studies.js). The [swallows](src/swallows.js) flap, bank and glide along separate curves. Each dip disturbs the [river](src/river.js), where the current carries the rings away. The browser draws these details without downloading additional models or video.

### Optional model builds

The committed meshes, textures and depth outputs are sufficient for the game. Authoring uses Git, curl, uv and Python 3.11. Tested on Apple silicon. The depth step fetches two pinned checkpoints of about 100 MB each, checks SHA-256 and runs on CPU. The figure step uses an isolated Blender 4.5 LTS Python environment and the neutral cages in `tools/anatomy.npz`. It also uses Node.js 24 and the dependencies installed by `npm ci` to [sample the animation](tools/motion-samples.js). You can build the figure independently of the depth step.

```sh
./tools/rebuild.sh
./tools/build-figures.sh
npm test
```

The figure build reads `tools/anatomy.npz` and `tools/glazes.csv`. It writes an animated, self-contained Blender scene to `release/La-Joconde.blend` and a mesh with facial shape keys to `public/world/joconde-3d.glb`. The web build uses the GLB with the live animation code.

In Blender, press **Space** to play at 30 frames per second. Frame 1 shows the pose at the easel, frame 53 catches a blink and frame 126 shows a small turn and smile. Render a frame with **F12**. The **Easel** camera frames the full composition. The **Study** camera frames the eyes and smile from the same optical centre. The translucent veil is hidden in the solid viewport so you can inspect the hair. It is visible in the render and the game.

The figure build checks the eyelids as they close and the contacts between the sleeves, hands, skirt and chair. Camera tests project the whole figure at different angles to catch clipping at full length. Browser tests check that switching off the sitter’s movements restores the original pose even when the scenery is controlled separately.

The web build uses meshoptimizer for Pages and the single-file edition. It decodes every stream with the browser’s decoder, checks triangle winding and increases precision on delicate parts to avoid collapsed or inverted faces. Each position coordinate stays within 0.008 mm of the Blender export. Each pigment channel stays within 8 steps on a 16-bit scale. The build also checks normal directions and hair highlights. Valley coordinates use lossless row differences. The GPL-3.0-or-later notice applies to the Blender scripts listed in [Rights and scope](docs/RIGHTS.md).

The upstream DA360 constructor may report that its separate pretraining file is missing. The reconstruction then loads the complete checkpoint and fails if a required parameter is absent.
