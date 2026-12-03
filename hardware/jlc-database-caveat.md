# The local JLCPCB database was truncated by a bad refresh - and the good copy is still there

**Resolved: use `jlcpcb_parts.db.pre-refresh-2026-10-10` instead.**

Checked 2026-10-16 against `/Users/kai/KiCAD-MCP-Server/data/jlcpcb_parts.db`
(1.07 GB, last written 2026-10-10) while choosing the 5 V boost (since deleted).

## Root cause

There are TWO database files:

| file | size | rows | Basic parts | verdict |
|---|---|---|---|---|
| `jlcpcb_parts.db` | 1.07 GB | 1,935,000 | **1** | truncated by the 2026-10-10 "refresh" |
| `jlcpcb_parts.db.pre-refresh-2026-10-10` | **4.48 GB** | **7,157,576** | **351** | complete, snapshot 2026-08-14 |

**`get_jlcpcb_database_stats` reports the OLD file's figures while the search tools
query the truncated one.** That is why the stats looked right and every search for a
common part came back empty. The tool is not lying; it is reading a different file
than it searches.

The truncated file is systematically biased:

| | tool reports | actually in the DB |
|---|---|---|
| total parts | 7,157,576 | **1,935,000** |
| in stock | 684,359 | **125,506** |
| Basic parts | 351 | **1** |

## The bias that matters

The DB covers essentially none of the older LCSC range:

| LCSC band | parts | in stock |
|---|---|---|
| `C` < 100,000 | **0** | 0 |
| `C`100k - 1M | **6** | 0 |
| `C`1M - 10M | 584,624 | 30,813 |
| `C` > 10M | 1,350,370 | 94,693 |

**Every part this project reuses from the sunstone panel is absent**, because they
are all low-numbered codes: `C25741` (100k 0402), `C82942` (ME6211C33M5),
`C45783` (22 uF 0805), `C131941` (TPS22918), `C5264268` (ISP1807). All return zero rows.
(At the time this list also named `C167747`, the 2.2 uH inductor of the 5 V boost; the crown
no longer has an inductor. `C25741` re-checked 2026-10-26: zero rows.)

## Consequences

1. **A search of this DB cannot tell you whether a common part is available.** It
   will report "not found" for parts that are perfectly in stock.
2. **It is biased toward newer, more obscure parts** - exactly the opposite of what
   this project wants, which is well-established parts shared with the panel.
3. **`library_type` is meaningless here** (1 Basic part in 1.9M rows).
4. `stock` figures come from the 2026-08-14 snapshot at best, so they are months stale.

## What to do

Query the complete file directly with sqlite3 and ignore the MCP search tools until
someone re-downloads the database:

```bash
sqlite3 -header -column /Users/kai/KiCAD-MCP-Server/data/jlcpcb_parts.db.pre-refresh-2026-10-10 "SELECT lcsc,mfr_part,package,stock,library_type,description FROM components WHERE lcsc='C919459';"
```

Schema: `components(lcsc, category, subcategory, mfr_part, package, solder_joints,
manufacturer, library_type, description, datasheet, stock, price_json, last_updated)`.

Even the complete file is a **2026-08-14 snapshot**, so its stock figures are two
months stale. It is authoritative for *existence, package and specifications*; it is
not live stock.

**Verify every final part choice against the live LCSC/JLCPCB site before ordering.**
That check is how the ISP1807-LR-RS stockout was found - the snapshot said 0, and
LCSC live confirmed it.

Unrelated but worth noting: the tool's output footer says "Extended parts charge $3
setup fee per unique part". That is wrong for this order - JLCPCB **Standard**
assembly charges **$1.50 per unique part, basic or extended**. Ignore the tool's
cost arithmetic.
