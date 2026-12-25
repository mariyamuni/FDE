import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { toMeal } from "../dist/meal.js";

test("toMeal keeps clean ingredients and skips blank sample slots", async () => {
  const source = await readFile(new URL("../data/sample_search_response.json", import.meta.url), "utf8");
  const response = JSON.parse(source);
  const meal = toMeal(response.meals[0]);

  assert.equal(meal.ingredients.length, 3);
  assert.deepEqual(meal.ingredients, ["1kg Beef", "300g Plain Flour", "2 cloves Garlic"]);
});
