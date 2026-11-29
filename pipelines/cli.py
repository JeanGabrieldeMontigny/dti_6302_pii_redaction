"""Run pipeline steps without Airflow.

uv run python -m pipelines.cli all
uv run python -m pipelines.cli validate_raw preprocess --config configs/default.yaml
uv run python -m pipelines.cli evaluate --model e2 --decode best --split test
"""

from __future__ import annotations

import argparse
import inspect
import json
import logging

from pipelines.steps import EXTRA_STEPS, STEPS
from src.config import load_config


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "steps",
        nargs="+",
        choices=[*STEPS, *EXTRA_STEPS, "all"],
        help="'all' runs the pipeline steps in order; "
        + ", ".join(EXTRA_STEPS)
        + " run on request",
    )
    parser.add_argument(
        "--config", default=None, help="YAML config (default: configs/default.yaml)"
    )
    # Options passed only to the steps that take them (evaluate, compare, decode_sweep, ...).
    parser.add_argument("--split", default=None, help="split to evaluate (validation | test)")
    parser.add_argument(
        "--model", default=None, help="evaluate: regex_baseline, model version or experiment"
    )
    parser.add_argument(
        "--decode", default=None, choices=["configured", "best"], help="evaluate: decoding"
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    cfg = load_config(args.config)
    options = {k: getattr(args, k) for k in ("split", "model", "decode")}
    options = {k: v for k, v in options.items() if v is not None}
    steps = list(STEPS) if "all" in args.steps else args.steps
    for name in steps:
        logging.info("=== %s ===", name)
        step = STEPS.get(name) or EXTRA_STEPS[name]
        accepted = inspect.signature(step).parameters
        kwargs = {k: v for k, v in options.items() if k in accepted}
        print(json.dumps({name: step(cfg, **kwargs)}, indent=2, default=str))


if __name__ == "__main__":
    main()
