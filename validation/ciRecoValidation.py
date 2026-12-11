"""Summarise a LArRecoND CI output file and compare it with reference outputs.

PandoraOuterface output is used when available, as it holds everything the
PandoraInterface output is needed for here, plus the track/shower fits and PID.
Otherwise the PandoraInterface output is used.

Writes <dataset-id>.json (containing the markdown for the PR comment),
<dataset-id>.png and, if timings are given, <dataset-id>-perf.json.

The work is split between the modules in reco_ci/:
    metrics.py  reading the files and calculating the numbers
    report.py   the markdown tables
    plots.py    the plots
"""

import argparse
import json
import sys
from pathlib import Path

from reco_ci import metrics, plots, report


def split_spec(spec):
    """Split "name=path" (or a bare path, named after its file stem)."""
    if "=" in spec:
        name, path = spec.split("=", 1)
        return name.strip(), path.strip()
    return Path(spec).stem, spec


def next_to(interface_path, suffix):
    """Another file saved alongside an x-LArRecoND.root file in a CI artifact."""
    ending = "-LArRecoND.root"
    if not interface_path.endswith(ending):
        return None
    return Path(interface_path[: -len(ending)] + suffix)


def read_timing(path):
    """Run time and peak memory from the output of GNU `time -v`."""
    fields = {}
    for line in Path(path).read_text().splitlines():
        key, _, value = line.strip().rpartition(": ")
        fields[key] = value
    seconds = 0.0
    for part in fields["Elapsed (wall clock) time (h:mm:ss or m:ss)"].split(":"):
        seconds = 60 * seconds + float(part)
    return {"time": seconds, "memory": int(fields["Maximum resident set size (kbytes)"]) / 1024}


def read_timings(specs, entries):
    timings = {}
    for spec in specs:
        program, path = split_spec(spec)
        if Path(path).is_file():
            try:
                timings[program] = read_timing(path)
            except (KeyError, ValueError) as error:
                print(f"Could not read timing file {path}: {error}", file=sys.stderr)
    # An average, so it includes the start-up time (e.g. loading the geometry).
    if "Interface" in timings:
        timings["Interface"]["per_event"] = timings["Interface"]["time"] / entries
    return timings


def validate(args):
    if not Path(args.input).is_file() or Path(args.input).stat().st_size == 0:
        raise ValueError(f"Output file is missing or empty: {args.input}")

    run = metrics.load(args.input, args.outerface)
    if run is None:
        raise ValueError(f"No usable output file: {args.input}")
    if run["entries"] == 0:
        raise ValueError("Output tree has no entries")
    if len(run["n3DHits"]) == 0:
        raise ValueError("Output tree has entries but no reconstructed PFOs")

    reference_runs, reference_perf = {}, {}
    for spec in args.reference:
        name, path = split_spec(spec)
        reference = metrics.load(path, next_to(path, "-Outerface.root"))
        if reference is None or len(reference["n3DHits"]) == 0:
            continue
        reference_runs[name] = reference
        perf_path = next_to(path, "-perf.json")
        found = perf_path is not None and perf_path.is_file()
        reference_perf[name] = json.loads(perf_path.read_text()) if found else {}

    particles = metrics.find_true_particles([run, *reference_runs.values()])
    values, arrays = metrics.measure(run, particles)
    references = {name: metrics.measure(ref, particles) for name, ref in reference_runs.items()}
    reference_values = {name: ref[0] for name, ref in references.items()}

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    plot_path = output_dir / f"{args.dataset_id}.png"
    plots.make_plots(
        plot_path,
        f"{args.dataset_name} ({run['source']} output, events: {run['entries']})",
        arrays,
        {name: ref[1] for name, ref in references.items()},
    )

    markdown = report.results_markdown(values, reference_values, run["source"], run["entries"])
    timings = read_timings(args.timing, run["entries"])
    if timings:
        perf_path = output_dir / f"{args.dataset_id}-perf.json"
        perf_path.write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
        markdown += "\n\n" + report.performance_markdown(timings, reference_perf)

    summary = {
        "dataset_id": args.dataset_id,
        "dataset_name": args.dataset_name,
        "source": run["source"],
        "entries": run["entries"],
        "values": values,
        "references": reference_values,
        "markdown": markdown,
        "plot": plot_path.name,
    }
    summary_path = output_dir / f"{args.dataset_id}.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(markdown)


def main():
    parser = argparse.ArgumentParser(description="Validate and summarise LArRecoND output.")
    parser.add_argument("--input", required=True, help="PandoraInterface output file")
    parser.add_argument("--outerface", help="PandoraOuterface output file, used if present")
    parser.add_argument("--dataset-id", required=True, help="Stable dataset identifier")
    parser.add_argument("--dataset-name", required=True, help="Human-readable dataset name")
    parser.add_argument("--output-dir", required=True, help="Directory for the summary and plot")
    parser.add_argument(
        "--reference",
        action="append",
        default=[],
        metavar="[NAME=]PATH",
        help="Interface output to compare against, e.g. main=x-LArRecoND.root. An "
        "x-Outerface.root next to it is used if present. May be repeated.",
    )
    parser.add_argument(
        "--timing",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="Output of GNU `time -v` for a program. Missing files are skipped.",
    )
    args = parser.parse_args()

    try:
        validate(args)
    except Exception as error:
        print(f"CI validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
