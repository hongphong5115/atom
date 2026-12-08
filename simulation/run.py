"""Build and simulate one Cu/Ni cylinder with LAMMPS."""
import argparse
import csv
import json
from pathlib import Path

import lammps
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
POTENTIAL = Path(lammps.__file__).parent / "share/lammps/potentials/CuNi.eam.alloy"
N_ATOMS = 16384
LATTICE = 3.520
THERMO_COLUMNS = "Step Time Temp PotEng Lx Ly Lz Pxx Pyy Pzz".split()


def build(radius, output):
    header, rows = (ROOT / "simulation/nickel.lmp").read_text().split("Atoms # atomic")
    atoms = np.loadtxt(rows.splitlines())
    assert atoms.shape == (N_ATOMS, 5)
    center = 8 * LATTICE
    copper = np.hypot(atoms[:, 2] - center, atoms[:, 4] - center) <= radius * LATTICE + 1e-9
    assert np.all(np.bincount((atoms[copper, 3] / (LATTICE / 2)).round().astype(int)) > 0)
    atoms[copper, 1] = 2
    with output.open("w") as stream:
        stream.write(header.replace("1  atom types", "2  atom types").rstrip() + "\n")
        stream.write("            2   63.546                  # Cu\n\nAtoms # atomic\n\n")
        np.savetxt(stream, atoms, fmt="%d %d %.12f %.12f %.12f")
    return int(copper.sum())


def read_thermo(path, columns):
    rows = {}
    reading = False
    for line in path.read_text().splitlines():
        fields = line.split()
        if fields[:1] == ["Step"]:
            reading = fields == columns
        elif reading:
            try:
                row = tuple(map(float, fields))
            except ValueError:
                reading = False
                continue
            if len(row) == len(columns):
                rows[int(row[0])] = row
    return np.array(list(rows.values()))


def write_csv(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def simulate(radius):
    work = ROOT / "results" / f"r{radius}"
    work.mkdir(parents=True, exist_ok=True)
    if (work / "complete.json").exists():
        return
    copper = build(radius, work / "structure.lmp")
    tension_log = work / "tension.log"
    if not tension_log.exists() or "Total wall time:" not in tension_log.read_text():
        integrate(radius, work)
    finalize(radius, work, copper)


def integrate(radius, work):
    common = f"""
units metal
dimension 3
boundary p p p
atom_style atomic
read_data {work / 'structure.lmp'}
pair_style eam/alloy
pair_coeff * * {POTENTIAL} Ni Cu
timestep 0.001
thermo_modify flush yes
"""
    with lammps.lammps(cmdargs=["-screen", "none", "-log", str(work / "balance.log")]) as engine:
        engine.commands_string(common + """
min_style cg
minimize 1e-10 1e-8 1000 10000
reset_timestep 0
velocity all create 300 12345 mom yes rot no
fix balance all npt temp 300 300 0.1 aniso 0 0 1
thermo 100
thermo_style custom step time temp pe lx ly lz pxx pyy pzz
thermo_modify flush yes format float %.12g
run 30000
""")
        while True:
            _, end, recent, delta, stable = equilibrium_status(work)
            print(f"r={radius} equilibrium at {end:g} ps: stable={stable}, delta={delta}", flush=True)
            if stable or end >= 100:
                break
            engine.command("run 10000")
        engine.commands_string(f"""
write_restart {work / 'equilibrated.restart'}
unfix balance
reset_timestep 0
log {work / 'tension.log'}
variable L0 equal $(lz:%.15g)
variable strain equal (lz-v_L0)/v_L0
variable szz equal -pzz/10000
fix relax all npt temp 300 300 0.1 x 0 0 1 y 0 0 1 couple none
fix stretch all deform 1 z erate 0.01 units box remap x
dump frames all custom 200 {work / 'tension.lammpstrj'} id type x y z
dump_modify frames sort id format float %.10g
thermo 10
thermo_style custom step time temp pe lx ly lz pxx pyy pzz v_strain v_szz
thermo_modify flush yes format float %.12g
run 20000
""")


def equilibrium_status(work):
    eq = read_thermo(work / "balance.log", THERMO_COLUMNS)
    end = eq[-1, 1]
    recent = eq[(eq[:, 1] > end - 5) & (eq[:, 1] <= end), 2:7].mean(axis=0)
    prior = eq[(eq[:, 1] > end - 10) & (eq[:, 1] <= end - 5), 2:7].mean(axis=0)
    delta = abs(recent - prior)
    tolerance = [5, 0.001 * N_ATOMS, *(0.001 * recent[2:])]
    stable = bool(abs(recent[0] - 300) <= 5 and np.all(delta <= tolerance))
    return eq, end, recent, delta, stable


def finalize(radius, work, copper):
    eq, end, recent, delta, stable = equilibrium_status(work)
    pull = read_thermo(work / "tension.log", THERMO_COLUMNS + ["v_strain", "v_szz"])
    assert pull.shape == (2001, 12) and abs(pull[-1, 10] - 0.2) < 1e-8
    assert np.allclose(pull[:, 11], -pull[:, 9] / 10000)
    pull[:, 1] = pull[:, 0] * 0.001
    fields = "step time_ps T_K PE_eV Lx_A Ly_A Lz_A Pxx_bar Pyy_bar Pzz_bar"
    write_csv(work / "equilibrium.csv", fields.split(), eq)
    write_csv(work / "tension.csv", (fields + " strain stress_GPa").split(), pull)
    (work / "complete.json").write_text(json.dumps(dict(radius=radius, copper=copper, nickel=N_ATOMS-copper,
        equilibration_ps=end, stable=stable, average_T_K=recent[0], delta=delta.tolist()), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("radius", type=int, choices=[1, 3, 5, 7])
    simulate(parser.parse_args().radius)
