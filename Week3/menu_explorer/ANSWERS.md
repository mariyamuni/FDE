# Answers

1. The public API uses `null` to mean that no recipes matched, rather than returning an empty array. I turn that value into `[]`, so the page can render the normal “No meals found” state instead of trying to map over `null`.

2. `ApiMeal` describes the raw names and optional slots returned by TheMealDB, while `Meal` is the smaller, cleaned-up shape used by the page. Keeping both means the UI does not need to understand the API’s numbered ingredient fields.

3. The browser treats the page and the FastAPI server on port 8000 as different origins, so the browser blocks the menu calls unless the API explicitly allows the page’s origin. The `CORSMiddleware` setup near the top of `backend/main.py` lists the local server origins and allows the required methods and headers.

4. Event delegation means putting one click listener on the results container and checking which button inside it was clicked. That lets the same handler work for every card, including cards rendered later, without adding separate listeners to each Save and Details button.

5. The category endpoint returns only each recipe’s id, name, and thumbnail, so category cards use the selected category and leave the area and ingredient fields empty. Details are fetched only if the user opens one of those cards; this avoids making a separate lookup request for every result that may never be opened.

6. In the browser, I caught the success message disappearing right after Save because refreshing the menu replaced it. I fixed it by refreshing the saved list first and then setting the confirmation message, and checked that the duplicate message still appears on a second click.
