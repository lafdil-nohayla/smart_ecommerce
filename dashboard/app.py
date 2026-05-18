"""
dashboard/app.py
----------------
Dashboard BI interactif — Smart eCommerce Intelligence
Design professionnel clair avec typographie stylisée
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
import sys
sys.path.insert(0, "/home/nohayla/smart_ecommerce")

st.set_page_config(
    page_title="Smart eCommerce Intelligence",
    page_icon="🛒", layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

    .stApp { font-family: 'DM Sans', sans-serif; background-color: #f8fafc; }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%);
        border-right: 1px solid #e2e8f0;
    }

    .main-header {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 50%, #4f46e5 100%);
        border-radius: 16px; padding: 2rem 2.5rem; margin-bottom: 2rem;
    }
    .main-header h1 {
        font-family: 'Space Mono', monospace;
        font-size: 1.8rem; color: #ffffff; margin: 0;
    }
    .main-header p { color: #c7d2fe; margin: 0.5rem 0 0 0; font-size: 0.8rem; letter-spacing: 0.1em; }

    .section-title {
        font-family: 'Space Mono', monospace; font-size: 0.85rem; color: #4f46e5;
        border-left: 3px solid #4f46e5; padding-left: 10px; margin: 1.5rem 0 1rem 0;
    }

    .stTabs [data-baseweb="tab-list"] {
        background: #f1f5f9; border-radius: 10px; padding: 4px; gap: 4px; border: 1px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent; color: #94a3b8 !important;
        border-radius: 8px; font-size: 13px; font-weight: 500; padding: 8px 14px;
    }
    .stTabs [aria-selected="true"] {
        background: #ffffff !important; color: #4f46e5 !important;
        box-shadow: 0 1px 4px rgba(79,70,229,0.15);
    }

    [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e2e8f0;
        border-radius: 10px; padding: 1rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    [data-testid="stMetricLabel"] {
        color: #94a3b8 !important; font-size: 11px !important;
        text-transform: uppercase; letter-spacing: 0.06em;
    }
    [data-testid="stMetricValue"] {
        color: #4f46e5 !important; font-family: 'Space Mono', monospace !important;
    }

    .stButton > button {
        background: #ede9fe; color: #4f46e5; border: 1px solid #c4b5fd;
        border-radius: 8px; font-size: 12px; width: 100%; transition: all 0.2s;
    }
    .stButton > button:hover { background: #4f46e5; color: #ffffff; border-color: #4f46e5; }

    [data-testid="stDataFrame"] { border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden; }
    [data-testid="stChatMessage"] { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; margin-bottom: 0.5rem; }

    .badge {
        display: inline-block; background: #ede9fe; color: #4f46e5;
        border: 1px solid #c4b5fd; border-radius: 20px;
        padding: 2px 10px; font-size: 11px; font-family: 'Space Mono', monospace; margin: 2px;
    }
    .sidebar-logo { font-family: 'Space Mono', monospace; font-size: 1rem; color: #4f46e5; }
    .sidebar-subtitle { font-size: 10px; color: #94a3b8; letter-spacing: 0.1em; text-transform: uppercase; }
    hr { border-color: #e2e8f0; }
    .stSelectbox label { color: #4f46e5 !important; font-weight: 500; }
    .stSelectbox > div > div {
        background: #ede9fe !important;
        border: 1px solid #c4b5fd !important;
        border-radius: 8px !important;
        color: #4f46e5 !important;
    }
    .stSlider label { color: #4f46e5 !important; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

QCOLORS = ["#4f46e5","#10b981","#f59e0b","#ef4444","#3b82f6","#8b5cf6","#14b8a6"]


@st.cache_data
def load_data():
    data = {}
    for key, path in [("raw","data/products_raw.csv"),("scored","data/products_scored.csv"),
                      ("clustered","data/products_clustered.csv"),("top_k","data/top_k_products.csv"),
                      ("top_cat","data/top_k_by_category.csv")]:
        data[key] = pd.read_csv(path, encoding="utf-8-sig") if os.path.exists(path) else pd.DataFrame()
    for name, path in [("classif","data/classification_results.json"),
                       ("cluster","data/clustering_results.json"),
                       ("assoc","data/association_results.json")]:
        data[name] = json.load(open(path)) if os.path.exists(path) else {}
    return data

data       = load_data()
df_raw     = data.get("raw", pd.DataFrame())
df_cluster = data.get("clustered", pd.DataFrame())
df_top     = data.get("top_k", pd.DataFrame())
df_top_cat = data.get("top_cat", pd.DataFrame())
classif    = data.get("classif", {})
cluster    = data.get("cluster", {})
assoc      = data.get("assoc", {})

with st.sidebar:
    st.markdown("""
    <div style="padding:1rem 0 1.5rem 0;">
        <div class="sidebar-logo">⬡ Smart eCommerce</div>
        <div class="sidebar-subtitle">Intelligence Dashboard</div>
    </div>""", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("**FILTRES**")
    plateformes = ["Toutes"] + sorted(df_raw["plateforme"].dropna().unique().tolist()) if not df_raw.empty else ["Toutes"]
    selected_plateforme = st.selectbox("Plateforme", plateformes)
    boutiques = ["Toutes"] + sorted(df_raw["shop"].dropna().unique().tolist()) if not df_raw.empty else ["Toutes"]
    selected_boutique = st.selectbox("Boutique", boutiques)
    if not df_raw.empty and "prix" in df_raw.columns:
        pmin = float(df_raw["prix"].min())
        pmax = float(df_raw["prix"].quantile(0.99))
        prix_range = st.slider("Prix ($)", pmin, pmax, (pmin, pmax))
    else:
        prix_range = (0, 1000)
    st.markdown("---")
    st.markdown("**DATASET**")
    st.metric("Produits",   f"{len(df_raw):,}")
    st.metric("Boutiques",  df_raw["shop"].nunique() if not df_raw.empty else 0)
    st.metric("Catégories", df_raw["categorie"].nunique() if not df_raw.empty else 0)
    st.markdown("---")
    st.markdown('<div style="font-size:10px;color:#94a3b8;text-align:center;">FST Tanger · LSI 2 · 2025/2026</div>', unsafe_allow_html=True)


def filter_df(df):
    if df.empty: return df
    f = df.copy()
    if selected_plateforme != "Toutes" and "plateforme" in f.columns:
        f = f[f["plateforme"] == selected_plateforme]
    if selected_boutique != "Toutes" and "shop" in f.columns:
        f = f[f["shop"] == selected_boutique]
    if "prix" in f.columns:
        f = f[(f["prix"] >= prix_range[0]) & (f["prix"] <= prix_range[1])]
    return f

df_filtered = filter_df(df_raw)

st.markdown("""
<div class="main-header">
    <h1>🛒 Smart eCommerce Intelligence</h1>
    <p>PIPELINE A2A · ANALYSE ML · BI INTERACTIVE · LLM ENRICHMENT</p>
</div>""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📈  Vue Générale", "🏆  Top-K Produits", "🤖  Classification ML",
    "🔵  Clustering", "🔗  Règles d'Association", "🧠  Assistant LLM",
    "⚙️  Journal MCP"
])

# ════════════════ TAB 1 ════════════════
with tab1:
    st.markdown('<div class="section-title">KPIs Principaux</div>', unsafe_allow_html=True)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("🛍️ Produits", f"{len(df_filtered):,}")
    c2.metric("💰 Prix Moyen", f"${df_filtered['prix'].mean():.2f}" if not df_filtered.empty else "$0")
    avg_r = df_filtered["rating"].mean() if not df_filtered.empty and "rating" in df_filtered.columns else None
    c3.metric("⭐ Rating Moyen", f"{avg_r:.2f}/5" if avg_r is not None and not pd.isna(avg_r) else "N/A")
    promo = df_filtered["prix_promo"].notna().sum() if not df_filtered.empty and "prix_promo" in df_filtered.columns else 0
    c4.metric("🏷️ Avec Promo", f"{promo:,}")

    st.markdown('<div class="section-title">Répartition & Distribution</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        if not df_filtered.empty and "plateforme" in df_filtered.columns:
            pc = df_filtered["plateforme"].value_counts().reset_index()
            pc.columns = ["Plateforme","Nombre"]
            fig = px.pie(pc, values="Nombre", names="Plateforme", color_discrete_sequence=QCOLORS, hole=0.5)
            fig.update_layout(height=320, margin=dict(t=20,b=20))
            st.plotly_chart(fig, use_container_width=True)
    with col2:
        if not df_filtered.empty and "prix" in df_filtered.columns:
            plat_colors = {p: QCOLORS[i] for i, p in enumerate(df_filtered["plateforme"].dropna().unique())}
            fig = px.histogram(df_filtered[df_filtered["prix"]>0], x="prix", nbins=50,
                  color="plateforme", color_discrete_map=plat_colors,
                  barmode="stack", opacity=0.7)
            fig.update_layout(height=320, showlegend=False, margin=dict(t=20,b=20), xaxis_title="Prix ($)", yaxis_title="Nombre")
            st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="section-title">Top 10 Catégories</div>', unsafe_allow_html=True)
        if not df_filtered.empty and "categorie" in df_filtered.columns:
            cc = df_filtered["categorie"].value_counts().head(10).reset_index()
            cc.columns = ["Catégorie","Nombre"]
            fig = px.bar(cc, x="Nombre", y="Catégorie", orientation="h", color="Nombre", color_continuous_scale="Purples")
            fig.update_layout(height=350, margin=dict(t=20,b=20), yaxis={"categoryorder":"total ascending"})
            st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.markdown('<div class="section-title">Prix vs Rating</div>', unsafe_allow_html=True)
        if not df_filtered.empty:
            sample = df_filtered[df_filtered["prix"]>0].dropna(subset=["rating"])
            if not sample.empty:
                fig = px.scatter(sample, x="prix", y="rating", color="plateforme",
                                hover_data=["nom","shop"], color_discrete_sequence=QCOLORS, opacity=0.7)
                fig.update_layout(height=350, margin=dict(t=20,b=20))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Pas de ratings disponibles pour cette sélection.")

    st.markdown('<div class="section-title">Produits par Boutique</div>', unsafe_allow_html=True)
    if not df_filtered.empty and "shop" in df_filtered.columns:
        ss = df_filtered.groupby("shop").agg(Produits=("nom","count"), Prix_moyen=("prix","mean"), Rating_moyen=("rating","mean")).round(2).reset_index()
        ss.columns = ["Boutique","Produits","Prix moyen ($)","Rating moyen"]
        st.dataframe(ss, use_container_width=True)

# ════════════════ TAB 2 ════════════════
with tab2:
    if not df_top.empty:
        st.markdown('<div class="section-title">Métriques Top-K</div>', unsafe_allow_html=True)
        c1,c2,c3 = st.columns(3)
        c1.metric("🏆 Sélectionnés", len(df_top))
        c2.metric("⭐ Score moyen", f"{df_top['score'].mean():.4f}")
        c3.metric("💰 Prix moyen", f"${df_top['prix'].mean():.2f}")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('<div class="section-title">Score des Top 20</div>', unsafe_allow_html=True)
            fig = px.bar(df_top.head(20), x="score", y="nom", orientation="h",
                        color="score", color_continuous_scale="Viridis",
                        range_color=[df_top["score"].min(), df_top["score"].max()])
            fig.update_layout(height=500, margin=dict(t=20,b=20),
                            yaxis={"categoryorder":"total ascending"},
                            coloraxis_colorbar=dict(title="Score"))
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            st.markdown('<div class="section-title">Répartition par Catégorie</div>', unsafe_allow_html=True)
            ct = df_top["categorie"].value_counts().head(15).reset_index()
            ct.columns = ["Catégorie","Nombre"]
            fig = px.pie(ct, values="Nombre", names="Catégorie", color_discrete_sequence=QCOLORS, hole=0.4)
            fig.update_layout(height=500, margin=dict(t=20,b=20))
            st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="section-title">Tableau Top-100</div>', unsafe_allow_html=True)
        cols_show = ["rank","nom","categorie","prix","rating","score","shop","plateforme"]
        avail = [c for c in cols_show if c in df_top.columns]
        st.dataframe(df_top[avail].style.background_gradient(subset=["score"], cmap="viridis"),
                    use_container_width=True, height=400)
        st.markdown('<div class="section-title">Top 5 par Catégorie</div>', unsafe_allow_html=True)
        if not df_top_cat.empty:
            sel_cat = st.selectbox("Choisir une catégorie", df_top_cat["categorie"].unique()[:20])
            cat_data = df_top_cat[df_top_cat["categorie"] == sel_cat]
            a = [c for c in avail if c in cat_data.columns]
            st.dataframe(cat_data[a] if a else cat_data, use_container_width=True)
    else:
        st.warning("Données Top-K non disponibles.")

# ════════════════ TAB 3 ════════════════
with tab3:
    if classif:
        rf  = classif.get("random_forest", {})
        xgb = classif.get("xgboost", {})
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('<div class="section-title">🌲 Random Forest</div>', unsafe_allow_html=True)
            m1,m2 = st.columns(2)
            m1.metric("Accuracy",  f"{float(rf.get('accuracy',0))*100:.2f}%")
            m2.metric("F1 Score",  f"{float(rf.get('f1_score',0))*100:.2f}%")
            m3,m4 = st.columns(2)
            m3.metric("Precision", f"{float(rf.get('precision',0))*100:.2f}%")
            m4.metric("Recall",    f"{float(rf.get('recall',0))*100:.2f}%")
            if "feature_importance" in rf:
                fi = pd.DataFrame(list(rf["feature_importance"].items()),columns=["Feature","Importance"]).sort_values("Importance")
                fig = px.bar(fi, x="Importance", y="Feature", orientation="h", color="Importance", color_continuous_scale="Blues")
                fig.update_layout(height=280, margin=dict(t=20,b=20))
                st.plotly_chart(fig, use_container_width=True)
        with col2:
            st.markdown('<div class="section-title">⚡ XGBoost</div>', unsafe_allow_html=True)
            m1,m2 = st.columns(2)
            m1.metric("Accuracy",  f"{float(xgb.get('accuracy',0))*100:.2f}%")
            m2.metric("F1 Score",  f"{float(xgb.get('f1_score',0))*100:.2f}%")
            m3,m4 = st.columns(2)
            m3.metric("Precision", f"{float(xgb.get('precision',0))*100:.2f}%")
            m4.metric("Recall",    f"{float(xgb.get('recall',0))*100:.2f}%")
            if "feature_importance" in xgb:
                fi = pd.DataFrame(list(xgb["feature_importance"].items()),columns=["Feature","Importance"]).sort_values("Importance")
                fig = px.bar(fi, x="Importance", y="Feature", orientation="h", color="Importance", color_continuous_scale="Oranges")
                fig.update_layout(height=280, margin=dict(t=20,b=20))
                st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="section-title">Comparaison des Modèles</div>', unsafe_allow_html=True)
        df_m = pd.DataFrame({
            "Modèle":["Random Forest","XGBoost"],
            "Accuracy":[float(rf.get("accuracy",0)),float(xgb.get("accuracy",0))],
            "F1 Score":[float(rf.get("f1_score",0)),float(xgb.get("f1_score",0))],
            "Precision":[float(rf.get("precision",0)),float(xgb.get("precision",0))],
            "Recall":[float(rf.get("recall",0)),float(xgb.get("recall",0))],
        })
        fig = px.bar(df_m.melt(id_vars="Modèle",var_name="Métrique",value_name="Score"),
                    x="Métrique", y="Score", color="Modèle", barmode="group",
                    color_discrete_sequence=["#4f46e5","#10b981"])
        fig.update_layout(height=350, margin=dict(t=20,b=20), yaxis_range=[0.95,1.01])
        st.plotly_chart(fig, use_container_width=True)
        c1,c2,c3 = st.columns(3)
        c1.info(f"**Train** : {classif.get('train_size',0):,} produits")
        c2.info(f"**Test** : {classif.get('test_size',0):,} produits")
        c3.info(f"**Seuil Top** : {float(classif.get('threshold',0)):.4f}")
    else:
        st.warning("Résultats de classification non disponibles.")

# ════════════════ TAB 4 ════════════════
with tab4:
    if cluster:
        km = cluster.get("kmeans",{})
        db = cluster.get("dbscan",{})
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("KMeans Clusters",   km.get("n_clusters",0))
        c2.metric("KMeans Silhouette", f"{km.get('silhouette_score',0):.4f}")
        c3.metric("DBSCAN Clusters",   db.get("n_clusters",0))
        c4.metric("DBSCAN Silhouette", f"{db.get('silhouette_score',0):.4f}")
        st.markdown('<div class="section-title">Visualisation PCA 2D</div>', unsafe_allow_html=True)
        if os.path.exists("data/plots/clustering_pca.png"):
            st.image("data/plots/clustering_pca.png", use_container_width=True)
        if not df_cluster.empty and "cluster_kmeans" in df_cluster.columns:
            st.markdown('<div class="section-title">Profil des Clusters</div>', unsafe_allow_html=True)
            cp = df_cluster.groupby("cluster_kmeans").agg(
                Produits=("nom","count"), Prix_moyen=("prix","mean"),
                Rating_moyen=("rating","mean"),
                Score_moyen=("score","mean") if "score" in df_cluster.columns else ("prix","count")
            ).round(2).reset_index()
            cp.columns = ["Cluster","Produits","Prix moyen ($)","Rating moyen","Score moyen"]
            col1,col2 = st.columns(2)
            with col1:
                fig = px.bar(cp, x="Cluster", y="Produits",
                             color="Cluster",
                             color_discrete_sequence=QCOLORS,
                             text="Produits")
                fig.update_traces(textposition="outside")
                fig.update_layout(height=300, margin=dict(t=20,b=20))
                st.plotly_chart(fig, use_container_width=True)
            with col2:
                fig = px.scatter(cp, x="Prix moyen ($)", y="Score moyen", size="Produits", color="Cluster", color_discrete_sequence=QCOLORS)
                fig.update_layout(height=300, margin=dict(t=20,b=20))
                st.plotly_chart(fig, use_container_width=True)
            st.dataframe(cp, use_container_width=True)
            if "cluster_names" in km:
                st.markdown('<div class="section-title">Noms des Clusters</div>', unsafe_allow_html=True)
                cols = st.columns(len(km["cluster_names"]))
                for i,(k,v) in enumerate(km["cluster_names"].items()):
                    cols[i].markdown(f'<div class="badge">Cluster {k}</div><br><small style="color:#64748b">{v}</small>', unsafe_allow_html=True)
    else:
        st.warning("Résultats de clustering non disponibles.")

# ════════════════ TAB 5 ════════════════
with tab5:
    c1,c2,c3 = st.columns(3)
    c1.metric("Transactions boutiques", assoc.get("transactions_boutiques",0))
    c2.metric("Règles générées", f"{assoc.get('regles_boutiques',0):,}")
    c3.metric("Transactions tags", assoc.get("transactions_tags",0))
    for label, path in [("Règles par Boutique","data/association_rules_shop.csv"),("Règles par Tags","data/association_rules_tags.csv")]:
        if os.path.exists(path):
            st.markdown(f'<div class="section-title">{label}</div>', unsafe_allow_html=True)
            rules_df = pd.read_csv(path)
            if not rules_df.empty:
                for col in ["antecedents","consequents"]:
                    rules_df[col] = rules_df[col].astype(str)
                    rules_df[col] = rules_df[col].str.replace("frozenset", "", regex=False)
                    rules_df[col] = rules_df[col].str.replace("{", "", regex=False)
                    rules_df[col] = rules_df[col].str.replace("}", "", regex=False)
                    rules_df[col] = rules_df[col].str.replace("(", "", regex=False)
                    rules_df[col] = rules_df[col].str.replace(")", "", regex=False)
                    rules_df[col] = rules_df[col].str.replace("'", "", regex=False)
                    rules_df[col] = rules_df[col].str.strip()
                col1,col2 = st.columns(2)
                with col1:
                    min_lift = st.slider("Lift minimum", float(rules_df["lift"].min()), float(rules_df["lift"].max()), float(rules_df["lift"].quantile(0.5)), key=path)
                with col2:
                    top_n = st.slider("Nb règles", 5, 50, 10, key=path+"n")
                fr = rules_df[rules_df["lift"]>=min_lift].nlargest(top_n,"lift")
                fig = px.scatter(fr, x="support", y="confidence", size="lift", color="lift",
                                hover_data=["antecedents","consequents"], color_continuous_scale=["#dc2626","#f97316","#ca8a04","#16a34a"])
                fig.update_layout(height=320, margin=dict(t=20,b=20))
                st.plotly_chart(fig, use_container_width=True)
                dcols = [c for c in ["antecedents","consequents","support","confidence","lift"] if c in fr.columns]
                st.dataframe(fr[dcols].round(4), use_container_width=True)

# ════════════════ TAB 6 ════════════════
with tab6:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#4f46e5,#7c3aed);border-radius:12px;
    padding:1.2rem 1.5rem;margin-bottom:1.5rem;">
        <span style="font-family:'Space Mono',monospace;color:#ffffff;font-size:1.1rem;">🧠 Assistant LLM</span>
        <span style="color:#c7d2fe;font-size:12px;margin-left:1rem;">Powered by Groq · LLaMA 3.1</span>
    </div>""", unsafe_allow_html=True)

    llm1, llm2, llm3 = st.tabs(["📝 Produits Enrichis","📊 Rapport IA","💬 Chatbot BI"])

    with llm1:
        st.markdown('<div class="section-title">Top Produits enrichis par IA</div>', unsafe_allow_html=True)
        if os.path.exists("data/top_k_enriched.csv"):
            df_en = pd.read_csv("data/top_k_enriched.csv", encoding="utf-8-sig")
            for _, row in df_en.head(5).iterrows():
                with st.expander(f"🏆 {row.get('nom','')}  —  Score : {row.get('score','')}  —  ${row.get('prix','')}"):
                    col1, col2 = st.columns([1,2])
                    with col1:
                        st.markdown(f"""
                        <div class="badge">💰 ${row.get('prix','')}</div>
                        <div class="badge">🏪 {row.get('shop','')}</div>
                        <div class="badge">🏷️ {row.get('categorie','')}</div>
                        """, unsafe_allow_html=True)
                    with col2:
                        st.info(f"**Description IA :** {row.get('description_llm','N/A')}")
                        st.success(f"**Recommandation :** {row.get('recommandation_llm','N/A')}")
        else:
            st.warning("Lance d'abord : python -m llm.pipeline")

    with llm2:
        st.markdown('<div class="section-title">Rapport d\'Analyse IA</div>', unsafe_allow_html=True)
        if os.path.exists("data/llm_report.json"):
            with open("data/llm_report.json","r",encoding="utf-8") as f:
                report = json.load(f)
            st.caption(f"Généré le : {report.get('timestamp','')}")
            st.markdown("### 📈 Tendances du Marché")
            st.markdown(report.get("rapport_tendances",""))
            st.markdown("---")
            st.markdown("### ⚔️ Analyse Concurrentielle")
            st.markdown(report.get("analyse_concurrentielle",""))
            st.markdown("---")
            st.markdown("### 🏆 Résumé Top-K")
            st.info(report.get("resume_top_k",""))
        else:
            st.warning("Lance d'abord : python -m llm.pipeline")

    with llm3:
        st.markdown('<div class="section-title">Chatbot BI</div>', unsafe_allow_html=True)
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        st.markdown("**💡 Questions suggérées**")
        col1,col2,col3 = st.columns(3)
        with col1:
            if st.button("📦 Nombre de produits ?"):
                st.session_state.suggested = "Combien de produits sont dans le dataset ?"
            if st.button("💰 Prix moyen ?"):
                st.session_state.suggested = "Quel est le prix moyen des produits ?"
        with col2:
            if st.button("🏪 Quelles boutiques ?"):
                st.session_state.suggested = "Quelles sont les boutiques disponibles ?"
            if st.button("🏷️ Produits en promo ?"):
                st.session_state.suggested = "Combien de produits sont en promotion ?"
        with col3:
            if st.button("📈 Recommandations"):
                st.session_state.suggested = "Donne-moi 2 recommandations marketing."
            if st.button("🏆 Top catégories ?"):
                st.session_state.suggested = "Quelles sont les catégories les plus représentées ?"
        st.markdown("---")
        for msg in st.session_state.chat_history:
            st.chat_message(msg["role"]).write(msg["content"])
        user_input = st.chat_input("Posez votre question...") or st.session_state.pop("suggested", None)
        if user_input:
            st.chat_message("user").write(user_input)
            try:
                from groq import Groq
                from llm.chatbot import get_dataset_context, chat
                client  = Groq(api_key=os.environ.get("GROQ_API_KEY"))
                df_chat = pd.read_csv("data/products_scored.csv", encoding="utf-8-sig")
                context = get_dataset_context(df_chat)
                response = chat(client, context, st.session_state.chat_history[-10:], user_input)
                st.chat_message("assistant").write(response)
                st.session_state.chat_history.append({"role":"user","content":user_input})
                st.session_state.chat_history.append({"role":"assistant","content":response})
            except Exception as e:
                st.error(f"Erreur : {e}")

# ════════════════ TAB 7 : MCP ════════════════
with tab7:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#059669,#0d9488);border-radius:12px;
    padding:1.2rem 1.5rem;margin-bottom:1.5rem;">
        <span style="font-family:'Space Mono',monospace;color:#ffffff;font-size:1.1rem;">
            ⚙️ Architecture MCP
        </span>
        <span style="color:#a7f3d0;font-size:12px;margin-left:1rem;">
            Model Context Protocol · Anthropic
        </span>
    </div>""", unsafe_allow_html=True)

    # ── Architecture visuelle ──
    st.markdown('<div class="section-title">Architecture Host → Client → Server</div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div style="background:#ede9fe;border:1px solid #c4b5fd;border-radius:12px;padding:1rem;text-align:center;">
            <div style="font-family:'Space Mono',monospace;color:#4f46e5;font-size:1rem;">🏠 MCP HOST</div>
            <div style="color:#64748b;font-size:12px;margin-top:0.5rem;">SmartEcommerce-Host</div>
            <div style="color:#64748b;font-size:11px;">Orchestration & Permissions</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div style="background:#dcfce7;border:1px solid #86efac;border-radius:12px;padding:1rem;text-align:center;">
            <div style="font-family:'Space Mono',monospace;color:#16a34a;font-size:1rem;">📡 MCP CLIENT</div>
            <div style="color:#64748b;font-size:12px;margin-top:0.5rem;">dashboard-client</div>
            <div style="color:#64748b;font-size:11px;">Requêtes JSON-RPC 2.0</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div style="background:#dbeafe;border:1px solid #93c5fd;border-radius:12px;padding:1rem;text-align:center;">
            <div style="font-family:'Space Mono',monospace;color:#2563eb;font-size:1rem;">⚙️ MCP SERVER</div>
            <div style="color:#64748b;font-size:12px;margin-top:0.5rem;">ecommerce-server</div>
            <div style="color:#64748b;font-size:11px;">5 Outils eCommerce</div>
        </div>""", unsafe_allow_html=True)

    # ── Outils disponibles ──
    st.markdown('<div class="section-title">Outils MCP Disponibles</div>', unsafe_allow_html=True)
    outils = [
        ("get_top_products",      "Retourne les meilleurs produits selon le score ML"),
        ("get_dataset_stats",     "Retourne les statistiques globales du dataset"),
        ("get_cluster_info",      "Retourne les informations sur les clusters KMeans/DBSCAN"),
        ("get_association_rules", "Retourne les meilleures règles d'association"),
        ("search_products",       "Recherche des produits par catégorie ou boutique"),
    ]
    for nom, desc in outils:
        with st.expander(f"🔧 {nom}"):
            st.write(f"**Description :** {desc}")

    # ── Journal MCP ──
    st.markdown('<div class="section-title">Journal des Requêtes MCP</div>', unsafe_allow_html=True)
    if os.path.exists("data/mcp_logs.json"):
        with open("data/mcp_logs.json") as f:
            logs = json.load(f)
        for server_name, server_logs in logs.items():
            st.markdown(f"**Serveur : `{server_name}`**")
            if server_logs:
                log_df = pd.DataFrame(server_logs)

                st.dataframe(log_df, use_container_width=True)
                
                # KPIs logs
                c1, c2, c3 = st.columns(3)
                c1.metric("Total requêtes", len([l for l in server_logs if l["type"]=="REQUEST"]))
                c2.metric("Total réponses", len([l for l in server_logs if l["type"]=="RESPONSE"]))
                c3.metric("Méthodes uniques", len(set(l["method"] for l in server_logs)))
    else:
        st.info("Lance d'abord : `python -m mcp.mcp_server` pour générer les logs.")