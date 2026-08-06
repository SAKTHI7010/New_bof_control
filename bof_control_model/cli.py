"""
Command-line interface for the BOF integrated control model.

Two subcommands, one per model.

Static -- what charge does this heat need?::

    python -m bof_control_model static
    python -m bof_control_model static --hm-wt 135 --scrap 18 --basicity 3.5
    python -m bof_control_model static --plot outputs/charge.png

Dynamic -- follow the blow from the waste gas::

    python -m bof_control_model dynamic
    python -m bof_control_model dynamic --csv data/my_heat.csv --out results.csv
    python -m bof_control_model dynamic --excel B289502.xlsx --plot outputs/deck.png

Both -- run the static model, then blow the heat against its oxygen setpoint::

    python -m bof_control_model both
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .dynamic import run_model
from .detector import compute_risk, summarize
from .dataio import load_csv, load_excel, load_reference, export_results
from .static import (StaticInputs, run_static, static_defaults, charge_balance,
                     summarize_static)


# ------------------------------------------------------------------ static -- #
def _add_static_args(ap: argparse.ArgumentParser) -> None:
    d = static_defaults()
    g = ap.add_argument_group("charge inputs (defaults = reference heat B289502)")
    for flag, attr, unit in [
        ("--hm-wt", "hm_wt", "t"), ("--hm-temp", "hm_T", "degC"),
        ("--hm-c", "hm_C", "%"), ("--hm-si", "hm_Si", "%"), ("--hm-mn", "hm_Mn", "%"),
        ("--hm-p", "hm_P", "%"), ("--hm-s", "hm_S", "%"),
        ("--scrap", "scrap", "t"), ("--millscale", "millscale", "t"),
        ("--ore", "ore", "t"), ("--dri", "dri", "t"), ("--rdolo", "rdolo", "t"),
        ("--target-c", "tgt_C", "%"), ("--target-temp", "tgt_T", "degC"),
        ("--basicity", "slag_B", "-"), ("--slag-feo", "slag_FeO", "%"),
        ("--slag-mgo", "slag_MgO", "%"), ("--conv-life", "conv_life", "heats"),
        ("--err-heat", "err_heat", "GJ"), ("--err-oxy", "err_oxy", "NM3"),
    ]:
        g.add_argument(flag, dest=attr, type=float, default=getattr(d, attr),
                       metavar=unit, help=f"{attr} [{unit}] (default {getattr(d, attr)})")


def _run_static(args) -> dict:
    v = StaticInputs(**{f: getattr(args, f) for f in StaticInputs().as_dict()})
    r = run_static(v)
    print(summarize_static(v, r))
    bal = charge_balance(v, r)
    print(f"  charge balance    : in {bal['totals']['in']:.1f} t  "
          f"out {bal['totals']['out']:.1f} t  "
          f"closure {bal['totals']['closure']:+.2f} t "
          f"({bal['totals']['closure_pct']:+.2f} %)")
    if getattr(args, "plot", None):
        from .plots import charge_figure
        charge_figure(v, r, bal, args.plot)
        print(f"  charge figure     : {args.plot}")
    return r


# ----------------------------------------------------------------- dynamic -- #
def _run_dynamic(args, o2_target: float | None = None) -> None:
    if getattr(args, "csv", None):
        heat, name = load_csv(args.csv), Path(args.csv).stem
    elif getattr(args, "excel", None):
        heat, name = load_excel(args.excel, sheet=args.sheet), args.sheet
    else:
        heat, name = load_reference(), "B289502 (reference)"

    series = run_model(heat)
    risk = compute_risk(series)
    cum = series["cumO2"].iloc[-1]

    print(f"Heat: {name}")
    print(f"  steps             : {len(series)}  ({series['procMoment'].iloc[-1]:.0f} s)")
    print(f"  oxygen blown      : {cum:.0f} NM3", end="")
    if o2_target:
        print(f"   (static setpoint {o2_target:.0f} NM3, diff {cum - o2_target:+.0f})")
    else:
        print()
    print(f"  final carbon      : {series['cBath'].iloc[-1]:.4f} %")
    print(f"  final slag weight : {series['slagWt'].iloc[-1] / 1000:.1f} t")
    print(f"  final basicity    : {series['basicity'].iloc[-1]:.2f}")
    print(f"  dry-blow          : {summarize(series, risk)}")

    if getattr(args, "out", None):
        print(f"  results written   : {export_results(series, risk, args.out)}")
    if getattr(args, "plot", None):
        from .plots import figure_deck
        figure_deck(series, risk, args.plot)
        print(f"  figure deck       : {args.plot}")


# -------------------------------------------------------------------- main -- #
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="bof_control_model",
        description="BOF integrated control model — static charge calculation "
                    "and dynamic blow control.")
    sub = ap.add_subparsers(dest="cmd")

    ps = sub.add_parser("static", help="calculate the charge for a heat")
    _add_static_args(ps)
    ps.add_argument("--plot", type=Path, help="write the charge-balance figure here")

    pd_ = sub.add_parser("dynamic", help="follow a blow from the waste gas")
    src = pd_.add_mutually_exclusive_group()
    src.add_argument("--csv", type=Path, help="heat log CSV")
    src.add_argument("--excel", type=Path, help="original program-sequence workbook")
    pd_.add_argument("--sheet", default="B289502", help="worksheet name for --excel")
    pd_.add_argument("--out", type=Path, help="write results CSV here")
    pd_.add_argument("--plot", type=Path, help="write the figure deck PNG here")

    pb = sub.add_parser("both", help="static charge, then blow against its setpoint")
    _add_static_args(pb)
    pb.add_argument("--csv", type=Path, help="heat log CSV for the dynamic half")

    args = ap.parse_args(argv)
    cmd = args.cmd or "both"

    if cmd == "static":
        _run_static(args)
    elif cmd == "dynamic":
        _run_dynamic(args)
    else:
        if not hasattr(args, "hm_wt"):          # bare `python -m bof_control_model`
            args = ap.parse_args(["both"])
        print("=" * 68)
        print("STATIC MODEL — charge calculation")
        print("=" * 68)
        r = _run_static(args)
        print()
        print("=" * 68)
        print("DYNAMIC MODEL — blow control")
        print("=" * 68)
        args.excel = None
        args.out = None
        args.plot = None
        args.sheet = "B289502"
        _run_dynamic(args, o2_target=r["vol_oxygen"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
