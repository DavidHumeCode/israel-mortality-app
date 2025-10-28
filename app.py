# --- Step 1: Import the necessary libraries ---
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px

# --- Step 2: Set up the page configuration ---
st.set_page_config(
    page_title="Israel Cause of Death Analysis | ניתוח סיבות מוות בישראל",
    layout="wide"
)

# --- Step 3: Function to load our filter options from DuckDB ---
@st.cache_data
def get_filter_options():
    """Connects to DuckDB and fetches unique values for the sidebar filters."""
    con = duckdb.connect("causes_of_death.duckdb")
    
    # Fetch options for all filters
    populations_df = con.execute("SELECT DISTINCT Population FROM deaths ORDER BY Population;").df()
    genders_df = con.execute("SELECT DISTINCT Gender FROM deaths ORDER BY Gender;").df()
    # IMPORTANT: Fetch BOTH English and Hebrew cause names
    causes_df = con.execute("SELECT DISTINCT Cause_Eng, Cause_Heb FROM deaths ORDER BY Cause_Eng;").df()
    min_year, max_year = con.execute("SELECT MIN(Year), MAX(Year) FROM deaths;").fetchone()
    
    con.close()
    
    # Clean up any invalid "causes" that are actually section headers
    invalid_causes = ['Males', 'Females', 'Jews', 'Arabs', 'All population']
    causes_df = causes_df[~causes_df['Cause_Eng'].isin(invalid_causes)]
    
    return populations_df['Population'].tolist(), genders_df['Gender'].tolist(), causes_df, min_year, max_year

# --- Load the filter options ---
populations, genders, causes_df, min_year, max_year = get_filter_options()

# --- ADJUSTED: Insert "Cancer (All)" intelligently before the first cancer option ---

# Define the names for our special option
CANCER_ALL_ENG = "Cancer (All)"
CANCER_ALL_HEB = "סרטן (כללי)"

# Create the new row as a one-row DataFrame
new_cause_row = pd.DataFrame([
    {'Cause_Eng': CANCER_ALL_ENG, 'Cause_Heb': CANCER_ALL_HEB}
])

# Find the integer position (index) of the first row containing 'Cancer'
try:
    # .str.contains('Cancer') creates a True/False series
    # .idxmax() finds the index label of the first True value
    first_cancer_index_label = causes_df['Cause_Eng'].str.contains('Cancer').idxmax()
    # .get_loc() converts the index label to its integer position
    first_cancer_pos = causes_df.index.get_loc(first_cancer_index_label)
except ValueError:
    # If no cause contains 'Cancer', we'll just insert it at the top as a fallback
    first_cancer_pos = 0

# Split the original DataFrame into two parts at the target position
df_before = causes_df.iloc[:first_cancer_pos]
df_after = causes_df.iloc[first_cancer_pos:]

# Concatenate the three parts together in the correct order to "insert" the new row
causes_df = pd.concat([df_before, new_cause_row, df_after], ignore_index=True)


# --- Step 4: Language Selection and Translation Dictionary ---
st.sidebar.header("Language / שפה")
language_selection = st.sidebar.radio("", ["English", "עברית"], horizontal=True)

# Dictionary for all UI text (shortened for brevity, but it's the full dictionary)
UI_TEXT = {
    "English": {
        "title": "Analysis of Mortality Rates in Israel (1998-2022)",
        "intro": "Use the controls in the sidebar to filter the data. **All rates are per 100,000 residents.**",
        "controls_header": "User Controls", "view_select_label": "Select View", "views": ["Trend Analysis", "Top N Ranking"],
        "pop_label": "Select Population(s)", "gender_label": "Select Gender(s)", "cause_label": "Select Cause(s) of Death (max 5)",
        "year_range_label": "Select Year Range", "top_n_year_label": "Select Year", "top_n_pop_label": "Select Population",
        "top_n_gender_label": "Select Gender", "top_n_label": "Select Top N", "warning": "Please select at least one option for each filter.",
        "no_data": "No data available for the selected filters.", "trend_title": "Mortality Rate Trends",
        "top_n_title": "Top {n} Causes of Death for {pop} - {gender} in {year}", "rate_axis": "Rate per 100,000",
        "cause_axis": "Cause of Death", "year_axis": "Year"
    },
    "עברית": {
        "title": "ניתוח שיעורי תמותה בישראל (1998-2022)",
        "intro": "השתמש בפקדים שבסרגל הצד כדי לסנן את הנתונים. **כל השיעורים הם ל-100,000 תושבים.**",
        "controls_header": "פקדי משתמש", "view_select_label": "בחר תצוגה", "views": ["ניתוח מגמות", "דירוג N הגבוהים ביותר"],
        "pop_label": "בחר אוכלוסייה", "gender_label": "בחר מין", "cause_label": "בחר סיבת מוות (עד 5)",
        "year_range_label": "בחר טווח שנים", "top_n_year_label": "בחר שנה", "top_n_pop_label": "בחר אוכלוסייה",
        "top_n_gender_label": "בחר מין", "top_n_label": "בחר N מובילים", "warning": "אנא בחר לפחות אפשרות אחת בכל מסנן.",
        "no_data": "אין נתונים זמינים עבור הבחירות שבוצעו.", "trend_title": "מגמות שיעורי תמותה",
        "top_n_title": "{n} סיבות המוות המובילות עבור {pop} - {gender} בשנת {year}", "rate_axis": "שיעור ל-100,000",
        "cause_axis": "סיבת המוות", "year_axis": "שנה"
    }
}
LANG = UI_TEXT[language_selection]
cause_col = 'Cause_Eng' if language_selection == 'English' else 'Cause_Heb'
pop_col = 'Population'
gender_col = 'Gender'

# --- Step 5: Main Title and Intro ---
st.title(LANG["title"])
st.write(LANG["intro"])

# --- Step 6: Sidebar Controls ---
st.sidebar.header(LANG["controls_header"])
view_selection = st.sidebar.radio(
    label=LANG["view_select_label"],
    options=LANG["views"],
    horizontal=True
)
st.sidebar.markdown("---")

# Dynamic sidebar based on view
if view_selection == LANG["views"][0]: # Trend Analysis
    selected_populations = st.sidebar.multiselect(label=LANG["pop_label"], options=populations, default=['All'])
    selected_genders = st.sidebar.multiselect(label=LANG["gender_label"], options=genders, default=['Male', 'Female'])
    selected_causes = st.sidebar.multiselect(
        label=LANG["cause_label"],
        options=causes_df[cause_col],
        default=[CANCER_ALL_ENG if language_selection == 'English' else CANCER_ALL_HEB],
        max_selections=5
    )
    selected_years = st.sidebar.slider(LANG["year_range_label"], min_year, max_year, (min_year, max_year))

elif view_selection == LANG["views"][1]: # Top N Ranking
    selected_year_top_n = st.sidebar.selectbox(LANG["top_n_year_label"], list(range(max_year, min_year - 1, -1)))
    selected_pop_top_n = st.sidebar.selectbox(LANG["top_n_pop_label"], populations)
    selected_gender_top_n = st.sidebar.selectbox(LANG["top_n_gender_label"], genders)
    top_n = st.sidebar.number_input(LANG["top_n_label"], min_value=3, max_value=20, value=10)

# --- Data Source Attribution ---
st.sidebar.markdown("---")
st.sidebar.markdown(
    """
    **Data Source:**<br>
    <a href="https://www.cbs.gov.il/he/subjects/Pages/%D7%A1%D7%99%D7%91%D7%95%D7%AA-%D7%9E%D7%95%D7%95%D7%AA.aspx" target="_blank">
    שיעורי תמותה גולמיים, לפי סיבה,<br>קבוצת אוכלוסייה ומין, 1998-2022
    </a>
    """,
    unsafe_allow_html=True
)
st.sidebar.markdown("Publication Date: 31 December 2024")

# --- Step 7: Main Panel Logic ---
con = duckdb.connect("causes_of_death.duckdb", read_only=True)

if view_selection == LANG["views"][0]: # Trend Analysis
    if not selected_populations or not selected_genders or not selected_causes:
        st.warning(LANG["warning"])
    else:
        # Separate normal and special causes
        special_causes = [c for c in selected_causes if c in [CANCER_ALL_ENG, CANCER_ALL_HEB]]
        normal_causes = [c for c in selected_causes if c not in [CANCER_ALL_ENG, CANCER_ALL_HEB]]
        results_dfs = []

        # Query for special "Cancer (All)" cause
        if special_causes:
            cancer_where_clauses = [
                f"{pop_col} IN {tuple(selected_populations)}", f"{gender_col} IN {tuple(selected_genders)}",
                "(Cause_Eng LIKE '%Cancer%' OR Cause_Eng LIKE '%malignant%')",
                f"Year BETWEEN {selected_years[0]} AND {selected_years[1]}"
            ]
            cancer_query = f"""
            SELECT Year, Population, Gender, SUM(Rate) AS Rate, '{CANCER_ALL_ENG}' AS Cause_Eng, '{CANCER_ALL_HEB}' AS Cause_Heb
            FROM deaths WHERE {' AND '.join(cancer_where_clauses)}
            GROUP BY Year, Population, Gender
            """
            cancer_df = con.sql(cancer_query).df()
            results_dfs.append(cancer_df)

        # Query for normal causes
        if normal_causes:
            normal_where_clauses = [
                f"{pop_col} IN {tuple(selected_populations)}", f"{gender_col} IN {tuple(selected_genders)}",
                f"{cause_col} IN {tuple(normal_causes)}", f"Year BETWEEN {selected_years[0]} AND {selected_years[1]}"
            ]
            normal_query = "SELECT * FROM deaths WHERE " + " AND ".join(normal_where_clauses)
            normal_df = con.sql(normal_query).df()
            results_dfs.append(normal_df)

        # Combine results
        results_df = pd.concat(results_dfs, ignore_index=True) if results_dfs else pd.DataFrame()

        if results_df.empty:
            st.info(LANG["no_data"])
        else:
            results_df['CauseDisplay'] = results_df[cause_col]
            results_df['Legend'] = (results_df['Population'].astype(str) + ' - ' +
                                    results_df['Gender'].astype(str) + ' - ' +
                                    results_df['CauseDisplay'].astype(str))
            fig = px.line(results_df, x="Year", y="Rate", color="Legend", title=LANG["trend_title"], labels={"Year": LANG["year_axis"], "Rate": LANG["rate_axis"]})
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(results_df)

elif view_selection == LANG["views"][1]: # Top N Ranking
    st.header(LANG["top_n_title"].format(n=top_n, pop=selected_pop_top_n, gender=selected_gender_top_n, year=selected_year_top_n))
    top_n_query = f"""
    SELECT {cause_col} AS CauseDisplay, Rate FROM deaths
    WHERE Year = {selected_year_top_n} AND {pop_col} = '{selected_pop_top_n}' AND {gender_col} = '{selected_gender_top_n}'
    ORDER BY Rate DESC NULLS LAST LIMIT {top_n};
    """
    top_n_df = con.sql(top_n_query).df()
    
    if top_n_df.empty:
        st.info(LANG["no_data"])
    else:
        fig = px.bar(
            top_n_df, x="CauseDisplay", y="Rate", title=LANG["top_n_title"].format(n=top_n, pop=selected_pop_top_n, gender=selected_gender_top_n, year=selected_year_top_n),
            labels={"CauseDisplay": LANG["cause_axis"], "Rate": LANG["rate_axis"]},
            category_orders={"CauseDisplay": top_n_df['CauseDisplay'].tolist()}
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(top_n_df)
        
con.close()