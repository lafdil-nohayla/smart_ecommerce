"""
Génère une visualisation HTML du pipeline Kubeflow
"""
import json
import yaml

# Lire le YAML du pipeline
with open("kubeflow/pipeline_diagram.yaml", "r") as f:
    pipeline = yaml.safe_load(f)

# Créer le HTML
html = """<!DOCTYPE html>
<html>
<head>
    <title>Smart eCommerce Pipeline — Kubeflow</title>
    <style>
        body { font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }
        h1 { color: #1a73e8; text-align: center; }
        .subtitle { text-align: center; color: #666; margin-bottom: 30px; }
        .pipeline { display: flex; flex-direction: column; align-items: center; gap: 10px; }
        .step { background: white; border: 2px solid #1a73e8; border-radius: 12px;
                padding: 20px 40px; width: 400px; text-align: center;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1); position: relative; }
        .step h3 { color: #1a73e8; margin: 0 0 8px 0; font-size: 16px; }
        .step p { color: #555; margin: 0; font-size: 13px; }
        .step .tools { margin-top: 8px; }
        .tool { display: inline-block; background: #e8f0fe; color: #1a73e8;
                padding: 2px 8px; border-radius: 10px; font-size: 11px; margin: 2px; }
        .arrow { font-size: 24px; color: #1a73e8; }
        .status { position: absolute; top: 10px; right: 10px;
                  background: #34a853; color: white; border-radius: 50%;
                  width: 20px; height: 20px; display: flex; align-items: center;
                  justify-content: center; font-size: 12px; }
        .header { background: #1a73e8; color: white; padding: 20px;
                  border-radius: 12px; text-align: center; margin-bottom: 20px; }
        .header h1 { color: white; margin: 0; }
        .metrics { display: flex; justify-content: center; gap: 20px; margin-top: 30px; }
        .metric { background: white; border-radius: 10px; padding: 15px 25px;
                  text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .metric .value { font-size: 24px; font-weight: bold; color: #1a73e8; }
        .metric .label { font-size: 12px; color: #666; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛒 Smart eCommerce — Pipeline Kubeflow</h1>
        <p>Pipeline ML orchestré avec Kubeflow Pipelines sur Kubernetes</p>
    </div>

    <div class="pipeline">
        <div class="step">
            <div class="status">✓</div>
            <h3>1. Scraping A2A</h3>
            <p>Collecte des données produits depuis Shopify et WooCommerce</p>
            <div class="tools">
                <span class="tool">requests</span>
                <span class="tool">BeautifulSoup</span>
                <span class="tool">Scrapy</span>
                <span class="tool">Playwright</span>
            </div>
        </div>
        <div class="arrow">↓</div>
        <div class="step">
            <div class="status">✓</div>
            <h3>2. Preprocessing & Feature Engineering</h3>
            <p>Nettoyage, normalisation et création des features ML</p>
            <div class="tools">
                <span class="tool">pandas</span>
                <span class="tool">numpy</span>
                <span class="tool">scikit-learn</span>
            </div>
        </div>
        <div class="arrow">↓</div>
        <div class="step">
            <div class="status">✓</div>
            <h3>3. Scoring & Sélection Top-K</h3>
            <p>Score synthétique pondéré → sélection des 100 meilleurs produits</p>
            <div class="tools">
                <span class="tool">numpy</span>
                <span class="tool">pandas</span>
            </div>
        </div>
        <div class="arrow">↓</div>
        <div class="step">
            <div class="status">✓</div>
            <h3>4. Entraînement ML</h3>
            <p>Classification supervisée — Random Forest + XGBoost</p>
            <div class="tools">
                <span class="tool">scikit-learn</span>
                <span class="tool">XGBoost</span>
            </div>
        </div>
        <div class="arrow">↓</div>
        <div class="step">
            <div class="status">✓</div>
            <h3>5. Évaluation & Rapport</h3>
            <p>Métriques finales et rapport du pipeline</p>
            <div class="tools">
                <span class="tool">accuracy</span>
                <span class="tool">F1-score</span>
                <span class="tool">precision</span>
            </div>
        </div>
    </div>

    <div class="metrics">
        <div class="metric">
            <div class="value">6800</div>
            <div class="label">Produits scrapés</div>
        </div>
        <div class="metric">
            <div class="value">100</div>
            <div class="label">Top-K sélectionnés</div>
        </div>
        <div class="metric">
            <div class="value">99.93%</div>
            <div class="label">Accuracy RF</div>
        </div>
        <div class="metric">
            <div class="value">100%</div>
            <div class="label">Accuracy XGBoost</div>
        </div>
        <div class="metric">
            <div class="value">4</div>
            <div class="label">Clusters KMeans</div>
        </div>
    </div>
</body>
</html>"""

with open("kubeflow/pipeline_visualization.html", "w") as f:
    f.write(html)

print("Visualisation générée : kubeflow/pipeline_visualization.html")
