# source it after DATABASE_URL: exports libpq's variables, so psql is called without the address (and its password) in
# the process list.
eval "$(python3 -c '
import os, shlex
from urllib.parse import urlsplit, unquote, parse_qsl
u = urlsplit(os.environ["DATABASE_URL"])
v = {"PGHOST": u.hostname, "PGPORT": str(u.port or 5432), "PGUSER": unquote(u.username or ""),
     "PGPASSWORD": unquote(u.password or ""), "PGDATABASE": u.path.lstrip("/") or "postgres"}
v.update({"PG" + k.upper(): x for k, x in parse_qsl(u.query) if k in ("sslmode",)})
print("\n".join("export %s=%s" % (k, shlex.quote(x)) for k, x in v.items()))
')"
