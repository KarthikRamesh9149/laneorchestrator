# How many agents does one fix need?

[Watch the launch film](assets/laneorchestrator-product-demo.mp4) · [Animated preview](assets/laneorchestrator-product-demo.gif) · [Poster](assets/laneorchestrator-product-demo.png)

The film runs for 60 seconds. It uses labelled illustrations, excerpts from the local v0.6.4 routing helper and a measured comparison with native Codex. All essential information is on screen. The examples show how work can be assigned. Their timing does not represent live execution speed.

## Follow the three decisions

| Time | What happens | What to look for |
| --- | --- | --- |
| 0:00 | 172 lanes surround the project mark. | Each lane represents one bundled specialist. You can start without activating any. |
| 0:06 | A report with no date moves to the bottom. | One owner checks the order, missing dates and the diff. The host still controls write access. |
| 0:16 | [Project pagination](examples/parallel-specialists.md) splits into two paths. | The endpoint rejects invalid cursors. The client stops on the last page. The owner checks both against the same contract. |
| 0:29 | [A reconnect](examples/high-risk-change.md) could replay an event after a crash. | The brief decision shows what happens when independent review is required and no capacity is reserved. Work stops before edits. |
| 0:42 | Both workflows pass all 12 tasks on the first submission. | Native Codex uses 59 shell commands, the installed skill uses 37. Most of the token reduction comes from cached input. |
| 0:55 | The lanes resolve into the logo. | Select the installed skill in a [new Codex task](../README.md#quickstart). |

### Reproduce the router excerpts

Run these from a trusted v0.6.4 checkout with Python 3.9–3.14. The commands calculate decisions locally. Neither edits files, grants permission or starts a model.

```sh
python3 -m laneorchestrator orchestrate --v3 --brief --require-direct --objective "Fix date sorting in reports" --known-area --acceptance-criteria --files 1 --risk-assessment normal
python3 -m laneorchestrator orchestrate --v3 --brief --objective "Fix stream recovery after reconnects" --known-area --acceptance-criteria --files 2 --risk-assessment high
```

The second example deliberately lacks review capacity. A host can [reserve an independent review](routing-v3.md) with the full workflow.

### Check the comparison

The [v0.6.4 release](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4) includes the numeric rows. Filter to the Direct group. Each arm ran 12 JavaScript maintenance projects with GPT-6.3 Astra High. Each had one editor turn per task, including source discovery and verification. Both had to pass external tests and workflow checks. The 27.74% reduction is 230,622 fewer reported tokens divided by 831,272 native tokens. Estimated standard credits fell 1.59%. Actual charges and weekly allowance effects are unknown.

## Production credits

The film uses [Brag](https://github.com/latent-spaces/brag/tree/06379432a9243c951dfcc051153be18d2d261044/skills/brag), HyperFrames 0.10.45, the project's [original mark](../assets/logo-dark.svg) and Geist type. Interface, key and slide effects come from the CC0 packs by [Kenney](https://kenney.nl/) and [unicae_games](https://opengameart.org/content/keyboard-soundpack-1-typing-and-single-keystrokes). There is no music or narration.

The H.264 MP4 runs at 1920 × 1080 and 30 fps. The README embeds a short GIF with a still for readers who prefer reduced motion. None of these media files are required to run the plugin.

The [previous 78-second film](https://github.com/KarthikRamesh9149/laneorchestrator/blob/v0.6.4/docs/assets/laneorchestrator-product-demo.mp4) and [its renderer](../scripts/render_product_launch.py) show the earlier report-filter example. The [original walkthrough](assets/laneorchestrator-demo.gif) is also available.
