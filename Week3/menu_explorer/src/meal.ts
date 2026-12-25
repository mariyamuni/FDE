export interface ApiMeal {
  idMeal: string;
  strMeal: string;
  strCategory: string | null;
  strArea: string | null;
  strMealThumb: string | null;
  strInstructions: string | null;
  [key: string]: string | null | undefined;
}

export interface Meal {
  id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  instructions: string;
  ingredients: string[];
}

export function toMeal(raw: ApiMeal): Meal {
  const ingredients: string[] = [];

  for (let slot = 1; slot <= 20; slot += 1) {
    const ingredient = raw[`strIngredient${slot}`]?.trim().replace(/\s+/g, " ") ?? "";
    const measure = raw[`strMeasure${slot}`]?.trim().replace(/\s+/g, " ") ?? "";
    if (ingredient.length > 0) {
      ingredients.push(measure.length > 0 ? `${measure} ${ingredient}` : ingredient);
    }
  }

  return {
    id: raw.idMeal,
    name: raw.strMeal,
    category: raw.strCategory?.trim() ?? "",
    area: raw.strArea?.trim() ?? "",
    thumbnail: raw.strMealThumb ?? "",
    instructions: raw.strInstructions?.trim() ?? "",
    ingredients,
  };
}
