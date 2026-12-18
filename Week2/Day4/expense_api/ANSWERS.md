1. The form checks whether the data has the expected shape and valid
   amount. An absent employee is allowed data, but the business rule
   still marks that claim as INVALID for approval.

2. The database connection, repository SQL, schema and seed script would
   likely change. The model, approval service and API routes can stay
   the same if the repository keeps the same interface.

3. Placeholders send the id as a parameter rather than SQL code. This
   prevents SQL injection and lets the driver handle values safely.
