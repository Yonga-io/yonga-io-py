"""The async client: three cities in parallel."""

import asyncio

from yonga import AsyncYonga


async def main() -> None:
    async with AsyncYonga() as yonga:
        cities = ["ankara", "izmir", "bursa"]
        results = await asyncio.gather(*(yonga.geo.city(c) for c in cities))
        for res in results:
            print(res.data.name, res.data.total_stations, "stations")


asyncio.run(main())
