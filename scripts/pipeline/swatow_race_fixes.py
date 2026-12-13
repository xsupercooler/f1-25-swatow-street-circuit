"""Swatow v1.1.0 DRS and driver portrait lighting corrections.

Python 3.11+. Generate MarkupList XML with --zones-xml (standard library only).
For ERP input, add Mapeditor 0.6.0's werkzeugkasten and its dependencies to
PYTHONPATH. Pass a Swatow development ERP with the original four DRS elements
and the matching lights layer. This is a final build step, not a v1.0 upgrade.

    python swatow_race_fixes.py --zones-xml
    python swatow_race_fixes.py input.erp
    python swatow_race_fixes.py input.erp --output new.erp

Preview is read-only. Output must be a new file. Nothing is installed.
"""

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


# TM progress measures spline knots. Do not divide distance by lap length.
# For the shipped 700-knot maintrack, exit gate 480 projects to 5574.035 m.
# Interpolating 5624.035 m in the cumulative knot distances gives the start below.
ZONES = (
    ("1", "0.862", "0.865", "0.893691709833", "0.0445"),  # crosses start/finish
    ("2", "0.0455", "0.0485", "0.062", "0.1125"),
)
AIR_ONLY = frozenset((
    "Lights$Spot_Haibin_Vol_Lamp3", "Lights$Spot_Haibin_Vol_Lamp5",
    "Lights$Spot_XGY_Vol_Approach", "Lights$Spot_XGY_Vol_Exit",
))
OFF_FIELDS = (
    "enable_lighting", "enable_moving", "lightmap_indirect", "diffuse_scale",
    "enable_diffuse_dynamic", "enable_specular_dynamic",
    "enable_diffuse_static", "enable_specular_static",
)
TRACK = "eaid://environment_package/tracks/shantou_n_dev/"
LIGHTS = TRACK + "wep/shantou_n_dev-lights.layer"
MARKUP = TRACK + "track_space_data/shantou_n_dev_common.trackmarkup"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def drs_markup():
    """Return four generated XML elements in a MarkupList for a new build."""
    root = ET.Element("MarkupList")
    for zid, det_start, det_end, act_start, act_end in ZONES:
        for label, kind, start, end in (
            ("detection", "drs_det", det_start, det_end),
            ("activation", "drs_act", act_start, act_end),
        ):
            zone = ET.SubElement(root, "MarkupElement", Name=f"drs_{label}_{zid}",
                                 SplineName="maintrack", Start=start, End=end)
            attr = ET.SubElement(ET.SubElement(zone, "Attributes"), "Attribute", Type=kind)
            ET.SubElement(ET.SubElement(attr, "Properties"), "Property", Type="ID", Value=zid)
    return root


def fix_markup(raw, bxml):
    """Accept only the known flat, nested, or final markup for these two zones."""
    doc = bxml.decode(raw)
    require(bxml.encode(doc) == raw, "Lossy BXML conversion")
    listing, = doc.root.iter("MarkupList")
    targets = bxml.from_xml(ET.tostring(drs_markup())).root.children
    expected = {z.attrib["Name"]: z for z in targets}
    seen = set()
    for i, old in enumerate(listing.children):
        if not isinstance(old, bxml.Element) or old.name != "MarkupElement":
            continue
        name = old.get("Name", "")
        if name not in expected:
            require(not any(a.get("Type") in ("drs_det", "drs_act") for a in old.iter("Attribute")),
                    "Extra DRS zone")
            continue
        require(name not in seen, "Duplicate DRS entry")
        seen.add(name)
        target = expected[name]
        previous = deepcopy(target)
        if name == "drs_activation_1":
            previous.set("Start", "0.896")
        flat = deepcopy(previous)
        attr, = flat.iter("Attribute")
        prop, = attr.iter("Property")
        attr.attrib["ID"] = prop.get("Value")
        attr.children.clear()
        require(old in (target, previous, flat), f"Unexpected markup for {name}")
        listing.children[i] = target
    require(seen == expected.keys(), "Missing DRS entry")
    return bxml.encode(doc)


def air_names(rows):
    """Never remove a light with unknown flags or a nonzero surface contribution."""
    names = [r["name"] for r in rows]
    require(len(names) == len(set(names)), "Duplicate light instance")
    selected = AIR_ONLY.intersection(names)
    if not selected:
        return selected
    require(selected == AIR_ONLY, "Partial set of atmospheric lights")
    for row in rows:
        if row["name"] not in selected:
            continue
        spot = row.get("overrides", {}).get("SpotLight", {})
        require(row.get("template") == "SpotLight" and spot.get("enable_diffuse_atmospherics") == 1
                and all(spot.get(k) == 0 for k in OFF_FIELDS), "Unexpected light flags")
    return selected


def fix_lights(raw, pkg):
    def read(data):
        p = pkg.loads(data)
        require(p.pruefen()["hashabweichungen"] == 0 and pkg.dumps(p) == data, "Invalid light PKG")
        return p, p.inhalt(p.wurzel.ziel)

    layer, expected = read(raw)
    removed = air_names(expected["instances"])
    if not removed:
        return raw, []
    expected["instances"] = [r for r in expected["instances"] if r["name"] not in removed]
    entries = layer.feld(layer.wurzel.ziel, "instances").wert.ziel
    entries.werte = [v for v in entries.werte if layer.wert(layer.feld(v.ziel, "name").wert) not in removed]
    result = pkg.dumps(layer)
    _, actual = read(result)
    require(actual == expected, "A retained instance or layer field changed")
    return result, sorted(removed)


def prepare(archive, bxml, pkg):
    """Edit two resources in memory after both conversions have been validated."""
    tm, lights = archive.find(MARKUP), archive.find(LIGHTS)
    for item, kind in ((tm, "TM"), (lights, "WOInstances")):
        require(item and item.resource_type == kind and len(item.fragments) == 1
                and item.verify(), f"Expected a valid {kind} resource")
    zones = fix_markup(tm.data(), bxml)
    layer, removed = fix_lights(lights.data(), pkg)
    changed = []
    for item, data in ((tm, zones), (lights, layer)):
        if item.data() != data:
            item.set_fragment_data(0, data)
            item.update_hash()
            require(item.verify() and item.data() == data, "Resource verification failed")
            changed.append(item.resource_type)
    return {"changed": changed, "removed": removed,
            "markup_sha256": hashlib.sha256(zones).hexdigest(),
            "lights_sha256": hashlib.sha256(layer).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--zones-xml", action="store_true")
    args = parser.parse_args()
    if args.zones_xml and args.source is None and args.output is None:
        xml = drs_markup()
        ET.indent(xml)
        print(ET.tostring(xml, encoding="unicode"))
        return
    if not args.source or args.zones_xml:
        parser.error("Use --zones-xml alone or supply an ERP input")
    from ego import bxml, erp, pkg

    with erp.open_erp(args.source) as archive:
        report = prepare(archive, bxml, pkg)
        if args.output:
            with args.output.open("xb") as output:
                archive.write(output)
    if args.output:
        with erp.open_erp(args.output) as check:
            require(not prepare(check, bxml, pkg)["changed"], "Output readback failed")
        with args.output.open("rb") as output:
            report["erp_sha256"] = hashlib.file_digest(output, "sha256").hexdigest()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
