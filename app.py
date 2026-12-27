import pandas as pd
import plotly.express as px
import requests
import streamlit as st

URL = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=10LD"

st.set_page_config(page_title="Asteroid Watch", page_icon="☄️", layout="wide")


# Ask NASA for the data, and keep the answer for 1 hour (3600 seconds)
@st.cache_data(ttl=3600, show_spinner="Asking NASA for the latest data...")
def get_flybys():
    answer = requests.get(URL, timeout=30)
    answer.raise_for_status()
    reply = answer.json()
    raw = pd.DataFrame(reply.get("data", []), columns=reply.get("fields"))
    fetched = pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None)
    return raw, fetched


# Turn NASA's raw data into the clean table from Step 3
def make_table(raw):
    raw = raw.copy()
    for col in ["dist", "dist_min", "dist_max", "v_rel", "h"]:
        raw[col] = pd.to_numeric(raw[col])
    raw = raw.dropna(subset=["h"])  # no brightness means no size estimate

    table = pd.DataFrame()
    table["Asteroid"] = raw["des"]
    table["Lahore time"] = pd.to_datetime(raw["cd"], format="%Y-%b-%d %H:%M") + pd.Timedelta(hours=5)
    table["Moon-distances"] = (raw["dist"] * 389).round(1)
    table["Nearest"] = (raw["dist_min"] * 389).round(1)
    table["Farthest"] = (raw["dist_max"] * 389).round(1)
    table["Speed km/s"] = raw["v_rel"].round(1)
    table["Size m"] = (3552000 * 10 ** (-raw["h"] / 5)).round(0).astype(int)
    table["Sure?"] = ((raw["dist_max"] - raw["dist_min"]) * 389 < 1).map({True: "Yes", False: "Not yet"})
    return table


# Draw the whole page, and redraw it every 5 minutes while it is open
@st.fragment(run_every="5m")
def show_page():
    st.title("☄️ Asteroid Watch")
    st.write("Asteroids passing within 10 Moon-distances of Earth in the next 60 days.")
    now = pd.Timestamp.now(tz="Asia/Karachi").tz_localize(None)
    st.caption(f"Page last refreshed: {now:%I:%M %p} Lahore time. It refreshes every 5 minutes while open.")

    try:
        raw, fetched = get_flybys()
    except requests.RequestException:
        st.error("NASA's service did not answer. Please try again in a few minutes.")
        return

    if raw.empty:
        st.info("NASA lists no flybys this close in the next 60 days.")
        return

    table = make_table(raw)

    # The headline numbers
    upcoming = table[table["Lahore time"] >= now].sort_values("Lahore time")
    closest = table.loc[table["Moon-distances"].idxmin()]
    biggest = table.loc[table["Size m"].idxmax()]

    a, b, c, d = st.columns(4)
    a.metric("Flybys listed", len(table))
    if not upcoming.empty:
        b.metric("Next to pass", upcoming.iloc[0]["Asteroid"])
        b.caption(upcoming.iloc[0]["Lahore time"].strftime("%d %b, %I:%M %p Lahore time"))
    c.metric("Closest", closest["Asteroid"])
    c.caption(f"{closest['Moon-distances']} Moon-distances")
    d.metric("Biggest", biggest["Asteroid"])
    d.caption(f"about {biggest['Size m']} m wide")

    # The chart from Step 4
    chart = px.scatter(
        table,
        x="Lahore time",
        y="Moon-distances",
        size="Size m",
        color="Sure?",
        color_discrete_map={"Yes": "royalblue", "Not yet": "darkorange"},
        hover_name="Asteroid",
        hover_data=["Nearest", "Farthest", "Speed km/s"],
        size_max=45,
    )
    chart.update_yaxes(range=[0, 11])
    chart.add_hline(y=1, line_dash="dash", annotation_text="Moon's distance")
    st.plotly_chart(chart)

    # The table from Step 3
    st.subheader("All flybys")
    st.dataframe(table, hide_index=True)

    st.caption(
        f"Data: NASA/JPL close-approach service, fetched {fetched:%d %b %Y, %I:%M %p} Lahore time. "
        "Positions are predictions from known orbits, not live sightings. "
        "Sizes are rough estimates from brightness. 'Sure?' is this page's own rule, not NASA's: "
        "'Yes' means the nearest and farthest estimates are under 1 Moon-distance apart."
    )


show_page()
