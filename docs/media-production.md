# LaneOrchestrator launch film

[Watch the silent 78-second film](assets/laneorchestrator-product-demo.mp4) · [Open the 20-second preview](assets/laneorchestrator-product-demo.gif) · [View the still](assets/laneorchestrator-product-demo.png)

The v0.6.0 film illustrates three coding decisions. The desktop and CLI sequences are labelled re-creations. All prompts, diagrams and example edits are scripted. For actual execution evidence, see [live validation](live-validation.md) and the [v0.6.0 evaluation](evaluation-0.6.0.md).

## What happens in the film

| Time | Scene | Decision |
| --- | --- | --- |
| 0:00 | Opening | How much help does your coding task need? |
| 0:06 | [Event-stream recovery](examples/high-risk-change.md) | A crash between applying an event and saving its checkpoint can cause duplicate work. Reserve an independent reviewer before editing. Give the reviewer the requirements, verified diff, digest and tests. |
| 0:28 | A report filter | Agree on invalid values and empty results. Give the API and UI specialists separate files and checks. Test the combined behaviour. The [pagination example](examples/parallel-specialists.md) applies the same approach. |
| 0:48 | [One README heading](examples/small-change.md) | The CLI returns a direct decision in Economy mode. After confirming write permission, the owner corrects one word and checks the diff. |
| 1:03 | [Operating modes](operating-modes.md) | Auto, Economy, Quality and Fast apply to one request. Permission to change the model and reasoning effort remains separate. |
| 1:12 | Closing | Start a Codex task with `$laneorchestrator`. |

The command shown in the README scene computes a local decision. It cannot edit a file, approve a change or launch an agent. To try your own decision, use the [offline example](routing-v3.md#try-a-decision-without-spending-credits).

## Rendering and assets

The [production renderer](../scripts/render_product_launch.py) draws the scenes from shapes, text and the [light](../assets/logo.svg) and [dark](../assets/logo-dark.svg) logo outlines. The MP4 contains 1920 × 1080 H.264 video at 30 frames per second with fast-start metadata and no audio track. The GIF uses selected frames at 1200 × 675. The README supplies a still for clients that honour reduced motion.

Rendering uses optional `skia-python` and Pillow packages. The film uses FFmpeg via `imageio-ffmpeg` or a local executable supplied with `--ffmpeg`. The brand export also needs `resvg-py`. Text uses locally available Helvetica Neue and Menlo, with Arial or DejaVu fallbacks. These tools and fonts are independent of the plugin runtime.

Run the renderer in a production environment with `--output` set to a directory outside the checkout. The default `--target preview` exports reference frames. Choose `film`, `gif`, `poster`, `brand` or `press` for individual exports, or `all` for the complete set. Check the final frames, dimensions and file sizes before replacing tracked assets. Keep the preview under 1 MiB and the full film under 10 MiB.

The [earlier walkthrough](assets/laneorchestrator-demo.gif) and its [renderer](../scripts/render_demo_gif.py) remain available for historical reference.
