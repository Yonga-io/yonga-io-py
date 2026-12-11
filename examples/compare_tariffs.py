"""AC and DC tariffs of two networks, with the date each was last checked."""

import sys

from yonga_io import Yonga, YongaAuthError, YongaConfigError


def main() -> None:
    yonga = Yonga()
    for slug in ("zes", "esarj"):
        p = yonga.networks.pricing(slug).data
        print(p.name, {"ac": p.fiyat_ac, "dc": p.fiyat_dc_fast, "ultra": p.fiyat_dc_ultra_fast})
        print("  ", p.fiyat_desc)


if __name__ == "__main__":
    try:
        main()
    except (YongaConfigError, YongaAuthError) as err:
        sys.exit(str(err))  # a missing or refused token: one line instead of a traceback
