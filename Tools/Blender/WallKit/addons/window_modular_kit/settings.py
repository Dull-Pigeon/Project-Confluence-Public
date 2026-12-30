# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Read shared wall, frame and glass settings from the bundled presets."""
from dataclasses import asdict
import json
import math
from pathlib import Path
from .core.window_kit import PLAIN_WALL, WINDOW_WALL, Parameters, PlainWallParameters

ROOT = Path(__file__).resolve().parent
VARIABLES = ("opening_width", "opening_height", "sill_height")
PRESETS = {tag:json.loads((ROOT/"presets"/f"window_{tag}.json").read_text(encoding="utf-8-sig"))
           for tag in ("120x140","160x150","160x230","80x60","90x120","160x150_Sill90")}
STANDARDS = {key:value for key,value in PRESETS["160x150"].items() if key not in VARIABLES}
for tag,preset in PRESETS.items():
    if {key:value for key,value in preset.items() if key not in VARIABLES} != STANDARDS:
        raise RuntimeError(f"Preset {tag} does not match the fixed Wall Kit parameters")


def parameters_from_cm(width,height,sill):
    values = (width,height,sill)
    if not all(isinstance(value,(float,int)) and math.isfinite(value) for value in values):
        raise ValueError("Dimensions must be finite numbers")
    if width<=0 or height<=0:
        raise ValueError("Opening Width and Height must be positive")
    if sill<0:
        raise ValueError("Sill Height cannot be negative")
    if width>=STANDARDS["wall_width"]*100:
        raise ValueError("Opening Width must be below 200 cm")
    if height+sill>=STANDARDS["wall_height"]*100:
        raise ValueError("Opening height plus sill height must be below 320 cm to leave wall above the opening")
    minimum_cm = 2*(STANDARDS["frame_visible_width"]+STANDARDS["bevel_width"])*100+.001
    if min(width,height)<=minimum_cm:
        raise ValueError(f"Opening Width and Height must exceed {minimum_cm:.3f} cm to accommodate the frame and bevel")
    p = Parameters(**STANDARDS,**dict(zip(VARIABLES,(value/100 for value in values))))
    p.validate()
    return p


def validate_fixed_parameters(data):
    p = Parameters(**data)
    p.validate()
    actual = asdict(p)
    if any(actual[key]!=value for key,value in STANDARDS.items()):
        raise ValueError("Fixed standards do not match the bundled presets")
    return p


def job_parameters(mode, data):
    if mode == WINDOW_WALL:
        return validate_fixed_parameters(data)
    if mode == PLAIN_WALL:
        p = PlainWallParameters(**data)
        p.validate()
        return p
    raise ValueError(f"Unknown generation mode: {mode}")


def parameters_from_settings(settings):
    if settings.generation_mode == PLAIN_WALL:
        return job_parameters(PLAIN_WALL,{
            "wall_width":settings.wall_width_cm / 100,
            "wall_height":settings.wall_height_cm / 100,
            "wall_depth":settings.wall_thickness_cm / 100,
        })
    return parameters_from_cm(settings.opening_width_cm,settings.opening_height_cm,settings.sill_height_cm)
