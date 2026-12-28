"""Shared visual style data for the browser renderer and future Python world renderer."""

VISUAL_PROFILE = {
    "version": "0.2.0",
    "street": {
        "sky_top": "#172b35",
        "haze": "#b0a58b",
        "ground_top": "#555548",
        "ground_bottom": "#292f2b",
    },
    "materials": {
        "earth": "#8d6a48",
        "clay": "#ad7355",
        "stone": "#7b8580",
        "basalt": "#515b60",
        "quartz": "#b9a8d7",
        "iron": "#a1a8a7",
        "copper": "#b97943",
    },
    "lighting": {
        "warm_lamp": "#ffd98a",
        "cold_shadow": "#10191c",
        "dust": "#d2c3a0",
    },
    "rendering": {
        "pixel_snap": True,
        "parallax_layers": 3,
        "ambient_particles": 26,
        "material_detail_seed": 7319,
    },
}


def get_visual_profile():
    """Return a fresh JSON-safe profile so callers cannot mutate shared defaults."""
    return {
        **VISUAL_PROFILE,
        "street": dict(VISUAL_PROFILE["street"]),
        "materials": dict(VISUAL_PROFILE["materials"]),
        "lighting": dict(VISUAL_PROFILE["lighting"]),
        "rendering": dict(VISUAL_PROFILE["rendering"]),
    }
