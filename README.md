# Mifjpn 3D Ladder PBR — Bedrock Edition

![Bedrock](https://img.shields.io/badge/Bedrock_Edition-26.0%2B-0078D4?style=flat-square)
![Engine](https://img.shields.io/badge/min__engine__version-1.26.0-1f6feb?style=flat-square)
![Resolution](https://img.shields.io/badge/Resolution-128x128_3D_PBR-b45309?style=flat-square)
![Pipeline](https://img.shields.io/badge/RenderDragon-Vibrant_Visuals_PBR-8957e5?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)

Procedural **3D Attachable Handheld Timber Ladder & 128x128 Roasted-Cedar / Wrought-Iron 3D-Relief Block PBR Overlay (`Mifjpn-3D-Ladder-Bedrock.mcpack`)** engineered for **Minecraft Bedrock Edition 26.0+** (`min_engine_version: 1.26.0`, RenderDragon / Vibrant Visuals).

外部画像や第三者モデルを使用せず、手斧仕上げの微妙な段差・傾き揺らぎと自然な色むら（焙煎シダー＆古材チェスナット調＋錬鉄リベット留め）を備えた 128x128 立体法線ハシゴブロック PBR（`_normal` / `_mer`）および、1人称・3人称の手持ち 3D Attachable ハシゴジオメトリを `NumPy` + `Pillow` から自動合成するオーバーレイパック（MITライセンス）です。

---

## Key Features / 技術仕様

* **128x128 Roasted-Cedar & Wrought-Iron 3D-Relief Block PBR (`textures/blocks/ladder`)**
  * **Natural Timber Mottling & Wear**: Warm roasted cedar-chestnut palette with multi-octave patina mottling, center boot-tread polish, and vertically seamless (`wrap_y`) stile grain.
  * **Hand-Hewn Rung Perturbation & Forged Rivets**: Subtly asymmetrical rung slants, mortise joint contact AO, DirectX (`-Y`) cylindrical relief normals (`strength=4.6`), and metallic wrought-iron bolt heads (`M=180..225`).
* **Native Bedrock 3D Attachable Handheld Ladder (`attachables/ladder.attachable.json`)**
  * Full 3D first-person & third-person handheld timber frame featuring twin vertical stiles, 4 individually micro-tilted rungs, and iron tie-collars.

---

## Architecture / モジュール構成

| Path | Description |
| :--- | :--- |
| **`Mifjpn-3D-Ladder-Bedrock.mcpack`** | Compiled Bedrock 26.0+ 3D attachable & 128x 3D-relief PBR ladder overlay |
| `Mifjpn-3D-Ladder-Bedrock/` | Unpacked block PBR, 3D handheld `.geo.json`, attachable, animations & `pack_icon.png` |
| `ladder_solver.py` | Periodic noise perturbation, Gaussian kernel & DirectX (`-Y`) normal/MER serializer |
| `ladder_assets.py` | Mottled roasted-cedar timber synthesizer, 128x block PBR, 3D handheld ladder & `pack_icon.png` |
| `build_ladder_bedrock.py` | Clean build & `.mcpack` packager |

---

## Installation & Load Order / 導入と推奨ロード順

Import `Mifjpn-3D-Ladder-Bedrock.mcpack` into Minecraft Bedrock Edition 26.0+ and place it **above** your base texture pack in **Active Resource Packs**:
（`.mcpack` を開くと、統合版へのインポートができます。リソースパック画面でベーステクスチャより**上**に配置してください）

1. **[`Mifjpn-PT-Clouds-Refurbish-Bedrock-Shader.mcpack`](https://github.com/mifjpn/mifjpn-pt-clouds-refurbish-addon)** *(or Clouds / Standard PT shader)*
2. **`Mifjpn-3D-Ladder-Bedrock.mcpack`** — *3D handheld ladder & 128x roasted-cedar 3D-relief block PBR*
3. **[`Mifjpn-3D-Food-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3d-Food-betrock)** *(3D attachable handheld foods & 128x culinary PBR)*
4. **[`Mifjpn-3D-Exp-Bedrock.mcpack`](https://github.com/mifjpn/mifjpn-3D-Exp-bedrock)** *(3D polyhedral experience crystals & Lissajous orbital PBR)*
5. **[`Mifjpn-3D-Bottles-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-3D-bottols-bedrock)** *(3D attachable flasks & 128x refractive PBR bottles)*
6. **[`Mifjpn-Bow-Arrow-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Bow-Arrow-betrock)** *(128x 3D-relief bow & arrow PBR overlay)*
7. **[`Mifjpn-Fire3D-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Fire3D-bedrock)** *(3D-relief fire & campfire PBR overlay)*
8. **[`Mifjpn-x128-FastLeaves.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Optional opaque foliage overlay)*
9. **[`Mifjpn-x128-Texture.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Base 128x128 PBR material pack)*

---

## License

MIT License
