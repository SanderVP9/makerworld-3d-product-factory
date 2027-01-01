"""Kabelkam, 3 kabels. Draait binnen Fusion; maakt een NIEUW document aan."""
import adsk.core, adsk.fusion

PARAMS = [("cable_d", "5 mm", "Kabeldiameter"), ("clearance", "0.5 mm", "Speling op diameter"),
          ("mouth", "4.2 mm", "Opening, kleiner dan de kabel zodat hij klemt"),
          ("pitch", "13 mm", "Hartafstand"), ("n_slots", "3", "Aantal kabels"),
          ("floor_t", "3.5 mm", "Materiaal onder de kabel"), ("height", "12 mm", "Hoogte van de kam"),
          ("thick", "6 mm", "Dikte, tevens printhoogte"), ("corner_r", "2 mm", "Hoekstraal")]


def square(sketch, lines):
    """Leg de vier rechthoekzijden horizontaal/verticaal vast."""
    g = sketch.geometricConstraints
    for i, c in enumerate((g.addHorizontal, g.addVertical, g.addHorizontal, g.addVertical)):
        try:
            c(lines.item(i))
        except RuntimeError:
            pass  # deze zijde is al vastgelegd


def build(app):
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    V = adsk.core.ValueInput.createByString
    for name, expr, note in PARAMS:
        design.userParameters.add(name, V(expr), "" if name == "n_slots" else "mm", note)
    root = design.rootComponent
    P = adsk.core.Point3D.create
    horizontal = adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation
    vertical = adsk.fusion.DimensionOrientations.VerticalDimensionOrientation

    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "Basis"
    ln = sk.sketchCurves.sketchLines.addTwoPointRectangle(P(0, 0, 0), P(3.9, 1.2, 0))
    ln.item(0).startSketchPoint.merge(sk.originPoint)
    square(sk, ln)
    d = sk.sketchDimensions
    d.addDistanceDimension(ln.item(0).startSketchPoint, ln.item(0).endSketchPoint, horizontal, P(2, -1, 0)).parameter.expression = "pitch * n_slots"
    d.addDistanceDimension(ln.item(1).startSketchPoint, ln.item(1).endSketchPoint, vertical, P(5, .5, 0)).parameter.expression = "height"
    ex = root.features.extrudeFeatures
    base = ex.addSimple(sk.profiles.item(0), V("thick"), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    base.bodies.item(0).name = "Kabelkam"

    def cut(sketch):
        profs = adsk.core.ObjectCollection.create()
        for p in sketch.profiles:
            profs.add(p)
        inp = ex.createInput(profs, adsk.fusion.FeatureOperations.CutFeatureOperation)
        inp.setDistanceExtent(False, V("thick"))
        return ex.add(inp)

    s2 = root.sketches.add(root.xYConstructionPlane)
    s2.name = "Kabelgat"
    circ = s2.sketchCurves.sketchCircles.addByCenterRadius(P(.65, .625, 0), .275)
    d2 = s2.sketchDimensions
    d2.addDiameterDimension(circ, P(1.2, 1, 0)).parameter.expression = "cable_d + clearance"
    d2.addDistanceDimension(s2.originPoint, circ.centerSketchPoint, horizontal, P(.3, -1, 0)).parameter.expression = "pitch / 2"
    d2.addDistanceDimension(s2.originPoint, circ.centerSketchPoint, vertical, P(-1, .3, 0)).parameter.expression = "floor_t + (cable_d + clearance) / 2"
    hole = cut(s2)

    s3 = root.sketches.add(root.xYConstructionPlane)
    s3.name = "Opening"
    m = s3.sketchCurves.sketchLines.addTwoPointRectangle(P(.44, .625, 0), P(.86, 1.3, 0))
    square(s3, m)
    a, b = m.item(0).startSketchPoint, m.item(0).endSketchPoint
    top = m.item(1).endSketchPoint
    d3 = s3.sketchDimensions
    d3.addDistanceDimension(s3.originPoint, a, horizontal, P(.2, -1, 0)).parameter.expression = "pitch / 2 - mouth / 2"
    d3.addDistanceDimension(a, b, horizontal, P(.6, -2, 0)).parameter.expression = "mouth"
    d3.addDistanceDimension(s3.originPoint, a, vertical, P(-1, .3, 0)).parameter.expression = "floor_t + (cable_d + clearance) / 2"
    d3.addDistanceDimension(s3.originPoint, top, vertical, P(-2, .3, 0)).parameter.expression = "height + 1 mm"
    slot = cut(s3)

    feats = adsk.core.ObjectCollection.create()
    feats.add(hole)
    feats.add(slot)
    pats = root.features.rectangularPatternFeatures
    pi = pats.createInput(feats, root.xConstructionAxis, V("n_slots"), V("pitch"),
                          adsk.fusion.PatternDistanceType.SpacingPatternDistanceType)
    pats.add(pi)

    # Rond de vier buitenhoeken af (verticale randen in de printrichting)
    body = root.bRepBodies.item(0)
    bb = body.boundingBox
    edges = adsk.core.ObjectCollection.create()
    for e in body.edges:
        s, t = e.startVertex, e.endVertex
        if not s or not t:
            continue
        s, t = s.geometry, t.geometry
        if abs(s.x - t.x) < 1e-6 and abs(s.y - t.y) < 1e-6 \
                and min(abs(s.x - bb.minPoint.x), abs(s.x - bb.maxPoint.x)) < 1e-4 \
                and min(abs(s.y - bb.minPoint.y), abs(s.y - bb.maxPoint.y)) < 1e-4:
            edges.add(e)
    if edges.count != 4:
        raise RuntimeError(f"Verwachtte 4 hoekranden, vond {edges.count}")
    fi = root.features.filletFeatures.createInput()
    fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, V("corner_r"), True)
    root.features.filletFeatures.add(fi)
    for s in root.sketches:
        s.isVisible = False
    return doc, design
