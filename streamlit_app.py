from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "data" / "results"
DOC_ASSETS = ROOT / "docs" / "assets"

CLASS_ORDER = [
    "Disminución fuerte",
    "Disminución moderada",
    "Cambio bajo o estabilidad relativa",
    "Aumento moderado",
    "Aumento fuerte",
]
CLASS_COLORS = {
    "Disminución fuerte": "#286FB4",
    "Disminución moderada": "#8BC2DB",
    "Cambio bajo o estabilidad relativa": "#E9E7E2",
    "Aumento moderado": "#EE9671",
    "Aumento fuerte": "#BD2031",
}
ZONE_ORDER = [
    "Zona analítica central (0-5 km)",
    "Contexto territorial (5-15 km)",
    "Exterior del buffer dentro del AOI (>15 km)",
]


st.set_page_config(
    page_title="Monitoreo satelital y GIS | Distrito Gabriela Mistral",
    page_icon="🛰️",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1380px; padding-top: 2rem; padding-bottom: 3rem;}
    h1, h2, h3 {letter-spacing: -0.02em;}
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #d8d2c7;
        border-radius: 8px;
        padding: 14px 16px;
    }
    .eyebrow {font-size: .78rem; font-weight: 700; letter-spacing: .12em; color: #8A3A29;}
    .context-box {
        background: #ffffff;
        border-left: 4px solid #B84A32;
        padding: 1rem 1.2rem;
        margin: .8rem 0 1.4rem 0;
    }
    .footer-note {font-size: .82rem; color: #4d5558; margin-top: 1.5rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    summary = pd.read_csv(RESULTS / "resumen_cambio_bsi.csv")
    classes = pd.read_csv(RESULTS / "superficie_clases_cambio_bsi.csv")
    zones = pd.read_csv(RESULTS / "superficie_cambio_bsi_por_zona.csv")
    priorities = pd.read_csv(RESULTS / "resumen_sectores_prioritarios.csv", sep=";")
    return summary, classes, zones, priorities


summary, classes, zones, priorities = load_data()
periods = summary["periodo"].tolist()

with st.sidebar:
    st.header("Parámetros de consulta")
    selected_period = st.selectbox(
        "Intervalo de análisis",
        periods,
        index=len(periods) - 1,
        help="Todos los intervalos tienen cuatro años, por lo que sus magnitudes son comparables.",
    )
    selected_zone = st.selectbox(
        "Zona territorial",
        ZONE_ORDER,
        help="Permite contrastar la zona central con el contexto territorial del AOI.",
    )
    st.divider()
    st.caption("Fuente satelital")
    st.write("Landsat Collection 2 Level 2")
    st.caption("Ventana estacional")
    st.write("Abril a junio")
    st.caption("Resolución espacial")
    st.write("30 m")
    st.divider()
    st.warning(
        "El BSI identifica variación espectral relativa. No demuestra por sí solo "
        "impacto ambiental, incumplimiento ni causalidad minera."
    )

st.markdown('<div class="eyebrow">PORTAFOLIO DE TELEDETECCIÓN Y GIS</div>', unsafe_allow_html=True)
st.title("Monitoreo multitemporal del Distrito Gabriela Mistral")
st.markdown(
    """
    <div class="context-box">
    Lectura ejecutiva de cambios relativos del <b>Bare Soil Index (BSI)</b> e integración
    territorial para apoyar la priorización de revisiones documentales, análisis GIS y
    verificaciones de terreno en un entorno minero de la Región de Antofagasta.
    </div>
    """,
    unsafe_allow_html=True,
)

selected_summary = summary.loc[summary["periodo"] == selected_period].iloc[0]
selected_classes = classes.loc[classes["periodo"] == selected_period].copy()
selected_zones = zones.loc[
    (zones["periodo"] == selected_period)
    & (zones["descripcion_zona"] == selected_zone)
].copy()

stable_pct = selected_classes.loc[
    selected_classes["clase"] == "Cambio bajo o estabilidad relativa",
    "porcentaje_superficie_valida",
].iloc[0]
increase_pct = selected_classes.loc[
    selected_classes["clase"].isin(["Aumento moderado", "Aumento fuerte"]),
    "porcentaje_superficie_valida",
].sum()
decrease_pct = selected_classes.loc[
    selected_classes["clase"].isin(["Disminución moderada", "Disminución fuerte"]),
    "porcentaje_superficie_valida",
].sum()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Superficie válida", f"{selected_summary['superficie_valida_km2']:,.1f} km²".replace(",", " "))
k2.metric("Cambio bajo", f"{stable_pct:.1f} %")
k3.metric("Aumento relativo", f"{increase_pct:.1f} %")
k4.metric("Disminución relativa", f"{decrease_pct:.1f} %")

st.caption(
    f"Periodo seleccionado: {selected_period}. Los porcentajes se calculan sobre la superficie "
    "válida del AOI para ese intervalo."
)

tab_overview, tab_territory, tab_priorities, tab_products = st.tabs(
    ["Evolución temporal", "Lectura territorial", "Priorización 2021–2025", "Productos técnicos"]
)

with tab_overview:
    st.subheader("Distribución de clases de cambio")
    chart_data = classes.copy()
    chart_data["clase"] = pd.Categorical(chart_data["clase"], CLASS_ORDER, ordered=True)
    fig_timeline = px.bar(
        chart_data.sort_values(["periodo", "clase"]),
        x="periodo",
        y="porcentaje_superficie_valida",
        color="clase",
        category_orders={"periodo": periods, "clase": CLASS_ORDER},
        color_discrete_map=CLASS_COLORS,
        labels={
            "periodo": "Intervalo",
            "porcentaje_superficie_valida": "Superficie válida (%)",
            "clase": "Clase de cambio",
        },
    )
    fig_timeline.update_layout(
        barmode="stack",
        height=470,
        legend_title_text="Clase de cambio relativo",
        legend_orientation="h",
        legend_y=-0.28,
        margin=dict(l=20, r=20, t=20, b=110),
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig_timeline.update_yaxes(range=[0, 100], gridcolor="#DDD8CF")
    st.plotly_chart(fig_timeline, width="stretch")

    left, right = st.columns([1.15, 0.85])
    with left:
        st.subheader(f"Composición del intervalo {selected_period}")
        selected_classes["clase"] = pd.Categorical(
            selected_classes["clase"], CLASS_ORDER, ordered=True
        )
        fig_selected = px.bar(
            selected_classes.sort_values("clase"),
            x="porcentaje_superficie_valida",
            y="clase",
            orientation="h",
            color="clase",
            color_discrete_map=CLASS_COLORS,
            text=selected_classes.sort_values("clase")["porcentaje_superficie_valida"].map(
                lambda value: f"{value:.1f} %"
            ),
            labels={"porcentaje_superficie_valida": "Superficie válida (%)", "clase": ""},
        )
        fig_selected.update_layout(
            showlegend=False,
            height=360,
            margin=dict(l=20, r=30, t=10, b=30),
            plot_bgcolor="rgba(0,0,0,0)",
        )
        fig_selected.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(fig_selected, width="stretch")
    with right:
        st.subheader("Estadísticos del cambio")
        stats_table = pd.DataFrame(
            {
                "Indicador": ["Media", "Mediana", "Percentil 2", "Percentil 98", "Desv. estándar"],
                "Valor": [
                    selected_summary["media"],
                    selected_summary["mediana"],
                    selected_summary["p02"],
                    selected_summary["p98"],
                    selected_summary["desviacion_estandar"],
                ],
            }
        )
        stats_table["Valor"] = stats_table["Valor"].map(lambda value: f"{value:.3f}")
        st.dataframe(stats_table, hide_index=True, width="stretch")
        st.info(
            "La media o mediana cercana a cero no implica ausencia de cambios locales. "
            "Las variaciones positivas y negativas pueden compensarse al resumir todo el AOI."
        )

with tab_territory:
    st.subheader(f"Composición territorial: {selected_zone}")
    zone_increase = selected_zones.loc[
        selected_zones["clase"].isin(["Aumento moderado", "Aumento fuerte"]),
        "porcentaje_zona_valida",
    ].sum()
    zone_decrease = selected_zones.loc[
        selected_zones["clase"].isin(["Disminución moderada", "Disminución fuerte"]),
        "porcentaje_zona_valida",
    ].sum()
    zone_stable = selected_zones.loc[
        selected_zones["clase"] == "Cambio bajo o estabilidad relativa",
        "porcentaje_zona_valida",
    ].iloc[0]

    z1, z2, z3 = st.columns(3)
    z1.metric("Aumento relativo en la zona", f"{zone_increase:.1f} %")
    z2.metric("Cambio bajo en la zona", f"{zone_stable:.1f} %")
    z3.metric("Disminución relativa en la zona", f"{zone_decrease:.1f} %")

    all_zones = zones.loc[zones["periodo"] == selected_period].copy()
    all_zones["clase"] = pd.Categorical(all_zones["clase"], CLASS_ORDER, ordered=True)
    fig_zones = px.bar(
        all_zones.sort_values(["descripcion_zona", "clase"]),
        x="descripcion_zona",
        y="porcentaje_zona_valida",
        color="clase",
        category_orders={"descripcion_zona": ZONE_ORDER, "clase": CLASS_ORDER},
        color_discrete_map=CLASS_COLORS,
        labels={
            "descripcion_zona": "Zona",
            "porcentaje_zona_valida": "Superficie de la zona (%)",
            "clase": "Clase de cambio",
        },
    )
    fig_zones.update_layout(
        barmode="stack",
        height=500,
        legend_orientation="h",
        legend_y=-0.3,
        margin=dict(l=20, r=20, t=20, b=130),
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig_zones.update_yaxes(range=[0, 100], gridcolor="#DDD8CF")
    st.plotly_chart(fig_zones, width="stretch")
    st.caption(
        "La zonificación permite distinguir si la señal se concentra cerca del punto de referencia "
        "o si también aparece en el contexto regional. Su interpretación requiere contraste con "
        "cartografía operacional, permisos, campañas de terreno y antecedentes ambientales."
    )

with tab_priorities:
    st.subheader("Sectores priorizados para revisión")
    priority_2025 = priorities.loc[priorities["periodo"] == "2021-2025"].copy()
    priority_summary = (
        priority_2025.groupby("prioridad", as_index=False)
        .agg(cantidad=("cantidad", "sum"), superficie_ha=("superficie_ha", "sum"))
    )
    priority_order = ["Alta", "Media", "Exploratoria"]
    priority_summary["prioridad"] = pd.Categorical(
        priority_summary["prioridad"], priority_order, ordered=True
    )
    priority_summary = priority_summary.sort_values("prioridad")

    p1, p2, p3 = st.columns(3)
    p1.metric("Sectores identificados", f"{int(priority_summary['cantidad'].sum())}")
    p2.metric("Superficie priorizada", f"{priority_summary['superficie_ha'].sum() / 100:.2f} km²")
    p3.metric(
        "Superficie de prioridad alta",
        f"{priority_summary.loc[priority_summary['prioridad'] == 'Alta', 'superficie_ha'].iloc[0] / 100:.2f} km²",
    )

    c1, c2 = st.columns([1, 1])
    with c1:
        fig_priority = go.Figure()
        colors = {"Alta": "#BD2031", "Media": "#EE9671", "Exploratoria": "#D9AE56"}
        fig_priority.add_bar(
            x=priority_summary["prioridad"].astype(str),
            y=priority_summary["superficie_ha"] / 100,
            marker_color=[colors[str(value)] for value in priority_summary["prioridad"]],
            text=(priority_summary["superficie_ha"] / 100).map(lambda value: f"{value:.2f} km²"),
            textposition="outside",
        )
        fig_priority.update_layout(
            title="Superficie por nivel de prioridad",
            xaxis_title="Nivel de prioridad",
            yaxis_title="Superficie (km²)",
            height=400,
            margin=dict(l=20, r=20, t=55, b=30),
            plot_bgcolor="rgba(0,0,0,0)",
        )
        fig_priority.update_yaxes(gridcolor="#DDD8CF")
        st.plotly_chart(fig_priority, width="stretch")
    with c2:
        priority_table = priority_summary.copy()
        priority_table["prioridad"] = priority_table["prioridad"].astype(str)
        priority_table["superficie_km2"] = priority_table["superficie_ha"] / 100
        priority_table = priority_table.rename(
            columns={
                "prioridad": "Prioridad",
                "cantidad": "Sectores",
                "superficie_km2": "Superficie (km²)",
            }
        )[["Prioridad", "Sectores", "Superficie (km²)"]]
        priority_table["Superficie (km²)"] = priority_table["Superficie (km²)"].map(
            lambda value: f"{value:.2f}"
        )
        st.dataframe(priority_table, hide_index=True, width="stretch")
        st.markdown(
            """
            **Uso propuesto**

            1. Contrastar los sectores con planes, permisos y cartografía operacional.
            2. Revisar accesibilidad y criticidad territorial.
            3. Programar inspecciones donde la incertidumbre o relevancia lo justifique.
            4. Documentar la verificación para alimentar el siguiente ciclo de monitoreo.
            """
        )

with tab_products:
    st.subheader("Productos cartográficos y comunicación técnica")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.image(DOC_ASSETS / "evolucion_temporal_bsi.jpg", width="stretch")
        st.markdown("**Evolución temporal del cambio relativo del BSI**")
        st.download_button(
            "Descargar lámina en PDF",
            data=(ROOT / "outputs" / "mapas" / "lamina_03_comparacion_temporal_cambio_bsi_2005_2025.pdf").read_bytes(),
            file_name="lamina_evolucion_temporal_BSI_2005_2025.pdf",
            mime="application/pdf",
            width="stretch",
        )
    with col_b:
        st.image(DOC_ASSETS / "contexto_territorial.jpg", width="stretch")
        st.markdown("**Contexto territorial y sectores priorizados**")
        st.download_button(
            "Descargar lámina en PDF",
            data=(ROOT / "outputs" / "maps" / "07_contexto_territorial_BSI_2021_2025.pdf").read_bytes(),
            file_name="contexto_territorial_BSI_2021_2025.pdf",
            mime="application/pdf",
            width="stretch",
        )
    with col_c:
        st.image(DOC_ASSETS / "sintesis_cuantitativa.jpg", width="stretch")
        st.markdown("**Síntesis cuantitativa territorial**")
        st.download_button(
            "Descargar lámina en PDF",
            data=(ROOT / "outputs" / "maps" / "08_sintesis_cuantitativa_territorial_BSI_2021_2025.pdf").read_bytes(),
            file_name="sintesis_cuantitativa_territorial_BSI_2021_2025.pdf",
            mime="application/pdf",
            width="stretch",
        )

    st.divider()
    st.markdown(
        "El informe técnico reúne la metodología, la ecuación del BSI, los resultados, "
        "sus aplicaciones para la gestión minera y las limitaciones del análisis."
    )
    st.download_button(
        "Descargar informe técnico",
        data=(ROOT / "outputs" / "informe_tecnico" / "Informe_tecnico_monitoreo_satelital_DGM.pdf").read_bytes(),
        file_name="Informe_tecnico_monitoreo_satelital_DGM.pdf",
        mime="application/pdf",
        type="primary",
    )

st.markdown(
    """
    <div class="footer-note">
    Elaboración propia con Landsat Collection 2 Level 2, Google Earth Engine, Python y QGIS.
    El dashboard presenta resultados de portafolio y no reemplaza una evaluación ambiental,
    geotécnica ni operacional.
    </div>
    """,
    unsafe_allow_html=True,
)
