"""AC and DC tariffs of two networks, with the date each was last checked."""

from yonga import Yonga

yonga = Yonga()
for slug in ("zes", "esarj"):
    p = yonga.networks.pricing(slug).data
    print(p.name, {"ac": p.fiyat_ac, "dc": p.fiyat_dc_fast, "ultra": p.fiyat_dc_ultra_fast})
    print("  ", p.fiyat_desc)
