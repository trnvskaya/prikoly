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
def _(mat_25_4_a):
    mat_25_4_a.info()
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
    print(mat_25_4['ss2_kraj'].nunique())
    mat_25_4['ss2_kraj'].unique()
    return


@app.cell
def _(mat_25_4):
    print(mat_25_4['ss1_kkov'].nunique())
    mat_25_4['ss1_kkov'].unique()
    return


@app.cell
def _(mat_25_4):
    print(mat_25_4['ss1_redizo'].nunique())
    mat_25_4['ss1_redizo'].unique()
    return


@app.cell
def _(mat_25_4):
    print(mat_25_4['ss1_smo16'].nunique())
    mat_25_4['ss1_smo16'].unique()
    return


@app.cell
def _(mat_25_4, mo):
    df = mat_25_4
    cols_id = ['id_ss']
    cols_score = ['dt_body', 'dt_uspesnost']
    cols_priority_1 = ['ss1_redizo', 'ss1_kkov', 'ss1_kraj'] # Смотрим только 1-й приоритет для компактности

    # Собираем список колонок "по умолчанию" (самые важные)
    default_cols = cols_id + cols_score + cols_priority_1

    # 2. Создаем виджет Multiselect, чтобы ты могла добавить колонки b1, b2 и т.д., если захочешь
    # Берем все колонки датафрейма, которых нет в списке "по умолчанию"
    other_cols = [c for c in df.columns if c not in default_cols]

    column_selector = mo.ui.multiselect(
        options=other_cols,
        label="Pridat další sloupce (např. body za úlohy b1...):"
    )
    return column_selector, default_cols, df


@app.cell
def _(column_selector, default_cols, df, mo):
    # 3. Формируем таблицу на основе выбора
    # Берем дефолтные + то, что ты выберешь в меню
    final_cols = default_cols + column_selector.value

    # Создаем саму таблицу
    # selection='single' позволяет кликнуть на строку и получить данные этого ученика
    table_view = mo.ui.table(
        df[final_cols], 
        selection='single',
        page_size=10, 
        label="Interaktivní prohlížeč dat"
    )
    return (table_view,)


@app.cell
def _(column_selector, mo, table_view):
    # 4. Выводим всё на экран
    mo.vstack([
        mo.md("### Prohlížení dat"),
        mo.md("Základní pohled ukazuje ID, celkové body a 1. prioritu. Další sloupce si můžeš přidat."),
        column_selector,
        table_view,
        # Бонус: Если ты кликнешь на строку, покажем детали
        mo.md(f"Vybraný žák: {table_view.value['id_ss'] if not table_view.value.empty else 'Nikdo'}")
    ])
    return


@app.cell
def _(df, mo, pd):
    import altair as alt

    # 1. Выбираем колонки с баллами (b1, b2.1...)
    cols_b = [c for c in df.columns if c.startswith('b') and c[1].isdigit()]

    # 2. Считаем макс. балл для каждого задания (ХАК: берем максимум из того, что набрали ученики)
    max_points = df[cols_b].max()

    # 3. Считаем средний балл
    mean_points = df[cols_b].mean()

    # 4. Считаем ПРОЦЕНТ успешности ((среднее / макс) * 100)
    difficulty = pd.DataFrame({
        'Uloha': cols_b,
        'Prumerny_bod': mean_points.values,
        'Max_oznaceny': max_points.values,
        'Uspesnost_proc': (mean_points.values / max_points.values) * 100
    })

    # 5. Строим график (теперь по оси Y проценты)
    chart_diff = alt.Chart(difficulty).mark_bar().encode(
        x=alt.X('Uloha', sort='y', title='Číslo úlohy'), # Сортируем: слева сложные, справа легкие
        y=alt.Y('Uspesnost_proc', title='Průměrná úspěšnost (%)', scale=alt.Scale(domain=[0, 100])),
        color=alt.condition(
            alt.datum.Uspesnost_proc < 30,  # Если решили хуже, чем на 40% - красим в красный
            alt.value('#d62728'), # Красный
            alt.value('#1f77b4')  # Синий
        ),
        tooltip=[
            alt.Tooltip('Uloha', title='Úloha'),
            alt.Tooltip('Uspesnost_proc', format='.1f', title='Úspěšnost (%)'),
            alt.Tooltip('Max_oznaceny', title='Max možných bodů')
        ]
    ).properties(
        title="Obtížnost úloh 2024 4-leta 1. termín (Jaké procento bodů žáci získali?)",
        width=700
    )

    mo.ui.altair_chart(chart_diff)
    return (alt,)


@app.cell
def _(alt, df, mo):
    # 1. Считаем, сколько раз каждый код встречается в 1-м приоритете
    top_fields = df['ss1_kkov'].value_counts().reset_index().head(15)
    top_fields.columns = ['KKOV', 'Pocet_prihlasek']

    # 2. Строим график
    chart_demand = alt.Chart(top_fields).mark_bar().encode(
        x=alt.X('Pocet_prihlasek', title='Počet uchazečů (1. priorita)'),
        y=alt.Y('KKOV', sort='-x', title='Kód oboru (KKOV)'),
        color=alt.value('green'),
        tooltip=['KKOV', 'Pocet_prihlasek']
    ).properties(
        title="TOP 15 nejžádanějších oborů (podle 1. priority)",
        width=600
    )

    mo.vstack([
        mo.md("### Analýza poptávky"),
        mo.md("Graf ukazuje obory, které si žáci dávali nejčastěji na 1. místo."),
        mo.ui.altair_chart(chart_demand)
    ])
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
