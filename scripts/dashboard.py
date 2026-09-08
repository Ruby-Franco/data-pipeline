import os
import psycopg2
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"]
    )

st.set_page_config(page_title="LA Metro Real-Time Pipeline", layout="wide")
st.title("LA Metro Real-Time Pipeline")
st.caption("Live GTFS-Realtime trip updates, ingested from Swiftly into PostgreSQL database")

conn = get_connection()

sneakpeak_df = pd.read_sql(
    "SELECT jsonb_array_length(payload_data->'entity') AS trip_count FROM raw_trip_updates WHERE poll_id = (SELECT MAX(poll_id) FROM raw_trip_updates)", 
    conn
)


polls_df = pd.read_sql(
    "SELECT poll_id, polled_at, feed_timestamp FROM raw_trip_updates ORDER BY poll_id",
    conn
)

col1, col2 , col3 = st.columns(3)
col1.metric("Total Polls Collected", len(polls_df))

if len(polls_df) > 0:
    span = polls_df["polled_at"].max() - polls_df["polled_at"].min()
    col3.metric("Total Time Covered", str(span))
    col2.metric("Trips in Latest Poll", sneakpeak_df["trip_count"][0])
   # col3.metric("Most Recent Poll", polls_df["polled_at"].max().strftime("%Y-%m-%d %H:%M:%S"))


st.subheader("Active Trips Per Poll Over Time")

trip_counts_df = pd.read_sql(
    "SELECT poll_id, jsonb_array_length(payload_data->'entity') AS trip_count FROM raw_trip_updates ORDER BY poll_id",
    conn
)

st.line_chart(trip_counts_df.set_index("poll_id")["trip_count"])

st.subheader("Busiest Routes (Latest Poll)")
routes_df = pd.read_sql(
    """
    SELECT trip -> 'tripUpdate' -> 'trip' ->> 'routeId' AS route_id, COUNT(*) AS trip_count
    FROM (
        SELECT jsonb_array_elements(payload_data->'entity') AS trip
        FROM raw_trip_updates
        WHERE poll_id = (SELECT MAX(poll_id) FROM raw_trip_updates)
    ) t
    GROUP BY route_id
    ORDER BY trip_count DESC
    LIMIT 10
    """,
    conn
)
st.bar_chart(routes_df.set_index("route_id")["trip_count"], height=350)

st.subheader("Raw Poll Log")
st.dataframe(polls_df, use_container_width=True)

conn.close()
