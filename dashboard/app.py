import streamlit as st
import plotly.express as px
import pandas as pd
from data_loader import load_gold_data

st.set_page_config(page_title="Tamil Nadu Election Analytics", page_icon="📊", layout="wide")

st.title("YouTube Election Analytics Dashboard 📊")
st.markdown("### Analyzing YouTube Data for Tamil Nadu Election Prediction")

prediction_df, mapping_df, sentiment_report = load_gold_data()

if prediction_df is None or mapping_df is None:
    st.warning("No data found in the `data/gold/` directory. Please run the data pipeline first.")
    st.stop()

# --- AI Sentiment Analysis Report ---
if sentiment_report:
    with st.expander("🤖 AI Qualitative Sentiment Analysis Report", expanded=True):
        st.markdown(sentiment_report)
    st.markdown("---")

# --- KPI Cards ---
st.header("Key Performance Indicators")
col1, col2, col3, col4 = st.columns(4)

total_videos = prediction_df['total_videos'].sum()
total_views = prediction_df['total_views'].sum()
total_likes = prediction_df['total_likes'].sum()
total_momentum = prediction_df['total_momentum_score'].sum()

col1.metric("Total Videos Processed", f"{total_videos:,}")
col2.metric("Total Views", f"{total_views:,.0f}")
col3.metric("Total Likes", f"{total_likes:,.0f}")
col4.metric("Total Momentum Score", f"{total_momentum:,.0f}")

st.markdown("---")

# --- Ranking and Metrics Table ---
st.header("Predicted Election Ranking")
st.markdown("Rankings are based on the calculated momentum score (Views + Likes + Comments).")

# Sorting by rank
prediction_df = prediction_df.sort_values("predicted_rank")

# Select relevant columns for display
display_df = prediction_df[['predicted_rank', 'political_party', 'total_videos', 'total_momentum_score', 'avg_momentum_per_video']]
display_df.columns = ['Rank', 'Political Party', 'Total Videos', 'Total Momentum', 'Avg Momentum / Video']
st.dataframe(display_df, hide_index=True, use_container_width=True)

st.markdown("---")

# --- Analytical Graphs ---
st.header("Analytical Insights")

col_a, col_b = st.columns(2)

with col_a:
    st.subheader("Total Momentum by Party")
    fig_momentum = px.bar(
        prediction_df, 
        x='political_party', 
        y='total_momentum_score',
        color='political_party',
        title="Momentum Comparison",
        labels={'total_momentum_score': 'Total Momentum Score', 'political_party': 'Party'}
    )
    st.plotly_chart(fig_momentum, use_container_width=True)

with col_b:
    st.subheader("Video Volume Distribution")
    fig_pie = px.pie(
        prediction_df, 
        names='political_party', 
        values='total_videos',
        title="Videos per Party",
        hole=0.4
    )
    st.plotly_chart(fig_pie, use_container_width=True)


# --- Time Series Analysis ---
st.header("Engagement Over Time")
if 'published_at' in mapping_df.columns:
    # Convert to datetime
    mapping_df['published_at'] = pd.to_datetime(mapping_df['published_at'])
    mapping_df['date'] = mapping_df['published_at'].dt.date
    
    # Group by date and party
    daily_views = mapping_df.groupby(['date', 'political_party'])['view_count'].sum().reset_index()
    
    fig_time = px.line(
        daily_views, 
        x='date', 
        y='view_count', 
        color='political_party',
        title="Daily Views by Party",
        labels={'view_count': 'Total Views', 'date': 'Date', 'political_party': 'Party'}
    )
    st.plotly_chart(fig_time, use_container_width=True)
else:
    st.info("Time series data not available.")

# --- Top Videos ---
st.header("Top Performing Videos")
top_n = st.slider("Select number of top videos to display", min_value=5, max_value=50, value=10)

if 'view_count' in mapping_df.columns:
    top_videos = mapping_df.nlargest(top_n, 'view_count')
    display_videos = top_videos[['title', 'channel_title', 'political_party', 'view_count', 'like_count']]
    display_videos.columns = ['Video Title', 'Channel', 'Party', 'Views', 'Likes']
    st.dataframe(display_videos, hide_index=True, use_container_width=True)
else:
    st.info("Video level metrics not available.")

