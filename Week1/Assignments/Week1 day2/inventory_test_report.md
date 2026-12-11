# Inventory API sample execution report

**Date:** 12 December 2026  
**Result:** All scenarios below passed.

The API was run against a temporary copy of the sample CSV. The live inventory
was not changed; the generated Webcam ID below existed only during this test.

## Starting data

| ID | Product | Category | Unit price | Quantity | Reorder level |
|---|---|---|---:|---:|---:|
| 201 | Keyboard | Accessories | 800 | 15 | 5 |
| 202 | Mouse | Accessories | 450 | 4 | 5 |
| 203 | Monitor | Displays | 9500 | 8 | 2 |

`GET /products` returned all three records with HTTP 200.
`GET /products?low_stock=true` returned Mouse (4 units, reorder level 5).

## Sample product

The following request was sent to `POST /products`:

```json
{
  "product_name": "Webcam",
  "category": "Accessories",
  "unit_price": 2200,
  "quantity": 10,
  "reorder_level": 3
}
```

The API returned HTTP 201 and generated ID
`94682aad-8e60-4745-bd38-aa8195899a29`.

## Execution results

| Scenario | HTTP status | Observed result |
|---|---:|---|
| Create duplicate `WEBCAM` | 409 | Product name already exists |
| Create a product with quantity -1 | 422 | Quantity must be at least 0 |
| Sell 3 Webcams | 200 | 7 remaining; total amount 6600 |
| Sell 8 when only 7 remain | 409 | Insufficient stock; CSV unchanged |
| Restock 10 | 200 | Quantity increased from 7 to 17 |
| PUT replacement product | 200 | Webcam HD, Cameras, price 2500, quantity 2, reorder level 1 |
| PATCH price to 2400 | 200 | Price changed; other fields stayed the same |
| Delete while 2 units remain | 409 | Product still has stock |
| Restart server and retrieve product | 200 | Updated price and quantity persisted |
| PATCH quantity to 0 | 200 | Quantity became 0 |
| Delete product with zero stock | 204 | Product deleted |
| Retrieve deleted product | 404 | Product not found |

After deletion, the temporary CSV still contained its header and the three
starting records.
