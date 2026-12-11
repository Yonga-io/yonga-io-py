"""Stations of one city into a pandas DataFrame (pip install "yonga-py[pandas]").

One request per 100 stations: mind your quota.
"""

import sys

import pandas as pd

from yonga_io import Yonga, YongaAuthError, YongaConfigError, to_bool, to_coordinates


def main() -> None:
    yonga = Yonga()
    rows = []
    for s in yonga.stations.iterate(city="bilecik", service_type="public", fields="summary", limit=100):
        c = to_coordinates(s)
        rows.append(
            {
                "id": s.id,
                "name": s.name,
                "network": s.network.slug if s.network else None,
                "latitude": c.latitude if c else None,
                "longitude": c.longitude if c else None,
                "green": to_bool(s.is_green_station),
                "sockets": s.sockets_summary.total,
                "ultra_fast": s.sockets_summary.ultra_fast,
            }
        )
    df = pd.DataFrame(rows)
    print(df.describe())


if __name__ == "__main__":
    try:
        main()
    except (YongaConfigError, YongaAuthError) as err:
        sys.exit(str(err))  # a missing or refused token: one line instead of a traceback
