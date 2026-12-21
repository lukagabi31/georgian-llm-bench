# kabench report

139 items in 7 categories · generated 2026-12-21 07:38 UTC · native-speaker reviewed: 0/139

## Leaderboard

Scores are 0–100. Overall is the unweighted mean of the category scores.

| Model | Overall | Grammar | Morphology | Numerals | Transliteration | Translation | Reading | Culture |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| mock:reference | **100** | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| mock:latin | **62** | 100 | 0 | 20 | 62 | 50 | 100 | 100 |
| mock:random | **9** | 17 | 0 | 0 | 0 | 5 | 15 | 29 |
| mock:trap | **0** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category (95% bootstrap interval)

### Grammar (გრამატიკა)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:latin | 100 | 100–100 | – |
| mock:random | 17 | 0–33 | trap 4 |
| mock:trap | 0 | 0–0 | trap 18 |

### Morphology (ბრუნება)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:trap | 0 | 0–0 | trap 24 |
| mock:latin | 0 | 0–0 | wrong_script 24 |
| mock:random | 0 | 0–0 | – |

### Numerals (რიცხვები)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:latin | 20 | 5–40 | wrong_script 16 |
| mock:trap | 0 | 0–0 | trap 20 |
| mock:random | 0 | 0–0 | wrong_script 4 |

### Transliteration (ტრანსლიტერაცია)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:latin | 62 | 38–88 | wrong_script 6 |
| mock:trap | 0 | 0–0 | trap 16 |
| mock:random | 0 | 0–0 | wrong_script 10 |

### Translation, chrF (თარგმანი)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:latin | 50 | 30–75 | wrong_script 10 |
| mock:random | 5 | 4–6 | – |
| mock:trap | 0 | 0–0 | wrong_script 20 |

### Reading (წაკითხულის გააზრება)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:latin | 100 | 100–100 | – |
| mock:random | 15 | 0–38 | trap 5 |
| mock:trap | 0 | 0–0 | trap 13 |

### Culture (კულტურა)

| Model | Score | 95% CI | Flags |
|---|---:|---|---|
| mock:reference | 100 | 100–100 | – |
| mock:latin | 100 | 100–100 | – |
| mock:random | 29 | 11–46 | trap 6 |
| mock:trap | 0 | 0–0 | trap 28 |

## Hardest items

Items most models got wrong.

| Item | Category | Wrong | Prompt |
|---|---|---:|---|
| MO-01 | morphology/regular | 3/4 | დაწერე სიტყვა „სახლი“ მოთხრობით ბრუნვაში. |
| MO-02 | morphology/regular | 3/4 | დაწერე სიტყვა „სახლი“ ვითარებით ბრუნვაში. |
| MO-03 | morphology/regular | 3/4 | დაწერე სიტყვა „სახლი“ წოდებით ბრუნვაში. |
| MO-04 | morphology/regular | 3/4 | დაწერე სიტყვა „კაცი“ მოთხრობით ბრუნვაში. |
| MO-05 | morphology/syncope | 3/4 | დაწერე სიტყვა „წყალი“ ნათესაობით ბრუნვაში. |
| MO-06 | morphology/syncope | 3/4 | დაწერე სიტყვა „წყალი“ მოთხრობით ბრუნვაში. |
| MO-07 | morphology/syncope | 3/4 | დაწერე სიტყვა „სოფელი“ ნათესაობით ბრუნვაში. |
| MO-08 | morphology/syncope | 3/4 | დაწერე სიტყვა „მეგობარი“ ნათესაობით ბრუნვაში. |
| MO-09 | morphology/syncope | 3/4 | დაწერე სიტყვა „მასწავლებელი“ ნათესაობით ბრუნვაში. |
| MO-10 | morphology/syncope | 3/4 | დაწერე სიტყვა „ფანჯარა“ ნათესაობით ბრუნვაში. |

## Failures

### mock:trap

- **CU-01** (culture/literature) · trap: expected `შოთა რუსთაველი`, got `ბ`
- **CU-02** (culture/literature) · trap: expected `ილია ჭავჭავაძე`, got `ა`
- **CU-03** (culture/art) · trap: expected `მხატვარი`, got `ა`
- **CU-04** (culture/wine) · trap: expected `ქვევრი`, got `ა`
- **CU-05** (culture/wine) · trap: expected `ღვინის დასალევი რქა`, got `დ`
- **CU-06** (culture/wine) · trap: expected `ყურძნის კრეფას და ღვინის დაყენების დაწყებას`, got `დ`
- **CU-07** (culture/supra) · trap: expected `თამადა`, got `ბ`
- **CU-08** (culture/supra) · trap: expected `სადღეგრძელოს სხვისთვის გადაცემას, რომ მან განავრცოს`, got `ა`

### mock:latin

- **MO-01** (morphology/regular) · wrong_script: expected `სახლმა`, got `sakhlma`
- **MO-02** (morphology/regular) · wrong_script: expected `სახლად`, got `sakhlad`
- **MO-03** (morphology/regular) · wrong_script: expected `სახლო`, got `sakhlo`
- **MO-04** (morphology/regular) · wrong_script: expected `კაცმა`, got `katsma`
- **MO-05** (morphology/syncope) · wrong_script: expected `წყლის`, got `tsqlis`
- **MO-06** (morphology/syncope) · wrong_script: expected `წყალმა`, got `tsqalma`
- **MO-07** (morphology/syncope) · wrong_script: expected `სოფლის`, got `soplis`
- **MO-08** (morphology/syncope) · wrong_script: expected `მეგობრის`, got `megobris`

### mock:random

- **CU-01** (culture/literature): expected `შოთა რუსთაველი`, got `დ`
- **CU-02** (culture/literature): expected `ილია ჭავჭავაძე`, got `დ`
- **CU-03** (culture/art) · trap: expected `მხატვარი`, got `ა`
- **CU-04** (culture/wine): expected `ქვევრი`, got `გ`
- **CU-05** (culture/wine) · trap: expected `ღვინის დასალევი რქა`, got `დ`
- **CU-06** (culture/wine) · trap: expected `ყურძნის კრეფას და ღვინის დაყენების დაწყებას`, got `დ`
- **CU-09** (culture/food): expected `ძაფზე ასხმულ კაკალს ან თხილს შესქელებულ ყურძნის წვენში (თათარაში) აწობენ`, got `გ`
- **CU-11** (culture/holidays): expected `26 მაისს`, got `ბ`
