import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Statistiky zkoušek ČR",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for white/blue/grey theme
st.markdown("""
<style>
    .main {
        background-color: #f8fafc;
    }
    .stButton>button {
        width: 100%;
        background-color: #3b82f6;
        color: white;
        border: none;
        padding: 1rem 2rem;
        border-radius: 0.5rem;
        font-size: 1.1rem;
        font-weight: 500;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        background-color: #2563eb;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .big-option-button {
        background-color: white;
        border: 2px solid #e2e8f0;
        padding: 2rem;
        border-radius: 1rem;
        text-align: center;
        cursor: pointer;
        transition: all 0.3s;
        margin: 1rem 0;
    }
    .big-option-button:hover {
        border-color: #3b82f6;
        box-shadow: 0 4px 12px rgba(59,130,246,0.2);
    }
    h1 {
        color: #1e293b;
        text-align: center;
        margin-bottom: 2rem;
    }
    h2 {
        color: #1e293b;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    .stat-card {
        background-color: white;
        padding: 1.5rem;
        border-radius: 0.75rem;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .prediction-result {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        padding: 2rem;
        border-radius: 1rem;
        text-align: center;
        margin: 2rem 0;
        box-shadow: 0 4px 12px rgba(59,130,246,0.3);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'exam_type' not in st.session_state:
    st.session_state.exam_type = None
if 'interest_type' not in st.session_state:
    st.session_state.interest_type = None

# Mock data
def get_mock_data():
    years = [2020, 2021, 2022, 2023, 2024]
    
    year_stats = pd.DataFrame({
        'Rok': years,
        'Průměrné skóre': [76.2, 78.1, 79.5, 80.3, 81.7],
        'Účastníci': [45230, 47850, 49120, 50340, 51890],
        'Úspěšnost (%)': [82.5, 84.3, 85.7, 86.2, 87.4]
    })
    
    schools = pd.DataFrame({
        'Škola': ['Gymnázium Praha 1', 'Gymnázium Brno', 'Střední škola Ostrava', 'Gymnázium Plzeň', 'Střední škola Liberec'],
        'Lokalita': ['Praha', 'Brno', 'Ostrava', 'Plzeň', 'Liberec'],
        'Průměrné skóre': [85.3, 82.7, 78.5, 81.2, 76.8],
        'Počet studentů': [245, 198, 312, 176, 203]
    })
    
    locations = pd.DataFrame({
        'Město': ['Praha', 'Brno', 'Ostrava', 'Plzeň', 'Liberec'],
        'Kraj': ['Hlavní město Praha', 'Jihomoravský kraj', 'Moravskoslezský kraj', 'Plzeňský kraj', 'Liberecký kraj'],
        'Průměrné skóre': [83.5, 81.2, 78.9, 80.1, 77.5],
        'Počet škol': [45, 32, 28, 18, 15]
    })
    
    tasks = pd.DataFrame({
        'Číslo úlohy': [1, 2, 3, 4, 5],
        'Předmět': ['Matematika', 'Matematika', 'Český jazyk', 'Český jazyk', 'Angličtina'],
        'Obtížnost': ['Střední', 'Těžká', 'Lehká', 'Střední', 'Střední'],
        'Úspěšnost (%)': [72.5, 45.8, 88.3, 65.2, 71.4],
        'Správná odpověď': ['B', 'C', 'A', 'D', 'B']
    })
    
    return year_stats, schools, locations, tasks

# Navigation functions
def go_to_page(page_name, exam_type=None, interest_type=None):
    st.session_state.page = page_name
    if exam_type:
        st.session_state.exam_type = exam_type
    if interest_type:
        st.session_state.interest_type = interest_type
    st.rerun()

def go_back():
    if st.session_state.page == 'data_view':
        st.session_state.page = 'interest_selection'
    elif st.session_state.page == 'interest_selection':
        st.session_state.page = 'home'
        st.session_state.exam_type = None
    elif st.session_state.page == 'quiz':
        st.session_state.page = 'interest_selection'
    st.rerun()

# Page 1: Home - Choose exam type
def home_page():
    st.title("📊 Statistiky zkoušek ČR")
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### Vyberte typ dat, která chcete analyzovat")
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("🎓 Maturitní zkoušky", key="mat", use_container_width=True):
            go_to_page('interest_selection', 'maturitni')
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("📚 Přijímací zkoušky", key="prij", use_container_width=True):
            go_to_page('interest_selection', 'prijimaci')
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("📋 Data z přihlášek", key="prihl", use_container_width=True):
            go_to_page('interest_selection', 'prihlasky')

# Page 2: Interest Selection
def interest_selection_page():
    st.button("← Zpět", on_click=go_back, key="back1")
    
    st.title(f"{'🎓 Maturitní zkoušky' if st.session_state.exam_type == 'maturitni' else '📚 Přijímací zkoušky' if st.session_state.exam_type == 'prijimaci' else '📋 Data z přihlášek'}")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## Co vás zajímá?")
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Main data exploration options
        st.markdown("#### 📊 Prohlížení statistik")
        
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("📍 Lokality", use_container_width=True):
                go_to_page('data_view', interest_type='locations')
            if st.button("📝 Úlohy a jejich řešení", use_container_width=True):
                go_to_page('data_view', interest_type='tasks')
        with col_b:
            if st.button("🏫 Školy", use_container_width=True):
                go_to_page('data_view', interest_type='schools')
            if st.button("📈 Celkový přehled", use_container_width=True):
                go_to_page('data_view', interest_type='overview')
        
        st.markdown("<br><br>", unsafe_allow_html=True)
        
        # Quiz/Prediction section
        st.markdown("#### 🎯 Predikce a analýza")
        
        if st.button("🔮 Kalkulačka bodů a percentilů", use_container_width=True):
            go_to_page('quiz', interest_type='calculator')

# Page 3: Data View
def data_view_page():
    st.button("← Zpět", on_click=go_back, key="back2")
    
    year_stats, schools, locations, tasks = get_mock_data()
    
    interest = st.session_state.interest_type
    exam_type = st.session_state.exam_type
    
    # Sidebar for year selection
    with st.sidebar:
        st.markdown("### 📅 Filtry")
        selected_years = st.multiselect(
            "Vyberte rok/roky",
            [2020, 2021, 2022, 2023, 2024],
            default=[2024]
        )
    
    # Overview
    if interest == 'overview':
        st.title("📈 Celkový přehled")
        
        # Key metrics
        latest_year = year_stats[year_stats['Rok'] == 2024].iloc[0]
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Rok", "2024")
        with col2:
            st.metric("Průměrné skóre", f"{latest_year['Průměrné skóre']}%")
        with col3:
            st.metric("Celkem účastníků", f"{latest_year['Účastníci']:,}")
        with col4:
            st.metric("Úspěšnost", f"{latest_year['Úspěšnost (%)']}%")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Trend over years
        filtered_stats = year_stats[year_stats['Rok'].isin(selected_years)]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=filtered_stats['Rok'], y=filtered_stats['Průměrné skóre'],
                                mode='lines+markers', name='Průměrné skóre',
                                line=dict(color='#3b82f6', width=3),
                                marker=dict(size=8)))
        fig.add_trace(go.Scatter(x=filtered_stats['Rok'], y=filtered_stats['Úspěšnost (%)'],
                                mode='lines+markers', name='Úspěšnost (%)',
                                line=dict(color='#10b981', width=3),
                                marker=dict(size=8)))
        fig.update_layout(title="Vývoj výsledků v čase", 
                         xaxis_title="Rok", yaxis_title="Hodnota",
                         template="plotly_white",
                         height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Data table
        st.markdown("### 📊 Detailní data")
        st.dataframe(filtered_stats, use_container_width=True)
    
    # Schools
    elif interest == 'schools':
        st.title("🏫 Statistiky škol")
        
        # Sort by score
        schools_sorted = schools.sort_values('Průměrné skóre', ascending=False)
        
        # Bar chart
        fig = px.bar(schools_sorted, x='Škola', y='Průměrné skóre',
                    color='Průměrné skóre',
                    color_continuous_scale=['#93c5fd', '#3b82f6', '#1e40af'],
                    title="Porovnání škol podle průměrného skóre")
        fig.update_layout(template="plotly_white", height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # School cards
        st.markdown("### 🏆 Žebříček škol")
        for idx, row in schools_sorted.iterrows():
            with st.container():
                col1, col2, col3 = st.columns([2, 1, 1])
                with col1:
                    st.markdown(f"**{row['Škola']}**")
                    st.caption(f"📍 {row['Lokalita']}")
                with col2:
                    st.metric("Průměr", f"{row['Průměrné skóre']}%")
                with col3:
                    st.metric("Studenti", row['Počet studentů'])
                st.progress(row['Průměrné skóre'] / 100)
                st.markdown("---")
    
    # Locations
    elif interest == 'locations':
        st.title("📍 Statistiky lokalit")
        
        # Map visualization (placeholder with bar chart)
        fig = px.bar(locations, x='Město', y='Průměrné skóre',
                    color='Průměrné skóre',
                    color_continuous_scale='Blues',
                    title="Průměrné skóre podle měst")
        fig.update_layout(template="plotly_white", height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Location details
        col1, col2 = st.columns(2)
        for idx, row in locations.iterrows():
            with col1 if idx % 2 == 0 else col2:
                with st.container():
                    st.markdown(f"### {row['Město']}")
                    st.caption(row['Kraj'])
                    st.metric("Průměrné skóre", f"{row['Průměrné skóre']}%")
                    st.metric("Počet škol", row['Počet škol'])
                    st.markdown("---")
    
    # Tasks
    elif interest == 'tasks':
        st.title("📝 Úlohy a jejich řešení")
        
        # Task selector
        col1, col2 = st.columns(2)
        with col1:
            selected_year_task = st.selectbox("Vyberte rok", [2024, 2023, 2022, 2021, 2020])
        with col2:
            selected_task_num = st.selectbox("Číslo úlohy", list(range(1, 11)))
        
        # Get task data (using mock data)
        if selected_task_num <= len(tasks):
            task = tasks.iloc[selected_task_num - 1]
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Task info
            col1, col2, col3 = st.columns(3)
            with col1:
                st.info(f"**Předmět:** {task['Předmět']}")
            with col2:
                difficulty_color = "🟢" if task['Obtížnost'] == 'Lehká' else "🟡" if task['Obtížnost'] == 'Střední' else "🔴"
                st.info(f"**Obtížnost:** {difficulty_color} {task['Obtížnost']}")
            with col3:
                st.success(f"**Správná odpověď:** {task['Správná odpověď']}")
            
            # PDF placeholder
            st.markdown("### 📄 Zadání úlohy")
            with st.container():
                st.markdown("""
                <div style='background-color: #f1f5f9; padding: 3rem; border-radius: 0.5rem; 
                            border: 2px dashed #cbd5e1; text-align: center;'>
                    <p style='color: #64748b; font-size: 1.1rem;'>📄 PDF zadání úlohy</p>
                    <p style='color: #94a3b8;'>Klikněte pro zobrazení</p>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Success rate
            st.markdown("### 📊 Statistika úspěšnosti")
            col1, col2 = st.columns([1, 3])
            with col1:
                st.metric("Úspěšnost", f"{task['Úspěšnost (%)']}%")
            with col2:
                st.progress(task['Úspěšnost (%)'] / 100)
            
            # AI Explanation
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("✨ Zobrazit AI řešení a vysvětlení", use_container_width=True):
                st.markdown("---")
                st.markdown("### 🤖 AI Řešení")
                
                with st.container():
                    st.markdown("""
                    <div style='background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%); 
                                padding: 2rem; border-radius: 1rem; border: 1px solid #93c5fd;'>
                    """, unsafe_allow_html=True)
                    
                    st.markdown("#### 📝 Postup řešení:")
                    st.markdown("""
                    1. **Analýza zadání** - Přečtěte si pozorně zadání a identifikujte klíčové informace
                    2. **Vyloučení odpovědí** - Analyzujte možnosti A, B, C, D a vyloučte nesprávné
                    3. **Aplikace znalostí** - Použijte relevantní vzorce nebo pravidla
                    4. **Výpočet** - Proveďte potřebné výpočty nebo logickou dedukci
                    5. **Ověření** - Zkontrolujte výsledek a porovnejte se správnou odpovědí
                    """)
                    
                    st.info(f"💡 **Správná odpověď je {task['Správná odpověď']}**. Tato úloha testuje znalosti z předmětu {task['Předmět']}.")
                    
                    st.warning("**Tip:** Pro úspěšné řešení podobných úloh je důležité procvičovat pravidelně a zaměřit se na pochopení principů.")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
        
        # Task comparison
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("### 📊 Porovnání úloh podle úspěšnosti")
        fig = px.bar(tasks, x='Číslo úlohy', y='Úspěšnost (%)',
                    color='Obtížnost',
                    color_discrete_map={'Lehká': '#10b981', 'Střední': '#f59e0b', 'Těžká': '#ef4444'},
                    title="Úspěšnost řešení jednotlivých úloh")
        fig.update_layout(template="plotly_white", height=400)
        st.plotly_chart(fig, use_container_width=True)

# Page 4: Quiz/Calculator
def quiz_page():
    st.button("← Zpět", on_click=go_back, key="back3")
    
    st.title("🔮 Kalkulačka bodů a percentilů")
    
    year_stats, schools, locations, tasks = get_mock_data()
    
    tab1, tab2 = st.tabs(["📍 Predikce bodů", "📊 Analýza percentilu"])
    
    # Tab 1: Predict points based on location/school
    with tab1:
        st.markdown("### Odhadněte své pravdě podobné bodové skóre")
        st.caption("Na základě vaší lokality a školy vypočítáme odhadované bodové skóre")
        
        col1, col2 = st.columns(2)
        with col1:
            selected_location = st.selectbox("Vyberte lokalitu", locations['Město'].tolist())
            study_hours = st.slider("Hodin studia týdně", 0, 40, 15)
        with col2:
            selected_school = st.selectbox("Vyberte školu", schools['Škola'].tolist())
            prev_grades = st.slider("Průměr z minulých let (1-5)", 1.0, 5.0, 2.0, 0.1)
        
        if st.button("🎯 Vypočítat predikci", use_container_width=True):
            # Mock calculation
            location_avg = locations[locations['Město'] == selected_location]['Průměrné skóre'].values[0]
            school_avg = schools[schools['Škola'] == selected_school]['Průměrné skóre'].values[0]
            
            # Simple prediction formula
            base_score = (location_avg + school_avg) / 2
            study_bonus = min(study_hours / 2, 10)
            grade_factor = (5 - prev_grades) * 2
            
            predicted_score = min(base_score + study_bonus + grade_factor, 100)
            percentile = min(predicted_score * 0.9, 99)
            
            st.markdown(f"""
            <div class='prediction-result'>
                <h2 style='color: white; margin: 0;'>Vaše odhadované skóre</h2>
                <h1 style='color: white; font-size: 4rem; margin: 1rem 0;'>{predicted_score:.1f} bodů</h1>
                <p style='font-size: 1.2rem; margin: 0;'>To je přibližně {percentile:.0f}. percentil</p>
            </div>
            """, unsafe_allow_html=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Lokalita průměr", f"{location_avg}%")
            with col2:
                st.metric("Škola průměr", f"{school_avg}%")
            with col3:
                st.metric("Váš potenciál", f"+{study_bonus + grade_factor:.1f}%")
            
            st.success("💡 **Tip:** Zvýšením týdenních hodin studia můžete své skóre ještě zlepšit!")
    
    # Tab 2: Analyze percentile from points
    with tab2:
        st.markdown("### Zjistěte své umístění")
        st.caption("Zadejte své bodové skóre a zjistěte, v jakém percentilu se nacházíte")
        
        col1, col2 = st.columns(2)
        with col1:
            score_input = st.number_input("Vaše bodové skóre (%)", 0, 100, 75)
            exam_year = st.selectbox("Rok zkoušky", [2024, 2023, 2022, 2021, 2020])
        with col2:
            task_specific = st.checkbox("Analýza konkrétní úlohy")
            if task_specific:
                task_num = st.selectbox("Číslo úlohy", list(range(1, 11)))
        
        if st.button("📊 Analyzovat pozici", use_container_width=True):
            # Mock percentile calculation
            percentile = min(score_input * 0.92, 99)
            
            # Determine region likelihood
            if score_input > 82:
                likely_region = "Praha"
                region_prob = 75
            elif score_input > 79:
                likely_region = "Brno"
                region_prob = 68
            else:
                likely_region = "Ostrava"
                region_prob = 60
            
            st.markdown(f"""
            <div class='prediction-result'>
                <h2 style='color: white; margin: 0;'>Váš percentil</h2>
                <h1 style='color: white; font-size: 4rem; margin: 1rem 0;'>{percentile:.0f}.</h1>
                <p style='font-size: 1.2rem; margin: 0;'>Jste lepší než {percentile:.0f}% uchazečů</p>
            </div>
            """, unsafe_allow_html=True)
            
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"**Pravděpodobná region:** {likely_region} ({region_prob}% shoda)")
            with col2:
                if score_input > 80:
                    st.success("✅ Vynikající výsledek!")
                elif score_input > 65:
                    st.info("📈 Dobrý výsledek")
                else:
                    st.warning("💪 Prostor pro zlepšení")
            
            # Comparison chart
            st.markdown("### 📊 Vaše pozice v kontextu")
            comparison_data = pd.DataFrame({
                'Kategorie': ['Celostátní průměr', 'Váš výsledek', 'Top 10%'],
                'Skóre': [year_stats[year_stats['Rok'] == exam_year]['Průměrné skóre'].values[0], 
                         score_input, 90]
            })
            fig = px.bar(comparison_data, x='Kategorie', y='Skóre',
                        color='Skóre',
                        color_continuous_scale='Blues')
            fig.update_layout(template="plotly_white", height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

# Main app routing
def main():
    if st.session_state.page == 'home':
        home_page()
    elif st.session_state.page == 'interest_selection':
        interest_selection_page()
    elif st.session_state.page == 'data_view':
        data_view_page()
    elif st.session_state.page == 'quiz':
        quiz_page()

if __name__ == "__main__":
    main()
