"""Read LArRecoND output files and calculate the numbers to report."""

import sys
from pathlib import Path

import awkward as ak
import numpy as np
import uproot

# A true particle is considered if it has at least this many hits (summed over
# the 2D views), and is well reconstructed if the PFO holding most of it has
# completeness and purity above these cuts.
MIN_TRUE_HITS = 50
MIN_COMPLETENESS = 0.5
MIN_PURITY = 0.5
# PFOs smaller than this are not counted as pieces of a true particle.
MIN_PIECE_HITS = 10

PARTICLE_TYPES = (
    ("muons", (13,)),
    ("protons", (2212,)),
    ("charged pions", (211,)),
    ("electrons / photons", (11, 22)),
)

EVENT_BRANCHES = ("run", "subRun", "event", "unixTime", "startTime")
PFO_BRANCHES = (
    "sliceId", "n3DHits", "isShower", "isClearRockOrCosmic", "trackScore",
    "gotMatch", "mcId", "mcNuId", "mcPDG", "nSharedHits", "completeness", "purity",
)
FIT_BRANCHES = ("trkfitLength", "trkfitContained", "trkfitPID_PDG", "shwrEnergy")


def read_file(path, source):
    """Read one output file into flat per-PFO arrays."""
    with uproot.open(path) as root_file:
        tree = root_file["LArRecoND"]
        wanted = EVENT_BRANCHES + PFO_BRANCHES
        if source == "Outerface":
            wanted += FIT_BRANCHES
        missing = sorted(set(wanted) - set(tree.keys()))
        if missing:
            raise ValueError(f"Missing branches in {path}: {', '.join(missing)}")
        data = tree.arrays(list(wanted))

    entries = len(data)
    per_event = ak.to_numpy(ak.num(data["n3DHits"]))
    run = {
        name: ak.to_numpy(ak.flatten(data[name]))
        for name in wanted
        if name not in EVENT_BRANCHES
    }
    events = list(zip(*(ak.to_numpy(data[name]).tolist() for name in EVENT_BRANCHES)))
    run["eventKey"] = [key for key, n in zip(events, per_event) for _ in range(n)]
    run["entries"] = entries
    run["source"] = source
    return run


def load(interface_path, outerface_path):
    """Load the Outerface output if usable, else the Interface output."""
    for path, source in ((outerface_path, "Outerface"), (interface_path, "Interface")):
        if path is None or not Path(path).is_file() or Path(path).stat().st_size == 0:
            continue
        try:
            return read_file(path, source)
        except Exception as error:
            print(f"Could not use {source} file {path}: {error}", file=sys.stderr)
    return None


def particle_key(run, i):
    return (run["eventKey"][i], int(run["mcNuId"][i]), int(run["mcId"][i]))


def find_true_particles(runs):
    """{key: |PDG|} of the true particles matched by any of the runs.

    The files only list true particles that some PFO matched, so the union is
    used, so that a particle lost by one run still counts against it.
    """
    particles = {}
    for run in runs:
        for i in np.flatnonzero((run["gotMatch"] == 1) & (run["completeness"] > 0)):
            if run["nSharedHits"][i] / run["completeness"][i] >= MIN_TRUE_HITS - 0.5:
                particles[particle_key(run, i)] = abs(int(run["mcPDG"][i]))
    return particles


def median(values):
    return float(np.median(values)) if len(values) else None


def measure(run, particles):
    """All the numbers for one run, plus the arrays used for plotting."""
    best, pieces = {}, {}
    for i in np.flatnonzero(run["gotMatch"] == 1):
        key = particle_key(run, i)
        if key not in best or run["completeness"][i] > best[key][0]:
            best[key] = (run["completeness"][i], run["purity"][i])
        if run["purity"][i] > MIN_PURITY and run["n3DHits"][i] >= MIN_PIECE_HITS:
            pieces[key] = pieces.get(key, 0) + 1

    completeness = np.array([best.get(key, (0, 0))[0] for key in particles])
    purity = np.array([best.get(key, (0, 0))[1] for key in particles])
    n_pieces = np.array([pieces.get(key, 0) for key in particles])
    good = (completeness > MIN_COMPLETENESS) & (purity > MIN_PURITY)
    pdgs = np.array(list(particles.values()))

    hits = run["n3DHits"]
    scored = run["trackScore"] >= 0
    track = run["isShower"] == 0

    values = {
        "good": (int(good.sum()), len(particles)),
        "pieces": float(n_pieces.mean()) if len(particles) else None,
        "completeness": float(np.average(run["completeness"], weights=hits)),
        "purity": float(np.average(run["purity"], weights=hits)),
        "slices": len(set(zip(run["eventKey"], run["sliceId"].tolist()))),
        "pfos": len(hits),
        "tracks": int(track.sum()),
        "showers": int((~track & scored).sum()),
        "unclassified": int((~track & ~scored).sum()),
        "rock": int((run["isClearRockOrCosmic"] == 1).sum()),
    }
    for name, codes in PARTICLE_TYPES:
        mask = np.isin(pdgs, codes)
        values[name] = (int(good[mask].sum()), int(mask.sum()))

    arrays = {
        "completeness": completeness,
        "purity": purity,
        "pieces": n_pieces,
        "hits": hits,
    }

    if run["source"] == "Outerface":
        length = run["trkfitLength"][track]
        energy = run["shwrEnergy"][~track & scored]
        arrays["length"] = length[length > 0]
        arrays["energy"] = energy[energy > 0]
        values["length"] = median(arrays["length"])
        values["contained"] = int(run["trkfitContained"][track].sum())
        values["energy"] = median(arrays["energy"])

        # PID, for PFOs which are a good match to a true muon or proton.
        pid = np.abs(run["trkfitPID_PDG"])
        matched = (
            (run["gotMatch"] == 1)
            & (run["completeness"] > MIN_COMPLETENESS)
            & (run["purity"] > MIN_PURITY)
            & (pid != 0)
        )
        for key, code in (("pid_muon", 13), ("pid_proton", 2212)):
            mask = matched & (np.abs(run["mcPDG"]) == code)
            if mask.any():
                values[key] = (int((pid[mask] == code).sum()), int(mask.sum()))

    return values, arrays
