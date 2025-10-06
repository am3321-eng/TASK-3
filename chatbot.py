import requests
import spacy

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None

# Memory for last recipes
last_recipes = {}
last_ingredient = None
last_dish = None

# ---------------- Intent Detection ---------------- #
def detect_intent(user_input):
    text = user_input.lower().strip()

    if any(greet in text for greet in ["hi", "hello", "hey"]):
        return "greeting"
    if any(bye in text for bye in ["bye", "goodbye", "exit", "quit"]):
        return "goodbye"
    if any(phrase in text for phrase in ["how to cook", "how do i cook", "how to make", "how make"]):
        meal_name = (
            text.replace("how to cook", "")
            .replace("how do i cook", "")
            .replace("how to make", "")
            .replace("how make", "")
            .strip()
        )
        return ("how_to_cook", meal_name)
    if "with" in text and any(word in text for word in ["recipe", "cook", "make", "suggest"]):
        ingredient = text.split("with")[-1].strip()
        return ("recipe_search", ingredient)
    return "unknown"

# ---------------- Recipe Search ---------------- #
def fetch_recipes_from_api(ingredient):
    global last_recipes, last_ingredient
    last_recipes.clear()
    last_ingredient = ingredient

    url = f"https://www.themealdb.com/api/json/v1/1/filter.php?i={ingredient}"
    try:
        res = requests.get(url, timeout=10)
        data = res.json()
        if not data or not data.get("meals"):
            return [f"No recipes found for '{ingredient}'. Try another ingredient!"]

        results = []
        for meal in data["meals"][:5]:
            name = meal["strMeal"]
            meal_id = meal["idMeal"]
            last_recipes[name.lower()] = meal_id
            results.append(f"🍽 {name}")
        return results

    except Exception as e:
        return [f"Error fetching recipes: {e}"]

# ---------------- Recipe Details ---------------- #
def fetch_recipe_details(meal_name):
    global last_dish

    # Fallback if user says "it"
    if not meal_name or meal_name.lower() in ["it", "that", "this"]:
        meal_name = last_dish

    if not meal_name:
        return "Please tell me which dish you want to cook. Example: 'how to cook egg curry'."

    try:
        meal_id = last_recipes.get(meal_name.lower())
        if meal_id:
            url = f"https://www.themealdb.com/api/json/v1/1/lookup.php?i={meal_id}"
        else:
            url = f"https://www.themealdb.com/api/json/v1/1/search.php?s={meal_name}"

        res = requests.get(url, timeout=10)
        data = res.json()
        meal = data["meals"][0] if data.get("meals") else None

        if not meal:
            return f"Sorry, I couldn’t find cooking steps for '{meal_name}'."

        last_dish = meal.get("strMeal", meal_name)

        title = meal.get("strMeal", "Unknown Dish")
        category = meal.get("strCategory", "N/A")
        area = meal.get("strArea", "N/A")
        instructions = meal.get("strInstructions", "No instructions available.")

        return f"🍽 {title} ({category}, {area})\n\nHow to cook:\n{instructions}"

    except Exception as e:
        return f"Error fetching recipe details: {e}"

# ---------------- Chatbot Core ---------------- #
def chatbot_reply(user_message):
    intent = detect_intent(user_message)

    if intent == "greeting":
        return "Hello! 👋 I can suggest recipes or explain how to cook them. Try: 'recipe with egg'."

    elif intent == "goodbye":
        return "Goodbye! 👋 Stay tasty!"

    elif isinstance(intent, tuple) and intent[0] == "recipe_search":
        ingredient = intent[1]
        if not ingredient:
            return "Please mention an ingredient, like 'recipe with chicken'."
        recipes = fetch_recipes_from_api(ingredient)
        if len(recipes) == 1 and "No recipes" in recipes[0]:
            return recipes[0]
        reply = f"Here are some recipes with '{ingredient}':\n" + "\n".join(recipes)
        return reply

    elif isinstance(intent, tuple) and intent[0] == "how_to_cook":
        meal_name = intent[1]
        return fetch_recipe_details(meal_name)

    else:
        return "Sorry, I didn’t understand that. Try: 'recipe with rice' or 'how to cook biryani'."

# ---------------- Run in Terminal ---------------- #
if __name__ == "__main__":
    print("🤖 Chatbot ready! Type 'exit' to quit.\n")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Bot:", chatbot_reply("bye"))
            break
        print("Bot:", chatbot_reply(user_input))
