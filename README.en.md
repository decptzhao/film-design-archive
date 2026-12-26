# Film Design Archive

[简体中文](README.md) · **English**

I have always loved the design of old film boxes. Within such a small area of packaging, designers found inventive ways to work with typography, color and graphics. Many of those ideas are still worth learning from today. As film has gradually faded from everyday life, I do not want these packaging designs to be forgotten. I started this project to leave behind a digital archive where we can browse, find and revisit them.

The project focuses on **closed 35 mm film paper cartons**, preserving die lines, printed artwork, reconstruction records and interactive models, with rounded folds, real paper thickness and responsive studio lighting. Wear may be restored conservatively; unknown information is never invented. The film cartridge workflow is currently paused.

![Original fictional demo carton](docs/demo/hero.jpg)

[Interactive offline demo](docs/demo/index.html) (download/open locally).

## What source is available?

This repository contains original reconstruction tools, a neutral Blender studio, example fixtures and an offline WebGL viewer generator. Historical collection images and packaging artwork are **not** distributed here. See [rights policy](NOTICE.md).

## Quick start

Linux reference environment: Python 3.11+, Node.js 20+, Blender 4.3+, Mesa EGL/GLES 3, ImageMagick 7, DejaVu Sans fonts.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
python examples/make_demo.py
python film.py examples/input --round 1 --check
python film.py examples/input --round 1 --jobs 4
python inspect_faces.py film-work/R01-new.json
```

The synthetic examples are fictional engineering test cartons. Inputs use an explicit 300×360 registration grid and 10 individual source scans. See [input / workflow](docs/WORKFLOW.md). The archive is local; external storage and Figma require separately authorized connectors.

## Project structure

| Path | Purpose |
| --- | --- |
| engine/ | Geometry, UV, ink restoration, lighting, Blender, WebGL and technical QA |
| examples/ | Original synthetic fixture generator |
| film.py | Per-item cache, preflight, independent ten-carton batch |
| sync.py | Package verification and local Figma staging |
| checkpoint.py | Durable round ledger and resume gates |
| docs/ | Input specification, QA and contribution guide |
| catalog.json | Empty public catalog; private production catalog is separate |
| private/ and film-work/ | Local data, ignored by Git |

## Design standards

- Preserve actual packaging design; differentiate restoration and reconstruction.
- Keep original files immutable; retain intermediate print, die line and UV stages.
- Physical folds with curvature and paper thickness; no cosmetic seams.
- Perspective with stable rotation, view-dependent HDR lighting, no ground shadow.
- Per-item technical QA is not evidence of historical identity, visual approval or permission to publish.
- Every round has exactly ten unique variants; reuse verified inputs, never recount a replay.

## Status

Engineering preview. The synthetic ten-carton batch passed 340 technical views, Blender/GLB re-open and the local checkpoint gate in the reference Linux environment. Only the closed-carton family is implemented; more die-cut structures need independent calibration. Visual and rights review must be explicit, even after technical tests pass.

Code license: [MIT + NO CLAUDE (MITNC-1.0)](LICENSE), a source-available license, not an OSI-approved open-source license. The earlier [initial MIT-licensed revision](https://github.com/decptzhao/film-design-archive/tree/755f1765df6a0b2e6f670dd677b81384e44e2c2b) remains available under its original terms. Third-party trademarks and artworks remain their holders' property. See [NOTICE.md](NOTICE.md) for scope.
