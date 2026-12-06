# MediGuide AI — SITE WEB (Streamlit).   Lancer :  python -m streamlit run app.py
# Ce fichier ne contient que le site web. Il utilise : core.py (modèle + historique) et assets_data.py (images).
import html as _h
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

import core
from assets_data import ASSETS

st.set_page_config(page_title="MediGuide AI", page_icon="🩺", layout="wide", initial_sidebar_state="expanded")

# ===================================================================== outils d'affichage
def H(s):  # évite que Markdown prenne le HTML indenté pour du code
    return " ".join(l.strip() for l in s.splitlines() if l.strip())


def img(name, height=None, width=None, cls=""):
    st_ = (f"height:{height}px;" if height else "") + (f"width:{width}px;" if width else "")
    return f'<img class="{cls}" style="{st_}" src="data:image/webp;base64,{ASSETS[name]}">'


# ----------------------------------------------------------------- icônes SVG
def ic(name, size=20):
    p = {
        "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
        "search": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
        "chart": '<path d="M5 21V11M12 21V4M19 21v-7"/>',
        "history": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><path d="M12 7.5h.01"/>',
        "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
        "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
        "check": '<path d="M5 13l4 4L19 7"/>',
        "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
        "eye": '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/>',
        "pen": '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
    }[name]
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{p}</svg>')


# ----------------------------------------------------------------- priorité (Faible / Modérée / Élevée)
def niveau_info(txt):
    t = (txt or "").lower()
    if t.startswith(("élev", "elev", "high", "haut")) or "lev" in t:
        return "elevee", "Élevée"
    if t.startswith(("mod", "med", "moy")):
        return "moderee", "Modérée"
    if t.startswith(("faib", "low", "bas")):
        return "faible", "Faible"
    return "", ""


def badge(txt):
    code, label = niveau_info(txt)
    if not code:
        return ""
    sym = {"faible": "✔", "moderee": "!", "elevee": "▲"}[code]  # le texte s'ajoute à la couleur
    return f'<span class="badge b-{code}">{sym} {label}</span>'


# ----------------------------------------------------------------- organe illustré (seulement associations évidentes)
ORGANES = {
    "pneumonia": "lungs", "bronchial asthma": "lungs", "common cold": "lungs",
    "hypertension": "heart", "migraine": "brain", "jaundice": "liver",
    "peptic ulcer disease": "stomach", "gastroesophageal reflux disease": "stomach", "gerd": "stomach",
    "urinary tract infection": "kidneys", "arthritis": "body_front", "cervical spondylosis": "body_back",
}


def organe(classe):
    return ORGANES.get((classe or "").strip().lower(), "shield")


# ----------------------------------------------------------------- zones du corps (information d'aide, ajoutée au texte)
ZONES = {
    "Tête": "I have pain in my head.", "Poitrine": "I have chest pain.",
    "Abdomen": "I have abdominal pain.", "Dos / cou": "I have back and neck pain.",
    "Articulations": "I have joint pain.", "Peau": "I have a skin problem.",
}


def construire_texte(sym, zone, desc):
    parts = []
    if sym:
        parts.append("I have " + ", ".join(sym) + ".")
    if zone:
        parts.append(ZONES[zone])
    if desc and desc.strip():
        parts.append(desc.strip())
    return " ".join(parts)


# ----------------------------------------------------------------- CSS
# ===================================================================== style (couleurs MediGuide AI)
BASE_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{--navy:#102C46;--turq:#24BEB5;--turq2:#1CA9A1;--ice:#EAF5F8;--txt:#263746;--txt2:#718096;
  --ok:#16A085;--warn:#F59E0B;--bad:#DC4C4C;--r:14px;--sh:0 4px 18px rgba(16,44,70,.08);--line:#D6E7EC}
html,body,.stApp,[class*="css"]{font-family:'Inter','Segoe UI',system-ui,sans-serif}
.stApp{background:var(--ice);color:var(--txt)}
header[data-testid="stHeader"]{display:none}
h1,h2,h3{color:var(--navy)}
.card{background:#fff;border-radius:var(--r);padding:24px;box-shadow:var(--sh);margin-bottom:18px}
.sec{font-size:1.15rem;font-weight:700;color:var(--navy);margin:0 0 10px}
.muted{color:var(--txt2);font-size:.9rem}
a.btn{display:inline-block;background:var(--turq);color:#fff!important;text-decoration:none!important;font-weight:600;
  padding:13px 24px;border-radius:10px}
a.btn:hover{background:var(--turq2)}
/* badges priorité */
.badge{display:inline-block;padding:4px 12px;border-radius:20px;font-size:.82rem;font-weight:700;border:1.5px solid}
.b-faible{background:#E6F7F2;color:var(--ok);border-color:var(--ok)}
.b-moderee{background:#FEF3DC;color:#B7740A;border-color:var(--warn)}
.b-elevee{background:#FDE9E9;color:var(--bad);border-color:var(--bad)}
/* barres Top 3 */
.row3{display:flex;align-items:center;gap:12px;margin:10px 0}
.row3 .rk{width:26px;height:26px;border-radius:50%;background:var(--ice);color:var(--navy);font-weight:700;display:grid;place-items:center;font-size:.85rem}
.row3 .nm{flex:0 0 38%;font-weight:600}
.bar{flex:1;background:#E3EEF1;border-radius:8px;height:10px;overflow:hidden}
.bar span{display:block;height:100%;background:var(--turq)}
.row3.first .bar span{background:var(--navy)}
.avert{background:#FEF3DC;border-left:5px solid var(--warn);border-radius:10px;padding:12px 14px;font-size:.9rem;margin-top:12px}
.ok{background:#E6F7F2;border-radius:10px;padding:12px 16px;color:var(--ok);font-weight:700}
/* widgets Streamlit */
.stButton>button p,.stDownloadButton>button p{color:inherit;font-weight:600}
.stButton>button[kind="primary"],.stDownloadButton>button{background:var(--turq);color:#fff;border:0;border-radius:10px;min-height:46px}
.stButton>button[kind="primary"]:hover,.stDownloadButton>button:hover{background:var(--turq2);color:#fff}
.stButton>button[kind="secondary"]{background:#fff;color:var(--navy);border:1.5px solid var(--navy);border-radius:10px;min-height:46px}
.stTextArea textarea,.stTextInput input,div[data-baseweb="select"]>div{background:#fff!important;border:1.5px solid var(--line)!important;border-radius:12px!important;color:var(--txt)}
[data-testid="stPills"] button{border-radius:20px;border:1.5px solid var(--line);background:#fff;color:var(--navy);min-height:40px}
[data-testid="stPills"] button[kind="pillsActive"],[data-testid="stPills"] button[data-testid="stBaseButton-pillsActive"],
[data-testid="stPills"] button[aria-checked="true"]{background:var(--turq)!important;color:#fff!important;border-color:var(--turq)!important}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:var(--r);box-shadow:var(--sh);border:0}
[data-testid="stExpander"]{background:#fff;border:1px solid var(--line);border-radius:12px}
</style>"""

WEB_CSS = """<style>
.block-container{max-width:1080px;padding:1.6rem 2rem 3rem!important}
section[data-testid="stSidebar"]{min-width:250px!important;max-width:250px!important}
section[data-testid="stSidebar"]>div:first-child{background:var(--navy)}
.brand{display:flex;align-items:center;gap:10px;margin:.3rem 0 1.6rem}
.brand b{color:#fff;font-size:1.25rem}.brand b i{color:var(--turq);font-style:normal}
.nav a{display:flex;align-items:center;gap:12px;padding:12px 14px;margin:5px 0;border-radius:10px;color:#C9D9E5!important;
  text-decoration:none!important;font-weight:500}
.nav a:hover{background:rgba(255,255,255,.08)}
.nav a.on{background:var(--turq);color:#fff!important;font-weight:700}
.sfoot{color:#9FB6C8;font-size:.8rem;margin-top:60px;line-height:1.7;display:flex;gap:8px;align-items:flex-start}
.pghead{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;color:var(--txt2);font-size:.88rem}
.pghead b{color:var(--navy);font-size:1.7rem;font-weight:800}
.hero{display:flex;align-items:center;gap:20px;padding:34px 40px;overflow:hidden}
.hero-l{flex:1.2}.hero-l h1{font-size:2.6rem;font-weight:800;margin:0 0 6px;color:var(--navy)}
.hero-l .lead{font-size:1.2rem;font-weight:600;color:var(--turq2);margin:0 0 10px}
.hero-r{flex:.8;display:flex;justify-content:center;position:relative}
.hero-r .halo{position:absolute;width:300px;height:300px;border-radius:50%;background:linear-gradient(160deg,#CFF1EE,#EAF5F8);top:50px}
.hero-r img{position:relative;height:340px}
.feats{display:flex;gap:18px;margin-bottom:18px}
.feat{flex:1;background:#fff;border-radius:var(--r);box-shadow:var(--sh);padding:22px;text-align:center}
.feat .ico{width:48px;height:48px;border-radius:50%;background:#DDF5F3;color:var(--turq2);display:grid;place-items:center;margin:0 auto 10px}
.feat b{display:block;color:var(--navy);margin-bottom:4px}
.steps{display:flex;gap:18px}.step{flex:1;text-align:center}
.step .n{width:34px;height:34px;border-radius:50%;background:var(--navy);color:#fff;display:grid;place-items:center;margin:0 auto 8px;font-weight:700}
.bodycard{text-align:center}
.bodycard img{height:300px}
.res{display:flex;gap:26px;align-items:center}
.res img{height:150px}
.res .nom{font-size:2rem;font-weight:800;color:var(--navy);line-height:1.1}
.res .prob{font-size:1.1rem;font-weight:600;margin:6px 0 10px}
table.hist{width:100%;border-collapse:collapse;background:#fff;border-radius:var(--r);overflow:hidden;box-shadow:var(--sh)}
table.hist th{background:var(--navy);color:#fff;text-align:left;padding:12px 14px;font-weight:600;font-size:.9rem}
table.hist td{padding:12px 14px;border-top:1px solid #E6EFF2;font-size:.92rem}
table.hist a{color:var(--navy)!important;font-weight:600;text-decoration:none;display:inline-flex;gap:6px;align-items:center;
  border:1.5px solid var(--navy);border-radius:8px;padding:4px 10px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.about h3{font-size:1.05rem;margin:0 0 8px}.about ul{margin:6px 0 0 18px;padding:0}
</style>"""


st.markdown(BASE_CSS + WEB_CSS, unsafe_allow_html=True)

EQUIPE = "À compléter : noms des membres du groupe"   # à adapter

# ---------------------------------------------------------------- navigation
PAGES = ["accueil", "analyse", "resultat", "historique", "apropos"]
page = st.query_params.get("p", "accueil")
if page not in PAGES:
    page = "accueil"


def go(p, **kw):
    st.query_params.clear()
    st.query_params["p"] = p
    for k, v in kw.items():
        st.query_params[k] = str(v)


NAV = [("accueil", "home", "Accueil"), ("analyse", "search", "Analyse"), ("resultat", "chart", "Résultat"),
       ("historique", "history", "Historique"), ("apropos", "info", "À propos")]
liens = "".join(f'<a href="?p={k}" target="_self" class="{"on" if k == page else ""}">{ic(i)}<span>{t}</span></a>'
                for k, i, t in NAV)
with st.sidebar:
    st.markdown(H(f"""<div class="brand">{img('heart_logo', height=44)}<b>MediGuide <i>AI</i></b></div>
      <div class="nav">{liens}</div>
      <div class="sfoot">{ic('lock', 16)}<span>Vos analyses restent enregistrées sur cet appareil.</span></div>"""),
                unsafe_allow_html=True)


def tete(titre, fil):
    st.markdown(H(f'<div class="pghead"><b>{titre}</b><span>MediGuide AI › {fil}</span></div>'), unsafe_allow_html=True)


AVERT = '<div class="avert">⚠️ Cette prédiction est indicative et ne constitue pas un diagnostic médical.</div>'

# ================================================================ 1. ACCUEIL
if page == "accueil":
    st.markdown(H(f"""<div class="card hero"><div class="hero-l">
      <h1>MediGuide AI</h1><p class="lead">Un guide intelligent pour votre santé</p>
      <p>Décrivez vos symptômes et obtenez une orientation indicative grâce à l'intelligence artificielle,
      avec une explication claire du résultat.</p>
      <a class="btn" href="?p=analyse" target="_self">Commencer l'analyse →</a></div>
      <div class="hero-r"><div class="halo"></div>{img('doctor')}</div></div>
      <div class="feats">
      <div class="feat"><div class="ico">{ic('bolt', 24)}</div><b>Rapide</b><span class="muted">Un résultat en quelques secondes</span></div>
      <div class="feat"><div class="ico">{ic('shield', 24)}</div><b>Fiable</b><span class="muted">Modèle évalué sur des données de test</span></div>
      <div class="feat"><div class="ico">{ic('lock', 24)}</div><b>Sécurisé</b><span class="muted">Historique conservé sur votre appareil</span></div></div>
      <div class="card"><div class="sec">Comment ça marche ?</div><div class="steps">
      <div class="step"><div class="n">1</div><b>Décrire</b><br><span class="muted">Choisissez ou écrivez vos symptômes</span></div>
      <div class="step"><div class="n">2</div><b>Analyser</b><br><span class="muted">Le modèle IA calcule les maladies probables</span></div>
      <div class="step"><div class="n">3</div><b>Consulter</b><br><span class="muted">Lisez le résultat et les précautions</span></div></div></div>
      <div class="avert">⚠️ MediGuide AI ne remplace pas un médecin. En cas de doute ou d'urgence, consultez un professionnel de santé.</div>"""),
                unsafe_allow_html=True)

# ================================================================ 2. ANALYSE
elif page == "analyse":
    tete("Décrivez vos symptômes", "Analyse")
    if not core.modele_ok():
        st.error("Modèle introuvable : placez modele.joblib dans le dossier backend (ou ici).")

    def effacer():
        st.session_state["desc"] = ""
        st.session_state["sym"] = []
        st.session_state["zone"] = None

    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        with st.container(border=True):
            st.markdown('<div class="sec">Votre description (en anglais)</div>', unsafe_allow_html=True)
            desc = st.text_area("Description", key="desc", height=120, label_visibility="collapsed",
                                placeholder="Ex : I have a high fever, chills and a bad headache for two days")
            st.markdown('<div class="sec">Suggestions populaires</div>', unsafe_allow_html=True)
            sym = st.pills("Symptômes", list(core.SYMPTOMES), format_func=core.SYMPTOMES.get,
                           selection_mode="multi", key="sym", label_visibility="collapsed") or []
    with c2:
        with st.container(border=True):
            st.markdown(H(f'<div class="sec">Où ressentez-vous la douleur ?</div><div class="bodycard">{img("body_front")}</div>'
                          f'<div class="muted" style="text-align:center">Zone du corps (optionnel)</div>'), unsafe_allow_html=True)
            zone = st.pills("Zone", list(ZONES), key="zone", label_visibility="collapsed")
    b1, b2 = st.columns([3, 1])
    if b1.button("Analyser mes symptômes →", type="primary", use_container_width=True, key="go"):
        texte = construire_texte(sym, zone, desc)
        try:
            res = core.analyser(texte)
            go("resultat", id=core.enregistrer(res, "web"))
            st.rerun()
        except ValueError as e:
            st.warning(str(e))
        except Exception as e:
            st.error(f"Erreur : {e}")
    b2.button("Effacer", on_click=effacer, use_container_width=True, key="clr")
    st.caption("Astuce : plus la description est complète (une phrase entière), plus le résultat est fiable.")

# ================================================================ 3. RÉSULTAT
elif page == "resultat":
    tete("Résultat de l'analyse", "Résultat")
    rid = st.query_params.get("id", "")
    res = core.lire(int(rid)) if rid.isdigit() else core.lire()
    if not res:
        st.info("Aucune analyse pour le moment.")
        st.button("Commencer une analyse", type="primary", on_click=go, args=("analyse",))
    else:
        e = _h.escape
        pct = round(res["confiance"] * 100)
        top3 = "".join(
            f'<div class="row3{" first" if i == 0 else ""}"><span class="rk">{i + 1}</span><span class="nm">{e(c)}</span>'
            f'<div class="bar"><span style="width:{p * 100:.0f}%"></span></div><b>{p * 100:.0f}%</b></div>'
            for i, (c, p) in enumerate(res["top"]))
        incert = ('<div class="avert">Confiance inférieure à 40 % : résultat <b>incertain</b>. '
                  'Ajoutez des symptômes pour l\'affiner.</div>' if res["incertain"] else "")
        st.markdown(H(f"""<div class="ok">✔ Analyse terminée</div>
          <div class="card" style="margin-top:14px"><div class="res">{img(organe(res['classe']))}
          <div><div class="muted">Maladie probable</div><div class="nom">{e(res['classe'])}</div>
          <div class="prob">Probabilité : {pct} %</div>{badge(res.get('niveau'))}</div></div>{incert}</div>
          <div class="card"><div class="sec">Top 3 des maladies possibles</div>{top3}</div>"""), unsafe_allow_html=True)
        with st.expander("Explication détaillée", expanded=True):
            mots = f'Mots de votre texte qui ont le plus pesé : <b>{e(", ".join(res["mots"]))}</b>.<br><br>' if res.get("mots") else ""
            st.markdown(H(f'{mots}{e(res["description"]) or "Aucune description disponible dans la base de connaissances."}'),
                        unsafe_allow_html=True)
        with st.expander("Précautions à prendre"):
            if res["precautions"]:
                st.markdown("\n".join(f"- {p}" for p in res["precautions"]))
            else:
                st.write("Aucune précaution disponible dans la base de connaissances.")
        with st.expander("Consulter un médecin"):
            st.write("Si les symptômes persistent, s'aggravent ou vous inquiètent, consultez un professionnel de santé. "
                     "En cas de difficulté à respirer, douleur intense ou malaise, appelez les urgences.")
        st.markdown(AVERT, unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.button("Nouvelle analyse", type="primary", on_click=go, args=("analyse",), use_container_width=True)
        c2.download_button("Télécharger le rapport", core.rapport_txt(res), "rapport_mediguide.txt", use_container_width=True)

# ================================================================ 4. HISTORIQUE
elif page == "historique":
    tete("Historique de mes analyses", "Historique")
    df = core.historique()
    kb = core.charger_kb()
    c1, c2, c3 = st.columns([3, 2, 2])
    q = c1.text_input("Rechercher", placeholder="Rechercher un symptôme ou une maladie...", label_visibility="collapsed", key="q")
    maladies = ["Toutes les maladies"] + sorted(df["classe"].unique().tolist()) if not df.empty else ["Toutes les maladies"]
    mal = c2.selectbox("Maladie", maladies, label_visibility="collapsed", key="mal")
    per = c3.selectbox("Période", ["Toute la période", "7 derniers jours", "30 derniers jours"], label_visibility="collapsed", key="per")
    if not df.empty:
        d = pd.to_datetime(df["date"])
        if per != "Toute la période":
            jours = 7 if per.startswith("7") else 30
            df = df[d >= datetime.now() - timedelta(days=jours)]
        if mal != "Toutes les maladies":
            df = df[df["classe"] == mal]
        if q:
            df = df[df.astype(str).apply(lambda r: r.str.contains(q, case=False, regex=False).any(), axis=1)]
    if df.empty:
        st.info("Aucune analyse à afficher. Lancez une analyse depuis la page Analyse.")
    else:
        PER = 8
        nb = max(1, -(-len(df) // PER))
        st.session_state.setdefault("hp", 1)
        st.session_state.hp = min(max(1, st.session_state.hp), nb)
        vue = df.iloc[(st.session_state.hp - 1) * PER: st.session_state.hp * PER]
        rows = "".join(
            f'<tr><td>{pd.to_datetime(r.date).strftime("%d/%m/%Y %H:%M")}</td>'
            f'<td>{_h.escape(r.texte[:55])}{"…" if len(r.texte) > 55 else ""}</td>'
            f'<td><b>{_h.escape(r.classe)}</b> ({r.confiance * 100:.0f}%)</td>'
            f'<td>{badge(str(kb.get(r.classe, {}).get("niveau") or ""))}</td>'
            f'<td><a href="?p=resultat&id={r.id}" target="_self">{ic("eye", 16)}Voir détails</a></td></tr>'
            for r in vue.itertuples())
        st.markdown(H(f'<table class="hist"><tr><th>Date</th><th>Symptômes</th><th>Résultat</th><th>Priorité</th><th>Action</th></tr>{rows}</table>'),
                    unsafe_allow_html=True)
        _, p1, p2, p3, _ = st.columns([4, 1, 1, 1, 4])
        if p1.button("‹", key="prev"):
            st.session_state.hp -= 1
            st.rerun()
        p2.button(str(st.session_state.hp), type="primary", key="cur", use_container_width=True)
        if p3.button("›", key="next"):
            st.session_state.hp += 1
            st.rerun()

# ================================================================ 5. À PROPOS
else:
    tete("À propos de MediGuide AI", "À propos")
    I = core.INFOS
    st.markdown(H(f"""<div class="card about"><div class="res">{img('logo', height=120)}<div><h3>Présentation du projet</h3>
      MediGuide AI est une application d'aide à l'orientation : l'utilisateur décrit ses symptômes en texte et un modèle de
      Machine Learning propose les maladies les plus probables, avec une explication et des précautions.</div></div></div>
      <div class="grid2">
      <div class="card about"><h3>Objectif du système</h3>Aider à comprendre des symptômes et à choisir quand consulter. Le système
      <b>ne remplace pas</b> un médecin.</div>
      <div class="card about"><h3>Dataset utilisé</h3>{I['donnees']}.<br>{I['classes']}.</div>
      <div class="card about"><h3>Prétraitement</h3>Nettoyage du texte, suppression des doublons, transformation TF-IDF (mots et paires de mots).</div>
      <div class="card about"><h3>Modèle</h3>{I['modele']}.</div>
      <div class="card about"><h3>Évaluation</h3>{I['accuracy']}.</div>
      <div class="card about"><h3>Limites</h3><ul><li>Données de démonstration (textes courts en anglais), non cliniques</li>
      <li>Phrases très courtes : confiance faible</li><li>Dengue : rappel plus faible (71 % sur le test)</li>
      <li>Résultats non définitifs</li></ul></div></div>
      <div class="card about"><h3>Équipe de réalisation</h3>{EQUIPE}</div>"""), unsafe_allow_html=True)
