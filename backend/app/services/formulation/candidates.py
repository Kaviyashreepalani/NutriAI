"""Hard filters applied before optimisation: allergens, diet, format compatibility, dislikes."""
from typing import Any, Dict, Iterable, List, Set, Tuple

# Canonical allergen codes and the spellings users / old clients may send.
ALLERGEN_ALIASES: Dict[str, str] = {
    "peanut": "peanut", "peanuts": "peanut", "groundnut": "peanut", "groundnuts": "peanut",
    "tree_nut": "tree_nut", "tree_nuts": "tree_nut", "treenut": "tree_nut", "nuts": "tree_nut", "almond": "tree_nut", "cashew": "tree_nut",
    "dairy": "dairy", "milk": "dairy", "lactose": "dairy",
    "gluten": "gluten", "wheat": "gluten", "barley": "gluten", "oats": "gluten",
    "sesame": "sesame", "til": "sesame",
    "soy": "soy", "soya": "soy", "soybean": "soy",
}
CANONICAL_ALLERGENS = ["peanut", "tree_nut", "dairy", "gluten", "sesame", "soy"]

# Diet hierarchy: which ingredient diet classes each diet may eat.
DIET_ALLOWED: Dict[str, Set[str]] = {
    "vegan": {"vegan"},
    "vegetarian": {"vegan", "vegetarian"},
    "jain": {"vegan", "vegetarian"},
    "eggetarian": {"vegan", "vegetarian", "eggetarian"},
    "non_vegetarian": {"vegan", "vegetarian", "eggetarian", "non_vegetarian"},
}
# Jain diets exclude roots, tubers, bulbs and fungi.
JAIN_EXCLUDED_KEYWORDS = ("ginger", "garlic", "onion", "potato", "carrot", "beet", "radish", "turmeric", "sonth", "mushroom")


def normalize_allergens(values: Iterable[str]) -> List[str]:
    out: List[str] = []
    for v in values or []:
        key = str(v).strip().lower().replace("-", "_").replace(" ", "_")
        code = ALLERGEN_ALIASES.get(key)
        if code and code not in out:
            out.append(code)
    return out


def filter_candidate_ingredients(
    all_ingredients: List[Dict[str, Any]],
    diet_type: str,
    allergens: Iterable[str],
    category_template: Dict[str, Any],
    disliked: Iterable[str] = (),
) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]]]:
    """Returns (candidates, exclusions). Each exclusion explains why an ingredient was removed."""
    user_allergens = set(normalize_allergens(allergens))
    allowed_diet = DIET_ALLOWED.get((diet_type or "vegetarian").lower(), DIET_ALLOWED["vegetarian"])
    allowed_categories = set(category_template.get("allowed_ingredient_categories", []))
    disliked_l = [d.strip().lower() for d in disliked or [] if d and d.strip()]

    candidates: List[Dict[str, Any]] = []
    exclusions: List[Dict[str, str]] = []
    for ing in all_ingredients:
        name = ing.get("name", "")
        lname = name.lower()
        ing_allergens = set(normalize_allergens(ing.get("allergens", [])))
        hit = sorted(ing_allergens & user_allergens)
        if hit:
            exclusions.append({"ingredient": name, "reason": "allergen", "detail": ",".join(hit)})
            continue
        if ing.get("diet_class", "vegan").lower() not in allowed_diet:
            exclusions.append({"ingredient": name, "reason": "diet", "detail": ing.get("diet_class", "")})
            continue
        if (diet_type or "").lower() == "jain" and any(k in lname for k in JAIN_EXCLUDED_KEYWORDS):
            exclusions.append({"ingredient": name, "reason": "diet", "detail": "jain_root"})
            continue
        if allowed_categories and ing.get("category") not in allowed_categories:
            exclusions.append({"ingredient": name, "reason": "format", "detail": ing.get("category", "")})
            continue
        if ing.get("availability") == "discontinued":
            exclusions.append({"ingredient": name, "reason": "availability", "detail": "discontinued"})
            continue
        if any(d in lname for d in disliked_l):
            exclusions.append({"ingredient": name, "reason": "disliked", "detail": ""})
            continue
        candidates.append(ing)
    return candidates, exclusions
