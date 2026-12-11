"""Markdown tables for the PR comment and run summary."""

from .metrics import PARTICLE_TYPES

# The "kind" of a row sets how it is formatted, and when a change is marked:
#   good              n / total, higher is better
#   higher, lower     a number where higher / lower is better
#   count, number     neither is better, so never marked
#   time, per_event,  performance, lower is better, but only larger changes are
#   memory            marked as CI machines vary
SECTIONS = (
    ("Physics", (
        ("Well-reconstructed particles", "good", "good"),
        *((f"↳ {name}", name, "good") for name, _ in PARTICLE_TYPES),
        ("PFOs per true particle", "pieces", "lower"),
        ("Completeness (hit-weighted)", "completeness", "higher"),
        ("Purity (hit-weighted)", "purity", "higher"),
    )),
    ("Output", (
        ("Slices with a PFO", "slices", "count"),
        ("PFOs", "pfos", "count"),
        ("Tracks", "tracks", "count"),
        ("Showers", "showers", "count"),
        ("Not classified", "unclassified", "count"),
        ("Tagged as rock or cosmic", "rock", "count"),
    )),
    ("Fits and PID (Outerface)", (
        ("Median track length [cm]", "length", "number"),
        ("Contained tracks", "contained", "count"),
        ("Median shower energy", "energy", "number"),
        ("Muons identified as muons", "pid_muon", "good"),
        ("Protons identified as protons", "pid_proton", "good"),
    )),
)

PERFORMANCE = ("Performance", (
    ("Interface run time", "Interface.time", "time"),
    ("Interface time per event", "Interface.per_event", "per_event"),
    ("Interface peak RAM", "Interface.memory", "memory"),
    ("Outerface run time", "Outerface.time", "time"),
    ("Outerface peak RAM", "Outerface.memory", "memory"),
))

# Changes smaller than UNCHANGED are not marked, and a change for the worse is
# red once it is larger than LARGE.
UNCHANGED = 0.005
LARGE = 0.05
PERF_UNCHANGED = 0.10
PERF_LARGE = 0.20
PERF_MIN_CHANGE = {"time": 30, "per_event": 5, "memory": 100}  # seconds, seconds, MB


def show(value, kind):
    if value is None:
        return "–"
    if kind == "good":
        return f"{value[0]:,} / {value[1]:,}"
    if kind == "count":
        return f"{value:,}"
    if kind == "number":
        return f"{value:,.1f}"
    if kind == "memory":
        return f"{value:,.0f} MB"
    if kind in ("time", "per_event"):
        if value < 10:
            return f"{value:.1f}s"
        minutes, seconds = divmod(round(value), 60)
        return f"{minutes}m {seconds:02d}s" if minutes else f"{seconds}s"
    return f"{value:.2f}"


def signed(value, spec):
    text = format(abs(value), spec)
    if float(text.replace(",", "")) == 0:
        return "0"
    return ("+" if value > 0 else "−") + text


def light(text, better, unchanged=UNCHANGED, large=LARGE):
    """Add a traffic light to a change; positive "better" is an improvement."""
    if abs(better) < unchanged:
        return text
    if better > 0:
        return f"🟢 {text}"
    return f"🟡 {text}" if -better <= large else f"🔴 {text}"


def change(current, reference, kind):
    """The change from the reference, with a traffic light where meaningful."""
    if current is None or reference is None:
        return "–"
    if kind == "count":
        return signed(current - reference, ",")
    if kind == "number":
        return signed(current - reference, ",.1f")

    if kind in PERF_MIN_CHANGE:
        if not reference:
            return "–"
        relative = (current - reference) / reference
        text = signed(100 * relative, ".0f")
        text += "" if text == "0" else "%"
        if abs(current - reference) < PERF_MIN_CHANGE[kind]:
            return text
        return light(text, -relative, PERF_UNCHANGED, PERF_LARGE)

    if kind == "good":
        if not current[1] or not reference[1]:
            return "-"
        better = current[0] / current[1] - reference[0] / reference[1]
        if current[1] == reference[1]:
            text = signed(current[0] - reference[0], ",")
        else:
            text = signed(100 * better, ".1f") + ("" if abs(better) < 0.0005 else " pts")
        # A single particle is never more than a warning, however small the sample.
        one_particle = abs(current[0] - reference[0]) <= 1
        return light(text, better, large=float("inf") if one_particle else LARGE)

    difference = current - reference
    better = difference
    if kind == "lower":
        better = -difference / reference if reference else -difference
    return light(signed(difference, ".2f"), better)


def table(section, current, columns):
    """One table; columns is a list of (heading, values) for the references."""
    title, rows = section
    header = f"| {title} | This run |"
    divider = "| --- | ---: |"
    for heading, _ in columns:
        header += f" {heading} | Change |"
        divider += " ---: | ---: |"
    lines = [header, divider]
    for label, key, kind in rows:
        if key not in current:
            continue
        line = f"| {label} | {show(current[key], kind)} |"
        for _, values in columns:
            reference = values.get(key)
            line += f" {show(reference, kind)} | {change(current[key], reference, kind)} |"
        lines.append(line)
    return "\n".join(lines)


def results_markdown(current, references, source, entries):
    """Tables of the current values against each reference."""
    # References with identical results share a column.
    columns = []
    for name, values in references.items():
        for column in columns:
            if column[1] == values:
                column[0].append(name)
                break
        else:
            columns.append(([name], values))
    columns = [(" = ".join(names), values) for names, values in columns]

    body = "\n\n".join(
        table(section, current, columns)
        for section in SECTIONS
        if any(key in current for _, key, _ in section[1])
    )
    note = f"{entries} event{'s' if entries != 1 else ''}, from {source} output."
    if source != "Outerface":
        note += " Outerface output was not available, so there are no fit or PID results."

    if not columns:
        return f"{note} No reference to compare with.\n\n{body}"
    if all(values == current for _, values in columns):
        names = ", ".join(references)
        return (
            f"{note}\n\n**No change** vs {names}.\n\n"
            f"<details><summary>Show values</summary>\n\n{body}\n\n</details>"
        )
    return f"{note}\n\n{body}"


def performance_markdown(current, references):
    """Table of run time and memory use."""

    def flatten(perf):
        return {f"{program}.{key}": value for program, values in perf.items() for key, value in values.items()}

    columns = [(name, flatten(perf)) for name, perf in references.items()]
    return table(PERFORMANCE, flatten(current), columns)
