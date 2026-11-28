# Credits

## Third-party art
- **Character base for `char_ranger` (official):** "Modular Character Outfits - Fantasy" (Male Ranger outfit),
  "Universal Base Characters" (head, eyes, brows) and "Universal Animation Library" (idle, walk, walk_chilled from Walk_Loop, work_swing from Sword_Attack, rest_sit from Sitting_Idle_Loop; whistle is hand-keyed)
  by **Quaternius** (https://quaternius.com), licensed **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/).
  Attribution is not required; credited as thanks.
  Changes: recoloured into `master_palette.png` cells (textures dropped), shoulder pauldron removed, head from
  Universal Base Characters fitted into the hood and scaled 1.25x, new linen cloak, timber mantle with iron clasp,
  canvas pack with lashed terracotta bedroll and straps, iron hip lantern on a belt hook, two extra socket bones
  (`pack`, `lantern_socket`), small lantern/pack swing keys added to the clips, plus walk_chilled / work_swing / whistle / rest_sit, scaled to 1.5 m, facing -Z.
  Build script: `tools/blender/build_char_ranger.py`. License files: `art_src/cc0_mockup/licenses/`.
- **Dog companion mockup `char_dog_cc0` (not yet official):** "Husky" from the "Ultimate Animated Animal Pack"
  by **Quaternius** (https://quaternius.com/packs/ultimateanimatedanimals.html; file via https://poly.pizza/m/wcWiuEqwzq),
  licensed **CC0 1.0**. Attribution is not required; credited as thanks.
  Changes: recoloured into `master_palette.png` cells (Weathered Ash-Wood coat, Linen face/chest/legs, Iron nose/eyes),
  flat-shading splits welded, subdivided once and smooth-shaded with weighted normals, chest/barrel widened and legs
  thickened, pricked ears re-lofted into smooth drop flaps and the sickle tail re-posed low, new terracotta neckerchief,
  ground-level `root` bone added (pole-target helpers removed), new clips `idle_sit`, `trot`, `sniff_track`,
  `shake_dry`, `bark_alert` built from the source Walk action (trot re-phased into a diagonal gait) plus hand-keyed layers (sit and shake solved with IK),
  scaled to 0.72 m tall, facing -Z. Build script: `tools/blender/build_char_dog_cc0.py`.
