# One last feature

[Download the 30-second film](https://raw.githubusercontent.com/KarthikRamesh9149/laneorchestrator/main/docs/assets/laneorchestrator-product-demo.mp4) · [English captions](assets/laneorchestrator-product-demo.en.srt) · [Animated preview](assets/laneorchestrator-product-demo.gif) · [Poster](assets/laneorchestrator-product-demo.png)

A developer asks Codex for one feature and ends up managing a team. The film follows the same request with LaneOrchestrator, then shows how the installed skill performed in a separate comparison with native Codex.

## What happens on screen

The Codex interface is a scripted recreation. The film compresses the action for clarity. You can [try the pagination request](examples/parallel-specialists.md) in a project with a cursor-based API and a typed client.

| Time | Scene |
| --- | --- |
| 0:00 | A request to add pagination turns into decisions about models, files and reviewers. |
| 0:04 | LaneOrchestrator brings those decisions into the Codex task. |
| 0:07 | The developer describes the goal once. Two specialists work on the API and TypeScript client in separate files. |
| 0:12 | The owner checks that both sides handle an empty page, a bad cursor and the last page. |
| 0:14 | A small change can stay with the current agent. |
| 0:17 | A separate trial compares native Codex with the installed skill on 12 JavaScript projects. |
| 0:27 | [Install the plugin](../README.md#quickstart) to try it on your own code. |

## Transcript

> I just wanted to ship one feature. Somehow, I became a project manager.
>
> So I built LaneOrchestrator for Codex. Now I just tell it what I want. It picks the right specialists, splits up the work, and checks it all fits together.
>
> And if one agent’s enough? It sticks with one.
>
> We tried it on twelve projects against native Codex. Both passed all twelve, first try. Ours used nearly 28 percent fewer tokens, and finished sooner.
>
> Save your tokens for the next feature.

## How to check the numbers

Open the [v0.6.4 release evidence](https://github.com/KarthikRamesh9149/laneorchestrator/releases/tag/v0.6.4) and filter the CSV to the **Direct** group. Each project has one native row (N) and one installed skill row (S). Both used GPT-6.3 Astra High settings. Each editor found its own files, ran checks and inspected the diff. Both passed all 12 on the first submission, including external tests and workflow checks.

| Total across the 12 projects | Native Codex | LaneOrchestrator | Reduction |
| --- | ---: | ---: | ---: |
| Reported tokens | 831,272 | 600,650 | 27.74% |
| Summed process seconds | 437.66 | 416.58 | 4.82% |
| Estimated standard credits | 33.408 | 32.878 | 1.59% |

Each task used one editor turn with no delegation or retry. These numbers measure direct work. The two-specialist example illustrates a different workflow. Time includes preparation and grading. The token difference came mostly from cached input. Actual charges and weekly allowance effects are unknown. [See the comparison and limitations](../README.md#measured-results).

## Try two more routing decisions

From a trusted v0.6.4 checkout, these commands show how the plugin handles a single-file change and a recovery fix with no reviewer available. Both run locally without editing files, granting permission or calling a model.

```sh
python3 -m laneorchestrator orchestrate --v3 --brief --require-direct --objective "Fix date sorting in reports" --known-area --acceptance-criteria --files 1 --risk-assessment normal
python3 -m laneorchestrator orchestrate --v3 --brief --objective "Fix stream recovery after reconnects" --known-area --acceptance-criteria --files 2 --risk-assessment high
```

The second decision blocks edits until the host can [reserve an independent review](examples/high-risk-change.md).

## Credits

The 1080p film uses the [project mark](../assets/logo-dark.svg), Three.js animation, Geist and Geist Mono. The male narration uses Kokoro’s synthetic `am_michael` voice. Typing and switch effects come from CC0 sound packs by [Kenney](https://kenney.nl/) and [unicae_games](https://opengameart.org/content/keyboard-soundpack-1-typing-and-single-keystrokes) via [Brag](https://github.com/latent-spaces/brag/tree/06379432a9243c951dfcc051153be18d2d261044/skills/brag). The MP4 includes optional English subtitles. These media files are separate from the installable plugin ZIP.
