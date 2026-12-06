"""
core.py — back-end partagé (web + mobile). Pas d'API à lancer : tout tourne dans Streamlit.

Fichiers à mettre dans CE dossier :
  model.pkl                 -> le pipeline `final` du notebook   (joblib.dump(final, "model.pkl"))
  base_connaissances.json   -> généré par le notebook (descriptions, précautions, niveau)
  Symptom2Disease.csv       -> (optionnel) si model.pkl est absent, le modèle est ré-entraîné depuis ce CSV
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

BASE = Path(__file__).parent
SEUIL = 0.4          # même seuil que le notebook : en dessous, résultat « incertain »
DB = BASE / "history.db"


def _trouver(noms):
    """Cherche un fichier dans ce dossier, puis dans les dossiers parents et leurs sous-dossiers backend."""
    dossiers = [BASE, BASE / "backend"]
    for p in list(BASE.parents)[:3]:
        dossiers += [p, p / "backend"]
    for d in dossiers:
        for n in noms:
            if (d / n).exists():
                return d / n
    return None


# Chiffres réels du notebook (page « À propos »)
INFOS = {
    "donnees": "Symptom2Disease : 1 200 textes (1 153 après suppression des doublons)",
    "classes": "24 maladies",
    "modele": "TF-IDF (mots et paires de mots) + régression logistique",
    "accuracy": "98,27 % (Accuracy sur le jeu de test, 173 exemples)",
}

SYMPTOMES = {
    "fever": "Fièvre", "headache": "Maux de tête", "cough": "Toux", "vomiting": "Vomissements",
    "chills": "Frissons", "skin rash": "Éruption cutanée", "joint pain": "Douleur articulaire",
    "fatigue": "Fatigue", "stomach pain": "Mal au ventre", "nausea": "Nausée",
    "sore throat": "Mal de gorge", "sweating": "Sueurs", "itching": "Démangeaisons",
    "blurred vision": "Vision floue", "burning urination": "Brûlure en urinant",
}


# ------------------------------------------------------------------ modèle
@st.cache_resource
def charger_modele():
    p = _trouver(["modele.joblib", "model.pkl", "modele.pkl", "model.joblib"])
    if p is not None:
        m = joblib.load(p)
        if isinstance(m, dict):  # au cas où le fichier contient un dictionnaire
            m = next((v for v in m.values() if hasattr(v, "predict_proba")), m)
        return m
    p = BASE / "model.pkl"
    csv = _trouver(["Symptom2Disease.csv"])
    if csv is not None:  # ré-entraînement identique au notebook
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        df = pd.read_csv(csv)
        df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
        df = df.dropna().drop_duplicates(subset="text")
        m = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                      ("clf", LogisticRegression(max_iter=2000, C=10))])
        m.fit(df["text"], df["label"])
        joblib.dump(m, p)
        return m
    return None


@st.cache_data
def charger_kb():
    f = _trouver(["base_connaissances.json"])
    if f is None:
        return {}
    return {r["label"]: r for r in json.loads(f.read_text(encoding="utf-8"))}


def modele_ok():
    return charger_modele() is not None


def _precautions(rec):
    out = []
    for i in range(1, 5):
        v = rec.get(f"Precaution_{i}")
        if v and str(v).lower() != "nan":
            out.append(str(v))
    return out


def _mots_importants(m, texte, classe, n=5):
    """Mots du texte qui ont le plus pesé dans la décision (TF-IDF × coefficients)."""
    try:
        vec, clf = m.named_steps["tfidf"], m.named_steps["clf"]
        X = vec.transform([texte])
        i = list(clf.classes_).index(classe)
        contrib = X.multiply(clf.coef_[i]).tocoo()
        noms = vec.get_feature_names_out()
        tri = sorted(zip(contrib.col, contrib.data), key=lambda t: -t[1])
        return [noms[c] for c, v in tri if v > 0][:n]
    except Exception:
        return []


def analyser(texte: str, k: int = 3) -> dict:
    m = charger_modele()
    if m is None:
        raise RuntimeError("model.pkl introuvable : ajoutez-le (ou Symptom2Disease.csv) dans le dossier.")
    texte = " ".join(texte.split())
    if len(texte.split()) < 3:
        raise ValueError("Décrivez au moins 3 mots (ex. « fever and cough »).")
    proba = m.predict_proba([texte])[0]
    idx = proba.argsort()[::-1][:k]
    top = [(str(m.classes_[i]), float(proba[i])) for i in idx]
    classe, p = top[0]
    rec = charger_kb().get(classe, {})
    return {
        "texte": texte, "classe": classe, "confiance": p, "top": top,
        "incertain": p < SEUIL, "description": rec.get("Description") or "",
        "precautions": _precautions(rec), "niveau": str(rec.get("niveau") or ""),
        "mots": _mots_importants(m, texte, classe),
    }


# ------------------------------------------------------------------ historique (SQLite)
def _con():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS analyses(
        id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, texte TEXT, classe TEXT,
        confiance REAL, details TEXT, source TEXT)""")
    return con


def enregistrer(res: dict, source="web") -> int:
    with _con() as con:
        cur = con.execute(
            "INSERT INTO analyses(date,texte,classe,confiance,details,source) VALUES (?,?,?,?,?,?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M"), res["texte"], res["classe"], res["confiance"],
             json.dumps(res, ensure_ascii=False), source))
        return cur.lastrowid


def historique() -> pd.DataFrame:
    with _con() as con:
        return pd.read_sql_query("SELECT id,date,texte,classe,confiance,source FROM analyses ORDER BY id DESC", con)


def lire(id_=None):
    with _con() as con:
        row = con.execute("SELECT details FROM analyses WHERE id=?" if id_ else
                          "SELECT details FROM analyses ORDER BY id DESC LIMIT 1",
                          (id_,) if id_ else ()).fetchone()
    return json.loads(row[0]) if row else None


def rapport_txt(res: dict) -> str:
    L = ["MedAI - Rapport d'analyse", "",
         f"Description : {res['texte']}", f"Maladie prédite : {res['classe']}",
         f"Confiance : {res['confiance']*100:.0f} %"]
    if res.get("niveau"):
        L.append(f"Niveau de priorité : {res['niveau']}")
    if res.get("description"):
        L += ["", "Description de la maladie :", res["description"]]
    if res.get("precautions"):
        L += ["", "Précautions :"] + [f"- {p}" for p in res["precautions"]]
    L += ["", "Autres possibilités :"] + [f"- {c} ({p*100:.0f} %)" for c, p in res["top"][1:]]
    L += ["", "Avertissement : prédiction indicative, elle ne remplace pas un avis médical."]
    return "\n".join(L)