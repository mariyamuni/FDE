import { toMeal, type ApiMeal, type Meal } from "./meal.js";

interface MealsResponse {
  meals: ApiMeal[] | null;
}

interface Category {
  strCategory: string;
}

interface CategoriesResponse {
  meals: Category[] | null;
}

interface FilterMeal {
  idMeal: string;
  strMeal: string;
  strMealThumb: string;
}

interface FilterResponse {
  meals: FilterMeal[] | null;
}

interface SavedMeal {
  id: number;
  meal_id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  ingredients: string[];
}

const MEAL_API = "https://www.themealdb.com/api/json/v1/1";
const MENU_API = "http://127.0.0.1:8000";

const searchForm = document.querySelector<HTMLFormElement>("#search-form");
const searchInput = document.querySelector<HTMLInputElement>("#search-input");
const categorySelect = document.querySelector<HTMLSelectElement>("#category-select");
const resultsElement = document.querySelector<HTMLDivElement>("#results");
const statusElement = document.querySelector<HTMLParagraphElement>("#status");
const savedMenuElement = document.querySelector<HTMLUListElement>("#saved-menu");
const menuStatusElement = document.querySelector<HTMLParagraphElement>("#menu-status");
const detailsDialog = document.querySelector<HTMLDialogElement>("#details-dialog");
const detailsTitle = document.querySelector<HTMLHeadingElement>("#details-title");
const detailsContent = document.querySelector<HTMLDivElement>("#details-content");
const closeDialogButton = document.querySelector<HTMLButtonElement>("#close-dialog");

if (
  !searchForm ||
  !searchInput ||
  !categorySelect ||
  !resultsElement ||
  !statusElement ||
  !savedMenuElement ||
  !menuStatusElement ||
  !detailsDialog ||
  !detailsTitle ||
  !detailsContent ||
  !closeDialogButton
) {
  throw new Error("The page is missing a required Menu Explorer element.");
}

const form = searchForm;
const input = searchInput;
const categories = categorySelect;
const results = resultsElement;
const statusLine = statusElement;
const savedMenu = savedMenuElement;
const menuStatus = menuStatusElement;
const dialog = detailsDialog;
const dialogTitle = detailsTitle;
const dialogContent = detailsContent;
const closeDialog = closeDialogButton;

const mealById = new Map<string, Meal>();

function setStatus(message: string): void {
  statusLine.textContent = message;
}

async function searchMeals(term: string): Promise<Meal[]> {
  const response = await fetch(`${MEAL_API}/search.php?s=${encodeURIComponent(term)}`);
  if (!response.ok) {
    throw new Error(`Recipe search failed (HTTP ${response.status}).`);
  }
  const data: MealsResponse = await response.json() as MealsResponse;
  return data.meals?.map(toMeal) ?? [];
}

async function loadCategories(): Promise<void> {
  try {
    const response = await fetch(`${MEAL_API}/list.php?c=list`);
    if (!response.ok) {
      throw new Error(`Category request failed (HTTP ${response.status}).`);
    }
    const data: CategoriesResponse = await response.json() as CategoriesResponse;
    for (const category of data.meals ?? []) {
      const option = document.createElement("option");
      option.value = category.strCategory;
      option.textContent = category.strCategory;
      categories.append(option);
    }
  } catch (error) {
    setStatus(`Could not load categories: ${errorMessage(error)}`);
  }
}

async function mealsByCategory(category: string): Promise<Meal[]> {
  const response = await fetch(`${MEAL_API}/filter.php?c=${encodeURIComponent(category)}`);
  if (!response.ok) {
    throw new Error(`Category search failed (HTTP ${response.status}).`);
  }
  const data: FilterResponse = await response.json() as FilterResponse;
  return (data.meals ?? []).map((raw) => ({
    id: raw.idMeal,
    name: raw.strMeal,
    category,
    area: "",
    thumbnail: raw.strMealThumb,
    instructions: "",
    ingredients: [],
  }));
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}

function renderMeals(meals: Meal[]): void {
  results.replaceChildren();
  mealById.clear();

  for (const meal of meals) {
    mealById.set(meal.id, meal);
    const card = document.createElement("article");
    card.className = "meal-card";

    const image = document.createElement("img");
    image.src = meal.thumbnail;
    image.alt = `Photo of ${meal.name}`;
    image.loading = "lazy";

    const content = document.createElement("div");
    content.className = "meal-card-content";
    const title = document.createElement("h3");
    title.textContent = meal.name;
    const meta = document.createElement("p");
    meta.className = "meal-meta";
    meta.textContent = [meal.category, meal.area].filter((value) => value.length > 0).join(" · ") || "Recipe";

    const actions = document.createElement("div");
    actions.className = "meal-actions";
    actions.append(
      createActionButton("save", meal.id, "Save", "button button-primary"),
      createActionButton("details", meal.id, "Details", "button button-secondary"),
    );
    content.append(title, meta, actions);
    card.append(image, content);
    results.append(card);
  }
}

function createActionButton(action: string, mealId: string, label: string, className: string): HTMLButtonElement {
  const button = document.createElement("button");
  button.type = "button";
  button.className = className;
  button.dataset.action = action;
  button.dataset.mealId = mealId;
  button.textContent = label;
  return button;
}

async function runSearch(term: string): Promise<void> {
  setStatus("Loading recipes…");
  results.replaceChildren();
  try {
    const meals = await searchMeals(term);
    renderMeals(meals);
    setStatus(meals.length > 0 ? `${meals.length} recipe${meals.length === 1 ? "" : "s"} found.` : "No meals found.");
  } catch (error) {
    setStatus(`Could not search recipes: ${errorMessage(error)}`);
  }
}

async function runCategorySearch(category: string): Promise<void> {
  setStatus("Loading recipes…");
  results.replaceChildren();
  try {
    const meals = await mealsByCategory(category);
    renderMeals(meals);
    setStatus(meals.length > 0 ? `${meals.length} recipe${meals.length === 1 ? "" : "s"} found.` : "No meals found.");
  } catch (error) {
    setStatus(`Could not load recipes: ${errorMessage(error)}`);
  }
}

function renderSavedMenu(meals: SavedMeal[]): void {
  savedMenu.replaceChildren();
  for (const meal of meals) {
    const item = document.createElement("li");
    item.textContent = meal.name;
    const metadata = document.createElement("small");
    metadata.textContent = meal.category || "Saved recipe";
    item.append(metadata);
    savedMenu.append(item);
  }
  menuStatus.textContent = meals.length > 0 ? `${meals.length} saved dish${meals.length === 1 ? "" : "es"}.` : "No saved dishes yet.";
}

async function loadSavedMenu(): Promise<void> {
  try {
    const response = await fetch(`${MENU_API}/menu`);
    if (!response.ok) {
      throw new Error(`Menu request failed (HTTP ${response.status}).`);
    }
    const meals: SavedMeal[] = await response.json() as SavedMeal[];
    renderSavedMenu(meals);
  } catch (error) {
    menuStatus.textContent = `Could not load your menu: ${errorMessage(error)}`;
  }
}

async function saveToMenu(meal: Meal): Promise<void> {
  try {
    const response = await fetch(`${MENU_API}/menu`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        meal_id: meal.id,
        name: meal.name,
        category: meal.category,
        area: meal.area,
        thumbnail: meal.thumbnail,
        ingredients: meal.ingredients,
      }),
    });

    if (response.status === 409) {
      menuStatus.textContent = `${meal.name} is already on your menu.`;
      return;
    }
    if (response.status === 201) {
      await loadSavedMenu();
      menuStatus.textContent = `${meal.name} was saved to your menu.`;
      return;
    }
    if (!response.ok) {
      throw new Error(`Save failed (HTTP ${response.status}).`);
    }
    await loadSavedMenu();
  } catch (error) {
    menuStatus.textContent = error instanceof TypeError
      ? "The menu server is not reachable. Start the FastAPI backend and try again."
      : `Could not save ${meal.name}: ${errorMessage(error)}`;
  }
}

async function showDetails(meal: Meal): Promise<void> {
  let detailedMeal = meal;
  if (meal.instructions.length === 0) {
    try {
      const response = await fetch(`${MEAL_API}/lookup.php?i=${encodeURIComponent(meal.id)}`);
      if (!response.ok) {
        throw new Error(`Recipe details failed (HTTP ${response.status}).`);
      }
      const data: MealsResponse = await response.json() as MealsResponse;
      const raw = data.meals?.[0];
      if (!raw) {
        throw new Error("Recipe details were not found.");
      }
      detailedMeal = toMeal(raw);
      mealById.set(meal.id, detailedMeal);
    } catch (error) {
      setStatus(`Could not load recipe details: ${errorMessage(error)}`);
      return;
    }
  }

  dialogTitle.textContent = detailedMeal.name;
  dialogContent.replaceChildren();
  const ingredientsHeading = document.createElement("h3");
  ingredientsHeading.textContent = "Ingredients";
  const ingredientList = document.createElement("ul");
  for (const ingredient of detailedMeal.ingredients) {
    const item = document.createElement("li");
    item.textContent = ingredient;
    ingredientList.append(item);
  }
  const instructionsHeading = document.createElement("h3");
  instructionsHeading.textContent = "Instructions";
  const instructions = document.createElement("p");
  instructions.textContent = detailedMeal.instructions || "No instructions are available.";
  dialogContent.append(ingredientsHeading, ingredientList, instructionsHeading, instructions);
  dialog.showModal();
}

form.addEventListener("submit", (event: SubmitEvent) => {
  event.preventDefault();
  const term = input.value.trim();
  if (term.length === 0) {
    setStatus("Enter a dish name to search.");
    input.focus();
    return;
  }
  categories.value = "";
  void runSearch(term);
});

categories.addEventListener("change", () => {
  const category = categories.value;
  if (category.length > 0) {
    input.value = "";
    void runCategorySearch(category);
  }
});

results.addEventListener("click", (event: MouseEvent) => {
  const target = event.target;
  if (!(target instanceof Element)) {
    return;
  }
  const button = target.closest<HTMLButtonElement>("button[data-action][data-meal-id]");
  if (!button) {
    return;
  }
  const meal = mealById.get(button.dataset.mealId ?? "");
  if (!meal) {
    return;
  }
  if (button.dataset.action === "save") {
    void saveToMenu(meal);
  } else if (button.dataset.action === "details") {
    void showDetails(meal);
  }
});

closeDialog.addEventListener("click", () => dialog.close());

void loadCategories();
void loadSavedMenu();
