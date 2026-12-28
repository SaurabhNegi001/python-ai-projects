import sqlite3

import requests
import streamlit as st

from db import DB_FILE, get_history, init_db, save_report

import os
API_BASE_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

init_db()

st.set_page_config(page_title="Feedback Analyzer", page_icon="💬")
st.title("Feedback Analyzer")
st.write(
    "Enter one or more customer reviews below (one per line) to analyze "
    "each review's sentiment, score, and main theme."
)

reviews_input = st.text_area(
    "Customer Reviews (one per line)",
    placeholder=(
        "The delivery was super fast and the food tasted amazing!\n"
        "The packaging was damaged and it arrived cold.\n"
        "Price is okay for the portion size."
    ),
    height=180,
)

col_analyze, col_history = st.columns([1, 1])
analyze_clicked = col_analyze.button("Analyze", type="primary")
if col_history.button("Saved History"):
    st.session_state["show_history"] = True

if analyze_clicked:
    reviews = [line.strip() for line in reviews_input.splitlines() if line.strip()]

    st.session_state["results"] = []
    st.session_state["errors"] = []
    st.session_state["total_reviews"] = 0
    st.session_state["report_saved"] = False
    st.session_state["saved_count"] = 0

    if not reviews:
        st.warning("Please enter at least one review before clicking Analyze.")
    else:
        results = []
        errors = []
        connection_failed = False

        progress = st.progress(0, text=f"Analyzing 0 / {len(reviews)} reviews...")

        analyzeUrl = f"{API_BASE_URL}/analyze"
        for i, review_text in enumerate(reviews, start=1):
            try:
                response = requests.post(
                    analyzeUrl,
                    json={"text": review_text},
                    timeout=30,
                )
                response.raise_for_status()
                data = response.json()
                results.append(
                    {
                        "review": review_text,
                        "label": data.get("label"),
                        "score": data.get("score"),
                        "theme": data.get("theme"),
                    }
                )
            except requests.exceptions.ConnectionError:
                st.error(
                    "Could not connect to the FastAPI server at "
                    f"`{analyzeUrl}`. Make sure `api.py` is running "
                    "(e.g., `fastapi dev api.py` or `uvicorn api:app --reload`)."
                )
                connection_failed = True
                break
            except requests.exceptions.Timeout:
                errors.append(f"Review #{i}: Request timed out.")
            except requests.exceptions.RequestException as exc:
                errors.append(f"Review #{i}: API request failed ({exc}).")

            progress.progress(
                i / len(reviews),
                text=f"Analyzing {i} / {len(reviews)} reviews...",
            )

        progress.empty()

        if not connection_failed:
            st.session_state["results"] = results
            st.session_state["errors"] = errors
            st.session_state["total_reviews"] = len(reviews)

results = st.session_state.get("results", [])
errors = st.session_state.get("errors", [])
total_reviews = st.session_state.get("total_reviews", 0)

if results:
    st.success(f"Analyzed {len(results)} of {total_reviews} review(s).")

    if len(results) == 1:
        item = results[0]
        label = (item.get("label") or "N/A").capitalize()
        col1, col2, col3 = st.columns(3)
        col1.metric("Sentiment", label)
        col2.metric("Score", f"{item.get('score', 'N/A')} / 5")
        col3.metric("Theme", item.get("theme") or "N/A")
    else:
        valid_scores = [
            r["score"] for r in results if isinstance(r.get("score"), (int, float))
        ]
        avg_score = sum(valid_scores) / len(valid_scores) if valid_scores else None
        pos_count = sum(
            1 for r in results if (r.get("label") or "").lower() == "positive"
        )
        neg_count = sum(
            1 for r in results if (r.get("label") or "").lower() == "negative"
        )
        neu_count = sum(
            1 for r in results if (r.get("label") or "").lower() == "neutral"
        )

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Reviews", len(results))
        col2.metric("Avg Score", f"{avg_score:.1f} / 5" if avg_score is not None else "N/A")
        col3.metric("Positive / Neutral", f"{pos_count} / {neu_count}")
        col4.metric("Negative", neg_count)

        table_rows = [
            {
                "Review": r.get("review", ""),
                "Sentiment": (r.get("label") or "N/A").capitalize(),
                "Score": r.get("score"),
                "Theme": r.get("theme") or "N/A",
            }
            for r in results
        ]
        st.subheader("Results")
        st.dataframe(table_rows, width="stretch", hide_index=True)

    report_saved = st.session_state.get("report_saved", False)
    if st.button("Save Report", disabled=report_saved):
        try:
            saved_count = save_report(results)
            st.session_state["report_saved"] = True
            st.session_state["saved_count"] = saved_count
            st.rerun()
        except sqlite3.Error as exc:
            st.error(f"Failed to save report to database: {exc}")

    if st.session_state.get("report_saved"):
        st.success(
            f"Saved {st.session_state['saved_count']} record(s) to `{DB_FILE}`."
        )

    with st.expander("Raw JSON response"):
        st.json(results)

for err in errors:
    st.error(err)

if st.session_state.get("show_history"):
    st.divider()
    st.subheader("Saved History")
    try:
        history_rows = get_history()
        if not history_rows:
            st.info(f"No saved feedback found in `{DB_FILE}` yet.")
        else:
            st.caption(f"Showing {len(history_rows)} saved record(s) from `{DB_FILE}`.")
            st.dataframe(history_rows, width="stretch", hide_index=True)
    except sqlite3.Error as exc:
        st.error(f"Failed to load saved history: {exc}")
