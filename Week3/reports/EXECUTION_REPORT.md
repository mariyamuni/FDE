# Week 3 Menu Explorer — Execution Report

**Date:** 2026-12-26  
**Project:** `Week3/menu_explorer`

## Build and sample test

| Check | Result | Notes |
| --- | --- | --- |
| `npm run build` | Passed | TypeScript compiled in strict mode with no errors. |
| `npm test` | Passed | The sample-conversion test confirmed exactly three non-empty ingredients; whitespace and `null` slots were skipped. |
| Explicit `any` in `src/` | None found | Search of TypeScript source returned no matches. |

## Backend checks

The FastAPI endpoints were exercised locally:

| Request | Result |
| --- | --- |
| `GET /menu` | `200 OK` |
| `POST /menu` | `201 Created` |
| Duplicate `POST /menu` | `409 Conflict` |
| `DELETE /menu/{id}` for an existing item | `200 OK` |
| `DELETE /menu/{id}` for a missing item | `404 Not Found` |
| CORS preflight from `http://localhost:8080` | `200 OK`, origin allowed |

The current backend stores menu items in memory. They survive a browser refresh while the backend remains running, but a backend restart clears them.

## Browser checks

- The category dropdown populated from TheMealDB.
- Searching `chicken` returned recipes; searching `zzzz` showed “No meals found.”
- An empty search showed an input prompt without sending a request.
- Category filtering returned results, and Details loaded recipe ingredients and instructions.
- Save displayed a success message for `201`; repeating the save displayed the duplicate message for `409`.
- Saved menu items appeared again after refreshing the page.
- Simulated recipe API and menu server network failures showed readable messages.
- The page was checked at phone width with no horizontal overflow.
- Screenshot with a recipe result: `Week3/menu_explorer/menu-explorer-submit.png`.

## Live servers

Both local servers were started and responded successfully:

- Web page: `http://localhost:8080` — `200 OK`
- Menu API: `http://127.0.0.1:8000/menu` — `200 OK` (empty menu after backend startup)
- API documentation: `http://127.0.0.1:8000/docs`

## Issue found and fixed

During browser testing, the successful-save message was overwritten by the saved-menu refresh status. The refresh now completes before the success message is shown; subsequent checks confirmed both the success and duplicate messages.
