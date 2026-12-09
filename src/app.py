import streamlit as st
from database import setup_database, run_query

st.set_page_config(page_title="NASA Asteroid Dashboard", layout="wide")



# create the tables
if "db_ready" not in st.session_state:
    setup_database()
    st.session_state["db_ready"] = True

st.title("NASA Near-Earth Asteroids Dashboard")
st.write("Data from the NASA NeoWs API")



# filters side bars
st.sidebar.header("Filters")

hazard_choice = st.sidebar.selectbox("Hazardous?", ["All", "Hazardous only", "Not hazardous"])

dates = run_query("SELECT MIN(close_approach_date), MAX(close_approach_date) FROM asteroids_final")
min_date = dates[0][0]
max_date = dates[0][1]
start_date = st.sidebar.date_input("Start date", min_date, min_value=min_date, max_value=max_date)
end_date = st.sidebar.date_input("End date", max_date, min_value=min_date, max_value=max_date)



# date chooser
where = "WHERE close_approach_date BETWEEN ? AND ?"
params = [start_date, end_date]

if hazard_choice == "Hazardous only":
    where += " AND is_potentially_hazardous = true"
elif hazard_choice == "Not hazardous":
    where += " AND is_potentially_hazardous = false"




# summary
summary = run_query(f"""
    SELECT
        COUNT(*),
        SUM(CASE WHEN is_potentially_hazardous THEN 1 ELSE 0 END),
        ROUND(AVG(relative_velocity_kps), 2),
        ROUND(MIN(miss_distance_km), 0),
        ROUND(MAX(diameter_max_m), 1)
    FROM asteroids_final
    {where}
""", params)

total, hazardous, avg_speed, closest, biggest = summary[0]

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Asteroids", total)
col2.metric("Hazardous", hazardous)
col3.metric("Avg Speed (km/s)", avg_speed)
col4.metric("Closest Miss (km)", f"{closest:,.0f}" if closest else "-")
col5.metric("Biggest (m)", biggest)

if total == 0:
    st.warning("No asteroids found for these filters.")
    st.stop()

st.divider()




# Univariate
st.header("Univariate Analysis")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Absolute Magnitude")
    rows = run_query(f"""
        SELECT ROUND(absolute_magnitude) AS magnitude, COUNT(*) AS count
        FROM asteroids_final
        {where}
        GROUP BY magnitude
        ORDER BY magnitude
    """, params)
    st.bar_chart({"magnitude": [r[0] for r in rows], "count": [r[1] for r in rows]},
                 x="magnitude", y="count")

with col2:
    st.subheader("Relative Velocity (km/s)")
    rows = run_query(f"""
        SELECT FLOOR(relative_velocity_kps / 2) * 2 AS velocity, COUNT(*) AS count
        FROM asteroids_final
        {where}
        GROUP BY velocity
        ORDER BY velocity
    """, params)
    st.bar_chart({"velocity": [r[0] for r in rows], "count": [r[1] for r in rows]},
                 x="velocity", y="count")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Miss Distance (million km)")
    rows = run_query(f"""
        SELECT FLOOR(miss_distance_km / 5000000) * 5 AS million_km, COUNT(*) AS count
        FROM asteroids_final
        {where}
        GROUP BY million_km
        ORDER BY million_km
    """, params)
    st.bar_chart({"million_km": [r[0] for r in rows], "count": [r[1] for r in rows]},
                 x="million_km", y="count")

with col2:
    st.subheader("Discovery Year")
    rows = run_query(f"""
        SELECT discovery_year, COUNT(*) AS count
        FROM asteroids_final
        {where} AND discovery_year IS NOT NULL
        GROUP BY discovery_year
        ORDER BY discovery_year
    """, params)
    st.bar_chart({"year": [str(r[0]) for r in rows], "count": [r[1] for r in rows]},
                 x="year", y="count")

st.subheader("Hazardous vs Not Hazardous")
rows = run_query(f"""
    SELECT
        CASE WHEN is_potentially_hazardous THEN 'Hazardous' ELSE 'Not Hazardous' END AS label,
        COUNT(*) AS count
    FROM asteroids_final
    {where}
    GROUP BY label
""", params)
st.bar_chart({"label": [r[0] for r in rows], "count": [r[1] for r in rows]},
             x="label", y="count", horizontal=True)

st.divider()




# bivariate
st.header("Bivariate Analysis")

st.subheader("Max Diameter vs Relative Velocity")
rows = run_query(f"""
    SELECT diameter_max_m, relative_velocity_kps,
           CASE WHEN is_potentially_hazardous THEN 'Hazardous' ELSE 'Not Hazardous' END
    FROM asteroids_final
    {where}
""", params)
st.scatter_chart({
    "diameter_max_m": [r[0] for r in rows],
    "velocity_kps": [r[1] for r in rows],
    "hazardous": [r[2] for r in rows],
}, x="diameter_max_m", y="velocity_kps", color="hazardous")

st.subheader("Average Velocity per Impact Scale")
rows = run_query(f"""
    SELECT impact_scale_max, ROUND(AVG(relative_velocity_kps), 2) AS avg_velocity
    FROM asteroids_final
    {where}
    GROUP BY impact_scale_max
    ORDER BY MIN(energy_mt_max)
""", params)
st.bar_chart({"impact_scale": [r[0] for r in rows], "avg_velocity": [r[1] for r in rows]},
             x="impact_scale", y="avg_velocity", sort=False)

st.subheader("Asteroids per Day")
rows = run_query(f"""
    SELECT close_approach_date, COUNT(*) AS count
    FROM asteroids_final
    {where}
    GROUP BY close_approach_date
    ORDER BY close_approach_date
""", params)
st.line_chart({"date": [r[0] for r in rows], "count": [r[1] for r in rows]},
              x="date", y="count")

st.divider()




# search
st.header("Search an Asteroid")
search = st.text_input("Type part of the asteroid name (ex: 2024)")
if search:
    rows = run_query("""
        SELECT name, close_approach_date, is_potentially_hazardous,
               ROUND(diameter_max_m, 1), ROUND(miss_distance_km, 0), impact_scale_max
        FROM asteroids_final
        WHERE name ILIKE ?
        LIMIT 50
    """, [f"%{search}%"])
    table = []
    for r in rows:
        table.append({
            "Name": r[0],
            "Approach Date": r[1],
            "Hazardous": r[2],
            "Max Diameter (m)": r[3],
            "Miss Distance (km)": r[4],
            "Impact Scale": r[5],
        })
    st.write(f"Found {len(table)} result(s)")
    st.dataframe(table, use_container_width=True)
