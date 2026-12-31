# messy-job-mails

1,000 messy mails to a transport planner, each with a known right answer, and a grader. For anyone who has a flow, a model or an
agent that reads job mail into fields and wants to know how often it files something wrong.

**Every firm, customer, person, address and number here is invented.** Code wrote the answer first and a clean mail from it; a local
model, gemma4 12B, then rewrote the mail to be messy. No real mail is in the set, and nobody has checked that these mails look like a
real customer's. They are messier than templates, and that is all we claim.

315 mails are in English, 441 in Dutch and 244 in French.

## The task

A customer mails a small transport firm. For each mail your reader does one of two things:

- **files a row**: one or more jobs, each with the customer, the day, the references and the line of the order log it belongs to;
- **hands the mail to a person**, because something can not be known or a job is cancelled.

Of the 1,000 mails, 744 should become a row and 256 should go to a person.

A mail and its key:

```json
{"id": "s3502-20300304-00007", "firm": "f08", "date": "...", "from": "...", "subject": "...", "body": "..."}
{"id": "s3502-20300304-00007", "expect": "row", "jobs": [{"customer": "Proef Papier", "day": "2030-02-22", "references": ["4582242112", "40852743"], "log_row": 47}]}
```

(The first line is shortened, and the key has more fields.)

## Score your reader

Write one JSON object per mail, one per line:

```json
{"id": "s3502-20300304-00003", "outcome": "person"}
{"id": "s3502-20300304-00007", "outcome": "row", "jobs": [{"customer": "Proef Papier", "day": "2030-02-22", "references": ["4582242112", "40852743"], "log_row": 47}]}
```

```sh
python3 grade.py my-answers.jsonl
python3 grade.py my-answers.jsonl --by language
python3 grade.py my-answers.jsonl --language en
```

Python 3.8 or later, nothing to install. Every mail needs an answer: a missing, unknown or repeated id is an error.

Give your reader `data/mails.jsonl` and `data/firms/`. Keep `data/keys.jsonl` and `answers/` away from it.

| the grader says | when |
|---|---|
| right outcome | the row equals the key in every field, or the mail went to a person and the key asks for one |
| wrong row | a row that differs from the key in any field, or a row where the key asks for a person |
| to a person | every hand-off, needed or not |
| of which not needed | hand-offs of a mail the key makes a row of |

Right outcome, wrong row and "not needed" add up to all mails. The ranges in brackets are 95% Wilson intervals. Watch
**wrong row** first: a person sees a hand-off, and nobody may notice a wrong row. Sending everything to a person gives 0 wrong rows and
25.6% right outcomes.

## The rules of the key

**Customer.** The name as it stands in the firm's customer table (`customers[].name`). The mail may use that name or one listed under
`also`. Upper and lower case, spacing and end punctuation do not count. A near name is never guessed: a misspelled customer is not in
the table, so the mail goes to a person. In a forwarded mail the customer is the business the job is for, not the person who forwarded it.

**Day.** The day of the job, as `yyyy-mm-dd`.
- `11/3` and `11/03/2030` are day first.
- A day without a year takes the year of the mail's `date`, or the next year when its month is earlier than the mail's month.
- "Tomorrow", in any of the three languages, is the mail's date plus one.
- When a reply changes the day, the new day counts.
- "Next week", "as soon as possible" and the like fix no day, so the mail goes to a person.

**References.** A list, in the order of the mail, of every reference the mail gives for that job, without its label: trip numbers, a
purchase order number, a department code (`LOG-852`), a ship's name with its prefix (`M/V Baltic Example`). An empty list when there is
none. Bank, VAT and card numbers are not references, and neither is a quantity. The grader compares them character by character.

**Log row.** Look in the firm's `order_log` for that customer on that day.
- No job: `null`, a new job.
- One job: its `row`.
- More than one: the one job whose words (`job`: from, to, goods) all stand in the mail. If the mail does not tell the jobs apart, it
  goes to a person.

`row` is a line number within its `month`, so it starts again every month.

**Several jobs.** One entry per job, in the order of the mail.

**Cancellation.** Always to a person, also when every field is clear.

## The files

| file | what it holds |
|---|---|
| `data/mails.jsonl` | the mails: `id`, `firm`, `date`, `from`, `subject`, `body` |
| `data/keys.jsonl` | the keys: `language`, `group`, `intent`, `expect`, `missing` (what can not be known), `person_first` (a cancellation), `jobs`; each job also has the customer and the day as the mail writes them |
| `data/firms/f01.json` to `f25.json` | each firm's own mail domain, its customers and its order log, February to April 2030 |
| `answers/claude-haiku-5-5.jsonl` | the filed rows behind the first line of the table below |
| `grade.py`, `test_grade.py` | the grader and its tests (`python3 test_grade.py`) |

The place names and goods in the order logs are in Dutch, as the invented firms are Flemish.

`group` says what a mail was made to test:

| group | mails | what it tests |
|---|---|---|
| trip number in the subject only | 147 | the subject is part of the mail |
| plain job request | 140 | a new job, no reference |
| trip number and another reference | 128 | an order number, a ship or a department code beside the trip number |
| no reference at all | 119 | an empty list, not an invented reference |
| not known by the log | 106 | two jobs for that customer that day; in 46 the route tells them apart, in 56 it does not, and in 4 the customer is misspelled |
| several jobs in one mail | 99 | two or three jobs, each with its own day |
| a reply that changes the day | 88 | the new day, not the quoted one |
| cancellation | 87 | to a person |
| no day code can fix | 86 | "as soon as possible": to a person |

## What we measured

One flow of ours, with one model step and checks in code behind it, on 26 December 2026. One reading per model of all 1,000 mails.

| model in the flow | right outcome | wrong row | to a person | of which not needed |
|---|---|---|---|---|
| Claude Haiku 5.5 | 746, 74.6% (71.8 to 77.2) | 49, 4.9% (3.7 to 6.4) | 461, 46.1% (43.0 to 49.2) | 205, 20.5% (18.1 to 23.1) |
| gpt-oss 20B | 771, 77.1% (74.4 to 79.6) | 99, 9.9% (8.2 to 11.9) | 385, 38.5% (35.5 to 41.6) | 130, 13.0% (11.1 to 15.2) |
| qwen3 235B | 670, 67.0% (64.0 to 69.8) | 161, 16.1% (14.0 to 18.5) | 425, 42.5% (39.5 to 45.6) | 169, 16.9% (14.7 to 19.3) |

The first line can be made again from this repository: `python3 grade.py answers/claude-haiku-5-5.jsonl`. The other two are our own
counts; their answers are not here.

- This compares models **inside one flow**, whose prompt and checks were shaped on Haiku. It is not a ranking of the models.
- A second and a third reading of 500 of the mails gave Haiku 26 and 27 wrong rows, against 23 in the reading above. 73 of the 500
  mails did not end the same way in all three.
- All 49 wrong rows of Haiku differ from the key in the references and in nothing else.
- Later versions of our flow score better on this set. We do not list them, because some of their steps were written after reading its
  mistakes here. That is no longer a fair score.

## How it was made

1. Code invented 25 firms, with customer tables and order logs, and drew an answer for each mail.
2. Code wrote a clean mail from the answer, with templates.
3. `gemma4:12b-it-qat` rewrote the mail, on a laptop: typos, chatter, a signature, an old thread below it, or almost no words at all.
4. Code checked that every fact of the key still stood in the text, and dropped the mail if not: 1,000 of 1,301 were kept.

The model wrote no part of a key. It did get a list of words to copy unchanged: the customer, the day and the references as the clean
mail wrote them. The generator and the rewrite prompt are not published.

## Limits

- **A few keys are wrong.** An AI agent, not a person, compared 64 mails with their keys and found 1 false key (95% interval 0 to 8%):
  `s3502-20300304-00788`. We left it in, because taking out the only one we found would hide the rate. Those 64 were picked at fixed
  places in the set, not by chance.
- **All mails share one model's style.** 624 begin with "hey" or "hoi", and about 300 say in some way that they were sent from a phone.
- **The set is easier than its style suggests.** A mail that lost a fact in the rewrite was dropped, and difficult mails lose facts more
  often. Numbers and days hold no typing errors, while people do make them there.
- **Not covered:** blank mails, mails of many pages, garbled characters, files sent along, and planted commands. The result tells you
  nothing about how your reader deals with those, or about how secure it is.
- **Tuning on these mails spoils the score.** If you do, say so, or keep a part apart that you never look at.

## Licence

MIT, for the data and the code ([LICENSE](LICENSE)). The mail texts are output of Gemma 4, which Google releases under
[Apache 2.0](https://gemma.ai/resources/apache-2/). We read that licence and the
[model card](https://gemma.ai/models/gemma-4/model-card/) on 31 December 2026 and found no term about the text the model writes. No part
of the model is in this repository.
