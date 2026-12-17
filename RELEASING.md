# Releasing LaneOrchestrator

## Verify a download

Use the [GitHub release page](https://github.com/KarthikRamesh9149/laneorchestrator/releases) for the intended tag. Check the annotated tag, its commit and the matching release workflow run. The v0.6.3 workflow prepares two sets of downloads.

| Purpose | Files | Checksums |
| --- | --- | --- |
| Desktop plugin | `laneorchestrator-0.6.3-plugin.zip` | `plugin-SHA256SUMS` |
| Source, tests and development tools | `laneorchestrator-0.6.3.tar.gz`, `laneorchestrator-0.6.3.zip` | `SHA256SUMS` |

Download each set into its own empty directory. GitHub's automatic source archives have different contents. Compare the exact filenames and SHA-256 digests. On macOS, run `shasum -a 256 -c plugin-SHA256SUMS` in the plugin directory and `shasum -a 256 -c SHA256SUMS` in the source directory. On Linux, use `sha256sum -c` with the same filenames.

Verify the GitHub artifact attestations for the plugin ZIP, its checksum file and both source archives. For the plugin ZIP, run the following command from its download directory.

```sh
gh attestation verify laneorchestrator-0.6.3-plugin.zip \
  --repo KarthikRamesh9149/laneorchestrator \
  --signer-workflow KarthikRamesh9149/laneorchestrator/.github/workflows/release.yml \
  --source-ref refs/tags/v0.6.3
```

Repeat with `plugin-SHA256SUMS` and the two source archives in their respective directories. Confirm the source commit matches the reviewed tag. The source checksum list identifies the two attested archives. A matching checksum by itself only establishes consistency with that list.

From an independently reviewed checkout of the same tag, run `python scripts/verify_release.py <source-directory>` and `python scripts/verify_plugin.py <plugin-directory>` with a supported interpreter. The plugin verifier compares the archive against trusted source before exercising the extracted helpers in an isolated home. Neither verifier establishes host entitlement, successful model execution or public directory acceptance.

## Prepare a candidate

1. Align the package, both plugin manifests, archive names, changelog, release notes and planned annotated `vX.Y.Z` tag. Keep generated digests out of prose.
2. At the exact candidate commit, confirm a clean, synchronised `main`. Check documented links and commands. Run the 100-case acceptance surface and the full validator.

   ```sh
   python3 -m unittest tests.test_acceptance_100 -v
   sh scripts/validate.sh
   ```

   The first command must report exactly 100 passing tests. Inspect every required CI and security result, including annotations, for that commit.
3. Generate and review the benchmark report. Check the thresholds and [v0.6.0 evaluation scope](docs/evaluation-0.6.0.md). Keep local contract tests, live evidence and cost estimates distinct.
4. Build the source archives using `python scripts/build_release.py --output <empty-source-directory>` and the desktop ZIP using `python scripts/build_plugin.py --output <empty-plugin-directory>`. Both builders write a local `SHA256SUMS` in their own directory. Verify both sets. The tag workflow renames only the plugin checksum file to `plugin-SHA256SUMS` before verification and upload.
5. Test isolated marketplace installation, both skills, Essential with no profile writes, subset activation, cancellation, explicit updates of older profiles, drift refusal, uninstall and retained data. Cover the interactive 176-profile path and v0.1.0 control adoption separately. Keep account details, paths, tokens and private reports out of public evidence.
6. Complete the required security review and a fresh independent read-only review. Resolve blocking findings before publication. The verifier's bounded credential and local-path checks can miss sensitive material. Contain suspected exposure before any public action.

## Publish only with authorisation

Confirm the [GitHub settings](docs/github-settings.md), required check sources and both branch and release-tag protections. Any visibility change requires separate authorisation. If protections depend on visibility, apply and verify them immediately after the authorised change, before tagging.

Create the annotated tag on the reviewed commit and wait for the [tag workflow](.github/workflows/release.yml) to pass. Download both verified artifact sets from that exact run. Attach those five files unchanged to the GitHub Release. Verify their checksums and attestations, then repeat the marketplace installation and public-link checks from a clean, unauthenticated context where applicable.

Keep publication, directory submission and directory acceptance separate in the release record. Never move or reuse a public tag. Correct an error with a new patch version and changelog entry. For rollback and retained data, see [upgrading](docs/upgrading.md) and [removal](docs/removal.md).
