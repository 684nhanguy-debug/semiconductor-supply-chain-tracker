# Interview prep: 15 questions about the Semiconductor Supply Chain Tracker

Short answers, in your own voice. Numbers are from the model as of December 2026.

**1. Walk me through the project in 30 seconds.**
"I modeled the AI chip supply chain as a network: 46 companies, from chemical and equipment makers to
Microsoft and Google, with 227 arrows showing who depends on whom. You can knock out any company or
country, or even type a made-up disaster, and it shows how the damage flows downstream to AI chips,
cloud capacity and everyday products. Every number is sourced, and estimates are clearly labeled."

**2. What's the most important thing you found?**
"Taiwan and ASML are both single points of failure: losing either removes about 90% of AI chip supply,
and there's no real backup for either. The less obvious one is advanced packaging. TSMC's CoWoS alone
takes out 71%."

**3. How did you pick the dependency weights?**
"I started from market shares in reports like TrendForce and Gartner, since a supplier with 30% of a
market usually supports about 30% of its customers' needs. Then I raised the weight when a supplier is
sole-source, like ASML for EUV. Companies don't publish exact dependencies, so most weights are
estimates, and I label every one and show the reasoning and source."

**4. How does the shock math work?**
"Damage flows downstream in supply order. Each customer's hit is the supplier's damage times the arrow
weight, and if several suppliers are hit, I keep the worst one. For example, ASML at 100% gives TSMC
90%, which gives Nvidia 90%."

**5. Why keep the worst hit instead of adding them up?**
"It's simple and conservative, and it avoids double counting when two suppliers make the same input.
The downside is that it understates combined shocks: losing all three HBM makers looks the same as
losing SK Hynix alone. So I added an option to add the hits, and I show both: 39% versus 66%."

**6. What are the model's biggest limitations?**
"Most weights are estimates, the max rule understates combined hits, and it only tracks physical
supply, not prices or government response. It's a way to reason about where the risk sits, not a
forecast."

**7. How do you know your results are reasonable?**
"Two checks. First, a sensitivity test nudges every estimated weight up and down 20% to see which ones
matter. The answer depends mostly on TSMC → Nvidia. Second, I compared against real events. The model
says a 2024-style Taiwan earthquake barely dents supply because of inventory, and that's what happened:
TSMC had over 70% of its tools back within 10 hours."

**8. What's HHI and why use it?**
"It's the sum of squared market shares, the measure regulators use for concentration. Above 2,500 is
highly concentrated. EUV lithography scores 10,000, a pure monopoly; AI chips 7,300; CoWoS packaging
6,900; foundry 5,000."

**9. What would you recommend Nvidia do?**
"Qualify Samsung and Intel as real second sources for leading-edge chips. In a Taiwan blockade that's
the only fix that changes the long-run outcome: it cuts the loss from 90% to 72%. Stockpiling HBM and
finished GPUs helps too, but it only buys time."

**10. Why doesn't building more packaging at ASE and Amkor help?**
"Because in a Taiwan scenario those lines still need TSMC-made chips. It diversifies packaging but not
the real dependency. You'd need a second foundry first."

**11. Why does timing matter?**
"Fabs keep running on installed tools for months, so an ASML halt peaks at 45% around week 26, while a
Taiwan blockade hits 93% by week 6. Same long-run damage, very different urgency."

**12. What surprised you?**
"That a US export ban on China barely affects the AI chain. SMIC is already outside it because of the
2022 export rules, so cutting it off costs about 0% of AI chip supply."

**13. Where does the data come from, and how did you handle gaps?**
"TrendForce, Gartner, Futurum, IDC, Synergy, Mercury Research, SIA/BCG, the Commerce Department, BLS and
company filings. When a number wasn't published, like server builders' market shares, I estimated it
and marked it as an estimate, rather than leaving it out or pretending it was reported."

**14. How does story mode work without AI?**
"Keyword matching. It splits the story at words like 'then' or 'heads for', finds company names and
places in each part, and maps action words to severity: 'destroys' is 100%, 'slows' is 20%. The cause
is ignored, so a monster and an earthquake in Japan do the same damage."

**15. What would you do next?**
"Replace the biggest estimated weights with better data, starting with TSMC → Nvidia and SK Hynix →
Nvidia since they move the results most. Then add a price model, so a shortage turns into a price
impact and not just lost supply."
