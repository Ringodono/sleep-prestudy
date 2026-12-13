"""Command line: python -m sleeprc report NIGHT.edf [--lights-off 23:10] [-o out.json]
                python -m sleeprc compare A.edf B.edf [--lights-off-a ..] [--lights-off-b ..] [-o out.json]
                python -m sleeprc calibrate LOCAL.csv -o site.json   (CSV: night, metric, estimate, expert)
                python -m sleeprc --site site.json report NIGHT.edf ...   (apply a site calibration)"""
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
    ap.add_argument("--rules", choices=["v1", "v2", "v2.1", "v3", "v3.1"], default="v3.1",
                    help="v3.1 = default (v3 with the group reference re-derived for v3); v3 = 9 Dec frozen rules "
                         "(whole-night window finder, v2 stager, no correction); v2.1 = 8 Dec default; "
                         "v2 = with correction; v1 = 2 Dec rules")
    ap.add_argument("--correction", action="store_true",
                    help="apply the per-night correction fitted on Sleep-EDF (same as --rules v2)")
    ap.add_argument("--stager", choices=["team", "yasa"], default="team",
                    help="team = default, calibrated stager; yasa = Week 10 trial stager (uncalibrated)")
    ap.add_argument("--rescale", action="store_true",
                    help="scale channels to the Sleep-EDF reference amplitude (files without physical calibration)")
    ap.add_argument("--age", type=int, help="participant age (YASA only)")
    ap.add_argument("--sex", choices=["F", "M"], help="participant sex (YASA only)")
    ap.add_argument("--site", help="site calibration file from 'calibrate' (offsets from locally scored nights)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    cal = sub.add_parser("calibrate", help="site calibration from locally scored nights")
    cal.add_argument("table", help="CSV with columns night, metric, estimate, expert (estimate = this tool's "
                                   "uncalibrated value, expert = the local scorers' value)")
    cal.add_argument("-o", "--out", required=True)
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

    if args.cmd == "calibrate":
        import csv
        from . import site as site_mod
        with open(args.table, newline="") as f:
            s = site_mod.from_table(csv.DictReader(f))
        site_mod.save(s, args.out)
        warn = "" if s["k"] >= site_mod.K_RECOMMENDED else f" (fewer than {site_mod.K_RECOMMENDED} nights: offset may be unstable)"
        print(f"wrote {args.out}: k = {s['k']} nights{warn}; offsets " +
              ", ".join(f"{m} {v:+.1f}" for m, v in s["offset"].items()), file=sys.stderr)
        return
    site_cal = None
    if args.site:
        from . import site as site_mod
        site_cal = site_mod.load(args.site)

    t = time.perf_counter()
    if args.correction and args.rules in ("v2.1", "v3", "v3.1"):
        args.rules = "v2"
    profile = Profile(args.rules)
    male = None if args.sex is None else args.sex == "M"
    if args.rules in ("v2", "v2.1", "v3", "v3.1"):
        stager = V2Stager(args.eeg, args.eog, args.age, male)
    elif args.stager == "yasa":
        stager = YasaStager(args.eeg, args.eog, args.age, male)
    else:
        stager = LightGBMStager(args.eeg, args.eog)
    def load_recording(path, channels):
        rec = _load(path, channels)
        return rescale_to_reference(rec, channels) if args.rescale else rec

    try:
        if args.cmd == "report":
            rep, _ = night(load_recording(args.edf, stager.channels), stager, args.lights_off, args.lights_on, profile, site_cal)
        else:
            ra, ia = night(load_recording(args.edf_a, stager.channels), stager, args.lights_off_a, args.lights_on_a, profile, site_cal)
            rb, ib = night(load_recording(args.edf_b, stager.channels), stager, args.lights_off_b, args.lights_on_b, profile, site_cal)
            rep = comparison(ra, ia, rb, ib)
    except (ValueError, OSError, AssertionError) as e:
        # R10: an unsuitable file gives one clear line and no report, never a traceback
        print(f"No report: {e}", file=sys.stderr)
        sys.exit(2)
    rep["seconds"] = round(time.perf_counter() - t, 2)
    text = json.dumps(rep, indent=2, ensure_ascii=False)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(text + "\n")
        print(f"wrote {args.out} ({rep['seconds']} s)", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
