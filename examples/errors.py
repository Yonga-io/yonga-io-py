"""Every error is a typed class; rate limits are retried for you."""

import sys

from yonga_io import (
    Yonga,
    YongaAuthError,
    YongaConfigError,
    YongaNotFoundError,
    YongaQuotaExceededError,
    YongaRateLimitError,
)

yonga = Yonga(max_retries=2)
try:
    yonga.networks.get("neva")  # wrong slug: it is neva-sarj
except YongaNotFoundError:
    page = yonga.networks.list(search_term="neva")
    print("Not found. Did you mean:", [n.slug for n in page.data])
except YongaQuotaExceededError as err:
    print("Monthly quota spent until", err.resets_at)
except YongaRateLimitError as err:
    print("Still rate limited after retries; wait", err.retry_after, "s")
except (YongaConfigError, YongaAuthError) as err:
    sys.exit(str(err))  # no token, or the token was refused
