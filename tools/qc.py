"""Kwaliteitscontrole voor een product. Vereist numpy.

  python tools/qc.py <id>      controleert STL/<slug>_vNN.stl van de huidige versie
Een bevroren versie mag opnieuw gecontroleerd worden (bijv. voor een andere printer): er komen dan
alleen rapporten bij, bestaande bestanden blijven ongewijzigd.
Resultaat: docs/qc_<slug>_vNN_rMM.json (elke run een nieuw bestand) en product.json.
"""
import json, re, stat, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path
import numpy as np
import factory


def load_stl(path):
    raw = Path(path).read_bytes()
    n = struct.unpack_from("<I", raw, 80)[0] if len(raw) >= 84 else -1
    if len(raw) != 84 + 50 * n:
        raise ValueError("geen geldige binaire STL")
    rec = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    return rec["v"].astype(float)


def mesh_stats(tri):
    flat = np.round(tri.reshape(-1, 3), 4)
    _, idx = np.unique(flat, axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, directed = np.unique(edges, axis=0, return_counts=True)
    _, undirected = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    parent = list(range(idx.max() + 1))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in edges:
        parent[root(a)] = root(b)
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(cross, axis=1) / 2
    normal = cross / np.maximum(2 * area, 1e-12)[:, None]
    return {"triangles": len(tri), "bad_edges": int((undirected != 2).sum()),
            "flipped_edges": int((directed != 1).sum()), "shells": len({root(i) for i in f[:, 0]}),
            "volume": float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6),
            "area": area, "normal": normal}


def min_wall(tri, normal, area, samples=1500):
    """Kleinste wanddikte langs de naar binnen gerichte normaal, op willekeurige oppervlaktepunten."""
    rng = np.random.default_rng(0)
    pick = rng.choice(len(tri), samples, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(samples)), rng.random(samples)
    t = tri[pick]
    pts = (1 - r1)[:, None] * t[:, 0] + (r1 * (1 - r2))[:, None] * t[:, 1] + (r1 * r2)[:, None] * t[:, 2]
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    found = []
    for o, d in zip(pts, -normal[pick]):
        h = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, h)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = o - tri[:, 0]
        u = inv * np.einsum("ij,ij->i", s, h)
        q = np.cross(s, e1)
        v = inv * (q @ d)
        dist = inv * np.einsum("ij,ij->i", e2, q)
        # alleen tegenoverliggende vlakken; anders telt een scherpe hoek als dunne wand
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 1e-3) & (normal @ d > 0.7)
        if hit.any():
            found.append(dist[hit].min())
    return float(min(found)) if found else None


def flat_profile(kind, name, cfg, target):
    """De CLI leest geen 'inherits'; voeg de overervingsketen daarom samen tot een bestand."""
    base = Path(cfg["bambu_profiles"]) / kind
    chain, cur = [], name
    while cur:
        d = json.loads((base / f"{cur}.json").read_text(encoding="utf-8"))
        chain.append(d)
        cur = d.get("inherits")
    merged = {}
    for d in reversed(chain):
        merged.update(d)
    merged.pop("inherits", None)
    merged["from"] = "system"
    target.write_text(json.dumps(merged), encoding="utf-8")
    return target


def run_slicer(stl, cfg, work, supports):
    """Slice echt in Bambu Studio. Geeft het 3MF-pad en de gegevens uit dat bestand terug."""
    work.mkdir()
    machine = flat_profile("machine", cfg["machine"], cfg, work / "machine.json")
    process = flat_profile("process", cfg["process"], cfg, work / "process.json")
    filament = flat_profile("filament", cfg["filament"], cfg, work / "filament.json")
    if supports:
        d = json.loads(process.read_text(encoding="utf-8"))
        d["enable_support"] = "1"
        process.write_text(json.dumps(d), encoding="utf-8")
    cmd = [cfg["bambu_exe"], "--arrange", "1", "--curr-bed-type", cfg["bed_type"],
           "--load-settings", f"{machine};{process}", "--load-filaments", str(filament),
           "--slice", "0", "--debug", "2", "--outputdir", str(work), "--export-3mf", "sliced.3mf", str(stl)]
    run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=300, cwd=work)
    made = work / "sliced.3mf"
    if run.returncode or not made.exists():
        raise RuntimeError(f"Bambu Studio code {run.returncode}: {(run.stdout + run.stderr)[-600:]}")
    with zipfile.ZipFile(made) as z:
        info = z.read("Metadata/slice_info.config").decode("utf-8")
        used = json.loads(z.read("Metadata/project_settings.config"))
        # 'support_used' in slice_info zegt alleen of de optie aanstond; de G-code toont echte supports
        gcode = z.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    plates = info.count("<plate>")
    meta = dict(re.findall(r'<metadata key="([^"]+)" value="([^"]*)"', info))
    fil = [dict(re.findall(r'(\w+)="([^"]*)"', f)) for f in re.findall(r"<filament ([^>]*)/>", info)]
    return made, {"plates": plates, "filament_g": float(meta["weight"]),
                  "filament_m": round(sum(float(f["used_m"]) for f in fil), 2),
                  "materials": sorted({f["type"] for f in fil}),
                  "print_minutes": round(int(meta["prediction"]) / 60, 1),
                  "support_sections": len(re.findall(r"^; FEATURE: Support", gcode, re.M)), "outside_bed": meta["outside"] == "true",
                  "slicer_warnings": sorted(set(re.findall(r'<warning msg="([^"]+)"', info))),
                  "printer_profile": used["printer_settings_id"], "process_profile": used["print_settings_id"],
                  "filament_profile": used["filament_settings_id"]}


def profile_height(cfg, work):
    path = flat_profile("machine", cfg["machine"], cfg, work / "height.json")
    return float(json.loads(path.read_text(encoding="utf-8"))["printable_height"])


def main():
    cfg = factory.load_config()
    _, folder, data = factory.find(sys.argv[1])
    v = data["version"]
    frozen = data["frozen"].get(str(v))
    if frozen is not None and factory.frozen_problems(folder, data):
        factory.die("bevroren bestanden zijn gewijzigd")
    base = f"{data['slug']}_v{v:02d}"
    stl = folder / "STL" / f"{base}.stl"
    run = 1
    while (folder / "docs" / f"qc_{base}_r{run:02d}.json").exists():
        run += 1
    checks = []

    def check(name, ok, detail):
        checks.append({"check": name, "ok": None if ok is None else bool(ok), "detail": detail})

    if data["kind"] == "test":
        check("originaliteit", None, "technische test, niet beoordeeld en niet publiceerbaar")
    else:
        bad = factory.originality_problems(folder, data)
        check("originaliteit beoordeeld", not bad, "; ".join(bad) or "compleet")

    files_at = len(checks)
    for p in (f"CAD/{base}_build.py", f"CAD/{base}.f3d", f"CAD/{base}.step", f"STL/{base}.stl", f"renders/{base}_iso.png",
              f"docs/cad_report_{base}.json"):
        f = folder / p
        check("bestand " + p, f.is_file() and f.stat().st_size > 0, "aanwezig" if f.is_file() else "ontbreekt")
    sliced, geometry = {}, {}
    if checks[files_at + 3]["ok"]:
        tri = load_stl(stl)
        m = mesh_stats(tri)
        lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
        size = hi - lo
        check("mesh waterdicht", m["bad_edges"] == 0 and m["flipped_edges"] == 0,
              f"{m['bad_edges']} open of dubbele randen, {m['flipped_edges']} omgekeerd, {m['triangles']} driehoeken")
        check("volume positief", m["volume"] > 0, f"{m['volume']:.1f} mm3")
        with tempfile.TemporaryDirectory() as t:
            height = min(cfg["bed_mm"][2], profile_height(cfg, Path(t)))
        margin = 2 * cfg["bed_margin_mm"]
        room = np.array([cfg["bed_mm"][0] - margin, cfg["bed_mm"][1] - margin, height])
        check("past op bed", (size <= room).all(), f"{size.round(2).tolist()} mm, ruimte {room.tolist()} mm")
        tol = cfg["duplicate_size_tolerance_pct"] / 100
        geometry = {"size_mm": sorted(size.round(3).tolist()), "volume_mm3": round(m["volume"], 1)}
        twins = [d["id"] for _, _, d in factory.products() if d["id"] != data["id"] and (d["qc"] or {}).get("volume_mm3")
                 and np.allclose(d["qc"]["size_mm"], geometry["size_mm"], rtol=tol, atol=0)
                 and np.isclose(d["qc"]["volume_mm3"], geometry["volume_mm3"], rtol=tol, atol=0)]
        check("geen bijna-kopie van eigen product", not twins, ", ".join(twins) or "maat en volume wijken af van alle andere")
        z = tri[:, :, 2]
        on_bed = (z < lo[2] + 0.01).all(1)
        check("vlak contact met bed", m["area"][on_bed].sum() >= 50, f"{m['area'][on_bed].sum():.0f} mm2")
        steep = (m["normal"][:, 2] < -np.sin(np.radians(cfg["max_overhang_deg"])) - 0.01) & ~on_bed
        over = m["area"][steep].sum()
        check("printbaar zonder support", over <= cfg["max_unsupported_overhang_mm2"],
              f"{over:.1f} mm2 steiler dan {cfg['max_overhang_deg']} graden")
        wall = min_wall(tri, m["normal"], m["area"])
        check("wanddikte (steekproef)", wall is None or wall >= cfg["min_wall_mm"],
              f"kleinste gemeten {wall:.2f} mm" if wall else "niet meetbaar")
        rep = folder / f"docs/cad_report_{base}.json"
        if rep.exists():
            cad = json.loads(rep.read_text(encoding="utf-8"))
            check("losse delen gelijk aan CAD", m["shells"] == cad["bodies"], f"STL {m['shells']}, CAD {cad['bodies']}")
            diff = abs(m["volume"] - cad["volume_mm3"]) / cad["volume_mm3"] * 100
            check("STL gelijk aan CAD (schaal/volume)", diff <= cfg["max_cad_stl_volume_diff_pct"], f"{diff:.3f}% verschil")
            check("CAD-tijdlijn gezond", not cad["unhealthy_features"], str(cad["unhealthy_features"] or "geen fouten"))
            check("parametrisch ontworpen", bool(cad["parameters"]) and cad.get("design_type", "parametrisch") == "parametrisch",
                  f"{len(cad['parameters'])} parameters")
            loose = cad.get("unconstrained_sketches")
            check("schetsen volledig vastgelegd", None if loose is None else not loose,
                  "niet vastgelegd in dit oudere rapport" if loose is None else str(loose or "alle"))
        try:
            with tempfile.TemporaryDirectory() as t:
                made, sliced = run_slicer(stl, cfg, Path(t) / "normal", False)
                _, probe = run_slicer(stl, cfg, Path(t) / "supports", True)
                with open(folder / "docs" / f"slicetest_{base}_r{run:02d}.3mf", "xb") as f:
                    f.write(made.read_bytes())
            sliced["support_sections_if_enabled"] = probe["support_sections"]
            real = [w for w in sliced["slicer_warnings"] if "timelapse" not in w]
            check("slicet in Bambu Studio", sliced["plates"] == 1 and not sliced["outside_bed"] and not real,
                  f"1 plaat, meldingen: {real or 'geen'}" if sliced["plates"] == 1 else f"{sliced['plates']} platen")
            check("juist printprofiel", sliced["printer_profile"] == cfg["machine"] and sliced["process_profile"] == cfg["process"]
                  and sliced["filament_profile"] == [cfg["filament"]] and sliced["materials"] == [cfg["material"]],
                  f"{sliced['printer_profile']} | {sliced['process_profile']} | {sliced['filament_profile'][0]}")
            check("gewicht en materiaalverbruik", 0 < sliced["filament_g"] <= cfg["max_filament_g"],
                  f"{sliced['filament_g']} g, {sliced['filament_m']} m {'/'.join(sliced['materials'])}")
            check("printtijd", 0 < sliced["print_minutes"] <= cfg["max_print_minutes"],
                  f"{sliced['print_minutes']} min (schatting Bambu Studio)")
            check("geen supports nodig", not probe["support_sections"] and not sliced["support_sections"],
                  f"met automatische supports aan maakt Bambu Studio {probe['support_sections']} supportdelen")
        except Exception as e:
            check("slicet in Bambu Studio", False, str(e))
    passed = all(c["ok"] is not False for c in checks)
    report = {"id": data["id"], "version": v, "run": run, "at": factory.now(), "passed": passed,
              "technical_status": "Technisch gecontroleerd" if passed else "Technisch afgekeurd",
              "physical_status": factory.physical_label(data), "checks": checks, **sliced}
    with open(folder / "docs" / f"qc_{base}_r{run:02d}.json", "x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    data["qc"] = {"version": v, "run": run, "passed": passed, "stl": f"STL/{base}.stl",
                  "stl_sha256": factory.sha(stl) if stl.exists() else None, "filament_g": sliced.get("filament_g"), "print_minutes": sliced.get("print_minutes"),
                  "printer": cfg["printer"], **geometry}
    factory.log(data, f"Kwaliteitscontrole r{run:02d} ({cfg['printer']}): {'geslaagd' if passed else 'AFGEKEURD'}")
    if frozen is not None:
        for p in (folder / "docs").glob(f"*_{base}_r{run:02d}.*"):
            frozen[p.relative_to(folder).as_posix()] = factory.sha(p)
            p.chmod(stat.S_IREAD)
    factory.save(folder, data)
    factory.cmd_history(None)
    for c in checks:
        print({True: "OK  ", False: "FOUT", None: "INFO"}[c["ok"]], c["check"], "-", c["detail"])
    print("RESULTAAT:", factory.technical_label(data), "/", factory.physical_label(data))
    sys.exit(not passed)


if __name__ == "__main__":
    main()
