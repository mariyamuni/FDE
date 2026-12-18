# Week 2 Homework Report: Expense Claims API

## Overview

Two standalone versions of the expense claims API were created:

- [Day 3 project](Day3/expense_api/README.md): stores expenses in JSON.
- [Day 4 project](Day4/expense_api/README.md): stores expenses in PostgreSQL.

Both versions load the supplied CSV, validate expense data with Pydantic,
apply approval rules in a service layer, and provide FastAPI endpoints.
The Day 4 project also includes a database schema, a parameterized
repository, an idempotent seed script, and [answers to the homework
questions](Day4/expense_api/ANSWERS.md).

## Day 3: JSON version

The CSV loader produced the following result:

```text
Loaded 13, skipped 3 (ids 9, 10, 5)
```

The JSON repository supports listing, retrieving, adding, and deleting
expenses. POST and DELETE changes are saved in the JSON file. Running the
loader again resets the file to the CSV data.

## Day 4: PostgreSQL version

The PostgreSQL version uses the same approval rules and API endpoints,
with database access through the repository. The seed script skips IDs
already present, so running it again does not insert duplicates.

The schema includes a positive-amount check. A `.env.example` file is
provided for connection configuration, and `.env` is ignored by Git.

## Verification results

The following command was run from the repository root:

```powershell
python -m unittest -v Week2.test_expense_projects
```

Result: **2 tests passed**. The API tests covered both versions using
direct ASGI requests. Day 3 used a temporary JSON file; Day 4 used a
fake database connection, not a live PostgreSQL database.

| Check | Result |
| --- | --- |
| CSV conversion for each project | 13 loaded; 3 skipped |
| Expense list and approval values | Passed for all 13 records |
| Missing employee and 50,000 boundary | Passed |
| Missing expense and duplicate ID | Returned 404 and 400 respectively |
| Invalid and negative amounts | Returned 422 |
| Create, summary update, and delete | Passed |
| Repeated Day 4 seed | 13 inserts, then 13 skipped, using fake database |
| Python syntax compilation | Passed |

The initial summary matched the expected results:

| Measure | Result |
| --- | ---: |
| Total claims | 13 |
| Total amount | 240550.48 |
| Auto approve | 5 |
| Manager review | 5 |
| Finance review | 2 |
| Invalid | 1 |
| Travel | 71200.00 |
| Meals | 2350.50 |
| Equipment | 96999.99 |
| Training | 69999.99 |

## Outstanding live checks

PostgreSQL was running locally, but the connection required a password.
Consequently, the live database seed, SQL count and CHECK constraint,
Swagger checklist, and persistence across server restarts were **not
verified**. Follow the [Day 4 setup instructions](Day4/expense_api/README.md)
with your own credentials to complete those checks. Do not include the
real `.env` file in the submission.
