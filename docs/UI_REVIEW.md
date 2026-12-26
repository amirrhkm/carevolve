# UI review (26 December 2026)

Screens checked at 1440 px, My careers also at 390 px, with the data-science example. Proposals only: no design change
has been made. The app has not been tested with real students.

## Verdict

- **AI slop?** Mostly not. The data is real, the limits are stated, the style is consistent. Three things look
  generic: the 25-second laptop film with glowing lines, the glass 3D icons by each heading, and the italic
  "next step." headline accent.
- **Bloated?** Yes, on My careers and About.
- **UX focused?** The three-step flow is good. The results screen then makes the student work to understand it.
- **Colour?** Dark green, lime and off-white work together, and purple for projections is a useful distinction.
  The grey caption text fails accessibility.

## Findings, most important first

| # | Finding | Proposal |
|---|---|---|
| 1 | A card is titled "Data Scientist / Machine Learning Engineer" but its 78% belongs to "Software Developer role". Students will read it as 78% data scientist. | Show the role as the group heading with its percentage, and the career under it |
| 2 | Caption text is 2.65:1 contrast; WCAG AA needs 4.5:1. It carries real information (ad counts, trend summary). | Darken one colour token |
| 3 | My careers has cards, skill comparison, career explorer, more details, full comparison and a help panel. Two of these compare the same skills. | Keep cards and explorer; fold the comparisons into the explorer |
| 4 | Four stat tiles on My skill gaps (7, 15, 7, 0) repeat what the list shows. | Replace with one sentence |
| 5 | On mobile the navigation is only a "»" symbol. | A labelled Menu button or bottom tabs |
| 6 | The film fills the first screen under the buttons. | Replace with one still of a real result |
| 7 | About is very long and mixes student information with research results. | Keep how it works, limits and privacy; move test results to a "For examiners" section |
| 8 | Jobs beyond IT suggests Economists and Biologists to a data science student. Correct by the data, odd to read. | Make it a section at the end of the gaps screen, not a main menu item |

## Are the categories relevant?

| Grouping | Assessment |
|---|---|
| Skill filters (Technical, Business, Soft, Languages) | Clear. The extra "Area" list is useful for 436 skills |
| 7 broad roles | Too uneven: Software Developer holds over half the ads and covers data science |
| 17 careers | Some names say little ("Software & Data Specialist", role "IT Support and Expertise") |
| Malaysian job group | Coarse: a data scientist shows as "Systems analysts". Keep it in details |

Renaming a career changes text the thesis may quote. Agree the names first.

## Suggested order

1. Findings 1 and 2 (they mislead or exclude).
2. Findings 3, 4 and 5.
3. Findings 6, 7 and 8.
