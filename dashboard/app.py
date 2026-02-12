import streamlit as st
import requests
import pandas as pd
import plotly.express as px

# Configuration
API_URL = "http://localhost:8000/api/v1"

st.set_page_config(
    page_title="Movie Recommender Dashboard",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 Movie Recommender & Analytics")

# Sidebar for navigation
page = st.sidebar.selectbox("Choose a page", ["Recommendations", "Analytics"])

if page == "Recommendations":
    st.header("Movie Recommendations")
    st.markdown("Enter a movie you like, and we'll recommend similar ones!")

    movie_title = st.text_input("Enter Movie Title", placeholder="e.g., Toy Story")
    
    if st.button("Get Recommendations"):
        if movie_title:
            try:
                response = requests.post(
                    f"{API_URL}/recommendations/similar",
                    json={"title": movie_title, "top_k": 10}
                )
                
                if response.status_code == 200:
                    recommendations = response.json()
                    
                    if recommendations:
                        st.success(f"Found {len(recommendations)} recommendations similar to '{movie_title}':")
                        
                        # Display as a clean table or cards
                        rec_df = pd.DataFrame(recommendations)
                        st.dataframe(
                            rec_df[['title', 'genres', 'score']],
                            column_config={
                                "title": "Movie Title",
                                "genres": "Genres",
                                "score": st.column_config.ProgressColumn(
                                    "Similarity Score",
                                    help="How similar this movie is to your input",
                                    format="%.2f",
                                    min_value=0,
                                    max_value=1,
                                ),
                            },
                            hide_index=True,
                            use_container_width=True
                        )
                    else:
                        st.warning("No recommendations found. Try a different movie title.")
                elif response.status_code == 404:
                    st.error(f"Movie '{movie_title}' not found in our database.")
                else:
                    st.error(f"Error: {response.text}")
            except Exception as e:
                st.error(f"Failed to connect to API: {e}")
        else:
            st.warning("Please enter a movie title.")

elif page == "Analytics":
    st.header("System Analytics")
    
    try:
        # 1. General Summary
        summary_response = requests.get(f"{API_URL}/analytics/summary")
        if summary_response.status_code == 200:
            data = summary_response.json()
            
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Users", data['total_users'])
            col2.metric("Total Movies", data['total_movies'])
            col3.metric("Total Ratings", data['total_ratings'])
            
            col4, col5 = st.columns(2)
            col4.metric("Avg Rating", f"{data['avg_rating']:.2f}")
            col5.metric("Avg Ratings/User", f"{data['avg_ratings_per_user']:.1f}")
            
        # 2. Detailed Stats
        stats_response = requests.get(f"{API_URL}/analytics/stats")
        if stats_response.status_code == 200:
            stats = stats_response.json()
            
            # Genre Distribution Chart
            st.subheader("Genre Distribution")
            genres = stats['genre_distribution']
            genre_df = pd.DataFrame(list(genres.items()), columns=['Genre', 'Count'])
            fig_genres = px.bar(genre_df, x='Genre', y='Count', title="Movies per Genre")
            st.plotly_chart(fig_genres, use_container_width=True)
            
            # Top Rated Movies Table
            st.subheader("Top Rated Movies (Min 10 ratings)")
            top_movies = stats['top_rated_movies']
            st.dataframe(pd.DataFrame(top_movies), use_container_width=True)
            
    except Exception as e:
        st.error(f"Failed to fetch analytics: {e}")
