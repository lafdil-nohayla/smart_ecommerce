import re, pandas as pd

def clean_price(p):
    if p is None: return None
    n = re.findall(r"[\d.]+", str(p).replace(",","."))
    return float(n[0]) if n else None

def clean_text(t):
    if not t: return ""
    t = re.sub(r"<[^>]+>"," ",str(t))
    return re.sub(r"\s+"," ",t).strip()

def clean_rating(r):
    try: return round(min(max(float(r),0),5),2)
    except: return None

def normalize_dataframe(df):
    cols=["product_id","nom","categorie","marque","prix","prix_promo","remise","devise","rating","nb_reviews","stock","disponible","description","tags","shop","pays","plateforme","url_produit"]
    for c in cols:
        if c not in df.columns: df[c]=None
    df["prix"]=df["prix"].apply(clean_price)
    df["prix_promo"]=df["prix_promo"].apply(clean_price)
    df["rating"]=df["rating"].apply(clean_rating)
    df["description"]=df["description"].apply(clean_text)
    df["nom"]=df["nom"].apply(clean_text)
    mask=df["remise"].isna()&df["prix"].notna()&df["prix_promo"].notna()
    df.loc[mask,"remise"]=((df.loc[mask,"prix"]-df.loc[mask,"prix_promo"])/df.loc[mask,"prix"]*100).round(1)
    df=df.drop_duplicates(subset=["nom","shop"]).reset_index(drop=True)
    df["product_id"]=df.index+1
    return df[cols]
