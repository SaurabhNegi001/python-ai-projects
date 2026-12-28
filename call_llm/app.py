from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai

# Load .env from the parent project directory (with fallback to current directory)
PROJECT_ENV = Path(__file__).resolve().parent.parent / ".env"
if PROJECT_ENV.exists():
    load_dotenv(PROJECT_ENV)
else:
    load_dotenv()

MODEL_NAME = "gemini-3.6-flash"

CUISINE_OPTIONS = [
    "Any",
    "Indian",
    "Italian",
    "Mexican",
    "Chinese",
    "Mediterranean",
    "Thai",
    "Japanese",
    "American",
    "French",
    "Other",
]

DIET_OPTIONS = [
    "Any",
    "Vegetarian",
    "Vegan",
    "Jain",
    "Gluten-Free",
    "Keto",
    "High-Protein",
    "Non-Vegetarian",
    "Other",
]


@st.cache_resource
def get_client() -> genai.Client:
    """Create and cache the Gemini API client."""
    return genai.Client()


def parse_ingredients(raw_text: str) -> list[str]:
    """Split comma- or newline-separated ingredients into a clean list."""
    items = []
    for line in raw_text.splitlines():
        for part in line.split(","):
            cleaned = part.strip()
            if cleaned:
                items.append(cleaned)
    return items


def generate_recipe(
    ingredients: list[str],
    cuisine: str,
    diet: str,
    max_words: int = 100,
) -> str:
    """Generate a single recipe using Gemini."""
    client = get_client()
    prompt = f"""
    Generate one food recipe using these ingredients: {', '.join(ingredients)}
    The recipe should not be more than {max_words} words.
    Format cleanly with a title, an Ingredients list, and numbered Instructions.
    Cuisine: {cuisine}
    Diet: {diet}
    """
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )
    return response.text


def main() -> None:
    st.set_page_config(
        page_title="AI Recipe Generator",
        page_icon="🍳",
        layout="centered",
    )

    st.title("🍳 AI Recipe Generator")
    st.caption(f"Powered by Gemini (`{MODEL_NAME}`) — enter what you have on hand and get a custom recipe.")

    if "recipe_history" not in st.session_state:
        st.session_state.recipe_history = []
    if "current_recipe" not in st.session_state:
        st.session_state.current_recipe = None

    with st.sidebar:
        st.header("About")
        st.write(
            "This app wraps the `generate_recipe()` function from `call_llm.ipynb` "
            "into an interactive web interface."
        )
        if st.session_state.recipe_history:
            st.divider()
            st.subheader("Recent Recipes")
            for idx, entry in enumerate(reversed(st.session_state.recipe_history[-5:]), start=1):
                with st.expander(f"{idx}. {entry['label']}"):
                    st.markdown(entry["text"])
            if st.button("Clear history", use_container_width=True):
                st.session_state.recipe_history = []
                st.session_state.current_recipe = None
                st.rerun()

    ingredients_input = st.text_area(
        "Ingredients",
        placeholder="Tomato, lentils, onion, jeera, salt",
        help="Separate ingredients with commas or new lines.",
        height=100,
    )

    col1, col2 = st.columns(2)
    with col1:
        cuisine_choice = st.selectbox("Cuisine", CUISINE_OPTIONS, index=1)
        if cuisine_choice == "Other":
            cuisine = st.text_input("Specify cuisine", placeholder="e.g., Korean").strip() or "Any"
        else:
            cuisine = cuisine_choice

    with col2:
        diet_choice = st.selectbox("Diet", DIET_OPTIONS, index=2)
        if diet_choice == "Other":
            diet = st.text_input("Specify diet", placeholder="e.g., Nut-Free").strip() or "Any"
        else:
            diet = diet_choice

    max_words = st.slider(
        "Maximum recipe length (words)",
        min_value=50,
        max_value=400,
        value=100,
        step=25,
    )

    if st.button("Generate Recipe", type="primary", use_container_width=True):
        ingredients = parse_ingredients(ingredients_input)
        if not ingredients:
            st.warning("Please enter at least one ingredient before generating a recipe.")
        else:
            with st.spinner("Cooking up your recipe..."):
                try:
                    recipe_text = generate_recipe(
                        ingredients=ingredients,
                        cuisine=cuisine,
                        diet=diet,
                        max_words=max_words,
                    )
                    label = f"{cuisine} · {diet} ({', '.join(ingredients[:3])}{'...' if len(ingredients) > 3 else ''})"
                    st.session_state.current_recipe = {
                        "label": label,
                        "text": recipe_text,
                        "cuisine": cuisine,
                        "diet": diet,
                    }
                    st.session_state.recipe_history.append(st.session_state.current_recipe)
                except Exception as exc:
                    st.error(
                        f"Could not generate a recipe: {exc}\n\n"
                        "Make sure your `GEMINI_API_KEY` is set in the `.env` file."
                    )

    if st.session_state.current_recipe:
        recipe = st.session_state.current_recipe
        st.divider()
        st.subheader("Your Recipe")
        with st.container(border=True):
            st.markdown(recipe["text"])
        st.download_button(
            label="Download Recipe (.md)",
            data=recipe["text"],
            file_name="recipe.md",
            mime="text/markdown",
        )


if __name__ == "__main__":
    main()
