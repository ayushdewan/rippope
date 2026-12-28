"""One of everything in `victorian_kit.py`, laid out on the three cutaway floors. See `preview.py kit`."""
from victorian_kit import Kit


def build_showcase(coll) -> None:
    k = Kit(coll, "Show")
    for z in (0.0, -3.4, -6.8):
        k.box("cobble", 0, 0.1, z - 0.1, 16.0, 4.6, 0.2)
        k.box("cream", 0, 2.45, z + 1.4, 16.0, 0.1, 2.8)
    z = 0.0
    k.hansom(-6.4, -1.0, z)
    k.omnibus(-1.4, -1.0, z)
    k.cart(3.4, -1.0, z, load="sacks")
    k.handcart(7.0, -1.0, z, load="bolts")
    for i, l in enumerate(("barrels", "coal", "bales", "crates")):
        k.cart(-6.4 + 4.0 * i, 1.5, z, load=l)
    z = -3.4
    poses = ("stand", "work", "reach", "carry", "push", "sit", "stride")
    for i, p in enumerate(poses):
        k.worker(-7.2 + 0.95 * i, -1.2, z, face=300, pose=p, coat=("indigo", "umber", "moss", "madder", "charcoal", "plum", "teal")[i], hat=("cap", "topper", "bowler", "cap", "cap", "none", "topper")[i], apron="cream" if i % 2 else None, holds=(None, "hammer", None, None, None, "paper", "broom")[i])
    k.worker(-0.4, -1.2, z, face=290, coat="plum", skirt=True, hat="bonnet", holds="bucket")
    k.horse(1.2, -1.0, z)
    k.barrel(2.6, -1.2, z), k.barrel(3.2, -1.2, z, lying=True), k.crate(3.9, -1.2, z), k.sack(4.5, -1.2, z), k.bale(5.2, -1.2, z)
    k.bolts(6.0, -1.2, z), k.heap("coal", 7.1, -1.1, z)
    for i, g in enumerate(("jars", "books", "bolts", "boxes")):
        k.shelf(-6.9 + 1.7 * i, 1.9, z, goods=g)
    k.lineshaft(0.2, 7.6, 1.4, z + 2.4, drops=((1.2, 1.2, z + 0.9), (3.6, 1.2, z + 0.9), (6.0, 1.2, z + 0.9)))
    k.bench(2.4, 1.3, z, vise=True), k.vat(4.8, 1.3, z), k.vat(7.0, 1.3, z, fill="madder")
    z = -6.8
    k.furnace_mouth(-6.8, 1.6, z), k.gauge(-5.4, 1.9, z + 1.4), k.valve(-4.9, 1.9, z + 1.4), k.gear("brass", -3.8, 1.8, z + 1.2, 0.55), k.wheel("iron", -2.4, 1.8, z + 1.2, 0.55)
    k.sign("DYE WORKS", 0.2, 2.3, z + 2.2, 2.2), k.text("Fleet St.", 0.2, 2.3, z + 1.6, size=0.4)
    k.sheet("indigo", (-1.0, 1.6, z + 0.3), (0.2, 1.6, z + 0.3), (0.2, 1.6, z + 1.4), (-1.0, 1.6, z + 1.4), ripple=0.08)
    k.chimney(3.0, 1.4, z, h=1.9, r=0.26, s_smoke=0.5), k.tree(4.4, 1.4, z), k.lamp(5.4, 1.2, z), k.carboy(6.2, 1.2, z), k.bucket(6.8, 1.2, z, fill="indigo")
    k.ladder((-6.2, -0.4, z), (-5.8, 0.6, z + 1.8)), k.tube("copper", [(-5, -0.8, z + 0.2), (-4, -0.8, z + 0.2), (-4, -0.8, z + 1), (-3, -0.8, z + 1)], 0.06)
    k.lathe("copper", -1.8, -0.8, z, [(0.3, 0), (0.42, 0.3), (0.2, 0.7), (0.07, 0.95), (0.07, 1.2)], smooth=True)
    k.smoke(0.0, -0.8, z + 0.3, s=0.7)
    k.street_and_earth(side=1, x0=8.1, width=2.3)
    k.finish()
