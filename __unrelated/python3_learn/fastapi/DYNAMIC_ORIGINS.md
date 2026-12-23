# Dynamic query field: `origin` without hardcoding

## Motivation

`?origin=` on `/motor-parts` and `/elec-parts` was first declared as
`Literal["india", "japan"]`. Adding a country such as `china` meant a code change and a
restart. The goal: **allowed values come from Redis**, so an outside system (an ERP or
CMS) can approve a country while the app runs, and `china` never appears in the code.

## Manual actions (runbook)

These are the steps done by hand, outside the code, to simulate an ERP approving `china` and then using it.
`redis-cli` runs inside the Redis container. If it is installed on the host, `redis-cli -p 6380 ...` works the same.

```console
# 1. Restart the stack: API reseeds parts and adds india/japan to the origin sets
cd __unrelated/python3_learn/fastapi
docker compose restart          # or: docker compose up -d --build  after code changes

# 2. See which origins are allowed
docker exec learn-redis redis-cli -p 6380 SMEMBERS elec:origins
docker exec learn-redis redis-cli -p 6380 SMEMBERS parts:origins

# 3. "ERP push": approve china for electrical parts (no code change, no restart)
docker exec learn-redis redis-cli -p 6380 SADD elec:origins china

# 4. Add a china part
curl -X POST localhost:12000/elec-parts -H 'content-type: application/json' \
  -d '[{"part_no":"FRT-9300","name":"femto-router","origin":"china","rating":"12V","make":"huawei"}]'

# 5. Query: all electrical parts, then only china
curl localhost:12000/elec-parts
curl 'localhost:12000/elec-parts?origin=china'

# 6. Check the docs dropdown: reload, then GET /elec-parts → Try it out → origin
open http://localhost:12000/docs

# 7. "ERP revoke": china rejected immediately (422), dropdown drops it on reload
docker exec learn-redis redis-cli -p 6380 SREM elec:origins china
curl 'localhost:12000/elec-parts?origin=china'
```

Remember:

- **Steps 3 and 7 survive a restart.** Only `india` and `japan` are re-added at boot.
- **Parts added in step 4 do not survive a restart.** Boot rewrites the parts data, so after a restart, repeat step 4.

## Options considered

| Option | How a country is added | Restart? | `/docs` dropdown |
|---|---|---|---|
| A. Build `Literal` from the seed table at import | edit the table in `*_data.py` | yes | yes |
| B. Build `Literal` from Redis at startup | `SADD` | yes | yes |
| **C. Check a Redis set on every request** (chosen) | `SADD` | **no** | yes, via a custom OpenAPI hook (below) |

A still edits code, and the POST body could not accept a country that wasn't already in the table.

## Two ways a country gets into Redis

| Origin | Written by | Purpose |
|---|---|---|
| `india`, `japan` | `seed()` at boot, from the countries used in the data table | convenience: a fresh Redis isn't empty, built-in parts stay filterable |
| `china` | `redis-cli SADD`, simulating an ERP push | the real use case |

`seed()` only ever adds (`SADD`) and never deletes, so pushed countries survive restarts.
Requests and `/docs` treat both kinds the same.

## Where origins are read from Redis

| Read | File | Redis command | When |
|---|---|---|---|
| Request check | `engine_data.py` `is_known_origin`, `elec_data.py` `is_known_origin` | `SISMEMBER parts:origins <origin>` / `elec:origins` | every request with an `origin` |
| `/docs` dropdown | `app.py` `fill_origin_enums` | `SMEMBERS <set>` | every load of `/openapi.json` |

How the pieces connect:

- `*_data.py` defines `ORIGINS = "parts:origins"` / `"elec:origins"`, one set per dataset, each with its own life cycle.
- `*_api.py` defines `Origin = Annotated[str, AfterValidator(known_origin), Field(json_schema_extra={"x-origins-set": ORIGINS})]`.
  - `AfterValidator` turns an unknown country into a 422: `unknown origin 'mars'; allowed values are in Redis set parts:origins`.
  - The `x-origins-set` tag tells the docs hook which Redis set to read.
- `Origin` is used both in the GET query model and in the POST body model, so one rule covers filtering and adding.

## What going dynamic cost us

With `Literal`, FastAPI derived both validation and the `/docs` dropdown from the type, with no
extra code. A plain `str` carries no values, so we had to supply both ourselves:

| | Hardcoded `Literal` | Redis set |
|---|---|---|
| Validation | free, from the type | `is_known_origin` + `known_origin` validator |
| `/docs` dropdown | free, FastAPI writes `enum` | `fill_origin_enums` + `openapi_with_live_origins` in `app.py` |
| Add a country | code change + restart | `SADD` |

## Bonus: this also demonstrates customising the docs

`app.openapi = openapi_with_live_origins` replaces the function that builds `/openapi.json`.
It deep-copies FastAPI's cached schema, then for every field tagged `x-origins-set`:

- sets `enum` from Redis, so Swagger draws a dropdown;
- collapses `anyOf: [string, null]` on optional fields into a plain string, because Swagger only draws a dropdown for a plain string enum.

A `/docs` reload picks up `SADD`/`SREM`. Validation is live on every request regardless.

The `examples=["japan"]` hint on the `origin` fields stays hardcoded, deliberately. It is
docs-only and doesn't restrict anything. It *could* be made live with one line in
`fill_origin_enums` (`node["examples"] = node["enum"][:2]`); building it inside `Field(...)`
would only run once, at import, before `seed()`.

## Demo (run on the live stack, port 12000)

```console
$ docker compose restart

$ redis-cli -p 6380 SMEMBERS elec:origins          # china survived the restart
china
india
japan

$ redis-cli -p 6380 SADD elec:origins china        # "ERP push" (0 = already there)
0

# make wasn't a field yet: strict body (extra="forbid") rejects it
$ curl -X POST localhost:12000/elec-parts -H 'content-type: application/json' \
    -d '[{"part_no":"FRT-9300","name":"femto-router","origin":"china","rating":"12V","make":"huawei"}]'
{"detail":[{"type":"extra_forbidden","loc":["body",0,"make"],"msg":"Extra inputs are not permitted","input":"huawei"}]}
HTTP 422

# after adding optional `make` to NewElecPart (elec_api.py)
$ curl -X POST localhost:12000/elec-parts ... (same body)
[{"id":9,"part_no":"FRT-9300","name":"femto-router","origin":"china","rating":"12V","make":"huawei"}]
HTTP 201

$ curl localhost:12000/elec-parts
[ ...8 seeded parts (india/japan)...,
 {"id":9,"part_no":"FRT-9300","name":"femto-router","origin":"china","rating":"12V","make":"huawei"}]

$ curl 'localhost:12000/elec-parts?origin=china'
[{"id":9,"part_no":"FRT-9300","name":"femto-router","origin":"china","rating":"12V","make":"huawei"}]
```

### Query outputs

All electrical parts, no filter:

```console
$ curl localhost:12000/elec-parts
```

```json
[
  {"id": 1, "part_no": "WIR-1100", "name": "wire",         "origin": "india", "rating": "15A"},
  {"id": 2, "part_no": "BLB-2200", "name": "bulb",         "origin": "japan", "rating": "60W"},
  {"id": 3, "part_no": "TRN-3300", "name": "transistor",   "origin": "japan", "rating": "40V"},
  {"id": 4, "part_no": "RES-4400", "name": "resistor",     "origin": "india", "rating": "10kOhm"},
  {"id": 5, "part_no": "CAP-5500", "name": "capacitor",    "origin": "japan", "rating": "100uF"},
  {"id": 6, "part_no": "DIO-6600", "name": "diode",        "origin": "india", "rating": "1A"},
  {"id": 7, "part_no": "FUS-7700", "name": "fuse",         "origin": "india", "rating": "5A"},
  {"id": 8, "part_no": "RLY-8800", "name": "relay",        "origin": "japan", "rating": "12V"},
  {"id": 9, "part_no": "FRT-9300", "name": "femto-router", "origin": "china", "rating": "12V", "make": "huawei"}
]
```

Filter by a pushed origin:

```console
$ curl 'localhost:12000/elec-parts?origin=china'
```

```json
[
  {"id": 9, "part_no": "FRT-9300", "name": "femto-router", "origin": "china", "rating": "12V", "make": "huawei"}
]
```

Origin not in the Redis set:

```console
$ curl 'localhost:12000/elec-parts?origin=mars'
HTTP 422
```

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["query", "origin"],
      "msg": "Value error, unknown origin 'mars'; allowed values are in Redis set elec:origins",
      "input": "mars",
      "ctx": {"error": {}}
    }
  ]
}
```

`mars` is rejected because it isn't in `elec:origins`, and the request never reaches the filter code.
After `SADD elec:origins mars`, the same request returns 200 with `[]`.

`git grep -i china` in this folder finds only this document. The code itself knows nothing about china.

## Try it yourself

```console
redis-cli -p 6380 SADD parts:origins vietnam     # allowed immediately
curl 'localhost:12000/motor-parts?origin=vietnam'  # 200, []
redis-cli -p 6380 SREM parts:origins vietnam     # revoked immediately
curl 'localhost:12000/motor-parts?origin=vietnam'  # 422
```

Reload http://localhost:12000/docs after `SADD`/`SREM` to see the dropdown change.
