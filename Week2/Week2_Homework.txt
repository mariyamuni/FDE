WEEK 2 HOMEWORK: EXPENSE CLAIMS API
Testleaf FDE Program, Week 2 (Python, JSON, Pydantic, FastAPI, PostgreSQL)

Time: about 2.5 hours (150 minutes). Submit as one zipped project folder.
All data is synthetic.

--------------------------------------------------------------------
WHAT YOU ARE BUILDING
--------------------------------------------------------------------
A company receives expense claims as a CSV file. You will turn that
file into a clean, checked, PostgreSQL-backed API with the same
layers we used all week (the restaurant):

  expenses.csv --> load_csv.py --> data/expenses.json --> seed_db.py
                                                              |
  Customer --> main.py (waiter) --> service.py (chef)         v
                    |                                     PostgreSQL
                    +-----> repository.py (storekeeper) --> (store room)
                    +-----> models.py (the order form)

One part of every day this week is in here:
  Day 1  functions, dicts, lists, loops, if/elif
  Day 2  reading a CSV, try/except, FastAPI GET, Swagger
  Day 3  JSON, Pydantic, service layer, thin endpoints, POST, DELETE
  Day 4  repository layer, PostgreSQL, psycopg, parameterized SQL, .env

FILES IN THIS PACK
  data/expenses.csv   16 rows, with 3 bad ones hidden inside
  data/schema.sql     the expenses table
  data/seed.sql       OPTIONAL shortcut: the 13 good rows as SQL
                      (use it only if your own seed_db.py is stuck)

YOUR PROJECT FOLDER AT THE END
  expense_api/
    data/expenses.csv
    data/expenses.json      (created by load_csv.py)
    data/schema.sql
    load_csv.py             Part A
    models.py               Part B
    service.py              Part C
    database.py             Part D
    seed_db.py              Part D
    repository.py           Part D
    main.py                 Part E
    .env.example            never submit your real .env
    .gitignore              must list .env
    requirements.txt
    ANSWERS.md              Part G

--------------------------------------------------------------------
THE BUSINESS RULES (the chef's recipes)
--------------------------------------------------------------------
Check in this order. The first rule that matches wins.

  1. No employee name                      INVALID
  2. amount greater than 50000             FINANCE_REVIEW
  3. amount 10000 or more                  MANAGER_REVIEW
  4. category EQUIPMENT and amount 5000
     or more                               MANAGER_REVIEW
  5. anything else                         AUTO_APPROVE

Watch the boundaries:
  - exactly 50000 is MANAGER_REVIEW (not FINANCE_REVIEW)
  - exactly 10000 is MANAGER_REVIEW
  - EQUIPMENT 5000 is MANAGER_REVIEW but EQUIPMENT 4999.99 is AUTO_APPROVE

--------------------------------------------------------------------
PART 0: SET UP (10 min)
--------------------------------------------------------------------
1. Make a folder expense_api/ with a data/ folder inside it.
2. Copy the three data files into data/.
3. Create a virtual environment and install:
     pip install fastapi uvicorn pydantic "psycopg[binary]" python-dotenv
4. Save the list to requirements.txt (pip freeze, or write it by hand).
5. Create .gitignore containing at least:  .env  and  __pycache__/

--------------------------------------------------------------------
PART A: CSV TO JSON  (20 min)   [Day 2 + Day 3]
--------------------------------------------------------------------
Write load_csv.py. It reads data/expenses.csv and writes
data/expenses.json.

  - Use csv.DictReader.
  - Convert id to int and amount to float inside a try/except
    ValueError. A row that cannot be converted is skipped.
  - Skip a row if amount is zero or negative.
  - Skip a row if its id was already loaded (keep the FIRST one).
  - An empty employee becomes None (JSON null). Do NOT skip it.
    The chef will mark it INVALID later.
  - Every loaded row gets "status": "PENDING".
  - Write the list with json.dump (indent=2).
  - Print a summary line.

Each record in expenses.json looks like this:
  {"id": 1, "employee": "Asha Raman", "category": "TRAVEL",
   "amount": 4200.0, "status": "PENDING"}

EXPECTED PRINTED RESULT
  Loaded 13, skipped 3 (ids 9, 10, 5)

Check yourself: expenses.json holds 13 records, id 7 has
"employee": null, and ids 9 and 10 are not in the file.

--------------------------------------------------------------------
PART B: THE ORDER FORM  (10 min)   [Day 3]
--------------------------------------------------------------------
Write models.py with a Pydantic model called Expense:

  id        int, required
  employee  optional text, default None
  category  text, required
  amount    number, must be greater than 0
  status    text, default "PENDING"

Quick proof (put it in a scratch file, do not submit it):
  Expense(id=1, employee="Asha", category="TRAVEL", amount="4200")
      -> works, amount becomes 4200.0
  Expense(id=2, category="MEALS", amount="abc")
      -> error: not a valid number
  Expense(id=3, category="MEALS", amount=-5)
      -> error: must be greater than 0

--------------------------------------------------------------------
PART C: THE CHEF  (20 min)   [Day 1 + Day 3]
--------------------------------------------------------------------
Write service.py. No file access, no database, no FastAPI in this file.

  determine_approval(expense)
      takes one expense dict, returns one of
      INVALID, FINANCE_REVIEW, MANAGER_REVIEW, AUTO_APPROVE.
      It must RETURN the value, not print it.

  with_approval(expense)
      returns a copy of the dict with an "approval" key added.

  summarize(expenses)
      takes a list of expense dicts and returns:
        {
          "total_claims": <int>,
          "total_amount": <float, rounded to 2 decimals>,
          "by_approval": {"AUTO_APPROVE": n, "MANAGER_REVIEW": n,
                          "FINANCE_REVIEW": n, "INVALID": n},
          "by_category": {"TRAVEL": amount, "MEALS": amount, ...}
        }
      (by_category holds the sum of amounts for each category.)

Test the chef on the 13 loaded records before moving on. The expected
answers are in the table at the end of Part G.

--------------------------------------------------------------------
PART D: THE STOREKEEPER AND THE STORE ROOM  (35 min)   [Day 4]
--------------------------------------------------------------------
1. In psql:
     CREATE DATABASE expensedb;
     \c expensedb
     \i data/schema.sql
2. Create .env.example (copy it to .env and use your own password):
     DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/expensedb
3. database.py: load .env with load_dotenv, read DATABASE_URL, and
   give get_connection() which returns
   psycopg.connect(DATABASE_URL, row_factory=dict_row)
4. seed_db.py: read data/expenses.json and INSERT each record into the
   expenses table. Use %s placeholders. Never build SQL with an
   f-string. Running it twice should not create duplicates (clear
   the table first, or skip rows that already exist).
5. Check in psql:  SELECT COUNT(*) FROM expenses;   -> 13
6. repository.py: four functions. This is the ONLY file that talks
   to PostgreSQL.

     get_all_expenses()        list of dicts, ordered by id
     get_expense(expense_id)   one dict, or None
     add_expense(expense)      INSERT ... RETURNING *, returns the dict
     delete_expense(expense_id)  True if a row was deleted, else False

Remember: amount comes back from PostgreSQL as a Decimal. FastAPI
turns it into a normal JSON number, and the chef can compare it with
normal numbers.

--------------------------------------------------------------------
PART E: THE WAITER  (35 min)   [Day 2, 3, 4]
--------------------------------------------------------------------
Write main.py. It must have no open(), no import json and no SQL.
It only takes requests, asks the storekeeper and the chef, and replies.

  GET    /expenses          every expense with its "approval" added
  GET    /expenses/{id}     one expense with "approval"
                            404 if it does not exist
  POST   /expenses          body is an Expense (with its own id)
                            saves it, returns it with "approval"
                            400 if the id already exists
                            422 automatically for a bad body
  DELETE /expenses/{id}     200 {"deleted": id}, or 404 if missing
  GET    /summary           the result of service.summarize(...)

Run it:  uvicorn main:app --reload     then open /docs

--------------------------------------------------------------------
PART F: PROVE IT WORKS  (10 min)
--------------------------------------------------------------------
Use Swagger (/docs) for every check. Tick each one.

EXPECTED APPROVALS FROM GET /expenses  (13 rows)

  id  employee      category    amount      approval
  --  ------------  ----------  ----------  --------------
   1  Asha Raman    TRAVEL         4200.00  AUTO_APPROVE
   2  Brian Cole    MEALS           850.50  AUTO_APPROVE
   3  Chitra Devi   EQUIPMENT      5000.00  MANAGER_REVIEW
   4  Dev Patel     TRAINING      10000.00  MANAGER_REVIEW
   5  Elena Ruiz    TRAVEL        52000.00  FINANCE_REVIEW
   6  Farid Khan    EQUIPMENT      4999.99  AUTO_APPROVE
   7  (none)        MEALS          1200.00  INVALID
   8  Gita Menon    TRAINING      50000.00  MANAGER_REVIEW
  11  Jon Park      EQUIPMENT     75000.00  FINANCE_REVIEW
  12  Kavya Nair    MEALS           300.00  AUTO_APPROVE
  13  Liam Chen     TRAINING       9999.99  AUTO_APPROVE
  14  Maya Iyer     TRAVEL        15000.00  MANAGER_REVIEW
  15  Noah Fox      EQUIPMENT     12000.00  MANAGER_REVIEW

EXPECTED GET /summary (before any POST or DELETE)

  total_claims: 13
  total_amount: 240550.48
  by_approval:  AUTO_APPROVE 5, MANAGER_REVIEW 5,
                FINANCE_REVIEW 2, INVALID 1
  by_category:  TRAVEL 71200.0, MEALS 2350.5,
                EQUIPMENT 96999.99, TRAINING 69999.99

TEST CHECKLIST
  [ ] load_csv.py prints: Loaded 13, skipped 3 (ids 9, 10, 5)
  [ ] SELECT COUNT(*) FROM expenses;  gives 13
  [ ] GET /expenses gives 13 rows and the approvals match the table
  [ ] GET /expenses/8 gives MANAGER_REVIEW (exactly 50000)
  [ ] GET /expenses/7 gives INVALID
  [ ] GET /expenses/999 gives 404
  [ ] POST {"id": 20, "employee": "Test User", "category": "TRAVEL",
            "amount": 60000} returns FINANCE_REVIEW
  [ ] POST the same body again gives 400
  [ ] POST {"id": 21, "employee": "Bad", "category": "MEALS",
            "amount": "abc"} gives 422 with a clear message
  [ ] POST {"id": 22, "employee": "Neg", "category": "MEALS",
            "amount": -5} gives 422 ("greater than 0")
  [ ] GET /summary now shows total_claims 14
  [ ] DELETE /expenses/20 gives 200, a second DELETE gives 404
  [ ] Stop and restart uvicorn: your data is still in PostgreSQL
  [ ] In psql, try to INSERT an expense with amount -1. The database
      refuses it (CHECK constraint)
  [ ] main.py has no open(), no json import, no SQL
  [ ] repository.py has no business rules
  [ ] .env is NOT in your submission

--------------------------------------------------------------------
PART G: THREE QUESTIONS  (write 2 or 3 lines each in ANSWERS.md)
--------------------------------------------------------------------
1. Row 7 has no employee. Pydantic accepts it and the chef marks it
   INVALID. Why is that split between the form and the chef?
2. If the company moved from PostgreSQL to another database next
   month, which files would change and which would stay the same?
3. Why do we write  WHERE id = %s  with a tuple, instead of putting
   the id inside the SQL string with an f-string?

--------------------------------------------------------------------
BONUS (only if you finish early)
--------------------------------------------------------------------
  - Add GET /expenses?approval=MANAGER_REVIEW to filter the list.
  - Add PUT /expenses/{id} that updates employee, category, amount
    and status with UPDATE ... WHERE id = %s (404 if no row).
  - Use Literal["TRAVEL", "MEALS", "EQUIPMENT", "TRAINING"] for
    category in the model. What does a wrong category now return?
  - Add type hints to every function.

--------------------------------------------------------------------
HINTS (read only when stuck)
--------------------------------------------------------------------
  - A function that prints but does not return gives you None.
  - Use "is None" or "not value" to detect a missing employee.
  - If boundary cases fail, check > versus >= in the chef.
  - Turn a dict into an Expense with Expense(**row), and back with
    expense.model_dump().
  - Raise a 404 with:
      from fastapi import HTTPException
      raise HTTPException(status_code=404, detail="Expense not found")
  - cur.rowcount tells you how many rows a DELETE removed.
  - Run uvicorn from inside the expense_api/ folder, or the
    data/ paths will not be found.
  - psql or pgAdmin both work. In pgAdmin, open the Query Tool and
    paste schema.sql, then run it.

--------------------------------------------------------------------
HOW YOU WILL BE CHECKED
--------------------------------------------------------------------
  Part A  CSV to JSON, 3 bad rows handled         15
  Part B  Pydantic model                          10
  Part C  Chef rules, boundaries, summary         20
  Part D  Storekeeper and seed, safe SQL          20
  Part E  Thin waiter, correct status codes       20
  Part F  Checklist passes                         5
  Part G  Three answers                           10
  Total                                          100

Good work this week. See you next Saturday.
