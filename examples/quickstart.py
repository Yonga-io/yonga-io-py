"""DC chargers within 3 km of central Istanbul.

Run: YONGA_API_TOKEN=... python examples/quickstart.py
"""

from yonga import Yonga

yonga = Yonga()  # reads YONGA_API_TOKEN
page = yonga.stations.nearby(latitude=41.0082, longitude=28.9784, radius=3, socket_type="DC")
for s in page.data:
    print(s.name, s.distance, s.sockets_summary.total)
