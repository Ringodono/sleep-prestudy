"""Command line: python -m sleeprc report NIGHT.edf [--lights-off 23:10] [-o out.json]
                python -m sleeprc compare A.edf B.edf [--lights-off-a ..] [--lights-off-b ..] [-o out.json]"""
import argparse
import json
import sys
import time
from datetime import datetime

from .edf import load_recording as _load
from .quality import rescale_to_reference
from .report import Profile, comparison, night
from .stager import LightGBMStager, V2Stager, YasaStager


def clock(s):
    if s is None:
        return None
    for f in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(s, f).time()
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"time must be HH:MM or HH:MM:SS, got {s}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sleeprc")
    ap.add_argument("--eeg", default="EEG Fpz-Cz")
    ap.add_argument("--eog", default="EOG horizontal")
    ap.add_argument("--rules", choices=["v1", "v2", "v2.1", "v3"], default="v3",
                    help="v3 = default (whole-night window finder, v2 stager, no correction); v2.1 = 8 Dec default; "
                         "v2 = with correction; v1 = 2 Dec rules")
    ap.add_argument("--correction", action="store_true",
                    help="apply the per-night correction fitted on Sleep-EDF (same as --rules v2)")
    ap.add_argument("--stager", choices=["team", "yasa"], default="team",
                    help="team = default, calibrated stager; yasa = Week 10 trial stager (uncalibrated)")
    ap.add_argument("--rescale", action="store_true",
                    help="scale channels to the Sleep-EDF reference amplitude (files without physical calibration)")
    ap.add_argument("--age", type=int, help="participant age (YASA only)")
    ap.add_argument("--sex", choices=["F", "M"], help="participant sex (YASA only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report", help="one night")
    r.add_argument("edf")
    r.add_argument("--lights-off", type=clock)
    r.add_argument("--lights-on", type=clock)
    r.add_argument("-o", "--out")
    c = sub.add_parser("compare", help="two nights of one person (B minus A)")
    c.add_argument("edf_a")
    c.add_argument("edf_b")
    for n in ("a", "b"):
        c.add_argument(f"--lights-off-{n}", type=clock)
        c.add_argument(f"--lights-on-{n}", type=clock)
    c.add_argument("-o", "--out")
    args = ap.parse_args(argv)

    t = time.perf_counter()
    if args.correction and args.rules in ("v2.1", "v3"):
        args.rules = "v2"
    profile = Profile(args.rules)
    male = None if args.sex is None else args.sex == "M"
    if args.rules in ("v2", "v2.1", "v3"):
        stager = V2Stager(args.eeg, args.eog, args.age, male)
    elif args.stager == "yasa":
        stager = YasaStager(args.eeg, args.eog, args.age, male)
    else:
        stager = LightGBMStager(args.eeg, args.eog)
    def load_recording(path, channels):
        rec = _load(path, channels)
        return rescale_to_reference(rec, channels) if args.rescale else rec

    if args.cmd == "report":
        rep, _ = night(load_recording(args.edf, stager.channels), stager, args.lights_off, args.lights_on, profile)
    else:
        ra, ia = night(load_recording(args.edf_a, stager.channels), stager, args.lights_off_a, args.lights_on_a, profile)
        rb, ib = night(load_recording(args.edf_b, stager.channels), stager, args.lights_off_b, args.lights_on_b, profile)
        rep = comparison(ra, ia, rb, ib)
    rep["seconds"] = round(time.perf_counter() - t, 2)
    text = json.dumps(rep, indent=2, ensure_ascii=False)
    if args.out:
        open(args.out, "w").write(text + "\n")
        print(f"wrote {args.out} ({rep['seconds']} s)", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
