import uuid
import time
import shutil
import zipfile
from pathlib import Path

from ladder_solver import write_json_nobom
from ladder_assets import (
    build_ladder_block_pbr,
    build_3d_handheld_ladder,
    build_pack_icon,
)

BASE_DIR = Path.cwd()
PACK_DIR = BASE_DIR / "Mifjpn-3D-Ladder-Bedrock"
MCPACK_PATH = BASE_DIR / "Mifjpn-3D-Ladder-Bedrock.mcpack"

def package_mcpack(src_dir: Path, mcpack_path: Path):
    if mcpack_path.exists():
        mcpack_path.unlink()
    with zipfile.ZipFile(mcpack_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp in sorted(src_dir.rglob("*")):
            if fp.is_file():
                zf.write(fp, fp.relative_to(src_dir).as_posix())

def main():
    t0 = time.perf_counter()
    if PACK_DIR.exists():
        shutil.rmtree(PACK_DIR)
    PACK_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/3] Synthesizing seamless 128x roasted-cedar 3D-relief ladder block PBR (with natural mottling & iron pins)...")
    build_ladder_block_pbr(PACK_DIR / "textures" / "blocks", res=128)

    print("[2/3] Generating 3D handheld Attachable ladder geometry, animations, 3D UV PBR atlas & pack_icon.png...")
    build_3d_handheld_ladder(PACK_DIR)
    build_pack_icon(PACK_DIR)

    print("[3/3] Writing manifest.json (min_engine_version: [1, 26, 0]) & packaging Mifjpn-3D-Ladder-Bedrock.mcpack...")
    write_json_nobom(PACK_DIR / "manifest.json", {
        "format_version": 2,
        "header": {
            "name": "Mifjpn 3D Ladder PBR (Bedrock)",
            "description": "3D Attachable Handheld Timber Ladder & 128x Weathered Cedar-Iron 3D-Relief Block PBR for Bedrock 26.0+",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.3d.ladder.bedrock.pbr.header.v1")),
            "version": [1, 0, 0],
            "min_engine_version": [1, 26, 0]
        },
        "modules": [{
            "type": "resources",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.3d.ladder.bedrock.pbr.module.v1")),
            "version": [1, 0, 0]
        }],
        "capabilities": ["pbr"]
    })

    package_mcpack(PACK_DIR, MCPACK_PATH)
    elapsed = time.perf_counter() - t0
    print(f"[OK] Built {PACK_DIR.name} in {elapsed:.2f}s -> {MCPACK_PATH.name} ({MCPACK_PATH.stat().st_size / 1024:.1f} KB)")

if __name__ == "__main__":
    main()
