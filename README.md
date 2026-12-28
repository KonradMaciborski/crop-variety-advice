# crop-variety-advice

Code and data of the article *Yield trade-offs and the cost of outdated data in a rule-based crop variety recommender*
(Konrad J. Maciborski, manuscript, 2026).

A farmer asks in plain words which variety to sow. A language model reads the question and words the answer. The varieties are
chosen by a program with fixed rules from the official list in force on the day of the question, and the program checks every name
and number in the text before the farmer sees it. For Poland and the United Kingdom it also states how much yield each requirement
costs. The choices, the stated costs and the age of the list are tested on the harvests that followed.

## Content
| Path | Content |
|---|---|
| `scripts/variety/system.py`, `choice.py`, `checker.py`, `plainwords.py`, `kb.py` | the system of the study: the whole path from question to answer, the rule of choice, the check of the text, its vocabulary, the knowledge base |
| `scripts/variety/revised.py` | the version revised after people had read its answers (Section 7.3). It was corrected once more after the verdicts in `wording.csv`, so it words some of these answers differently today |
| `scripts/variety/` | everything else; each script begins with a comment on what it does and how it is called |
| `data/study/kenya_questions.json`, `scripts/variety/study_poland.txt`, `study_uk.txt` | the 216 questions of the study; the right reading is in `kenya_gold.json` and marked in the two text files |
| `data/study/answers.jsonl`, `answers_extra.jsonl` | every answer of the models in the study, with the reading, the drafts, the errors found and the cost |
| `data/study/log_answers.jsonl` | the system on the questions about maize varieties in the log of a service in Kenya |
| `data/study/revised_*` | questions and answers of the test of the revised version |
| `data/study/wording.jsonl`, `scripts/variety/wording_poland.txt` | 24 more Polish questions and the answers whose wording was judged |
| `data/study/verdicts/` | verdicts of two people, see below |
| `data/study/outputs/` | what the scripts printed for the article: `NAME.txt` is the output of `NAME.py` |
| `data/study/frozen.json` | SHA-256 of questions, prompts, program and data, taken before the first call; `freeze.py` compares them |
| `data/pilot-variety/` | knowledge bases read from the lists, heights at which people live in Kenya, and earlier trials used by the tests of the program |
| `data/raw/coboru/` | the Polish lists and trial results |

In the comments, "by hand" means without the program.

### Verdicts
`yes` or `no` for each row. `question` counts from 0.

| File | Rows |
|---|---|
| `readings-1.csv` | Is the question read rightly? The first 100 questions of `kenya_questions.json`, read by the first version, judged by the author and by a farmer. The farmer had the questions also in Polish (`kenya_questions_pl.txt`) |
| `readings-2.csv` | the same for the revised version and the 100 questions of `revised_kenya_final.json`, judged by the author |
| `answers-1.csv` | Is there a false or misleading sentence? 50 Polish answers of the first version (`answers.jsonl`, design `system`, run 0), judged by the farmer, who did not know the model |
| `answers-2.csv` | the same for the 24 Polish answers of the revised version (`revised_new.jsonl`, model `gemma:none`) |
| `wording.csv` | 48 answers to 24 further Polish questions, each worded once by the model and once by the template of the program, as the author and the farmer saw them: is there a false or misleading sentence (`found_error`), and is the answer clear to a farmer (`clear`)? `wording_tables.py` counts them |

## What is not included
| Source | Reason | Where to get it |
|---|---|---|
| AHDB Recommended Lists | all rights reserved | `python scripts/variety/get_ahdb.py` downloads the workbooks from the publisher to `data/raw/ahdb/` |
| AHDB ratings of 14 August 2025 | the same | [notice of AHDB](https://ahdb.org.uk/news/large-falls-in-winter-wheat-yellow-rust-disease-resistance-confirmed-as-new-ratings-issued-early), save as `data/raw/ahdb/early_ratings/yellow_rust_2025-08-14.xlsx` |
| AHDB handbook 2026/27 | the same | only for `uk_regions.py`, whose result is stored; `data/raw/ahdb/RL_Handbook_2026_27.pdf` |
| KEPHIS National Crop Variety List | no licence stated | [2024](https://kephis.go.ke/sites/default/files/NATIONAL%20CROP%20VARIETY%20LIST%202024%20EDITION.pdf) as `data/raw/kenya/kephis2024.pdf`, [2025](https://www.kephis.go.ke/sites/default/files/2025-02/NATIONAL%20CROP%20VARIETY%20LIST-%202025%20EDITION.pdf) as `data/raw/kenya/kephis2025/kephis2025.pdf`; needed only by `kenya_2025.py` and `kenya_list.py` |
| Log of the service, `farmerchat-queries-large` | 1.2 GB | [Hugging Face](https://huggingface.co/datasets/DigiGreen/farmerchat-queries-large), revision 5003649, file `train-00000-of-00001.parquet`, save as `data/raw/farmerchat.parquet` (SHA-256 `4573189964582de58ca042b3e9febeaa0176599f4f1217604d897099a09466d7`) |
| Boundaries, population, heights, cropland | large | [geoBoundaries](https://www.geoboundaries.org), [WorldPop](https://data.worldpop.org/GIS/Population/Global_2000_2020_1km/2020/KEN/), [geodata](https://geodata.ucdavis.edu/geodata/); only to build the `kenya_wards*.json`, `kenya_fields.json` and `kenya_counties.json` again |

In the records of the agents, the rows of the AHDB list that a query returned are replaced by their number. The queries are complete.

## Replication
Python 3.11. On Windows set `PYTHONUTF8=1`.
```
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt   # on Windows: .venv\Scripts\python
```
Run everything from this folder with the interpreter of `.venv`. No step in this section calls a model or needs a key.

**With the files of this repository**
```
python scripts/variety/backtest.py          # Poland: choices of each September at the next harvest
python scripts/variety/fair.py              # against the recommended lists, with the same data and quality class
python scripts/variety/pl_lists.py
python scripts/variety/engine.py            # winter wheat, rye, triticale
python scripts/variety/rye_types.py
python scripts/variety/seed_lists.py        # certified seed as printed in the descriptive lists of 2021 to 2026, compared across editions
python scripts/variety/kenya_order.py
python scripts/variety/kenya_dev.py -       # readings of real questions
python scripts/variety/wording_tables.py    # verdicts on the two wordings
```
**With the AHDB lists.** Run `get_ahdb.py` first, then one of the other scripts alone; it reads the workbooks and stores them in
`data/pilot-variety/uk_lists.json`, which takes a few seconds. After that the scripts can run at the same time.
```
python scripts/variety/freeze.py            # "changed since: nothing" if the lists are those of the study
python scripts/variety/uk_age.py            # the choice at the next harvest, and the age of the list
python scripts/variety/uk_pairs.py
python scripts/variety/uk_price.py          # stated costs; also uk_error.py, uk_frontier.py, pl_error.py
python scripts/variety/uk_known.py          # the same with nothing but the data known at sowing; also pl_known.py
python scripts/variety/pl_seed.py           # Poland with the certified seed known at sowing, the varieties in use, and the table of the Polish questions
python scripts/variety/uk_ablation.py       # parts of the system; also uk_parts.py, uk_thresholds.py, uk_misread.py, uk_engine.py, uk_growers.py
python scripts/variety/uk_early.py          # needs the ratings of 14 August 2025
python scripts/variety/study_tables.py      # the designs compared
python scripts/variety/study_pairs.py       # also study_exact.py, study_flow.py, study_same.py, study_extra_tables.py, paired_tests.py
python scripts/variety/study_rules.py       # the three tests of altitude, the new ratings of August 2025, exact sets
python scripts/variety/revised_tables.py new   # or final
python scripts/variety/properties.py uk     # or poland, or kenya 0/7 to 6/7
python scripts/variety/checker_test.py      # planted errors; also with second or third
```
**With the log of the service**
```
python scripts/variety/kenya_flow.py        # also with fields
python scripts/variety/kenya_age.py
python scripts/variety/kenya_named.py
python scripts/variety/kenya_2025.py        # needs both KEPHIS lists
```
Compare the results with `data/study/outputs/`. `supplement.py` turns these outputs into the rows of the tables in the supplement.

### New answers of the models
These runs are paid. Put the keys `OPENAI_API_KEY`, `GEMINI_API_KEY` and `SHERLOCK_API_KEY` in a file named `.env`. Sherlock
(CloudFerro) is an OpenAI-compatible service that ran Gemma 4 31B, gpt-oss-120b, Mistral Small 4, Llama 3.3 70B and Bielik 11B. The
programs stop at the limits in `scripts/pilot_rain.py` and ask only what is missing, so move the stored answers aside to repeat a run.
```
python scripts/variety/study.py gemma:none system
python scripts/variety/study.py gemma,gptoss,mistral,llama,bielik memory,table,rag,agent
python scripts/variety/study_log.py run
python scripts/variety/revised_study.py gemma:none new
```
`gemma:none` is Gemma without long reasoning. `pilot_season.py` and `pilot_rain.py` only pass on `llm.py` and the limits; the scripts of
the study are frozen and load them under these names.

The answers in this repository were made for research. They are no advice for the present season.

## Licences
Code: MIT (`LICENSE`). Data: `LICENSE-DATA`.
