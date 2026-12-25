# Week 3 Assignment 2 - Invoice Manager Execution Report

## Environment

- Frontend: `http://localhost:8082`
- API: `http://127.0.0.1:8001`
- API documentation: `http://127.0.0.1:8001/docs`
- Build: `npm run build`

## Evidence

### Invoice list

The page loads three invoices and displays the invoice ID, customer, status, and amount.

![Invoice list](./invoice/01-invoice-list.png)

### Invoice details

Selecting an invoice opens its details. The Invoice ID field is read-only, while the customer, amount, dates, status, and description fields are editable.

![Invoice details](./invoice/02-invoice-details.png)

### Save validation

The Save changes button is disabled initially and becomes enabled only after editable data changes.

- Unchanged invoice: Save changes remained disabled.
- Edited invoice: Save changes became enabled.
- PUT request: returned "Invoice saved."
- Updated invoice list: Avery Chen Updated appeared in the list with Pending status.

![Invoice saved](./invoice/03-invoice-saved.png)

### Delete

Deleting invoice 1003 displayed a confirmation and removed it from the list. The browser verification ended with 2 remaining invoices.

![Invoice deleted](./invoice/04-invoice-deleted.png)

## API verification

| Operation | Endpoint | Result |
|---|---|---|
| GET one invoice | `GET /invoices/{invoice_id}` | Returned invoice details |
| Update invoice | `PUT /invoices/{invoice_id}` | Updated and returned the invoice |
| Delete invoice | `DELETE /invoices/{invoice_id}` | Deleted the requested invoice |
| GET invoice list | `GET /invoices` | Returned the remaining invoices |

## Build and quality checks

- TypeScript strict build: passed
- Python syntax compilation: passed
- Frontend mechanical detector: passed with no findings
- Browser GET/PUT/DELETE behavior: passed
