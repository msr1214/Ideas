import streamlit as st
import pandas as pd
import os
from datetime import datetime

# --- CONFIGURATION & CONSTANTS ---
EXCEL_FILE = "nielsen_ideas.xlsx"
CATEGORIES = ["Audience Measurement", "Data Science", "Operations", "Product/Tech", "Client Success", "Culture & Fun"]

# --- HELPER FUNCTIONS ---
def load_data():
    """Loads ideas from the Excel file or creates a new DataFrame if it doesn't exist."""
    if os.path.exists(EXCEL_FILE):
        try:
            df = pd.read_excel(EXCEL_FILE)
            # Ensure correct data types
            df['Upvotes'] = df['Upvotes'].astype(int)
            df['Downvotes'] = df['Downvotes'].astype(int)
            df['Net_Score'] = df['Net_Score'].astype(int)
            return df
        except Exception as e:
            st.error(f"Error loading Excel file: {e}")
            return create_empty_df()
    else:
        return create_empty_df()

def create_empty_df():
    """Creates an empty DataFrame with the required schema."""
    return pd.DataFrame(columns=["ID", "Timestamp", "User_Name", "Category", "Idea_Title", "Idea_Description", "Upvotes", "Downvotes", "Net_Score"])

def save_data(df):
    """Saves the DataFrame back to the local Excel sheet."""
    try:
        df.to_excel(EXCEL_FILE, index=False)
    except Exception as e:
        st.error(f"Error saving to Excel: {e}")

# --- APP INITIALIZATION ---
st.set_page_config(page_title="Nielsen Idea Share", page_icon="💡", layout="wide")
df = load_data()

# Initialize session state for tracking if a user voted during this session
# (Prevents immediate accidental double-voting, though a real app would use user authentication)
if 'voted_ids' not in st.session_state:
    st.session_state.voted_ids = set()

# --- HEADER ---
st.title("💡 Nielsen Innovation Hub")
st.markdown("Share your ideas, upvote your colleagues' pitches, and collaborate across teams!")
st.write("---")

# --- SIDEBAR: SUBMIT NEW IDEA ---
st.sidebar.header("Submit a New Idea")
with st.sidebar.form(key="idea_form", clear_on_submit=True):
    user_name = st.text_input("Your Name *", placeholder="e.g., Jane Doe")
    idea_title = st.text_input("Idea Title *", placeholder="Brief, catchy title")
    idea_category = st.selectbox("Category", CATEGORIES)
    idea_desc = st.text_area("Description *", placeholder="Explain your idea, the problem it solves, and its impact...")
    
    submit_button = st.form_submit_button("Post Idea")

if submit_button:
    if not user_name.strip() or not idea_title.strip() or not idea_desc.strip():
        st.sidebar.error("Please fill out all mandatory fields (*).")
    else:
        # Generate a unique ID based on current timestamp
        new_id = int(datetime.now().timestamp() * 1000)
        new_row = {
            "ID": new_id,
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "User_Name": user_name.strip(),
            "Category": idea_category,
            "Idea_Title": idea_title.strip(),
            "Idea_Description": idea_desc.strip(),
            "Upvotes": 0,
            "Downvotes": 0,
            "Net_Score": 0
        }
        
        # Append and save
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        save_data(df)
        st.sidebar.success("Idea submitted successfully! Refreshing feed...")
        st.rerun()

# --- MAIN PAGE: SEARCH, FILTER & SORT ---
col_search, col_filter = st.columns([2, 1])

with col_search:
    search_query = st.text_input("🔍 Search ideas by title or description", placeholder="Type to search...")

with col_filter:
    filter_category = st.selectbox("📂 Filter by Category", ["All Categories"] + CATEGORIES)

# Apply Filters
filtered_df = df.copy()
if filter_category != "All Categories":
    filtered_df = filtered_df[filtered_df["Category"] == filter_category]
if search_query:
    filtered_df = filtered_df[
        filtered_df["Idea_Title"].str.contains(search_query, case=False, na=False) | 
        filtered_df["Idea_Description"].str.contains(search_query, case=False, na=False)
    ]

# Sort: Highest Net Score first, then newest first
filtered_df = filtered_df.sort_values(by=["Net_Score", "Timestamp"], ascending=[False, False])

# --- MAIN PAGE: DISPLAY IDEAS ---
st.subheader(f"Top Ideas ({len(filtered_df)})")

if filtered_df.empty:
    st.info("No ideas found. Be the first to submit one in the sidebar!")
else:
    for idx, row in filtered_df.iterrows():
        idea_id = row["ID"]
        
        # Unique key identifier for buttons
        up_key = f"up_{idea_id}"
        down_key = f"down_{idea_id}"
        
        # Container style for each idea card
        with st.container(border=True):
            col_vote, col_content = st.columns([1, 8])
            
            # Left column: Voting UI
            with col_vote:
                st.markdown(f"<h3 style='text-align: center; margin: 0;'>{row['Net_Score']}</h3>", unsafe_allow_html=True)
                st.markdown("<p style='text-align: center; font-size: 0.8rem; color: gray; margin: 0;'>Score</p>", unsafe_allow_html=True)
                
                st.write("") # Spacer
                
                # Check if voted in this session to grey them out or handle logically
                disable_votes = idea_id in st.session_state.voted_ids
                
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("👍", key=up_key, disabled=disable_votes, use_container_width=True):
                        df.loc[df["ID"] == idea_id, "Upvotes"] += 1
                        df.loc[df["ID"] == idea_id, "Net_Score"] = df.loc[df["ID"] == idea_id, "Upvotes"] - df.loc[df["ID"] == idea_id, "Downvotes"]
                        save_data(df)
                        st.session_state.voted_ids.add(idea_id)
                        st.rerun()
                with c2:
                    if st.button("👎", key=down_key, disabled=disable_votes, use_container_width=True):
                        df.loc[df["ID"] == idea_id, "Downvotes"] += 1
                        df.loc[df["ID"] == idea_id, "Net_Score"] = df.loc[df["ID"] == idea_id, "Upvotes"] - df.loc[df["ID"] == idea_id, "Downvotes"]
                        save_data(df)
                        st.session_state.voted_ids.add(idea_id)
                        st.rerun()
            
            # Right column: Content display
            with col_content:
                st.markdown(f"### {row['Idea_Title']}")
                st.markdown(f"**Submitted by:** {row['User_Name']} | **Category:** `{row['Category']}` | **Date:** {row['Timestamp']}")
                st.write(row['Idea_Description'])
                
                # Small metric footer
                st.caption(f"📊 Total breakdown: Upvotes: {row['Upvotes']} | Downvotes: {row['Downvotes']}")