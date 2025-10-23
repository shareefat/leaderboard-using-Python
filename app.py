# app.py
import streamlit as st
import pandas as pd

# --- Page setup ---
st.set_page_config(page_title="Leaderboard Wizard", page_icon="🏆", layout="wide")

# --- Styles ---
CSS = """
<style>
.big-title { font-size: 2.2rem; font-weight: 800; margin-bottom: 0.5rem; }
.subtle { color: #6b7280; }
.center { display: flex; justify-content: center; align-items: center; }
.leaderboard th, .leaderboard td { font-size: 1.1rem; text-align: center; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# --- Session State ---
if "page" not in st.session_state:
    st.session_state.page = 1  # 1 = setup, 2 = leaderboard

if "teams" not in st.session_state:
    st.session_state.teams = pd.DataFrame(columns=["team", "score"])

# --- Helper functions ---
def do_rerun():
    try:
        st.experimental_rerun()
    except Exception:
        pass

def leaderboard_df():
    df = st.session_state.teams.copy()
    if df.empty:
        return df
    df = df.sort_values(["score", "team"], ascending=[False, True]).reset_index(drop=True)
    df["rank"] = df["score"].rank(method="dense", ascending=False).astype(int)
    return df[["rank", "team", "score"]]

def add_team(name: str):
    name = name.strip()
    if not name:
        return "Enter a team name."
    if name in st.session_state.teams["team"].values:
        return f"Team '{name}' already exists."
    st.session_state.teams = pd.concat(
        [st.session_state.teams, pd.DataFrame([{"team": name, "score": 0}])],
        ignore_index=True
    )
    return f"Added team '{name}'."

def bulk_add(blk: str):
    lines = [x.strip() for x in blk.splitlines() if x.strip()]
    added, skipped = 0, []
    for nm in lines:
        msg = add_team(nm)
        if msg.startswith("Added"):
            added += 1
        else:
            skipped.append(nm)
    if skipped:
        return f"Added {added}. Skipped duplicates: {', '.join(skipped)}"
    return f"Added {added} team(s)."

# --- Page 1: Setup teams and scores ---
def page_setup():
    st.markdown('<div class="big-title">🏗 Setup: Teams & Scores</div>', unsafe_allow_html=True)
    st.caption("Add teams first, then enter totals. Click Next to see the leaderboard.")

    colA, colB = st.columns([1.2, 1])
    with colA:
        st.subheader("Add Teams")
        with st.form("add_one", clear_on_submit=True):
            tname = st.text_input("Team name", placeholder="e.g., Alpha")
            if st.form_submit_button("Add Team"):
                st.success(add_team(tname))

        with st.form("bulk_add", clear_on_submit=True):
            st.text_area("Bulk team names (one per line)", height=100, placeholder="Alpha\nBravo\nCharlie")
            blk = st.session_state.get("bulk_input", "")
            if st.form_submit_button("Add All"):
                st.success(bulk_add(blk))

        if not st.session_state.teams.empty:
            st.subheader("Current Teams")
            st.dataframe(st.session_state.teams.sort_values("team").reset_index(drop=True), use_container_width=True)

    with colB:
        st.subheader("Quick Actions")
        if st.button("Reset Scores"):
            st.session_state.teams["score"] = 0
            st.success("Scores reset to 0")
        if st.button("Clear All"):
            st.session_state.teams = st.session_state.teams.iloc[0:0]
            st.success("Cleared all teams")

    st.divider()
    st.subheader("Enter / Update Scores")
    if not st.session_state.teams.empty:
        new_scores = {}
        cols = st.columns(3)
        df = st.session_state.teams.sort_values("team").reset_index(drop=True)
        for i, row in df.iterrows():
            if i % 3 == 0 and i != 0:
                cols = st.columns(3)
            col = cols[i % 3]
            with col:
                new_scores[row["team"]] = st.number_input(
                    f"{row['team']}", min_value=0, step=1, value=int(row["score"]), key=f"score_{row['team']}"
                )

        c1, c2 = st.columns(2)
        with c1:
            if st.button("💾 Save Scores"):
                for tm, val in new_scores.items():
                    st.session_state.teams.loc[st.session_state.teams["team"] == tm, "score"] = int(val)
                st.success("Scores saved")
        with c2:
            if st.button("Next ➡ Leaderboard", disabled=st.session_state.teams.empty):
                for tm, val in new_scores.items():
                    st.session_state.teams.loc[st.session_state.teams["team"] == tm, "score"] = int(val)
                st.session_state.page = 2
                do_rerun()
    else:
        st.info("Add teams to start entering scores.")

# --- Page 2: Leaderboard ---
def page_leaderboard():
    st.markdown('<div class="big-title">🏆 Leaderboard</div>', unsafe_allow_html=True)
    df_ranked = leaderboard_df()

    if df_ranked.empty:
        st.info("No teams yet.")
    else:
        top_row = df_ranked.iloc[0]
        c1, c2, c3 = st.columns(3)
        with c1: st.metric("Top Rank", int(top_row["rank"]))
        with c2: st.metric("Top Team", top_row["team"])
        with c3: st.metric("Top Score", int(top_row["score"]))

        st.subheader("Current Standings")
        st.dataframe(df_ranked, use_container_width=True, hide_index=True)

        st.subheader("Score Chart")
        st.bar_chart(df_ranked.set_index("team")["score"])

    st.divider()
    c1, c2, c3 = st.columns([1, 6, 1])
    with c1:
        if st.button("⬅ Update Scores"):
            st.session_state.page = 1
            do_rerun()
    with c3:
        if st.button("🔄 Refresh"):
            do_rerun()

# --- Router ---
if st.session_state.page == 1:
    page_setup()
else:
    page_leaderboard()
