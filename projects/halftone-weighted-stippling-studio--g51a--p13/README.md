# Halftone & Weighted Lloyd Stippling Studio (HiDPI Canvas + Python Imaging Kernel)

> Batch `20270102-g51a` · Slot `P13` · Category `D` · Status `V3`

Interactive visual art studio comparing Floyd-Steinberg error-diffusion dithering, Bayer ordered dithering, and weighted Voronoi/Lloyd stippling with real-time Canvas controls and a Python verification kernel.

## Key Findings & Verification
- **Outcome**: Verified Floyd-Steinberg mean luminance preservation and Lloyd stipple coordinate containment across synthetic luminance fields.
- **Automated Verification**: `2/2 unittest + node --check`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 added finite [0, 1] luminance range validation and bool-type guards; 2/2 unit tests and node --check pass.

## Reference Projects & Gap Analysis
- **[Secord (2002) Weighted Voronoi Stippling](https://www.cs.ubc.ca/labs/imager/tr/2002/secord2002b/secord.2002b.pdf)**: Paper describes C++ offline rendering; our studio brings interactive Lloyd stippling and halftone switching to HiDPI Canvas with mean-luminance verification.
- **[Ditherpunk (Surma)](https://surma.dev/things/ditherpunk/)**: Article focuses on shader dithering; our studio adds weighted Lloyd centroid relaxation alongside Floyd-Steinberg and Bayer matrices.
- **[StippleGen (Evil Mad Scientist)](https://github.com/evil-mad/StippleGen)**: StippleGen requires Processing/Java; our zero-install HTML5 Canvas + Python kernel runs natively in any browser.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
