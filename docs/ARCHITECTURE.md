# Carevolve architecture

## Run it locally

```
cp .env.example .env      # set two passwords
docker compose up --build
open http://localhost:8501
```

`docker compose down` stops it; add `-v` to delete the database too (the next start reloads it from the files).

## Three tiers

```
Browser                 presentation     what the student sees
  |  http://localhost:8501
app  (Streamlit)        application      app/ screens -> services -> domain
  |  read-only user
db   (PostgreSQL 19)    data             published job-ad results

seed (runs once, then exits): creates the tables and loads data/ into db
```

This is the Laravel MVC idea without forcing its folders onto Streamlit:

| Laravel | Here |
|---|---|
| Blade views | `app/screens`, `app/components` |
| Controllers | `app/state`, `carevolve/services` |
| Models and business rules | `carevolve/domain` |
| Eloquent, repositories | `carevolve/data` |
| Migrations, seeders | `db/migrations`, `carevolve/data/seed.py` |

`domain` imports nothing from `data`, `services` or the screens.

## What is deliberately not included

| Part | Why not | Add it when |
|---|---|---|
| Redis or Valkey | One user; data loads once into memory and results take milliseconds. A shared cache of student input would break the privacy promise. | Several app copies need to share state |
| Separate API (FastAPI) | The only client is this web app | A mobile app or another system needs the results |
| Login, user tables | Nothing about the student is stored | Students need saved history. Malaysia's PDPA then applies |
| Reverse proxy, TLS | Published to 127.0.0.1 only | It is ever reachable from another computer |

## Data: what is where

| Kind | Stored in | Read by |
|---|---|---|
| Job-ad matrix, market trends, forecasts, careers, related skills | PostgreSQL | app |
| Non-IT occupation profiles | PostgreSQL | app |
| Test results quoted on screens | PostgreSQL (`document`) | app |
| Trained models (XGBoost JSON, TF-IDF joblib) | files in the app image | app |
| Skills, resume, learning plan | browser session memory | nobody else |

`CAREVOLVE_DATA_SOURCE=files` (default) reads the data files, so notebooks and tests need no database.
`db` reads PostgreSQL. A database error stops the app; it never falls back to files silently.
`sh tests/db_tests.sh` checks that both sources return identical tables.

Figures that no saved file held (for example "28% for popular skills") are in `data/reference/published_figures.json`.
They are still typed by hand, once, from the notebooks. The next step is for the notebooks to write them.

## How a prediction is made

1. **Skills in.** The student picks skills, or uploads a resume. Resume reading is rules, not AI: extract the text,
   find section headings, match a skill alias list, check the words around each match. The student confirms.
2. **Encode.** A row of 437 zeros and ones, one per skill. Skills that almost always come with another
   (95% of at least 50 training ads) are counted as implied.
3. **Broad role.** XGBoost gives a probability for each of 7 IT roles. The screen shows the top 3.
4. **Reasons.** SHAP values say which of the student's skills raised each role.
5. **Career.** Inside the role, the closest of its career profiles by TF-IDF cosine similarity (17 careers in all).
6. **Gaps.** Score = share of the career's recent ads that ask for the skill x a weight for its market category.
7. **Demand.** Each career's and skill's share of ads, projected to 2027 with the Theta method and an 80% range.

The student is compared with the dataset in steps 3, 5 and 6 only. Nothing is learned from the student.

### How far to trust it

| Measure | Result |
|---|---|
| Right broad role in the top 3 | 92.3% |
| Macro F1 (average over roles, so small roles count) | 0.362 |
| Missing skills found in the top 10 | 31% (28% for just listing popular skills) |
| Forecast values inside the 80% range | 73.7% |

The data is very uneven (13,630 Software Developer ads, 415 Telecom), so 92% overstates how well small roles work.
The saved settings record that XGBoost did not beat the simpler rule model on macro F1. Say so in the thesis.

## Where the data comes from

| Source | What | Updates |
|---|---|---|
| [ADEM, data.public.lu](https://data.public.lu/en/datasets/skills-required-in-adem-job-vacancies/) | Skills asked for in Luxembourg job ads, 2015 onward, CC0 | quarterly |
| [ESCO](https://esco.ec.europa.eu) | Skill and occupation names | occasional releases |
| ROME (France Travail) | ADEM's occupation codes | occasional |
| MASCO 2020 / ISCO-08 | Malaysian job group names | rare |
| [DOSM Job Market Insights](https://www.dosm.gov.my/portal-main/release-archive/big-data-analytics-job-market-insights-q32026) | Malaysian online job ads, context only | quarterly |

Today the flow is manual: download CSVs to `../Article/`, run notebooks 03 to 08, commit the outputs, then the seed
job publishes them. The raw CSVs are not in the repository.

## Handling yearly change (designed, not built)

```
quarterly: download -> validate -> rebuild tables -> retrain -> compare with current -> publish or keep
```

| Step | Rule that stops a bad update |
|---|---|
| Download | Record file checksums and the period covered |
| Validate | Required columns, row counts within range, no sudden loss of a role |
| Retrain | Split by time: train on the past, test on the newest months |
| Compare | Publish only if top-3 accuracy and macro F1 do not fall by more than an agreed margin |
| Publish | New `dataset_version` row in one transaction |
| Roll back | Check out the previous data commit and run the seed again |
| Watch | Share of new skills the vocabulary does not know; large jumps in a skill's share |

Gaps in today's code: the notebooks are run by hand, the app keeps only one dataset version, and nothing watches drift.

## Can it see the next hot role?

Only partly.

- It **can** show skills and existing careers rising or falling. From 2015-17 to 2024-26, the share of IT ads asking
  for cyber security went from 0.9% to 10.0%, information security policies 1.9% to 10.9%, DevOps 1.2% to 11.0%,
  machine learning 1.5% to 7.3%.
- The **IT Security, Risk & Audit Specialist** career stayed flat at about 8% of ads (2027 projection 7.9%,
  range 6.4 to 9.4). Security is spreading into other jobs more than it is creating more security-titled jobs.
- It **cannot** discover a role it has never seen (such as forward deployed engineer): the 7 roles and 17 careers are
  fixed at training time.
- It **cannot** say which jobs pay more: the data has no salaries.
- It **cannot** foresee a shock. A forecast continues the past. The argument that AI raises security risk is
  reasonable, but the app cannot prove it, and should not show it as a prediction.

Options for new roles, cheapest first:

1. A yearly human review of fast-rising skill groups and of careers that no longer fit their ads.
2. Re-cluster each year and report new clusters for a person to name.
3. A second source with job titles and salaries for Malaysia. Check its licence first; scraping job sites usually
   breaks their terms.

## Security

| Threat | Control now |
|---|---|
| Harmful resume upload | Read in memory, size and type limits, never saved. **pypdf has a known high-severity flaw: upgrade it** |
| App changes data | Its database user can only read |
| Database reached from outside | No published port; internal network |
| Secrets in git | `.env` is ignored; `.env.example` holds no real value |
| Container takeover | Non-root, read-only file system, no Linux capabilities |
| Malicious model file | joblib files run code when loaded: load only your own |

Known gaps: the database container itself is not hardened beyond the image defaults, image tags are pinned by digest
but not rebuilt on a schedule, and there is no audit log because there are no users.

## Failure, recovery, operations

| Event | What happens |
|---|---|
| Database down at start | The app waits for the seed job, which waits for a healthy database |
| Database down later | The next uncached load shows an error; containers restart unless stopped |
| Seed fails | One transaction: the old data stays |
| Data lost | `docker compose down -v && docker compose up` rebuilds it from the files. No backup needed |

Logs: `docker compose logs`. Health: `docker compose ps`. Metrics, tracing and alerts are left out: there is one
local user and nobody on call.

Cost: nothing beyond this computer.

## Next steps

1. Upgrade the vulnerable dependencies and confirm results are unchanged.
2. Make the notebooks write the published figures.
3. Script the download and validation steps of the refresh.
4. UI changes (see [UI_REVIEW.md](UI_REVIEW.md)).
