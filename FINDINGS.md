# Findings: Where the AI chip supply chain breaks

*Semiconductor Supply Chain Tracker · December 2026 · Simplified model built from public data; not a prediction.*

## Bottom line
**The AI chip supply chain has two single points of failure, Taiwan and ASML, and a third chokepoint
that gets less attention: advanced packaging.** Losing any one of TSMC, ASML or TSMC's CoWoS packaging
removes 70-90% of global AI chip supply in the model. Backup suppliers can't fill those gaps, because
the alternatives are either small (Samsung and Intel at the leading edge), depend on the same company
(OSAT packaging still needs TSMC-made chips), or don't exist (EUV lithography).

## What the data showed

**1. Five steps are monopolies or near-monopolies.** Measured with HHI (sum of squared market shares;
above 2,500 = highly concentrated):

| Step | HHI | Leader |
|---|---|---|
| EUV lithography | 10,000 | ASML (sole supplier) |
| AI chips | 7,284 | Nvidia (~85%, Futurum) |
| Advanced packaging (CoWoS-class) | 6,904 | TSMC (~82% of capacity, est.) |
| Foundry | 5,042 | TSMC (70%, TrendForce) |
| HBM memory | 3,920 | SK Hynix (~52%, TrendForce projection) |

**2. The biggest single knockouts** (100% loss, backups included, share of global AI chip supply lost):
TSMC 90% · ASML 90% · Nvidia 85% · TSMC CoWoS 71% · Tokyo Electron 42% · SK Hynix 39%.

**3. Taiwan is the worst country to lose.** Stopping every factory in Taiwan removes 90% of AI chip
supply, versus 42% for Japan, 40% for South Korea, 36% for the US and ~0% for China. Taiwan holds 92%
of sub-10nm capacity (SIA/BCG).

**4. Timing changes the story.** ASML matches Taiwan in the long run, but fabs keep running on installed
tools, so the hit peaks at 45% around week 26 instead of 93% in week 6 for a Taiwan blockade. A
2024-style Taiwan earthquake looks like a 27% hit on the map, yet peaks at only 2% over time because
~6 weeks of inventory covers a two-week outage. That matches what happened in April 2024.

**5. A US export ban on China barely touches the AI chain.** SMIC already sits outside the US-led
supply chain, so knocking it out costs ~0% of AI chip supply.

**6. Building packaging outside TSMC doesn't protect against a Taiwan crisis.** Expanding CoWoS-class
capacity at ASE and Amkor changes nothing in a blockade, because those lines still need TSMC-made chips.

## Recommendations
| Fix | Effect in the model (Taiwan blockade unless noted) |
|---|---|
| Nvidia and AMD qualify Samsung and Intel Foundry as real second sources | Steady-state loss 90% → 72%; average over 78 weeks 55% → 48% |
| Keep 8 extra weeks of HBM and finished GPUs stockpiled | Average loss 55% → 50%; Korea memory disruption 5.2% → 3.6% |
| Fabs hold a year of critical spare parts for EUV and process tools | ASML halt average loss 17% → 13% |
| Qualify all three HBM makers on every AI chip | Korea memory disruption steady-state loss 32% → 23% |

Second-sourcing the foundry is the only fix that moves the long-run number for Taiwan. Stockpiles buy
time but don't change where the chain ends up.

## How confident is this?
- **Most dependency weights are estimates** (217 of 227), built from market shares and filings.
  The sensitivity check shows the results hinge mostly on two of them: TSMC → Nvidia (moves the TSMC
  result by up to ~8 points) and SK Hynix → Nvidia (~14 points for an SK Hynix knockout).
- **The "worst hit" rule understates combined shocks.** Losing all three HBM makers shows 39% under
  the default rule but 66% if hits are added together. The truth is somewhere in between.
- The model tracks physical supply only, not prices, contracts or government response.
