"""Run alongside the generator with python -B test_swatow_race_fixes.py.

No game content or third-party Python dependencies are needed.
"""
import unittest

if __package__:
    from . import swatow_race_fixes as fixes
else:
    import swatow_race_fixes as fixes


def synthetic_lights():
    rows = []
    for name in sorted(fixes.AIR_ONLY) + ["Unrelated", "Podium", "Street"]:
        fields = dict.fromkeys(fixes.OFF_FIELDS, 0)
        fields["enable_diffuse_atmospherics"] = 1
        rows.append({"name": name, "template": "SpotLight",
                     "overrides": {"SpotLight": fields}})
    return rows


class RaceFixes(unittest.TestCase):
    def test_generated_drs(self):
        actual = {}
        for zone in fixes.drs_markup():
            self.assertEqual(zone.get("SplineName"), "maintrack")
            attr, = zone.findall("./Attributes/Attribute")
            self.assertEqual(list(attr.attrib), ["Type"])
            prop, = attr.findall("./Properties/Property")
            self.assertEqual(prop.get("Type"), "ID")
            self.assertNotIn(zone.get("Name"), actual)
            actual[zone.get("Name")] = (
                attr.get("Type"), prop.get("Value"), zone.get("Start"), zone.get("End")
            )
        self.assertEqual(actual, {
            "drs_detection_1": ("drs_det", "1", "0.862", "0.865"),
            "drs_activation_1": ("drs_act", "1", "0.893691709833", "0.0445"),
            "drs_detection_2": ("drs_det", "2", "0.0455", "0.0485"),
            "drs_activation_2": ("drs_act", "2", "0.062", "0.1125"),
        })

    def test_remove_only_named_spots(self):
        rows = synthetic_lights()
        removed = fixes.air_names(rows)
        self.assertEqual(len(removed), 4)
        kept = [r for r in rows if r["name"] not in removed]
        self.assertEqual([r["name"] for r in kept], ["Unrelated", "Podium", "Street"])
        self.assertFalse(fixes.air_names(kept))

    def test_fail_closed_on_lighting_changes(self):
        for key in fixes.OFF_FIELDS:
            rows = synthetic_lights()
            spot = rows[0]["overrides"]["SpotLight"]
            spot[key] = 1
            with self.assertRaises(ValueError):
                fixes.air_names(rows)
            del spot[key]
            with self.assertRaises(ValueError):
                fixes.air_names(rows)
        rows = synthetic_lights()
        rows[0]["overrides"]["SpotLight"]["enable_diffuse_atmospherics"] = 0
        with self.assertRaises(ValueError):
            fixes.air_names(rows)

    def test_partial_or_duplicate_light_set(self):
        rows = synthetic_lights()
        for invalid in (rows[1:], rows + rows[:1]):
            with self.assertRaises(ValueError):
                fixes.air_names(invalid)


if __name__ == "__main__":
    unittest.main()
