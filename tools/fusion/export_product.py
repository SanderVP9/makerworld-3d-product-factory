"""Hulpfuncties die BINNEN Fusion draaien (via fusion_mcp_execute). Overschrijft nooit."""
import json, os
import adsk.core, adsk.fusion


def export_all(design, folder, slug, version):
    """Exporteer F3D, STEP, STL, 3MF, renders en een meetrapport. Weigert als een doelbestand bestaat."""
    app = adsk.core.Application.get()
    base = f"{slug}_v{version:02d}"
    views = {"iso": "IsoTopRightViewOrientation", "top": "TopViewOrientation", "front": "FrontViewOrientation"}
    out = {k: os.path.join(folder, *p) for k, p in {
        "f3d": ("CAD", base + ".f3d"), "step": ("CAD", base + ".step"),
        "stl": ("STL", base + ".stl"), "3mf": ("STL", base + ".3mf"),
        "report": ("docs", f"cad_report_{base}.json"),
        **{f"render_{v}": ("renders", f"{base}_{v}.png") for v in views}}.items()}
    clash = [p for p in out.values() if os.path.exists(p)]
    if clash:
        raise RuntimeError("Bestaat al, niets overschreven: " + "; ".join(clash))
    root = design.rootComponent
    bodies = [b for b in root.bRepBodies if b.isSolid]
    unhealthy = [design.timeline.item(i).name for i in range(design.timeline.count)
                 if design.timeline.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    em = design.exportManager
    jobs = {"f3d": em.createFusionArchiveExportOptions(out["f3d"]),
            "step": em.createSTEPExportOptions(out["step"]),
            "stl": em.createSTLExportOptions(root, out["stl"])}
    jobs["stl"].meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    jobs["stl"].sendToPrintUtility = False
    if hasattr(em, "createC3MFExportOptions"):
        jobs["3mf"] = em.createC3MFExportOptions(root, out["3mf"])
        jobs["3mf"].sendToPrintUtility = False
    result = {}
    for name, opt in jobs.items():
        try:
            ok = em.execute(opt)
            result[name] = bool(ok) and os.path.exists(out[name])
        except RuntimeError as e:  # bijv. een exportformaat dat de licentie niet toestaat: rapporteren
            result[name] = "FOUT: " + str(e)
    vp = app.activeViewport
    for v, orient in views.items():
        cam = vp.camera
        cam.isSmoothTransition = False
        cam.viewOrientation = getattr(adsk.core.ViewOrientations, orient)
        cam.isFitView = True
        vp.camera = cam
        adsk.doEvents()
        opt = adsk.core.SaveImageFileOptions.create(out[f"render_{v}"])
        opt.width, opt.height, opt.isAntiAliased, opt.isBackgroundTransparent = 1600, 1200, True, False
        result[f"render_{v}"] = vp.saveAsImageFileWithOptions(opt)
    bb = root.preciseBoundingBox
    report = {"bodies": len(bodies), "volume_mm3": round(sum(b.volume for b in bodies) * 1000, 3),
              "bbox_mm": [round((getattr(bb.maxPoint, c) - getattr(bb.minPoint, c)) * 10, 4) for c in "xyz"],
              "unhealthy_features": unhealthy,
              "design_type": "parametrisch" if design.designType == adsk.fusion.DesignTypes.ParametricDesignType else "direct",
              "unconstrained_sketches": [s.name for c in design.allComponents for s in c.sketches if not s.isFullyConstrained],
              "parameters": {p.name: p.expression for p in design.userParameters}, "exports": result}
    with open(out["report"], "x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report
