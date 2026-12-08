"""Prepare genuine simulation coordinates for interactive OVITO GUI views."""
import argparse
import json
from pathlib import Path

import numpy as np
from ovito.io import import_file
from ovito.modifiers import PolyhedralTemplateMatchingModifier

from analyze import PHASE_COLORS, RADII, phase_types
from run import LATTICE, ROOT


def color(value):
    return [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]


def xyz(path, positions, labels, rgb, cell, origin):
    columns = "species:S:1:pos:R:3:Color:R:3"
    lattice = " ".join(f"{v:.10g}" for v in cell.T.ravel())
    origin_values = " ".join(f"{v:.10g}" for v in origin)
    with path.open("w") as stream:
        stream.write(f'{len(positions)}\nLattice="{lattice}" Origin="{origin_values}" Properties={columns} pbc="T T T"\n')
        for name, point, hue in zip(labels, positions, rgb):
            stream.write(name + " " + " ".join(f"{v:.8g}" for v in (*point, *hue)) + "\n")


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    for radius in RADII:
        work = ROOT / "results" / f"r{radius}"
        atoms = np.loadtxt((work / "structure.lmp").read_text().split("Atoms # atomic", 1)[1].splitlines())
        copper = atoms[:, 1] == 2
        nickel_face = np.flatnonzero((~copper) & np.any(atoms[:, 2:] == 0, axis=1))[::3]
        chosen = np.r_[np.flatnonzero(copper), nickel_face]
        labels = np.where(copper[chosen], "Cu", "Ni")
        rgb = np.array([color("#e4a11b") if name == "Cu" else color("#3574a5") for name in labels])
        xyz(output / f"r{radius}-model.xyz", atoms[chosen, 2:], labels, rgb, np.eye(3)*16*LATTICE, np.zeros(3))

        pipeline = import_file(str(work / "tension.lammpstrj.gz"))
        pipeline.modifiers.append(PolyhedralTemplateMatchingModifier(rmsd_cutoff=0.1))
        metrics = json.loads((work / "mechanics.json").read_text())
        names = {"Gần điểm chảy": "yield", "Cực đại": "peak", "Cuối phép kéo": "20pct"}
        for mark in metrics["snapshots"]:
            if mark["title"] not in names:
                continue
            step = mark["step"]
            frame = pipeline.compute(step // 200)
            assert frame.attributes["Timestep"] == step
            cell = np.asarray(frame.cell)
            labels = phase_types(frame)
            xyz(output / f"r{radius}-{names[mark['title']]}.xyz", np.asarray(frame.particles.positions),
                np.array(["FCC", "BCC", "HCP", "Others"])[labels], np.array([color(v) for v in PHASE_COLORS])[labels],
                cell[:, :3], cell[:, 3])



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    prepare(parser.parse_args().output)
