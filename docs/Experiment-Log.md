# Experiment log

[Run the consolidated notebook](../notebooks/credit_review.ipynb) · [Replication guide](../RESEARCH.md)

Study numbers identify the order of the original experiments. Each group links to its methods and saved observations. The working notebooks are archived separately. Replaying a prediction file checks scoring, while a fresh model run also tests inference.

## Business context, extraction and review actions

[Methods and findings](14-Live-LLM.md) · [Evidence](../reports/fresh-Auto-extended.json)

### Study 00

**Portfolio** · Does the choice of sector hold up when the comparison period changes?

### Study 01

**Evidence and EDA** · What blocks a calculation or a rate projection?

### Study 02

**Extraction** · What happens when we remove identity and date checks?

### Study 03

**Optimization and release** · How do schema errors, regressions, response times and abstentions affect release?

### Study 04

**Live extraction** · Can the original E5 result transfer to the app? How much does a retry cost?

## Public filings

[Methods and findings](15-Document-Intelligence.md) · [Evidence](../reports/filings)

### Study 05

**PDF EDA** · Which pages have a usable text layer and multiple lenders?

### Study 06

**Retrieval** · Do layout and scope checks improve lender assignment?

### Study 07

**Prompt experiment** · Do E5 and E6 read the selected phrases correctly?

### Study 08

**Citations** · Can each claim be traced to a highlighted line?

### Study 09

**Indonesian prompt** · Can a glossary reduce direction errors?

## Search, reranking and OCR

[Methods and findings](16-Hybrid-Retrieval.md) · [Evidence](../reports/hybrid)

### Study 10

**Corpus EDA** · Where does native PDF extraction fall short?

### Study 11

**Dense index** · How expensive is multilingual indexing?

### Study 12

**Lightweight OCR** · Which resolution preserves short targets?

### Study 13

**Retrieval benchmark** · Does reranking improve page selection?

### Study 14

**Local readers** · Can Qwen and SmolLM2 read the same evidence?

### Study 15

**Sparse PDF pages** · How much text does OCR recover?

### Study 16

**Source checks** · Do phrase matches eliminate errors?

### Study 17

**Phrase selection** · Can a shorter output improve numeric fidelity?

## Borrower and lender identification

[Methods and findings](17-Entity-Checks.md) · [Evidence](../reports/scope)

### Study 18

**Borrower scope** · What happens when entities share a threshold?

### Study 19

**Entity EDA** · Can a short passage retain the borrower heading?

### Study 20

**Development run** · Does checking entity and lender improve the original result?

### Study 21

**OCR inputs** · How do we isolate the image layer?

### Study 22

**OCR reader** · Can OCR feed Qwen without embedded text?

### Study 23

**First holdout** · Where does the first reader fail on eight new issuers?

### Study 24

**Failure audit** · Which errors survive verification?

### Study 25

**Scope first** · What happens when we filter scope before the LLM?

### Study 26

**OCR repeat** · Does the revised path need native corroboration?

### Study 27

**Second holdout** · Does the revision generalize to seven more issuers?

### Study 28

**Release audit** · Which requests were recovered or lost?

### Study 29

**Facility check** · Can a syndicated loan be mistaken for a bilateral facility?

## Page layout and facility boundaries

[Methods and findings](18-Layout-Review.md) · [Evidence](../reports/layout)

### Study 30

**Layout EDA** · How dense are the candidate pages?

### Study 31

**Table structure** · Which dates and limits belong to one row?

### Study 32

**Layout development** · Can a lender carry over to the next page?

### Study 33

**Unseen filings** · What did the frozen reader miss?

### Study 34

**Layout repairs** · Which merged banks and subsidiary headings changed outcomes?

### Study 35

**Additional issuer** · Does a new creditor schedule transfer?

### Study 36

**Collateral columns** · Can we separate collateral and ratios?

### Study 37

**Agreement identity** · Can we distinguish two agreements of one borrower?

## Statement structure

[Methods and findings](19-Advanced-Document-Intelligence.md) · [Evidence](../reports/advanced)

### Study 38

**Statement EDA** · Which scans contain a damaged hidden text layer?

### Study 39

**Visual structure** · Can a vision model identify useful columns?

### Study 40

**Line cleanup** · How do table rules affect OCR?

### Study 41

**Development ablation** · What does each component add?

### Study 42

**Facility selection** · Which loan applies to a numbered heading?

### Study 43

**Blind statement test** · How often do both amounts match?

### Study 44

**Blind credit notes** · Does the new reader improve on the existing Qwen pipeline?

### Study 45

**Release audit** · Where should we hold a proposal?

### Study 46

**Scan repair** · Can cell-level OCR recover totals?

### Study 47

**Crop comparison** · Do narrower boundaries help?

### Study 48

**Ink bands** · Can we isolate the printed numbers?

### Study 49

**Fresh transfer** · How well does the frozen repair generalize?

## Scans and numerical accuracy

[Methods and findings](20-Scan-Robustness.md) · [Evidence](../reports/scan)

### Study 50

**Scan EDA** · Are original scanned pages usable as a numeric benchmark?

### Study 51

**Pixel VLM** · Can a local VLM copy the digits from images alone?

### Study 52

**OCR preprocessing** · Which reader benefits from trimming rules and whitespace?

### Study 53

**Financial amounts** · When should the app withhold an entire pair?

### Study 54

**Municipality holdout** · What transferred to the three unseen issuers?

### Study 55

**Crop robustness** · How sensitive are the readers to row shifts and when can we skip the VLM?

### Study 56

**Financial cross-check** · Do signed components reconcile to both printed totals?

## Full-report discovery

[Methods and findings](21-Automated-Statements.md) · [Evidence](../reports/auto)

### Study 57

**Full reports** · Which pages mention the balance sheet and why does the first OCR route overfire?

### Study 58

**Retrieval** · Can the model find complete statement page groups?

### Study 59

**Two periods** · How do column positions and subtotal boundaries affect amounts?

### Study 60

**Locked evaluation** · What did the first run return on six unseen issuers?

### Study 61

**Exceptions** · How should the reader treat wrapped labels, inconsistent dates and missing scope?

### Study 62

**Transfer** · Does the revision work on four further issuers?

### Study 63

**Ablation** · Does a semantic margin change the selected page groups?

## Financial analysis

[Methods and findings](22-Financial-Credit-Engine.md) · [Evidence](../reports/finance)

### Study 64

**Financial EDA** · Which filing structures confuse page selection?

### Study 65

**Signed values** · Can wrapped rows preserve signs and both years?

### Study 66

**Header validation** · Which date and scale checks reject false matches?

### Study 67

**Metrics and Qwen** · Does explicit ranking improve memo priorities?

### Study 68

**First blind test** · How many paired fields survive five new issuers?

### Study 69

**Error analysis** · Which conflicts can be resolved safely?

### Study 70

**Transfer test** · Does the repair generalize to three fresh companies?

### Study 71

**Stress controls** · How do missing data and invalid exposures affect the result?

### Study 72

**Release replay** · Do release checks preserve all 12 historical examples?

## Debt and repayment capacity

[Methods and findings](23-Debt-and-Repayment.md) · [Evidence](../reports/debt)

### Study 73

**Debt discovery** · Which pages mention debt and liquidity?

### Study 74

**Maturity retrieval** · Does MiniLM help find the right maturity table?

### Study 75

**Debt rows** · Can section context recover wrapped liabilities?

### Study 76

**Repayment sensitivity** · How do cash interest and interest expense differ?

### Study 77

**First debt blind** · What survives a five-issuer holdout?

### Study 78

**Debt error analysis** · Which header and unit rules failed?

### Study 79

**Debt transfer** · How well do those repairs transfer?

### Study 80

**Calendar and split buckets** · How should calendar outflows and monthly buckets be read?

### Study 81

**Final debt blind** · What happens on three further reports?

### Study 82

**Scan triage** · What can OCR recover for manual inspection?

### Study 83

**Release debt replay** · Which repairs survive a full replay?

### Study 84

**Total column regression** · Does narrative text look like a total?

### Study 85

**Debt reconciliation** · Do note carrying values reconcile to repricing balances?

## Analyst workflow

[Methods and findings](24-Integrated-Review.md) · [Evidence](../reports/workflow)

### Study 86

**Integrated feasibility** · Which evidence can two readers share from the same public filing?

## Issuer transfer and reliability

[Methods and findings](25-Reliability.md) · [Evidence](../reports/reliability)

### Study 87

**Reliability EDA** · How do reporting layouts change across issuers?

### Study 88

**Frozen debt baseline** · Which printed lines were missed?

### Study 89

**Section experiment** · Can heading context recover a missing amount?

### Study 90

**Blind predictions** · What did the first frozen parser return?

### Study 91

**Blind results** · Which issuer layouts failed?

### Study 92

**Repair replay** · What changed on the inspected cases?

### Study 93

**Transfer predictions** · Can the repair generalize?

### Study 94

**Transfer results** · What happened before further changes?

### Study 95

**Maturity retrieval** · How do the two ranking methods order identical candidates?

### Study 96

**Ranking results** · Should MiniLM be the default?

### Study 97

**Nested headings** · How should the WTON header be interpreted?

### Study 98

**Historical safety** · Did the new parser preserve historical figures?

### Study 99

**Safety predictions** · What happened on five additional files?

### Study 100

**Safety results** · Did the challenger degrade accuracy?

### Study 101

**Release gate** · What is the final regression result?

### Study 102

**Issuer sensitivity** · Is the measured gain concentrated in one issuer?
