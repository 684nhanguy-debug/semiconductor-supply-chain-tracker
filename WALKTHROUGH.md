# Walkthrough: how the tracker works, start to finish

This follows one scenario, **TSMC loses 40% of its output**, from the data files all the way to the
numbers on screen. Every number below comes from actually running the code.

```
data/*.csv, *.json  →  src/data.py  →  src/model.py (graph + shock math)  →  app.py (dashboard)
   (the numbers)       (loads them)     (moves damage downstream)            (draws it)
```

---

## Step 1: The data files (`data/`)

Everything the model knows lives in plain spreadsheets, so you can change a number without touching code.

**`companies.csv`**: one row per company.
```
TSMC,TSMC,TSM,3,Foundry,Taiwan,1,,Makes nearly all leading-edge AI chips
NVDA,Nvidia,NVDA,5,AI chips,United States,0,0.85,GPUs + Grace CPU + Mellanox networking; fabless
```
- `column` (3, 5) is where it sits left to right on the map.
- `makes_here` = 1 means it has major factories in that country (used by the country view and story mode).
- `ai_chip_share` (0.85 for Nvidia) is its share of data center AI chips, used for the headline number.

**`edges.csv`**: one row per dependency arrow, supplier → customer.
```
TSMC,NVDA,1.0,estimate,"TSMC makes nearly all leading-edge AI chips ...",SIA/BCG ...,2021-04-01,https://...
```
Read it as: "if TSMC loses everything, Nvidia loses **1.0** (100%) of its AI output." Every arrow carries
its reasoning, source, date and whether it's an **estimate** or **share-based**.

**`backups.csv`**: how much of a company's lost output alternatives can cover.
```
TSMC,Samsung Foundry; Intel Foundry,0.1,52,estimate,...
```
For TSMC that's only **0.1** (10%), ramping up over **52 weeks**, because Taiwan holds 92% of
leading-edge capacity.

---

## Step 2: Loading (`src/data.py`)

```python
companies = pd.read_csv(DATA_DIR / "companies.csv").set_index("id")
edges = pd.read_csv(DATA_DIR / "edges.csv")
backups = pd.read_csv(DATA_DIR / "backups.csv").set_index("company")
```
- Line 1 reads companies and makes the `id` column (like `"TSMC"`) the row label, so
  `companies.loc["TSMC"]` gets TSMC's row.
- Line 2 reads all 227 arrows into a table.
- Line 3 reads backups, keyed by company, so `backups.loc["TSMC", "absorb_share"]` gives `0.1`.

`check_data()` then makes sure every arrow points to a real company and every weight is between 0 and 1.

---

## Step 3: Building the graph (`build_graph` in `src/model.py`)

```python
G = nx.DiGraph()
for cid, row in data["companies"].iterrows():
    G.add_node(cid, **row.to_dict())
for _, e in data["edges"].iterrows():
    G.add_edge(e["supplier"], e["customer"], weight=..., source=..., ...)
if not nx.is_directed_acyclic_graph(G):
    raise ValueError(...)
```
- `nx.DiGraph()` makes an empty **directed** graph: arrows have a direction.
- The first loop adds 46 nodes. `G.nodes["TSMC"]` now holds TSMC's name, country, column and so on.
- The second loop adds 227 arrows. `G["TSMC"]["NVDA"]["weight"]` is now `1.0`.
- The last check makes sure there are no loops (A depends on B depends on A). Without loops, damage
  can always flow one way, from left to right.

---

## Step 4: The shock math (`propagate` in `src/model.py`)

This is the heart of the project. Here's the code, then the values it produces for TSMC at 40%.

```python
damage = {n: 0.0 for n in G.nodes}
passed = {}
for node in nx.topological_sort(G):
    hits = [passed[s] * G[s][node]["weight"] for s in G.predecessors(node)]
    incoming = max(hits, default=0.0)
    own = shocks.get(node, 0.0)
    damage[node] = max(own, incoming)
    own_after_backup = own * (1 - cover.get(node, 0.0))
    passed[node] = max(own_after_backup, incoming)
```

Line by line:
1. `damage` starts every company at 0.0 (unaffected).
2. `passed` will hold how much damage each company **passes on** to its customers.
3. `topological_sort` lists companies so that **every supplier comes before its customers**: ASML and
   materials first, then TSMC, then CoWoS, then Nvidia, and so on down to Microsoft.
4. `hits` takes each supplier's passed-on damage and multiplies it by the arrow weight.
5. `incoming` keeps the **worst** of those hits (the max rule from your spec).
6. `own` is the company's direct knockout. It's 0.4 for TSMC and 0 for everyone else.
7. `damage[node]` is what the company suffers: its own knockout or the worst incoming hit, whichever
   is bigger.
8. `own_after_backup` shrinks a directly hit company's loss by its backup cover.
9. `passed[node]` is what flows on to customers.

### Worked example: TSMC loses 40%

| Company | What happens | Value |
|---|---|---|
| **TSMC** | `own` = 0.4, so `damage['TSMC']` = **0.40**. Backups cover 10%, so it passes on 0.4 × (1 − 0.1) = **0.36** | 0.40 |
| **TSMC CoWoS** | hit from TSMC = 0.36 × 1.0 | **0.36** |
| **Nvidia** | hits: from TSMC 0.36 × 1.0 = 0.36, from CoWoS 0.36 × 0.9 = 0.324. Worst = **0.36** | 0.36 |
| **Foxconn** | from Nvidia 0.36 × 0.9 | **0.324** |
| **Microsoft** | from Nvidia 0.36 × 0.75 = 0.27, from Foxconn 0.324 × 0.4 = 0.13. Worst = **0.27** | 0.27 |

With backups turned off, TSMC passes on the full 0.4, so Nvidia becomes 0.4 × 1.0 = **0.40**, which is
the example from your spec.

---

## Step 5: The headline numbers (`ai_chip_supply_hit`, `data_center_hit`)

```python
shares = data["companies"]["ai_chip_share"]
return sum(damage[c] * s for c, s in shares.items()) / shares.sum()
```
Each AI chip maker's damage is weighted by its market share (Nvidia 0.85, AMD 0.06, custom chips the
rest). For TSMC at 40% almost every AI chip maker is at 0.36, so **global AI chip supply lost = 36%**.
Cloud AI capacity does the same over the five clouds, weighted by cloud market share: **25%**.

---

## Step 6: Time and recovery (`shock_at_week`)

```python
remaining = severity * max(0.0, 1 - week / recovery)
felt = remaining * min(1.0, week / buffer)
covered = cover * min(1.0, week / ramp)
return felt * (1 - covered)
```
- `remaining`: TSMC fixes itself evenly over 26 weeks (the default).
- `felt`: customers live off ~6 weeks of inventory first, so the loss fades in.
- `covered`: backups slowly ramp up over 52 weeks.

TSMC at 40%, week by week: week 0 → **0.0**, week 3 → **0.176**, week 6 → **0.304** (peak),
week 13 → **0.195**, week 26 → **0.0** (recovered). The model reruns the whole network once per week
to draw the timeline.

---

## Step 7: The dashboard (`app.py`)

- The **sidebar** turns your choice (one company, a preset, a story, your own build) into a `shocks`
  dict like `{"TSMC": 40}`.
- `compute()` runs Steps 3-6 and is cached, so moving a slider back to a value you've already tried is
  instant.
- **Metric cards** show the Step 5 numbers and the timeline peak.
- `network_view.build_html()` colors each company by its damage (gray < 0.5%, amber < 15%,
  orange < 40%, red 40%+) and draws it with pyvis.
- The expandable sections reuse the same damage numbers for products, stocks, backups,
  recommendations and sensitivity.

### Story mode (`src/story.py`)
"A giant monster lands in Japan and heads for TSMC":
1. Split at "heads for" → stop 1 "a giant monster lands in japan", stop 2 "tsmc".
2. Stop 1: "japan" → all 8 companies with Japanese factories; no action word → 50%.
3. Stop 2: "tsmc" → TSMC and TSMC CoWoS; reuses 50%, escalated 20% for the second stop → **60%**.
4. Result: global AI chip supply −54%. Headline: *"Giant monster wipes out 54% of global AI chip supply."*

---

## Quiz yourself

**Part 1: Data and the shock model**
1. Why does the model use a topological sort instead of going through companies in any order?
2. Nvidia depends on TSMC (1.0) and TSMC CoWoS (0.9). If TSMC passes on 0.5 and CoWoS passes on 0.5, what is Nvidia's damage under the max rule? Under the "add hits" rule?
3. Why do backups only reduce what a *directly hit* company passes on, and not everyone's damage?

**Part 2: The dashboard and map**
1. What does a red company with a thick black border mean?
2. Why does the network view sometimes show a bigger loss than the timeline's peak?
3. Where would you change Microsoft's reliance on Foxconn, and what else updates automatically?

**Part 3: Scenarios, timeline, recommendations, sensitivity**
1. A 2024-style earthquake shows 27% on the map but only 2% on the timeline. Why?
2. Why doesn't "build CoWoS at ASE and Amkor" help in a Taiwan blockade?
3. The sensitivity check says TSMC → Nvidia matters most. What does that tell you about confidence in the result?

**Part 4: Methodology and limitations**
1. Calculate the HHI for a market where three companies have 50%, 30% and 20%. Is it highly concentrated?
2. Name two reasons the model's numbers are not predictions.
3. Why might losing all three HBM makers look no worse than losing SK Hynix alone?

<details><summary>Answers</summary>

- P1-1: So every supplier's damage is final before its customers use it.
- P1-2: Max: max(0.5×1.0, 0.5×0.9) = 0.5. Add: 0.5 + 0.45 = 0.95.
- P1-3: Backups replace the knocked-out company's own output; downstream companies still face whatever is passed on.
- P2-1: That company was knocked out directly and lost 40%+.
- P2-2: The map shows the full loss with no recovery. On the timeline, the hit company is already recovering while customers use up their inventory, so the peak comes out lower.
- P2-3: In `data/edges.csv` (FOXCONN, MSFT row). The map, Methodology table, sensitivity and all results update.
- P3-1: About 6 weeks of inventory covers a 2-week outage.
- P3-2: Those lines still need TSMC-made chips, which are also gone.
- P3-3: The headline depends heavily on one estimated weight, so check that one first.
- P4-1: 2,500 + 900 + 400 = 3,800 → highly concentrated.
- P4-2: Most weights are estimates; it ignores prices, contracts and government response (also: max rule, static network).
- P4-3: The max rule only counts the worst single supplier hit, so extra hits from other suppliers don't add up.
</details>
