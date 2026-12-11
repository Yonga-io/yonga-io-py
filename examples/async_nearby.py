"""The async client: three cities in parallel."""

import asyncio
import sys

from yonga_io import AsyncYonga, YongaAuthError, YongaConfigError


async def main() -> None:
    async with AsyncYonga() as yonga:
        cities = ["ankara", "izmir", "bursa"]
        results = await asyncio.gather(*(yonga.geo.city(c) for c in cities))
        for res in results:
            print(res.data.name, res.data.total_stations, "stations")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (YongaConfigError, YongaAuthError) as err:
        sys.exit(str(err))  # a missing or refused token: one line instead of a traceback
