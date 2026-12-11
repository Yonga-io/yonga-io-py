"""Which operators serve İzmir, and how many stations each has: one request."""

from yonga import Yonga

yonga = Yonga()
res = yonga.stations.group_by_network(city="izmir")
print(f"{res.meta['total_results']} stations across {res.meta['total_groups']} networks")
for row in res.data[:10]:
    print(row.station_count, row.network.name)
