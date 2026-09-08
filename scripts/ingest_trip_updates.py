import os
import requests
import json
import streamlit as st
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import Json
import time

load_dotenv()

def request():
    api_key = os.environ["API_KEY"]
    agency_key = "lametro"
    url = f"https://api.goswift.ly/real-time/{agency_key}/gtfs-rt-trip-updates?format=json"

    headers = {
        "Accept": "application/json, application/json; charset=utf-8",
        "Authorization": api_key
    }

    response = requests.get(url, headers=headers)

    try:
        data = response.json()
        print(json.dumps(data["entity"][:2], indent=2))
        print(json.dumps(data["header"]))
        return data
    except:
        print(response.text)

def get_connection():
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"]
    )
    return conn


def insert_raw_poll(conn, feed_timestamp, payload):
    cursor = conn.cursor()

    cursor.execute(
        'INSERT INTO raw_trip_updates (feed_timestamp, payload_data) VALUES (to_timestamp(%s), %s)',
        (feed_timestamp, Json(payload))
    )

    conn.commit()
    cursor.close()

def main ():
    conn = get_connection()
    try:    
        while True: 
            data = request()
            if data is not None: 
                insert_raw_poll(conn, data["header"]["timestamp"], data)
            else:
                print("Skipped insert, request() returned no data! ")
            time.sleep(10 * 60)
    except KeyboardInterrupt:
        print("Stopping poll loop :0 !")
    finally: 
        conn.close()
    return
if __name__ == '__main__':
    main()
