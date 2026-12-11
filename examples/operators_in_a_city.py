"""Which operators serve İzmir, and how many stations each has: one request."""

import sys

from yonga_io import Yonga, YongaAuthError, YongaConfigError


def main() -> None:
    yonga = Yonga()
    res = yonga.stations.group_by_network(city="izmir")
    print(f"{res.meta['total_results']} stations across {res.meta['total_groups']} networks")
    for row in res.data[:10]:
        print(row.station_count, row.network.name)


if __name__ == "__main__":
    try:
        main()
    except (YongaConfigError, YongaAuthError) as err:
        sys.exit(str(err))  # a missing or refused token: one line instead of a traceback
