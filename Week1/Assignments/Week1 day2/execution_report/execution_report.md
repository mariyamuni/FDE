# Week 1 Day 2: FastAPI CSV homework - execution report

**Date:** 12 December 2026
**Environment:** Python 3.13.17, `.venv`, Windows, Swagger UI in Microsoft Edge

Both APIs were started from temporary copies of the code and sample CSVs, so
the committed data was not changed. Each scenario below was executed through
Swagger UI (`/docs`) using **Try it out**, and the screenshot shows the request
result. The new IDs shown were generated during this run.

## Summary

| Check | Result |
|---|---|
| Automated tests: `python -m pytest -v` | 31 passed, 2 subtests passed in 6.89s |
| Automated tests: `python -m unittest -v test_assignments` | Ran 3 tests in 6.203s OK |
| Activity 1 (enrollments), Swagger scenarios | 7 executed |
| Activity 2 (inventory), Swagger scenarios | 7 executed |

## Automated tests

![pytest output](screenshots/tests_pytest.png)

![unittest output](screenshots/tests_unittest.png)

## Activity 1: Course Enrollment API

| # | Scenario | Request | HTTP status |
|---|---|---|---:|
| 1 | List all enrollments | `GET /enrollments` | 200 |
| 2 | Create an enrollment | `POST /enrollments` | 201 |
| 3 | Reject a duplicate email | `POST /enrollments` | 409 |
| 4 | Unknown enrollment returns 404 | `GET /enrollments/{enrollment_id}` | 404 |
| 5 | Completing an enrollment without the full fee is rejected | `PATCH /enrollments/{enrollment_id}` | 422 |
| 6 | Partially update the new enrollment (cancel it) | `PATCH /enrollments/{enrollment_id}` | 200 |
| 7 | Delete the new enrollment | `DELETE /enrollments/{enrollment_id}` | 204 |

### 1. List all enrollments

`GET /enrollments` returned **200**.

![List all enrollments](screenshots/a1_01_list.png)

Response body:

```json
[
  {
    "enrollment_id": "101",
    "student_name": "Arun",
    "email": "arun@example.com",
    "course": "Python",
    "fee_paid": 12000,
    "status": "Active"
  },
  {
    "enrollment_id": "102",
    "student_name": "Meena",
    "email": "meena@example.com",
    "course": "Playwright",
    "fee_paid": 15000,
    "status": "Active"
  },
  {
    "enrollment_id": "103",
    "student_name": "Ravi",
    "email": "ravi@example.com",
    "course": "FastAPI",
    "fee_paid": 10000,
    "status": "Completed"
  }
]
```

### 2. Create an enrollment

`POST /enrollments` returned **201**.

![Create an enrollment](screenshots/a1_02_create.png)

Response body:

```json
{
  "enrollment_id": "37c02ccc-b557-4a2b-b7c0-aee3c6719392",
  "student_name": "Divya",
  "email": "divya@example.com",
  "course": "FastAPI",
  "fee_paid": 5000,
  "status": "Active"
}
```

### 3. Reject a duplicate email

`POST /enrollments` returned **409**.

![Reject a duplicate email](screenshots/a1_03_duplicate_email.png)

Response body:

```json
{
  "detail": "Email already exists"
}
```

### 4. Unknown enrollment returns 404

`GET /enrollments/{enrollment_id}` returned **404**.

![Unknown enrollment returns 404](screenshots/a1_04_not_found.png)

Response body:

```json
{
  "detail": "Enrollment not found"
}
```

### 5. Completing an enrollment without the full fee is rejected

`PATCH /enrollments/{enrollment_id}` returned **422**.

![Completing an enrollment without the full fee is rejected](screenshots/a1_05_patch_rejected.png)

Response body:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [],
      "msg": "Value error, Completed enrollments require the full course fee",
      "input": {
        "student_name": "Divya",
        "email": "divya@example.com",
        "course": "FastAPI",
        "fee_paid": 5000,
        "status": "Completed"
      },
      "url": "https://errors.pydantic.dev/2.14/v/value_error"
    }
  ]
}
```

### 6. Partially update the new enrollment (cancel it)

`PATCH /enrollments/{enrollment_id}` returned **200**.

![Partially update the new enrollment (cancel it)](screenshots/a1_06_patch.png)

Response body:

```json
{
  "enrollment_id": "37c02ccc-b557-4a2b-b7c0-aee3c6719392",
  "student_name": "Divya",
  "email": "divya@example.com",
  "course": "FastAPI",
  "fee_paid": 5000,
  "status": "Cancelled"
}
```

### 7. Delete the new enrollment

`DELETE /enrollments/{enrollment_id}` returned **204**.

![Delete the new enrollment](screenshots/a1_07_delete.png)

Response body:

```json
date: Fri,11 Dec 2026 22:49:32 GMT 
 server: uvicorn
```

## Activity 2: Inventory and Stock API

| # | Scenario | Request | HTTP status |
|---|---|---|---:|
| 1 | List all products | `GET /products` | 200 |
| 2 | Low-stock filter | `GET /products` | 200 |
| 3 | Create a product | `POST /products` | 201 |
| 4 | Sell 3 units | `POST /products/{product_id}/sell` | 200 |
| 5 | Selling more than the stock is rejected | `POST /products/{product_id}/sell` | 409 |
| 6 | Deleting a product that still has stock is rejected | `DELETE /products/{product_id}` | 409 |
| 7 | Unknown product returns 404 | `GET /products/{product_id}` | 404 |

### 1. List all products

`GET /products` returned **200**.

![List all products](screenshots/a2_01_list.png)

Response body:

```json
[
  {
    "product_id": "201",
    "product_name": "Keyboard",
    "category": "Accessories",
    "unit_price": 800,
    "quantity": 15,
    "reorder_level": 5
  },
  {
    "product_id": "202",
    "product_name": "Mouse",
    "category": "Accessories",
    "unit_price": 450,
    "quantity": 4,
    "reorder_level": 5
  },
  {
    "product_id": "203",
    "product_name": "Monitor",
    "category": "Displays",
    "unit_price": 9500,
    "quantity": 8,
    "reorder_level": 2
  }
]
```

### 2. Low-stock filter

`GET /products` returned **200**.

![Low-stock filter](screenshots/a2_02_low_stock.png)

Response body:

```json
[
  {
    "product_id": "202",
    "product_name": "Mouse",
    "category": "Accessories",
    "unit_price": 450,
    "quantity": 4,
    "reorder_level": 5
  }
]
```

### 3. Create a product

`POST /products` returned **201**.

![Create a product](screenshots/a2_03_create.png)

Response body:

```json
{
  "product_id": "80407a1f-12c2-44a5-9949-153743df73bd",
  "product_name": "Webcam",
  "category": "Accessories",
  "unit_price": 2200,
  "quantity": 10,
  "reorder_level": 3
}
```

### 4. Sell 3 units

`POST /products/{product_id}/sell` returned **200**.

![Sell 3 units](screenshots/a2_04_sell.png)

Response body:

```json
{
  "product_id": "80407a1f-12c2-44a5-9949-153743df73bd",
  "sold_quantity": 3,
  "remaining_quantity": 7,
  "total_amount": 6600
}
```

### 5. Selling more than the stock is rejected

`POST /products/{product_id}/sell` returned **409**.

![Selling more than the stock is rejected](screenshots/a2_05_oversell.png)

Response body:

```json
{
  "detail": "Insufficient stock"
}
```

### 6. Deleting a product that still has stock is rejected

`DELETE /products/{product_id}` returned **409**.

![Deleting a product that still has stock is rejected](screenshots/a2_06_delete_with_stock.png)

Response body:

```json
{
  "detail": "Product still has stock"
}
```

### 7. Unknown product returns 404

`GET /products/{product_id}` returned **404**.

![Unknown product returns 404](screenshots/a2_07_not_found.png)

Response body:

```json
{
  "detail": "Product not found"
}
```

