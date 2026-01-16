import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils import remove_accents, go_to_page, go_back
from data_loader import load_prihlasky_data, process_filtered_data, get_school_detail_data, get_city_detail_data, get_mock_data

def data_view_page(go_to_page_callback):
    # Sidebar Filtry
    with st.sidebar:
        st.header("⚙️ Filtry")
        st.markdown("---")
        available_years = [2025, 2024]
        selected_years = st.multiselect("📅 Roky:", available_years, default=[2025, 2024])
        st.info("💡 Výběr roku automaticky přepočítá všechny statistiky.")
        st.markdown("---")
        if st.button("🧹 Vymazat cache a načíst znovu"):
            st.cache_data.clear()
            st.rerun()

    # Horní navigace
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět", on_click=go_back)

    # Načtení dat
    raw_df = load_prihlasky_data()
    if raw_df is not None:
        schools_df, cities_df, overview_df = process_filtered_data(raw_df, selected_years)
    else:
        st.warning("Data nebyla nalezena, používám demo data.")
        schools_df, cities_df, overview_df = get_mock_data()

    # Zjistíme aktuální typ zkoušky
    current_exam_type = st.session_state.exam_type

    # --- VIEW: ŠKOLY (SEZNAM) ---
    if st.session_state.interest_type == 'schools':
        with col_title: st.title("🏫 Statistiky škol")
        
        if schools_df is not None:
            schools_df['nazev_normalized'] = schools_df['nazev'].apply(remove_accents).str.lower().str.strip()
            
            # VYHLEDÁVÁNÍ
            st.markdown("### 🔍 Vyhledávání školy")
            st.markdown("""<style>div[data-testid="column"]:nth-of-type(2) button { margin-top: 0px; position: relative; top: 2px; height: 46px; padding-top: 0px; padding-bottom: 0px; }</style>""", unsafe_allow_html=True)
            
            col_search, col_button = st.columns([6, 1], vertical_alignment="bottom")
            with col_search:
                search_input = st.text_input("Hledat školu", placeholder="např. Smíchovská, gymnazium...", key="main_search_input", label_visibility="collapsed")
            with col_button:
                fuzzy_search_clicked = st.button("🔎", use_container_width=True, type="primary", help="Klikněte pro hledání")
            
            if (fuzzy_search_clicked or search_input) and search_input:
                search_normalized = remove_accents(search_input).lower().strip()
                display_df = schools_df[schools_df['nazev_normalized'].str.contains(search_normalized, na=False, regex=False)].copy()
                
                if len(display_df) > 0:
                    st.success(f"✅ Nalezeno {len(display_df)} škol odpovídajících '{search_input}'")
                    display_df = display_df.sort_values('skore', ascending=False)
                else:
                    st.warning(f"❌ Žádná shoda pro '{search_input}'")
                    display_df = pd.DataFrame()
            else:
                display_df = schools_df.head(10)
                st.subheader("🏆 TOP 10 škol dle průměrného skóre")
                st.caption("💡 Pro vyhledání konkrétní školy zadejte název výše")
            
            # VÝPIS KARET
            if not display_df.empty:
                for idx, row in display_df.iterrows():
                    color = '#10b981' if row['uspesnost'] > 50 else '#f59e0b'
                    uspesnost_html = f"<span style='color:{color}; font-weight:bold;'>{row['uspesnost']:.1f}%</span>"
                    if row['prihlasek'] > 0 and row['prijato'] == 0:
                         uspesnost_html = "<span style='color:#94a3b8;'>0 %</span>"

                    st.markdown(f"""
                    <div class="result-container">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h3 style="margin:0; color:#1e3a8a;">{row['nazev']}</h3>
                            <span style="background-color:#eff6ff; color:#1d4ed8; padding:4px 12px; border-radius:15px; font-weight:bold; white-space: nowrap;">
                                {row['skore']:.1f} bodů
                            </span>
                        </div>
                        <div style="display: flex; flex-wrap: wrap; gap: 15px; color: #64748b; font-size: 0.9rem; margin-bottom: 15px; padding-bottom: 10px; border-bottom: 1px solid #f1f5f9;">
                            <span>📍 {row['misto']}</span>
                            <span>🗺️ {row['kraj']}</span>
                            <span>🆔 IZO: {row['redizo']}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; text-align: center;">
                            <div><div style="font-weight:bold; font-size:1.1rem;">{int(row['prihlasek'])}</div><div style="font-size:0.8rem; color:#64748b;">Přihlášek</div></div>
                            <div><div style="font-weight:bold; font-size:1.1rem;">{int(row['prijato'])}</div><div style="font-size:0.8rem; color:#64748b;">Přijato</div></div>
                            <div><div style="font-size:1.1rem;">{uspesnost_html}</div><div style="font-size:0.8rem; color:#64748b;">Úspěšnost</div></div>
                        </div>
                    </div>""", unsafe_allow_html=True)
                    
                    st.button("📊 Zobrazit detailní profil", key=f"detail_{row['redizo']}", use_container_width=True, 
                              on_click=go_to_page, args=('school_detail', current_exam_type), kwargs={'school_id': row['redizo']})
                    st.markdown("</div><br>", unsafe_allow_html=True)
        else: st.info("Pro vybrané roky nejsou k dispozici žádná data.")

    # --- VIEW: LOKALITY ---
    elif st.session_state.interest_type == 'locations':
        with col_title: st.title("📍 Statistiky lokalit")
        if cities_df is not None:
            cities_df['misto_normalized'] = cities_df['misto'].apply(remove_accents).str.lower().str.strip()
            search_city_text = st.text_input("🔍 Vyhledat město:", placeholder="Např: Praha, Brno, Ceske Budejovice...")
            
            display_df = pd.DataFrame()
            if search_city_text:
                search_normalized = remove_accents(search_city_text).lower().strip()
                display_df = cities_df[cities_df['misto_normalized'].str.contains(search_normalized, na=False, regex=False)].copy()
                if len(display_df) > 0:
                    st.caption(f"✅ Nalezeno {len(display_df)} lokalit.")
                    display_df = display_df.sort_values('skore', ascending=False)
                else:
                    st.warning(f"❌ Nenalezeno město odpovídající hledání '{search_city_text}'")
            else:
                display_df = cities_df.head(10)
                st.subheader("🏆 TOP 10 měst dle výsledků")

            if not display_df.empty:
                fig = px.bar(display_df.head(15), x='misto', y='skore', color='skore', color_continuous_scale='Blues', title="Porovnání průměrného skóre")
                st.plotly_chart(fig, use_container_width=True)

                for _, row in display_df.iterrows():
                    st.markdown(f"""
                    <div class="result-container">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div><h3 style="margin:0;">{row['misto']}</h3><p style="margin:0; color:#64748b; font-size:0.9rem;">{row['kraj']}</p></div>
                            <div style="text-align:right;"><h2 style="margin:0; color:#3b82f6;">{row['skore']:.1f}</h2><p style="margin:0; color:#64748b; font-size:0.8rem;">Prům. skóre</p></div>
                        </div>
                        <hr style="margin: 10px 0; border: 0; border-top: 1px solid #f1f5f9;">
                        <div style="display: flex; gap: 30px; margin-bottom: 15px;">
                            <span>🏫 <b>{int(row['pocet_skol'])}</b> škol</span><span>📄 <b>{int(row['prihlasek'])}</b> přihlášek</span><span>✅ <b>{row['uspesnost']:.1f}%</b> úspěšnost</span>
                        </div>
                    </div>""", unsafe_allow_html=True)
                    st.button("📊 Zobrazit detailní profil města", key=f"city_{row['misto']}", use_container_width=True, 
                              on_click=go_to_page, args=('city_detail', current_exam_type), kwargs={'city': row['misto']})
                    st.markdown("</div><br>", unsafe_allow_html=True)
        else: st.info("Žádná data pro lokality.")

    # --- VIEW: PŘEHLED ---
    elif st.session_state.interest_type == 'overview':
        with col_title: st.title("📈 Celkový přehled")
        if overview_df is not None and not overview_df.empty:
            avg_score = overview_df['c_m_procentni_skor'].mean()
            total_students = overview_df['celkem'].sum()
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Průměrné skóre (ČJ+M)", f"{avg_score:.1f} b")
            c2.metric("Celkem uchazečů", f"{total_students:,}")
            c3.metric("Analyzované roky", ", ".join(map(str, sorted(selected_years))))
            c4.metric("Počet škol celkem", len(schools_df) if schools_df is not None else 0)
            st.markdown("---")
            
            st.markdown('<div class="detail-section">', unsafe_allow_html=True)
            st.subheader("📊 Vývoj výsledků v čase")
            c1, c2 = st.columns(2)
            with c1:
                fig1 = go.Figure(data=[go.Bar(x=overview_df['rok'], y=overview_df['c_m_procentni_skor'], name='Skóre', marker_color='#3b82f6')])
                fig1.update_layout(title="Průměrné skóre", xaxis_title="Rok", yaxis_title="Body", template="plotly_white", height=350)
                st.plotly_chart(fig1, use_container_width=True)
            with c2:
                fig2 = go.Figure(data=[go.Bar(x=overview_df['rok'], y=overview_df['celkem'], name='Uchazeči', marker_color='#10b981')])
                fig2.update_layout(title="Počet uchazečů", xaxis_title="Rok", yaxis_title="Počet", template="plotly_white", height=350)
                st.plotly_chart(fig2, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        else: st.info("Data nejsou dostupná.")

def school_detail_page(go_back_callback):
    with st.sidebar:
        st.header("⚙️ Filtry")
        st.markdown("---")
        available_years = [2025, 2024]
        selected_years = st.multiselect("📅 Vyberte rok(y):", available_years, default=[2025, 2024], key="detail_year_filter")
        st.info("💡 Výběr roku automaticky přepočítá statistiky.")
        st.markdown("---")
        if st.button("🧹 Vymazat cache"):
            st.cache_data.clear()
            st.rerun()
    
    col_back, col_title = st.columns([1, 5])
    with col_back: st.button("← Zpět na seznam", on_click=go_back)
    
    raw_df = load_prihlasky_data()
    school_id = st.session_state.selected_school_id
    if raw_df is None or school_id is None:
        st.error("Data nejsou k dispozici")
        return
    
    school_detail = get_school_detail_data(raw_df, school_id, selected_years)
    if school_detail is None or school_detail.empty:
        st.error("Pro tuto školu nejsou k dispozici data")
        return
    
    with col_title:
        school_name = school_detail['nazev_skoly'].mode()[0] if 'nazev_skoly' in school_detail.columns else f"Škola {school_id}"
        st.title(f"🏫 {school_name}")
    
    years_text = ", ".join(map(str, sorted(selected_years)))
    if len(selected_years) > 1: st.info(f"📊 Zobrazená data jsou agregována za roky: **{years_text}**.")
    else: st.info(f"📊 Zobrazená data jsou za rok: **{years_text}**.")
    
    # ZÁKLADNÍ INFO
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📋 Základní informace")
    info_cols = st.columns(4)
    
    if 'kraj' in school_detail.columns: info_cols[0].metric("Kraj", school_detail['kraj'].mode()[0] if len(school_detail['kraj'].mode()) > 0 else "N/A")
    if 'misto' in school_detail.columns: info_cols[1].metric("Město", school_detail['misto'].mode()[0] if len(school_detail['misto'].mode()) > 0 else "N/A")
    
    # OPRAVA: Zobrazíme prostě to, co je v datech (číslo nebo text), žádné "Neznámý"
    zrizovatel_val = "-"
    if 'zrizovatel_txt' in school_detail.columns:
        valid_values = school_detail['zrizovatel_txt'].mode()
        if len(valid_values) > 0: 
            zrizovatel_val = valid_values[0]
            
    info_cols[2].metric("Zřizovatel", zrizovatel_val)
    info_cols[3].metric("RED IZO", school_id)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # STATISTIKY PO LETECH
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📊 Statistiky podle roku")
    if 'prijat' in school_detail.columns: school_detail['prijat'] = pd.to_numeric(school_detail['prijat'], errors='coerce').fillna(0)
    yearly_stats = school_detail.groupby('rok').agg({'c_m_procentni_skor': 'mean', 'prijat': 'sum'}).reset_index()
    yearly_counts = school_detail.groupby('rok').size().reset_index(name='prihlasek')
    yearly_stats = yearly_stats.merge(yearly_counts, on='rok')
    yearly_stats['uspesnost'] = yearly_stats.apply(lambda row: (row['prijat'] / row['prihlasek'] * 100) if row['prihlasek'] > 0 else 0, axis=1).round(1)
    
    year_cols = st.columns(len(yearly_stats))
    for idx, (_, row) in enumerate(yearly_stats.iterrows()):
        with year_cols[idx]:
            st.markdown(f"### {int(row['rok'])}")
            st.metric("Průměrné skóre", f"{row['c_m_procentni_skor']:.1f}")
            st.metric("Přihlášek", int(row['prihlasek']))
            st.metric("Přijato", int(row['prijat']))
            st.metric("Úspěšnost", f"{row['uspesnost']:.1f}%")
    st.markdown('</div>', unsafe_allow_html=True)
    
    # ROZLOŽENÍ PRIORIT
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("🎯 Rozložení podle priority přihlášky")
    priority_stats = school_detail.groupby('priorita').size().reset_index(name='pocet')
    priority_stats = priority_stats.sort_values('priorita')
    fig_priority = px.bar(priority_stats, x='priorita', y='pocet', title="Priority", labels={'priorita': 'Priorita', 'pocet': 'Počet'}, color='pocet', color_continuous_scale='Blues')
    fig_priority.update_layout(height=400)
    st.plotly_chart(fig_priority, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # KAPACITY
    if 'kapacita_skoly' in school_detail.columns or 'kapacita_oboru' in school_detail.columns:
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("👥 Kapacity a přijatí")
        cap_cols = st.columns(3)
        if 'kapacita_skoly' in school_detail.columns:
            kap = pd.to_numeric(school_detail['kapacita_skoly'], errors='coerce').dropna()
            if not kap.empty: cap_cols[0].metric("Celková kapacita školy", int(kap.max()))
        if 'kapacita_oboru' in school_detail.columns:
            cols_dedup = ['nazev_oboru', 'kapacita_oboru']
            if 'kkov' in school_detail.columns: cols_dedup.append('kkov')
            unique_obory = school_detail[cols_dedup].drop_duplicates()
            suma = pd.to_numeric(unique_obory['kapacita_oboru'], errors='coerce').sum()
            if suma > 0: cap_cols[1].metric("Součet kapacit oborů", int(suma))
        if 'prijat' in school_detail.columns:
            cap_cols[2].metric("Počet přijatých (z dat)", int(school_detail['prijat'].sum()))
        st.markdown('</div>', unsafe_allow_html=True)

    # OBORY
    if 'nazev_oboru' in school_detail.columns:
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("📚 Nabízené obory a porovnání let")
        obory_counts = school_detail['nazev_oboru'].value_counts().reset_index()
        obory_counts.columns = ['Obor', 'Počet']
        for _, row_obor in obory_counts.iterrows():
            nazev_oboru = row_obor['Obor']
            obor_data = school_detail[school_detail['nazev_oboru'] == nazev_oboru].copy()
            st.markdown(f"#### 🎓 {nazev_oboru}")
            
            if 'prijat' in obor_data.columns: obor_data['prijat'] = pd.to_numeric(obor_data['prijat'], errors='coerce').fillna(0)
            obor_yearly = obor_data.groupby('rok').agg({'c_m_procentni_skor': 'mean', 'prijat': 'sum'}).reset_index()
            counts = obor_data.groupby('rok').size().reset_index(name='prihlasek')
            obor_yearly = obor_yearly.merge(counts, on='rok')
            obor_yearly['uspesnost'] = (obor_yearly['prijat'] / obor_yearly['prihlasek'] * 100).round(1)
            obor_yearly = obor_yearly.sort_values('rok')
            
            cols = st.columns(len(obor_yearly))
            for idx, (_, row_year) in enumerate(obor_yearly.iterrows()):
                with cols[idx]:
                    st.markdown(f"""<div style="background-color: #f8fafc; padding: 10px; border-radius: 8px; border: 1px solid #e2e8f0; text-align: center;">
                        <div style="font-weight: bold; color: #3b82f6;">Rok {int(row_year['rok'])}</div>
                        <div style="font-size: 0.9rem;">📝 Přihlášek: <b>{int(row_year['prihlasek'])}</b></div>
                        <div style="font-size: 0.9rem;">✅ Přijato: <b>{int(row_year['prijat'])}</b></div>
                        <div style="font-size: 0.9rem;">📊 Úspěšnost: <b>{row_year['uspesnost']:.1f} %</b></div>
                        <div style="font-size: 0.8rem; color: #64748b;">Ø Skóre: {row_year['c_m_procentni_skor']:.1f} b</div>
                    </div>""", unsafe_allow_html=True)
            st.markdown("---")
        st.markdown('</div>', unsafe_allow_html=True)

    # TREND SKÓRE
    if len(yearly_stats) > 1:
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("📈 Vývoj průměrného skóre")
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=yearly_stats['rok'],
            y=yearly_stats['c_m_procentni_skor'],
            mode='lines+markers',
            name='Průměrné skóre',
            line=dict(color='#3b82f6', width=3),
            marker=dict(size=10),
            hovertemplate="<b>Rok:</b> %{x}<br><b>Skóre:</b> %{y:.1f} b<extra></extra>"
        ))
        fig_trend.update_layout(xaxis=dict(tickmode='linear', dtick=1), yaxis_title="Skóre", template="plotly_white", height=400, hovermode="x unified")
        st.plotly_chart(fig_trend, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

def city_detail_page(go_back_callback):
    with st.sidebar:
        st.header("⚙️ Filtry")
        st.markdown("---")
        available_years = [2025, 2024]
        selected_years = st.multiselect("📅 Vyberte rok(y):", available_years, default=[2025, 2024], key="city_detail_year_filter")
        st.info("💡 Výběr roku automaticky přepočítá statistiky.")
        if st.button("🧹 Vymazat cache"):
            st.cache_data.clear()
            st.rerun()
            
    col_back, col_title = st.columns([1, 5])
    with col_back: st.button("← Zpět na seznam", on_click=go_back)
    
    raw_df = load_prihlasky_data()
    city_name = st.session_state.selected_city
    if raw_df is None or city_name is None:
        st.error("Data nejsou k dispozici")
        return
    
    city_schools = get_city_detail_data(raw_df, city_name, selected_years)
    if city_schools is None or city_schools.empty:
        st.error("Pro toto město nejsou k dispozici data")
        return
        
    with col_title: st.title(f"📍 {city_name}")
    
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📊 Přehled města")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Počet škol", len(city_schools))
    col2.metric("Celkem přihlášek", int(city_schools['prihlasek'].sum()))
    col3.metric("Celkem přijato", int(city_schools['prijato'].sum()))
    avg_success = 0.0
    if city_schools['prihlasek'].sum() > 0:
        avg_success = (city_schools['prijato'].sum() / city_schools['prihlasek'].sum() * 100).round(1)
    col4.metric("Průměrná úspěšnost", f"{avg_success}%")
    st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("🏆 TOP 5 škol")
    top_5_score = city_schools.head(5)
    for idx, row in top_5_score.iterrows():
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"""<div style="background-color: #f8fafc; padding: 1rem; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 0.5rem;">
                <h4 style="margin:0;">#{idx+1} {row['nazev']}</h4>
                <div style="color:#64748b; font-size:0.9rem;">📝 {int(row['prihlasek'])} přihlášek • <b>{row['skore']:.1f} bodů</b></div>
            </div>""", unsafe_allow_html=True)
        with col2:
            st.button("🔍 Detail", key=f"school_detail_{row['redizo']}", use_container_width=True, 
                      on_click=go_to_page, args=('school_detail', st.session_state.exam_type), kwargs={'school_id': row['redizo']})
    st.markdown('</div>', unsafe_allow_html=True)