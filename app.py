"""Replay the next-day forecasts from analysis.ipynb. Run with: streamlit run app.py"""
from datetime import time

import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8a8a8a"

st.set_page_config(page_title="Melbourne foot traffic", layout="wide")


@st.cache_data
def load():
    sensors = pd.read_csv("data/sensors.csv").rename(columns={"sensor_description": "place"})
    shared = sensors.place.duplicated(keep=False)  # some sensors have the same name
    sensors.loc[shared, "place"] += " (sensor " + sensors.location_id[shared].astype(str) + ")"
    return pd.read_parquet("data/forecasts.parquet").merge(sensors, on="location_id", validate="m:1")


df = load()
st.title("How busy will Melbourne be tomorrow?")
st.caption("A replay of forecasts made the day before, June to December 2026. The model never saw these days in training.")

left, right = st.columns(2)
first, last = df.date.min().date(), df.date.max().date()
day = left.date_input("Day", value=pd.Timestamp("2026-10-16").date(), min_value=first, max_value=last)
hour = right.slider("Hour", value=time(17), min_value=time(0), max_value=time(23), step=pd.Timedelta(hours=1).to_pytimedelta(), format="HH:mm").hour

today = df[df.date == pd.Timestamp(day)]
now = today[today.hour == hour]
if now.empty:
    st.warning("No sensor has data for that hour. Try another.")
    st.stop()

a, b, c = st.columns(3)
a.metric("Forecast, all sensors", f"{now.forecast.sum():,.0f}")
b.metric("Counted", f"{now.actual.sum():,.0f}")
c.metric("Error that day, % of foot traffic", f"{(today.forecast - today.actual).abs().sum() / today.actual.sum():.0%}")

points = now.assign(radius=12 + now.forecast**0.5 * 2.2, forecast_text=now.forecast.map("{:,.0f}".format), actual_text=now.actual.map("{:,.0f}".format))
st.pydeck_chart(pdk.Deck(
    layers=[pdk.Layer("ScatterplotLayer", points[["longitude", "latitude", "radius", "place", "forecast_text", "actual_text"]],
                      get_position=["longitude", "latitude"], get_radius="radius", get_fill_color=[37, 125, 224, 150],
                      get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=1, pickable=True)],
    initial_view_state=pdk.ViewState(latitude=-37.812, longitude=144.96, zoom=13.2),
    tooltip={"text": "{place}\nForecast {forecast_text}\nCounted {actual_text}"},
))
st.caption("Bigger circles mean more people forecast. Hover over one for the numbers.")

places = sorted(today.place.unique())
place = st.selectbox("Look at one place", places, index=places.index("Town Hall (West)") if "Town Hall (West)" in places else 0)
one = today[today.place == place].sort_values("hour")

fig = go.Figure()
fig.add_scatter(x=one.hour, y=one.high, line_width=0, showlegend=False, hoverinfo="skip")
fig.add_scatter(x=one.hour, y=one.low, line_width=0, fill="tonexty", fillcolor="rgba(37,125,224,0.18)", name="80% range", hoverinfo="skip")
fig.add_scatter(x=one.hour, y=one.average, name="Four-week average", line=dict(color=GREY, width=2, dash="dot"))
fig.add_scatter(x=one.hour, y=one.forecast, name="Forecast", line=dict(color=BLUE, width=2))
fig.add_scatter(x=one.hour, y=one.actual, name="Counted", mode="lines+markers", line=dict(color=ORANGE, width=2))
fig.update_layout(hovermode="x unified", yaxis_title="People per hour", xaxis=dict(title="Hour of day", dtick=3), yaxis_rangemode="tozero",
                  legend=dict(orientation="h", y=1.1), margin=dict(t=30, b=10), height=380)
st.plotly_chart(fig)

with st.expander("See the numbers"):
    st.dataframe(one[["hour", "forecast", "low", "high", "average", "actual"]], hide_index=True)

st.caption("Counts: City of Melbourne (CC BY 4.0). Weather: Open-Meteo.com (CC BY 4.0).")
