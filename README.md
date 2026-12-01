# openvla-quic plugin

QuIC multiplicative-adapter inference and QuIC training. Dense inference and training only (`none`). Quantized hosts are unsupported.

## Registration and dependencies

```bash
ovlab plugin register /path/to/openvla-quic
ovlab plugin sync openvla-quic
ovlab plugin check openvla-quic
```

`extension.json` declares pinned upstream source commits, model capabilities,
build roles, checkpoint catalogs and optional training hooks. This project can
be registered independently; it does not require another model plugin.

Shared Python primitives are the explicit **ovlab-openvla-support==0.2.0**
distribution. `extension.json` binds its Git repository to immutable commit
`9031e7827d97fccd1f0181cecd85a48c46b950de` and lists it in `control_sources` and every relevant build.
Host bundles freeze this source; images install it before this plugin. No sibling
checkout is required. Upstream model code has its own independent source pin.

## Configuration categories

- `configs/policy/`: model runtime and interface defaults.
- `configs/deploy/`: persistent-service settings, separate from policy settings.
- `configs/registry/`: checkpoint links and identities; large weights stay outside Git/images.
- `configs/train/`: model training defaults, when supported; the experiment supplies its dataset.
- `configs/evaluate/`: model-side evaluation selection; the experiment supplies benchmark, metrics, protocol and artifact store.

Each supported category has one commented example under `examples/`.
Default references use `plugin://openvla-quic/CATEGORY/default.yaml`. Copy an example
to ignored `configs/`, extend the plugin reference, and explicitly select that
extension from your experiment. No local file is applied automatically.
Benchmark scenarios, smoke experiments and ablation studies belong to user
experiments or the small OVLAB verification examples, not this plugin.

The default policy is an adapter template. In a workflow, bind the finalized training checkpoint with `checkpoint_from`. Standalone evaluation/deployment requires an extension with the adapter path and both SHA256 identities; templates cannot execute directly.

Choose checkpoints explicitly through your policy/registry extension or bind a
training output from the experiment. `configs/registry/default.yaml` provides
available references; it contains no model weights. Changing quantization is a
`settings.runtime.quantization` override validated by the plugin, not a separate
copy of the policy config.

## Build and validation

```bash
ovlab plugin build openvla-quic --dry-run
ovlab plugin build openvla-quic
```

Builds acquire registered sources in isolation and need no mutable `external/`
checkout. Model-specific Docker recipes and dependency locks belong to this
project. Python packaging includes its manifest, defaults, examples, recipes,
locks and control sources; it does not include another model's integration.

## Independent Git registration

```bash
ovlab plugin register https://github.com/kon0327/ovlab-plugin-openvla-quic.git --commit FULL_40_CHARACTER_COMMIT
ovlab plugin sync openvla-quic
ovlab plugin check openvla-quic
ovlab plugin build openvla-quic
```

Replace the commit with the exact revision you reviewed. Registration alone does
not install model dependencies or acquire checkpoint weights. For local work,
register this directory instead; user extensions explicitly inherit `plugin://`
references and are selected by an experiment or build profile.

Docker recipes run through OVLAB's generic staged context: `code/` supplies the
SDKs, `deploy/` supplies common installation helpers/configuration, and declared
project sources appear below `external/extensions/openvla-quic/`. This context is
assembled in isolation, not read from a developer's mutable `external/`.
Control imports must stay lightweight; runtime dependencies belong in locks and
recipes. Keep capabilities, compatible interfaces, quantization modes and train
hooks in `extension.json` consistent with actual implementation. LoRA is an
adapter selection within OpenVLA, not another registered plugin.

Build the distributable assets with
`python -m pip wheel --no-deps --no-build-isolation . -w dist`.
The project manifest, default configs, examples, locks and recipes are included.
OVLAB SDK usage and full acceptance workflow are documented in
[OVLAB's developer guide](https://github.com/kon0327/ovlab/blob/feat/external-plugin-projects/docs/POLICY_PLUGINS.md).

Run standalone packaging checks with `python -m pytest tests -q` (pytest, pip,
setuptools and wheel required; model runtimes and weights are not needed).

## Continuous integration

The CPU contract workflow builds and installs this project's wheel in isolation,
checks its packaged assets and declared SDK controls against OVLAB commit
`7b12fa1cafd57a8ab35c2af87d3200260e4928c6`, and runs project tests when present.
It uses pinned CPU dependencies and never loads model weights or native/GPU
runtimes. Native image and GPU qualification are separate release gates.
Update the framework pin deliberately when qualifying a new SDK release; the
[developer workflow](https://github.com/kon0327/ovlab/blob/7b12fa1cafd57a8ab35c2af87d3200260e4928c6/docs/EXTENSION_DEVELOPMENT.md)
explains the boundaries. A CI-only commit does not automatically update OVLAB's
production source registry.
