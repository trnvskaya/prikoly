import marimo

__generated_with = "0.17.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    import numpy as np
    import plotly.express as px
    return mo, pd, px


@app.cell
def _(pd):
    mat_25_4_a = pd.read_excel("data baka/cermat - prijimacky/2025/4leta/mat/JPZ2025_M4_polozkova_data.xlsx", sheet_name="M4-A")
    return (mat_25_4_a,)


@app.cell
def _(pd):
    mat_25_4_b = pd.read_excel("data baka/cermat - prijimacky/2025/4leta/mat/JPZ2025_M4_polozkova_data.xlsx", sheet_name="M4-B")
    return (mat_25_4_b,)


@app.cell
def _(pd):
    mat_25_4_c = pd.read_excel("data baka/cermat - prijimacky/2025/4leta/mat/JPZ2025_M4_polozkova_data.xlsx", sheet_name="M4-C")
    return (mat_25_4_c,)


@app.cell
def _(pd):
    mat_25_4_d = pd.read_excel("data baka/cermat - prijimacky/2025/4leta/mat/JPZ2025_M4_polozkova_data.xlsx", sheet_name="M4-D")
    return (mat_25_4_d,)


@app.cell
def _(mat_25_4_d):
    mat_25_4_d.info()
    return


@app.cell
def _(mat_25_4_a):
    mat_25_4_a.columns
    return


@app.cell
def _(mat_25_4_a):
    mat_25_4_a['projekt_nazev'].unique()
    return


@app.cell
def _(mat_25_4_a, mat_25_4_b, mat_25_4_c, mat_25_4_d):
    mat_25_4 = [mat_25_4_a, mat_25_4_b, mat_25_4_c, mat_25_4_d]
    return (mat_25_4,)


@app.cell
def _(mat_25_4):
    for a in mat_25_4:
        a.drop('projekt_nazev', axis=1, inplace=True)
    return


@app.cell
def _(mat_25_4, px):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    names = ["M4-A", "M4-B", "M4-C", "M4-D"]

    # --- CHOOSE YOUR PALETTE HERE ---
    # Option 1: Set2 (Soft, professional, looks great in overlays)
    colors = px.colors.qualitative.Set2 

    # Option 2: D3 (Classic, strong colors, very standard)
    # colors = px.colors.qualitative.D3

    # Option 3: Pastel (Very soft, requires higher opacity to see)
    # colors = px.colors.qualitative.Pastel

    fig = make_subplots(
        rows=2, cols=1, 
        shared_xaxes=True,            
        vertical_spacing=0.03,       
        row_heights=[0.7, 0.3]       
    )

    for i, (b, name) in enumerate(zip(mat_25_4, names)):
        # Cycle through the chosen palette
        color = colors[i % len(colors)]

        # --- 1. HISTOGRAM ---
        fig.add_trace(go.Histogram(
            x=b['dt_body'],
            name=name,
            legendgroup=name,    
            marker_color=color,
            opacity=0.75,     # Increased opacity slightly for better visibility with Set2
            histnorm='probability density'
        ), row=1, col=1)

        # --- 2. BOXPLOT ---
        fig.add_trace(go.Box(
            x=b['dt_body'],
            name=name,
            legendgroup=name,
            showlegend=False,    
            marker_color=color,
            boxpoints=False      
        ), row=2, col=1)

    fig.update_layout(
        barmode='overlay',
        title="Rozdělení bodů (Palette: Set2)",
        yaxis_title="Hustota",      
        height=700,                           
        margin=dict(t=50, b=50, l=50, r=50)
    )
    fig.update_yaxes(showticklabels=False, row=2, col=1)

    fig.show()
    return (names,)


@app.cell
def _(mat_25_4, mo, names, pd):
    def _():
        import altair as alt


        charts_list = []

        for df, name in zip(mat_25_4, names):
            # 1. Vybereme sloupce s body (b1, b2.1...)
            cols_b = [c for c in df.columns if c.startswith('b') and c[1].isdigit()]

            # 2. Spočítáme max. bod pro každou úlohu (HACK: bereme maximum z toho, co žáci reálně získali)
            max_points = df[cols_b].max()

            # 3. Spočítáme průměrný bod
            mean_points = df[cols_b].mean()

            # 4. Spočítáme PROCENTO úspěšnosti ((průměr / max) * 100)
            difficulty = pd.DataFrame({
                'Uloha': cols_b,
                'Prumerny_bod': mean_points.values,
                'Max_oznaceny': max_points.values,
                'Uspesnost_proc': (mean_points.values / max_points.values) * 100
            })

            # 5. Vytvoříme graf pro aktuální dataset
            chart = alt.Chart(difficulty).mark_bar().encode(
                x=alt.X('Uloha', sort='y', title='Číslo úlohy'), 
                y=alt.Y('Uspesnost_proc', title='Průměrná úspěšnost (%)', scale=alt.Scale(domain=[0, 100])),
                color=alt.condition(
                    alt.datum.Uspesnost_proc < 30,  # Červeně, pokud je úspěšnost pod 30 %
                    alt.value('#d62728'), # Červená
                    alt.value('#1f77b4')  # Modrá
                ),
                tooltip=[
                    alt.Tooltip('Uloha', title='Úloha'),
                    alt.Tooltip('Uspesnost_proc', format='.1f', title='Úspěšnost (%)'),
                    alt.Tooltip('Max_oznaceny', title='Max možných bodů')
                ]
            ).properties(
                title=f"Obtížnost úloh: {name}", # Dynamický nadpis
                width=700,
                height=300
            )

            charts_list.append(chart)

        # Spojíme všechny grafy pod sebe (vconcat)
        final_chart = alt.vconcat(*charts_list).resolve_scale(
            color='independent'
        )

        # Zobrazení v Marimo
        return mo.ui.altair_chart(final_chart)


    _()
    return


@app.cell
def _(mat_25_4):
    def _():
        import altair as alt
        import pandas as pd
        import marimo as mo

        names = ["M4-A", "M4-B", "M4-C", "M4-D"]
        stacked_charts = []

        for df, name in zip(mat_25_4, names):
            cols_b = [c for c in df.columns if c.startswith('b') and c[1].isdigit()]
        
            # Převedeme data na "dlouhý formát" (student-úloha-body)
            df_long = df[cols_b].melt(var_name='Uloha', value_name='Ziskane_body')
        
            # Zjistíme max body pro každou úlohu (abychom poznali, kdo má plný počet)
            max_vals = df[cols_b].max().to_dict()
        
            def categorize(row):
                m = max_vals[row['Uloha']]
                if row['Ziskane_body'] == 0:
                    return '0 bodů (Fail)'
                elif row['Ziskane_body'] == m:
                    return 'Max bodů (Full)'
                else:
                    return 'Částečné body'

            df_long['Kategorie'] = df_long.apply(categorize, axis=1)

            # Počítáme procentuální zastoupení kategorií
            chart = alt.Chart(df_long).mark_bar().encode(
                x=alt.X('Uloha', sort=cols_b, title='Úloha'),
                y=alt.Y('count()', stack='normalize', axis=alt.Axis(format='%'), title='Podíl žáků'),
                color=alt.Color('Kategorie', 
                                scale=alt.Scale(domain=['0 bodů (Fail)', 'Částečné body', 'Max bodů (Full)'],
                                                range=['#d62728', '#ff7f0e', '#2ca02c']), # Červená, Oranžová, Zelená
                                legend=alt.Legend(title="Výsledek")
                ),
                tooltip=['Uloha', 'Kategorie', alt.Tooltip('count()', title='Počet žáků')]
            ).properties(
                title=f"Struktura úspěšnosti: {name}",
                width=700,
                height=300
            )
        
            stacked_charts.append(chart)

        final_stacked = alt.vconcat(*stacked_charts)
        return mo.ui.altair_chart(final_stacked)


    _()
    return


@app.cell
def _(mat_25_4):
    def _():

        import altair as alt
        import pandas as pd
        import marimo as mo

        names = ["M4-A", "M4-B", "M4-C", "M4-D"]
        charts_disc = []

        for df, name in zip(mat_25_4, names):

            # --- 1. Výběr sloupců s body ---
            cols_b = [c for c in df.columns if c.startswith('b') and c[1].isdigit()]

            # ✅ OPRAVA: Definujeme číselné řazení (b1, b2, ... b10)
            sorted_ulohy = sorted(cols_b, key=lambda x: [int(part) for part in x[1:].split('.')])

            # --- 2. Celkové skóre každého žáka ---
            df_scores = df.copy()
            df_scores["total_score"] = df_scores[cols_b].sum(axis=1)

            # --- 3. Kvartily ---
            q75 = df_scores["total_score"].quantile(0.75)
            q25 = df_scores["total_score"].quantile(0.25)

            # --- 4. Rozdělení na skupiny ---
            top_students = df_scores[df_scores["total_score"] >= q75]
            bot_students = df_scores[df_scores["total_score"] <= q25]

            # --- 5. Normalizace na % ---
            max_pts = df[cols_b].max()

            res_top = (top_students[cols_b].mean() / max_pts * 100).reset_index()
            res_top.columns = ["Uloha", "Uspesnost"]
            res_top["Skupina"] = "Top 25% (Jedničkáři)"

            res_bot = (bot_students[cols_b].mean() / max_pts * 100).reset_index()
            res_bot.columns = ["Uloha", "Uspesnost"]
            res_bot["Skupina"] = "Bottom 25% (Slabší)"

            # --- 6. Spojení ---
            combined = pd.concat([res_top, res_bot])
            # Poznámka: Tento sort_values níže je pro data, ale Altair použije 'sort' v definici osy
            combined = combined.sort_values("Uspesnost", ascending=True)

            # ✅ ✅ ✅ SAFE DUMBBELL CHART (NO LAYER BUG)
            chart = alt.Chart(combined).mark_line(
                point=alt.OverlayMarkDef(size=60)
            ).encode(
                x=alt.X("Uspesnost", title="Úspěšnost (%)", scale=alt.Scale(domain=[0, 100])),
            
                # ✅ OPRAVA: Přidán parametr sort=sorted_ulohy
                y=alt.Y("Uloha", title="Úloha", sort=sorted_ulohy),
            
                color=alt.Color(
                    "Skupina",
                    scale=alt.Scale(
                        domain=["Bottom 25% (Slabší)", "Top 25% (Jedničkáři)"],
                        range=["#d62728", "#2ca02c"]
                    )
                )
            ).properties(
                title=f"Rozlišovací schopnost: {name}",
                width=700,
                height=300
            )

            charts_disc.append(chart)

        # --- 7. Vertikální spojení všech grafů ---
        final_disc = alt.vconcat(*charts_disc)

        return mo.ui.altair_chart(final_disc)


    _()
    return


@app.cell
def _(mat_25_4):
    def _():
        import altair as alt
        import pandas as pd
        import marimo as mo

        names = ["M4-A", "M4-B", "M4-C", "M4-D"]
        corr_charts = []

        for df, name in zip(mat_25_4, names):
            cols_b = [c for c in df.columns if c.startswith('b') and c[1].isdigit()]
        
            # --- OPRAVA: Seřadíme sloupce numericky (podle čísla za 'b') ---
            # Vezme x[1:], což je např. "10", převede na int 10 a podle toho seřadí
            sorted_cols = sorted(cols_b, key=lambda x: [int(part) for part in x[1:].split('.')])
            # ---------------------------------------------------------------

            corr_matrix = df[cols_b].corr().reset_index().melt('index')
            corr_matrix.columns = ['Uloha1', 'Uloha2', 'Korelace']
        
            chart = alt.Chart(corr_matrix).mark_rect().encode(
                # Zde použijeme sort=sorted_cols
                x=alt.X('Uloha1', title=None, sort=sorted_cols),
                y=alt.Y('Uloha2', title=None, sort=sorted_cols),
                color=alt.Color('Korelace', scale=alt.Scale(scheme='redblue', domain=[-1, 1])),
                tooltip=['Uloha1', 'Uloha2', alt.Tooltip('Korelace', format='.2f')]
            ).properties(
                title=f"Korelace úloh: {name}",
                width=300,
                height=300
            )
            corr_charts.append(chart)
        return mo.ui.altair_chart(alt.concat(*corr_charts, columns=2))


    _()
    return


@app.cell
def _(mat_25_4):
    def _():
        import altair as alt
        import pandas as pd
        import marimo as mo

        # Předpokládám, že mat_25_4 je list [df_a, df_b, df_c, df_d]
        names = ["M4-A", "M4-B", "M4-C", "M4-D"]
        charts = []

        for df, name in zip(mat_25_4, names):
            # Filtrujeme prázdné kraje, pokud existují
            df_clean = df.dropna(subset=['ss1_kraj'])

            chart = alt.Chart(df_clean).mark_boxplot(extent='min-max').encode(
                x=alt.X("ss1_kraj:N", title="Kraj"),
                y=alt.Y("dt_uspesnost:Q", title="Úspěšnost (%)", scale=alt.Scale(domain=[0, 100])),
                color=alt.Color("ss1_kraj:N", legend=None) # Barva pro lepší čitelnost
            ).properties(
                title=f"Úspěšnost dle kraje: {name}",
                width=300,
                height=300
            )
            charts.append(chart)

        # Zobrazení v mřížce 2 sloupce
        return mo.ui.altair_chart(alt.concat(*charts, columns=2))
    _()
    return


@app.cell
def _(mo):
    # Definice ovládacích prvků
    term_select = mo.ui.dropdown(
        options=["M4-A", "M4-B", "M4-C", "M4-D"],
        value="M4-A",
        label="📅 Vyber termín"
    )

    points_input = mo.ui.number(
        start=0, stop=50, step=1, value=25, label="🔢 Tvoje body"
    )

    # Zobrazení prvků
    mo.hstack([term_select, points_input], justify="start")
    return points_input, term_select


@app.cell
def _(mat_25_4, mo, points_input, term_select):
    def _():
        import altair as alt
        import pandas as pd

        # Načteme hodnoty z ovládacích prvků z předchozí buňky
        selected_term = term_select.value
        my_score = points_input.value

        # --- Logika výpočtu (stejná jako předtím) ---
        names = ["M4-A", "M4-B", "M4-C", "M4-D"]
        idx = names.index(selected_term)
        df = mat_25_4[idx]

        # Získání bodů
        if 'dt_body_celkem' in df.columns:
            scores = df['dt_body_celkem']
        else:
            b_cols = [c for c in df.columns if c.startswith('b') and c[1].isdigit()]
            scores = df[b_cols].sum(axis=1)

        # Výpočet percentilu
        count_worse = (scores < my_score).sum()
        total_people = len(scores)
        percentile = (count_worse / total_people) * 100
        count_better_eq = (scores >= my_score).sum()
        top_percent = (count_better_eq / total_people) * 100

        # --- Graf ---
        # --- Graf (Histogram) ---
        # 1. Nejdříve spočítáme četnosti v Pandas (agregace)
        # Tím zmenšíme dataset z 95 000 řádků na cca 50 řádků
        chart_df = pd.DataFrame({'Body': scores})
        aggregated_data = chart_df['Body'].value_counts().reset_index()
        aggregated_data.columns = ['Body', 'Pocet_studentu'] # Přejmenování sloupců

        # 2. Vykreslíme už sečtená data
        hist = alt.Chart(aggregated_data).mark_bar(color='#cbd5e1').encode(
            x=alt.X('Body', title='Počet bodů'), # Zde už není potřeba bin(), data jsou diskrétní
            y=alt.Y('Pocet_studentu', title='Počet studentů'),
            tooltip=['Body', 'Pocet_studentu']
        )

        # Červená čára pro tvůj výsledek (zůstává stejná)
        rule = alt.Chart(pd.DataFrame({'x': [my_score]})).mark_rule(color='#e11d48', size=3).encode(
            x='x'
        )
        
            # ... zbytek kódu (text, return) zůstává stejný ...

        text = alt.Chart(pd.DataFrame({'x': [my_score]})).mark_text(
            align='left', dx=5, dy=-80, color='#e11d48', 
            text=f"Ty ({my_score} b.)", fontSize=15, fontWeight='bold'
        ).encode(x='x')

        final_chart = (hist + rule + text).properties(
            title=f"Pozice v termínu {selected_term}",
            width=500,
            height=200
        )

        # --- Výstup ---
        emoji = "😎" if percentile > 80 else "👍" if percentile > 50 else "💪"
        return mo.vstack([
            mo.md(f"""
            ### Výsledek: Jsi lepší než **{percentile:.1f} %** účastníků! {emoji}
            *   Patříš mezi **{top_percent:.1f} %** nejlepších.
            *   Celkem se zúčastnilo: **{total_people}** žáků.
            """),
            final_chart
        ])


    _()
    return


if __name__ == "__main__":
    app.run()
