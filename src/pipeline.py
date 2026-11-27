"""Single entry point: python -m src.pipeline <stage>."""
from __future__ import annotations

import argparse
import importlib

from src.config import set_seed

STAGES = {
    "data": ("src.data", "run"),
    "eda": ("src.eda", "run"),
    "baselines": ("src.baselines", "run"),
    "train": ("src.train", "run"),
    "evaluate": ("src.evaluate", "run"),
    "inventory": ("src.inventory", "run"),
    "explain": ("src.explain", "run"),
    "export": ("src.export", "run"),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=[*STAGES, "all"])
    args = parser.parse_args()
    set_seed()
    for name in STAGES if args.stage == "all" else [args.stage]:
        module, func = STAGES[name]
        getattr(importlib.import_module(module), func)()


if __name__ == "__main__":
    main()
