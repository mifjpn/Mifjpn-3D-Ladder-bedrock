from pathlib import Path
import numpy as np
from PIL import Image

from ladder_solver import fbm_2d, blur_2d_pad, height_to_normal_dx, save_pbr_triplet, write_json_nobom

def synthesize_wood_field(xx: np.ndarray, yy: np.ndarray, vertical_grain: bool, seed: int, periodic_y: bool = False):
    # Warm roasted cedar-walnut timber with organic color mottling (色むら), sapwood streaks & wood knots
    if vertical_grain:
        gx, gy = xx * 22.0, yy * 4.0
        px, py = (0, 4) if periodic_y else (0, 0)
    else:
        gx, gy = xx * 4.0, yy * 24.0
        px, py = 0, 0

    grain = fbm_2d(gx, gy, octaves=5, seed=seed, px=px, py=py)
    ring_wave = 0.5 + 0.5 * np.sin((gx if vertical_grain else gy) * 3.4 + grain * 5.8)
    mottle = fbm_2d(xx * 3.0, yy * 3.0, octaves=4, seed=seed + 53, px=0, py=(3 if periodic_y else 0))
    weather_stain = fbm_2d(xx * 7.0 + 1.7, yy * 7.0 + 2.3, octaves=4, seed=seed + 97, px=0, py=(7 if periodic_y else 0))

    # Shifted away from vanilla flat oak into rich roasted cedar / aged chestnut with natural unevenness
    c_heart = np.array([0.44, 0.27, 0.14], np.float32)   # Deep roasted chestnut
    c_amber = np.array([0.62, 0.40, 0.21], np.float32)   # Warm honey-cedar
    c_weath = np.array([0.33, 0.22, 0.13], np.float32)   # Aged umber mottling

    mix1 = np.clip(0.35 + 0.65 * ring_wave * (0.6 + 0.6 * grain), 0.0, 1.0)[..., None]
    wood = c_heart * (1.0 - mix1) + c_amber * mix1

    # Apply organic blotchy mottling / patina variation ("むら")
    m_fac = np.clip((mottle - 0.36) * 1.85, 0.0, 1.0)[..., None]
    wood = wood * (1.0 - 0.38 * m_fac) + c_weath * (0.38 * m_fac)
    wood *= (0.82 + 0.34 * weather_stain[..., None])

    micro_relief = ring_wave * 0.12 + grain * 0.10 - m_fac[..., 0] * 0.05
    rough = np.clip(168.0 + m_fac[..., 0] * 42.0 - ring_wave * 24.0, 118.0, 232.0)
    return np.clip(wood, 0.0, 1.0), micro_relief, rough

def build_ladder_block_pbr(blocks_dir: Path, res: int = 128):
    # Vertically tileable (wrap_y=True) 128x128 3D-relief ladder block texture
    # Features twin hand-hewn vertical stiles (rails), 4 subtly tilted/uneven rungs, mortise joints & wrought-iron rivets
    ux = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    # Periodic edge wobble for stiles so vertical stacking across blocks is 100% seamless
    stile_wob_l = 0.008 * np.sin(yy * 2.0 * np.pi * 2.0 + 0.6) + (fbm_2d(xx * 6.0, yy * 8.0, octaves=3, seed=111, px=0, py=8) - 0.5) * 0.012
    stile_wob_r = 0.008 * np.cos(yy * 2.0 * np.pi * 2.0 - 0.4) + (fbm_2d(xx * 6.0, yy * 8.0, octaves=3, seed=149, px=0, py=8) - 0.5) * 0.012

    l_center, r_center = 2.6 / 16.0, 13.4 / 16.0
    stile_hw = 1.42 / 16.0

    dl = np.abs((xx + stile_wob_l) - l_center) / stile_hw
    dr = np.abs((xx + stile_wob_r) - r_center) / stile_hw
    in_stile_l = dl <= 1.0
    in_stile_r = dr <= 1.0
    in_stiles = in_stile_l | in_stile_r

    stile_arch_l = np.sqrt(np.clip(1.0 - dl ** 2, 0.0, 1.0))
    stile_arch_r = np.sqrt(np.clip(1.0 - dr ** 2, 0.0, 1.0))
    stile_arch = np.where(in_stile_l, stile_arch_l, np.where(in_stile_r, stile_arch_r, 0.0))

    v_wood, v_rel, v_rough = synthesize_wood_field(xx, yy, vertical_grain=True, seed=211, periodic_y=True)

    # 4 Hand-hewn horizontal rungs with subtle individual slant, thickness jitter & distinct wood mottling
    rung_specs = [
        (2.05 / 16.0,  0.014, 1.08 / 16.0, 307),
        (5.92 / 16.0, -0.018, 1.12 / 16.0, 347),
        (10.08 / 16.0, 0.016, 1.06 / 16.0, 389),
        (13.94 / 16.0,-0.013, 1.10 / 16.0, 431),
    ]

    in_rungs = np.zeros((res, res), dtype=bool)
    rung_arch = np.zeros((res, res), dtype=np.float32)
    rung_wood = np.zeros((res, res, 3), dtype=np.float32)
    rung_rel = np.zeros((res, res), dtype=np.float32)
    rung_rough = np.full((res, res), 175.0, dtype=np.float32)

    in_iron = np.zeros((res, res), dtype=bool)
    iron_dome = np.zeros((res, res), dtype=np.float32)

    for cy_base, slant, r_hh, r_seed in rung_specs:
        wob = (fbm_2d(xx * 9.0, yy * 9.0, octaves=3, seed=r_seed) - 0.5) * 0.009
        cy_line = cy_base + slant * (xx - 0.5) + wob
        dy_r = np.abs(yy - cy_line) / r_hh
        dx_span = (xx >= 1.45 / 16.0) & (xx <= 14.55 / 16.0)
        here = (dy_r <= 1.0) & dx_span

        arch = np.sqrt(np.clip(1.0 - dy_r ** 2, 0.0, 1.0))
        hw_c, hw_rel, hw_ro = synthesize_wood_field(xx, yy + cy_base * 3.1, vertical_grain=False, seed=r_seed, periodic_y=False)

        # Subtle wear brightening near center tread where boots step
        boot_wear = np.exp(-((xx - 0.5) ** 2) / 0.055) * 0.16
        hw_c = np.clip(hw_c * (1.0 + boot_wear[..., None]), 0.0, 1.0)

        in_rungs = in_rungs | here
        rung_arch = np.where(here, arch, rung_arch)
        rung_wood = np.where(here[..., None], hw_c, rung_wood)
        rung_rel = np.where(here, hw_rel, rung_rel)
        rung_rough = np.where(here, hw_ro - boot_wear * 35.0, rung_rough)

        # Wrought-iron square washers & rounded bolt heads pinning rungs to stiles
        for bx in (l_center, r_center):
            by = cy_base + slant * (bx - 0.5)
            pr = np.sqrt(((xx - bx) / 0.024) ** 2 + ((yy - by) / 0.024) ** 2)
            pin_here = pr <= 1.0
            in_iron = in_iron | pin_here
            iron_dome = np.maximum(iron_dome, np.where(pin_here, np.sqrt(np.clip(1.0 - pr ** 2, 0.0, 1.0)), 0.0))

    # Compose layers: Stiles -> Mortise AO shadow -> Rungs -> Wrought-iron pins
    mask = in_stiles | in_rungs | in_iron
    rgb = np.zeros((res, res, 3), dtype=np.float32)
    height = np.zeros((res, res), dtype=np.float32)
    metal = np.zeros((res, res), dtype=np.uint8)
    rough = np.full((res, res), 185, dtype=np.uint8)

    # Stiles base
    stile_shaded = v_wood * (0.56 + 0.54 * stile_arch[..., None])
    # Contact AO around rung joints on stiles
    joint_ao = blur_2d_pad(in_rungs.astype(np.float32)[..., None], sigma=2.4, wrap_y=True)[..., 0]
    stile_shaded *= (1.0 - 0.34 * joint_ao[..., None])

    rgb = np.where(in_stiles[..., None], np.clip(stile_shaded, 0.0, 1.0), rgb)
    height = np.where(in_stiles, 0.34 + stile_arch * 0.38 + v_rel, height)
    rough = np.where(in_stiles, np.clip(np.rint(v_rough), 100, 240).astype(np.uint8), rough)

    # Rungs protruding slightly forward in 3D relief over stiles
    rung_inner_span = (xx > (l_center + stile_hw * 0.72)) & (xx < (r_center - stile_hw * 0.72))
    side_ao = 0.78 + 0.22 * np.clip(np.sin(np.clip((xx - l_center) / (r_center - l_center), 0.0, 1.0) * np.pi), 0.0, 1.0)
    rung_shaded = rung_wood * (0.58 + 0.52 * rung_arch[..., None]) * side_ao[..., None]

    show_rung = in_rungs & (rung_inner_span | (rung_arch > 0.32))
    rgb = np.where(show_rung[..., None], np.clip(rung_shaded, 0.0, 1.0), rgb)
    height = np.where(show_rung, 0.48 + rung_arch * 0.42 + rung_rel, height)
    rough = np.where(show_rung, np.clip(np.rint(rung_rough), 95, 235).astype(np.uint8), rough)

    # Forged dark iron pins with slight rust/patina mottling
    rust_n = fbm_2d(xx * 32.0, yy * 32.0, octaves=3, seed=503, px=0, py=32)
    iron_col = (
        np.array([0.24, 0.25, 0.28], np.float32) * (0.62 + 0.55 * iron_dome[..., None])
        + np.array([0.42, 0.22, 0.11], np.float32) * np.clip((rust_n - 0.55) * 2.2, 0.0, 1.0)[..., None] * 0.45
    )
    rgb = np.where(in_iron[..., None], np.clip(iron_col, 0.0, 1.0), rgb)
    height = np.where(in_iron, 0.82 + iron_dome * 0.18, height)
    metal = np.where(in_iron, np.clip(np.rint(225.0 - rust_n * 45.0), 150, 240), metal).astype(np.uint8)
    rough = np.where(in_iron, np.clip(np.rint(68.0 + rust_n * 55.0), 50, 145), rough).astype(np.uint8)

    alpha = np.where(mask, 255, 0).astype(np.uint8)
    rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), alpha[..., None]], axis=-1)
    norm = height_to_normal_dx(height, strength=4.6, wrap_y=True)
    mer = np.stack([metal, np.zeros((res, res), dtype=np.uint8), rough, np.full((res, res), 255, dtype=np.uint8)], axis=-1)

    save_pbr_triplet(blocks_dir, "ladder", rgba, norm, mer)

def build_3d_handheld_ladder(pack_root: Path):
    # True 3D Bedrock Attachable Geometry for handheld `minecraft:ladder` (1st-person & 3rd-person)
    # 64x64 PBR UV Atlas:
    # TL (0..32, 0..32): Vertical roasted cedar stile timber
    # TR (32..64, 0..32): Horizontal mottled chestnut rung timber
    # BL (0..32, 32..64): End-grain cut wood rings
    # BR (32..64, 32..64): Wrought-iron tie-brackets & rivets
    s = 64
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), indexing="ij")

    vw, vr, vro = synthesize_wood_field(xx * 2.0, yy * 2.0, vertical_grain=True, seed=601)
    hw, hr, hro = synthesize_wood_field(xx * 2.0, yy * 2.0, vertical_grain=False, seed=643)
    n_iron = fbm_2d(xx * 24.0, yy * 24.0, octaves=4, seed=683)

    tl = (xx < 0.5) & (yy < 0.5)
    tr = (xx >= 0.5) & (yy < 0.5)
    bl = (xx < 0.5) & (yy >= 0.5)
    br = (xx >= 0.5) & (yy >= 0.5)

    # End-grain concentric growth rings in BL
    ex, ey = (xx - 0.25) * 4.0, (yy - 0.75) * 4.0
    er = np.sqrt(ex * ex + ey * ey)
    rings = 0.5 + 0.5 * np.sin(er * 18.0 + n_iron * 3.0)
    end_col = np.array([0.52, 0.34, 0.18], np.float32) * (0.72 + 0.36 * rings[..., None])

    iron_col = np.array([0.25, 0.26, 0.29], np.float32) * (0.78 + 0.35 * n_iron[..., None]) + np.array([0.38, 0.20, 0.10], np.float32) * np.clip((n_iron - 0.55) * 1.8, 0.0, 1.0)[..., None] * 0.35

    rgb = np.zeros((s, s, 3), dtype=np.float32)
    rgb = np.where(tl[..., None], vw, rgb)
    rgb = np.where(tr[..., None], hw, rgb)
    rgb = np.where(bl[..., None], np.clip(end_col, 0.0, 1.0), rgb)
    rgb = np.where(br[..., None], np.clip(iron_col, 0.0, 1.0), rgb)

    h = np.where(tl, 0.52 + vr, np.where(tr, 0.54 + hr, np.where(bl, 0.48 + rings * 0.12, 0.75 + n_iron * 0.10)))
    m = np.where(br, 215, 0).astype(np.uint8)
    ro = np.where(tl, vro, np.where(tr, hro, np.where(bl, 195.0, 74.0 + n_iron * 40.0)))

    rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), np.full((s, s, 1), 255, dtype=np.uint8)], axis=-1)
    norm = height_to_normal_dx(h, strength=3.8, wrap_y=False)
    mer = np.stack([m, np.zeros((s, s), dtype=np.uint8), np.clip(np.rint(ro), 50, 235).astype(np.uint8), np.full((s, s), 255, dtype=np.uint8)], axis=-1)

    ent_tex_dir = pack_root / "textures" / "entity" / "mifjpn_ladder"
    save_pbr_triplet(ent_tex_dir, "ladder_3d", rgba, norm, mer)

    # 3D Geometry with hand-crafted micro-asymmetry on each rung bone
    write_json_nobom(pack_root / "models" / "entity" / "mifjpn_ladder_3d.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.mifjpn.ladder_3d",
                "texture_width": 64,
                "texture_height": 64,
                "visible_bounds_width": 2,
                "visible_bounds_height": 2,
                "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [
                {
                    "name": "root_item",
                    "pivot": [0, 0, 0],
                    "binding": "q.item_slot_to_bone_name(c.item_slot)"
                },
                {
                    "name": "ladder_frame",
                    "parent": "root_item",
                    "pivot": [0, 8, 0],
                    "cubes": [
                        {"origin": [-5.8, 0.0, -1.1], "size": [2.2, 16.0, 2.2], "uv": [0, 0]},
                        {"origin": [3.6, 0.0, -1.1],  "size": [2.2, 16.0, 2.2], "uv": [0, 0]}
                    ]
                },
                {
                    "name": "rung_1",
                    "parent": "ladder_frame",
                    "pivot": [0.0, 2.1, 0.0],
                    "rotation": [0.0, 0.8, 1.1],
                    "cubes": [
                        {"origin": [-4.2, 1.3, -0.8], "size": [8.4, 1.6, 1.6], "uv": [32, 0]},
                        {"origin": [-6.05, 1.45, -1.25], "size": [2.7, 1.3, 2.5], "uv": [32, 32]},
                        {"origin": [3.35, 1.45, -1.25],  "size": [2.7, 1.3, 2.5], "uv": [32, 32]}
                    ]
                },
                {
                    "name": "rung_2",
                    "parent": "ladder_frame",
                    "pivot": [0.0, 6.0, 0.0],
                    "rotation": [0.0, -0.6, -1.3],
                    "cubes": [
                        {"origin": [-4.2, 5.2, -0.8], "size": [8.4, 1.6, 1.6], "uv": [32, 0]},
                        {"origin": [-6.05, 5.35, -1.25], "size": [2.7, 1.3, 2.5], "uv": [32, 32]},
                        {"origin": [3.35, 5.35, -1.25],  "size": [2.7, 1.3, 2.5], "uv": [32, 32]}
                    ]
                },
                {
                    "name": "rung_3",
                    "parent": "ladder_frame",
                    "pivot": [0.0, 10.0, 0.0],
                    "rotation": [0.0, 0.7, 1.2],
                    "cubes": [
                        {"origin": [-4.2, 9.2, -0.8], "size": [8.4, 1.6, 1.6], "uv": [32, 0]},
                        {"origin": [-6.05, 9.35, -1.25], "size": [2.7, 1.3, 2.5], "uv": [32, 32]},
                        {"origin": [3.35, 9.35, -1.25],  "size": [2.7, 1.3, 2.5], "uv": [32, 32]}
                    ]
                },
                {
                    "name": "rung_4",
                    "parent": "ladder_frame",
                    "pivot": [0.0, 13.9, 0.0],
                    "rotation": [0.0, -0.9, -1.0],
                    "cubes": [
                        {"origin": [-4.2, 13.1, -0.8], "size": [8.4, 1.6, 1.6], "uv": [32, 0]},
                        {"origin": [-6.05, 13.25, -1.25], "size": [2.7, 1.3, 2.5], "uv": [32, 32]},
                        {"origin": [3.35, 13.25, -1.25],  "size": [2.7, 1.3, 2.5], "uv": [32, 32]}
                    ]
                }
            ]
        }]
    })

    write_json_nobom(pack_root / "animations" / "mifjpn_ladder_3d.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.mifjpn.ladder.first_person": {
                "loop": True,
                "bones": {
                    "root_item": {
                        "position": [1.8, -4.2, -1.5],
                        "rotation": [12.0, -28.0, -6.0],
                        "scale": 0.56
                    }
                }
            },
            "animation.mifjpn.ladder.third_person": {
                "loop": True,
                "bones": {
                    "root_item": {
                        "position": [0.0, -1.5, -2.0],
                        "rotation": [68.0, 8.0, 0.0],
                        "scale": 0.52
                    }
                }
            }
        }
    })

    write_json_nobom(pack_root / "attachables" / "ladder.attachable.json", {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": "minecraft:ladder",
                "materials": {
                    "default": "entity_alphatest",
                    "enchanted": "entity_alphatest_glint"
                },
                "textures": {
                    "default": "textures/entity/mifjpn_ladder/ladder_3d",
                    "enchanted": "textures/misc/enchanted_item_glint"
                },
                "geometry": {
                    "default": "geometry.mifjpn.ladder_3d"
                },
                "animations": {
                    "fp_hold": "animation.mifjpn.ladder.first_person",
                    "tp_hold": "animation.mifjpn.ladder.third_person"
                },
                "scripts": {
                    "animate": [
                        {"fp_hold": "c.is_first_person"},
                        {"tp_hold": "!c.is_first_person"}
                    ]
                },
                "render_controllers": ["controller.render.default"]
            }
        }
    })

def build_pack_icon(pack_root: Path):
    # 128x128 emblem showcasing the weathered roasted-cedar 3D ladder tilted dynamically over warm lantern-lit slate backdrop
    lad = Image.open(pack_root / "textures" / "blocks" / "ladder.png").convert("RGBA").resize((96, 96), Image.Resampling.LANCZOS)
    lad_rot = lad.rotate(-9.0, resample=Image.Resampling.BICUBIC, expand=False)
    sp = np.array(lad_rot, dtype=np.float32) / 255.0

    res = 128
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)

    bg = (
        np.array([0.08, 0.07, 0.06], np.float32) * (1.0 - np.clip(r * 0.55, 0.0, 0.72))[..., None]
        + np.array([0.42, 0.25, 0.12], np.float32) * np.exp(-(r ** 2) * 2.2)[..., None] * 0.68
    )
    border = ((np.abs(xx) > 0.92) | (np.abs(yy) > 0.92)) & ((np.abs(xx) < 0.97) & (np.abs(yy) < 0.97))
    bg = np.where(border[..., None], np.array([0.78, 0.54, 0.28], np.float32), bg)

    canvas = bg.copy()
    ox, oy = 16, 16
    # Drop shadow behind ladder for 3D depth pop
    sh_ox, sh_oy = 20, 20
    sh_a = sp[..., 3:4] * 0.52
    canvas[sh_oy:sh_oy + 96, sh_ox:sh_ox + 96] *= (1.0 - sh_a)

    fg_a = sp[..., 3:4]
    sub = canvas[oy:oy + 96, ox:ox + 96]
    canvas[oy:oy + 96, ox:ox + 96] = sub * (1.0 - fg_a) + sp[..., :3] * fg_a

    u8 = np.concatenate([np.clip(np.rint(np.clip(canvas, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(u8, mode="RGBA").save(pack_root / "pack_icon.png", format="PNG", compress_level=5)
