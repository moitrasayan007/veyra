# Veyra

**A programming language for machine learning, created by [Sayan Kumar Moitra](https://github.com/moitrasayan007).**

[![Veyra CI](https://github.com/moitrasayan007/veyra/actions/workflows/test.yml/badge.svg)](https://github.com/moitrasayan007/veyra/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

Write a loss as an ordinary expression. Declare the weights with `param`. Use `step` to differentiate the loss and update every connected parameter together.

```veyra
let x = [-2, -1, 0, 1, 2]
let y = [-7, -4, -1, 2, 5]
param slope: [] = 0
param bias: [] = 0

for epoch in 0..30 {
    let loss = mse(slope * x + bias, y)
    step loss by 0.25
}

print(slope * 4 + bias)  # approximately 11
```

Veyra has its own parser, lexical checker, interpreter and reverse-mode differentiation engine. It runs on Python and NumPy using CPU float64 tensors. The `.vey` programs in this repository range from the line fit above to a [million-parameter character transformer](examples/gpt.vey).

## Try it locally

Use Python 3.9 or later. From a fresh terminal on macOS or Linux, run the following. If you downloaded the source archive, start inside its extracted directory and skip the first two commands.

```sh
git clone https://github.com/moitrasayan007/veyra.git
cd veyra
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
veyra examples/hello.vey
```

On Windows, create the environment with `py -m venv .venv` and activate it in PowerShell with `.venv\Scripts\Activate.ps1`. Then use the same installation and example commands. With NumPy installed, `python -m veyra` also runs directly from a checkout.

## Train a transformer in two commands

```sh
veyra --seed 0 --allow-read --save harbor.json examples/gpt.vey
veyra --seed 0 --load harbor.json examples/generate.vey
```

The first command trains two causal attention blocks on a short harbor journal. The second predicts one character at a time. The model has 1,000,000 trainable weights, four attention heads per block and a 16-character context. It learns recurring patterns, still misspells words and can memorize training text. It is a teaching example for language modeling.

On the included data with seed 0, next-character validation loss fell from 3.355 to 1.107 nats after 240 updates. See the [training guide](docs/gpt.md) for the split, model, output and limitations. See the [CPU benchmark](docs/benchmarks.md) for an equivalent PyTorch implementation and numerical checks.

## What to try next

| Goal | Command |
| --- | --- |
| Check a program without executing it | `veyra --check examples/linear.vey` |
| Differentiate a function | `veyra -e 'fn f(x) { return x ** 2 }; print(grad(f, 3))'` |
| Fit a line and extrapolate | `veyra examples/linear.vey` |
| Save a two-layer classifier | `veyra --save weights.json examples/xor.vey` |
| Predict with its weights | `veyra --load weights.json examples/predict.vey` |
| Flag outliers in local data | `veyra --allow-read examples/sensors.vey` |
| Classify unseen synthetic points | `veyra examples/spiral.vey` |

Use a fresh checkpoint path. `--save` replaces the named JSON file on success. Run trusted programs only. Execution limits help catch mistakes but cannot isolate untrusted programs.

[First tutorial](docs/tutorial.md) · [Language reference](docs/reference.md) · [VS Code extension](editors/vscode/README.md) · [Roadmap](ROADMAP.md)

## Help build Veyra

Start with the [contribution guide](CONTRIBUTING.md) or pick a [good first issue](https://github.com/moitrasayan007/veyra/labels/good%20first%20issue). Small reproducible examples of confusing errors, unexpected gradients or setup friction are especially useful. To run the tests locally, use `python -W error -m unittest discover -s tests -v`.

The main components are the [parser](veyra/frontend.py), [static checks](veyra/analysis.py), [runtime](veyra/runtime.py) and [tensor engine](veyra/tensor.py). Version 0.2.0 is experimental. It supports first-order differentiation on CPU. Native compilation, GPU kernels and distributed training are future work.

## License and attribution

Copyright 2026 Sayan Kumar Moitra. Licensed under [Apache 2.0](LICENSE). See [NOTICE](NOTICE) for attribution.
