# MediGuide AI — VERSION MOBILE (Streamlit).   Lancer :  python -m streamlit run mobile.py --server.port 8502
# Ce fichier ne contient que la version mobile. Il utilise : core.py (modèle + historique) et assets_data.py (images).
import html as _h

import pandas as pd
import streamlit as st

import core
from assets_data import ASSETS

st.set_page_config(page_title="MediGuide AI", page_icon="🩺", layout="centered", initial_sidebar_state="collapsed")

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

MOBILE_CSS = """<style>
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none}
.block-container{max-width:430px!important;padding:78px 16px 110px!important}
[data-testid="stVerticalBlock"]{gap:14px}
.mbar{position:fixed;left:50%;transform:translateX(-50%);width:min(100%,430px);z-index:100}
.mtop{top:0;background:var(--navy);color:#fff;padding:10px 16px;display:flex;align-items:center;gap:10px}
.mtop b{font-size:1.15rem}.mtop b i{color:var(--turq);font-style:normal}
.mnav{bottom:0;background:#fff;border-top:1px solid var(--line);display:flex;padding:6px 4px}
.mnav a{flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 0;min-height:56px;color:var(--txt2)!important;
  text-decoration:none!important;font-size:.8rem;font-weight:600;border-radius:12px}
.mnav a.on{color:var(--turq2)!important;background:#DDF5F3}
.mtitle{text-align:center;font-size:1.4rem;font-weight:800;color:var(--navy);margin:0}
.msub{text-align:center;color:var(--txt2);margin:0 0 6px}
.mlogo{text-align:center}
.stButton>button,.stDownloadButton>button{min-height:54px!important;border-radius:14px!important;width:100%;font-size:1.02rem}
.mres{text-align:center}.mres img{height:120px}
.mres .nom{font-size:1.7rem;font-weight:800;color:var(--navy)}
.mcard a{color:inherit!important;text-decoration:none!important;display:block}
.mbody{text-align:center}.mbody img{height:250px}
.steps{display:flex;justify-content:center;gap:8px}.steps i{width:28px;height:6px;border-radius:4px;background:#CFE2E7}.steps i.on{background:var(--turq)}
</style>"""




# ===================================================================== cadre de téléphone (écran d'ordinateur seulement)
# Sur un grand écran, l'application s'affiche dans un téléphone. Sur un vrai téléphone, elle s'affiche normalement.
PHONE_CSS = """<style>
@media (min-width: 700px){
  html,body,.stApp{overflow:hidden!important}
  .block-container{position:fixed!important;left:calc(50% - 183px);top:calc(50% - 368px);width:366px!important;max-width:366px!important;
    height:736px;overflow-y:auto;overflow-x:hidden;box-sizing:border-box;padding:84px 14px 96px!important;
    border-radius:44px;background:var(--ice);scrollbar-width:none}
  .block-container::-webkit-scrollbar{display:none}
  .mbar{left:calc(50% - 183px)!important;transform:none!important;width:366px!important}
  .mtop{top:calc(50% - 368px)!important;height:66px;box-sizing:border-box;padding-top:30px!important;border-radius:44px 44px 0 0}
  .mnav{top:calc(50% + 368px - 70px)!important;bottom:auto!important;border-radius:0 0 44px 44px}
  .phone-shell{position:fixed;left:calc(50% - 195px);top:calc(50% - 380px);width:390px;height:760px;box-sizing:border-box;
    border:12px solid #2c393d;border-radius:58px;box-shadow:0 22px 50px rgba(16,44,70,.40),inset 0 0 0 2px #6f8085;
    pointer-events:none;z-index:1000}
  .phone-shell::before{content:"";position:absolute;top:10px;left:50%;transform:translateX(-50%);width:104px;height:28px;
    background:#000;border-radius:20px}
}
@media (max-width: 699px){.phone-shell{display:none}}
</style><div class="phone-shell"></div>"""
st.markdown(BASE_CSS + MOBILE_CSS + PHONE_CSS, unsafe_allow_html=True)

PAGES = ["analyse", "resultat", "historique", "apropos"]
page = st.query_params.get("p", "analyse")
if page not in PAGES:
    page = "analyse"
st.session_state.setdefault("step", 1)


def go(p, **kw):
    st.query_params.clear()
    st.query_params["p"] = p
    for k, v in kw.items():
        st.query_params[k] = str(v)


# barre du haut + navigation du bas (icône + libellé, toujours visibles)
actif = "analyse" if page in ("analyse", "resultat") else page
nav = "".join(f'<a href="?p={k}" target="_self" class="{"on" if k == actif else ""}">{ic(i, 22)}<span>{t}</span></a>'
              for k, i, t in [("analyse", "search", "Analyse"), ("historique", "history", "Historique"), ("apropos", "info", "À propos")])
st.markdown(H(f"""<div class="mbar mtop">{img('heart_logo', height=30)}<b>MediGuide <i>AI</i></b></div>
  <div class="mbar mnav">{nav}</div>"""), unsafe_allow_html=True)

AVERT = '<div class="avert">⚠️ Prédiction indicative : ne constitue pas un diagnostic médical.</div>'


def etape2():  # on copie les choix : les widgets de l'étape 1 disparaissent à l'étape 2
    st.session_state["d_sym"] = st.session_state.get("sym") or []
    st.session_state["d_desc"] = st.session_state.get("desc", "")
    st.session_state.step = 2


def retour():
    st.session_state.step = 1


# ============================================================ ANALYSE : 2 écrans puis résultat
if page == "analyse":
    step = st.session_state.step
    st.markdown(f'<div class="steps"><i class="{"on" if step == 1 else ""}"></i><i class="{"on" if step == 2 else ""}"></i></div>',
                unsafe_allow_html=True)
    if not core.modele_ok():
        st.error("Modèle introuvable (modele.joblib).")

    if step == 1:  # --- Écran 1 : Choisir les symptômes
        st.markdown('<p class="mtitle">Choisissez vos symptômes</p><p class="msub">Touchez ceux qui vous concernent</p>',
                    unsafe_allow_html=True)
        st.pills("Symptômes", list(core.SYMPTOMES), format_func=core.SYMPTOMES.get, selection_mode="multi",
                 key="sym", label_visibility="collapsed")                     # règle 8 : touches, pas de clavier
        st.text_area("Autres détails (en anglais)", key="desc", height=90, placeholder="Ex : I have a fever and a cough")
        st.button("Continuer →", type="primary", on_click=etape2, key="next1")
    else:          # --- Écran 2 : Localisation
        st.markdown('<p class="mtitle">Localisation</p><p class="msub">Où ressentez-vous la douleur ? (optionnel)</p>',
                    unsafe_allow_html=True)
        st.markdown(f'<div class="mbody">{img("body_front")}</div>', unsafe_allow_html=True)
        zone = st.pills("Zone", list(ZONES), key="zone", label_visibility="collapsed")
        c1, c2 = st.columns(2)
        c1.button("← Retour", on_click=retour, key="back")
        if c2.button("Analyser →", type="primary", key="go"):
            texte = construire_texte(st.session_state.get("d_sym", []), zone, st.session_state.get("d_desc", ""))
            try:
                res = core.analyser(texte)
                st.session_state.step = 1
                go("resultat", id=core.enregistrer(res, "mobile"))
                st.rerun()
            except ValueError as e:
                st.warning(str(e))
            except Exception as e:
                st.error(f"Erreur : {e}")

# ============================================================ ÉCRAN 3 : RÉSULTAT
elif page == "resultat":
    st.markdown('<p class="mtitle">Résultat</p>', unsafe_allow_html=True)
    rid = st.query_params.get("id", "")
    res = core.lire(int(rid)) if rid.isdigit() else core.lire()
    if not res:
        st.info("Aucune analyse pour le moment.")
    else:
        e = _h.escape
        pct = round(res["confiance"] * 100)
        autres = "".join(f'<div class="row3"><span class="nm">{e(c)}</span><div class="bar"><span style="width:{p * 100:.0f}%"></span></div>'
                         f'<b>{p * 100:.0f}%</b></div>' for c, p in res["top"])
        incert = ('<div class="avert">Confiance inférieure à 40 % : résultat <b>incertain</b>. Ajoutez des symptômes.</div>'
                  if res["incertain"] else "")
        st.markdown(H(f"""<div class="card mres">{img(organe(res['classe']))}
          <div class="muted">Maladie probable</div><div class="nom">{e(res['classe'])}</div>
          <div style="margin:6px 0"><b>Probabilité : {pct} %</b></div>{badge(res.get('niveau'))}</div>
          {incert}<div class="card"><div class="sec">Top 3</div>{autres}</div>"""), unsafe_allow_html=True)
        with st.expander("Voir les détails"):
            st.write(res["description"] or "Aucune description disponible.")
            if res["precautions"]:
                st.markdown("**Précautions**\n\n" + "\n".join(f"- {p}" for p in res["precautions"]))
        st.markdown(AVERT, unsafe_allow_html=True)
        st.download_button("Télécharger le rapport", core.rapport_txt(res), "rapport_mediguide.txt")
    st.button("Nouvelle analyse", type="primary", on_click=go, args=("analyse",), key="new")

# ============================================================ HISTORIQUE (même base que le web)
elif page == "historique":
    st.markdown('<p class="mtitle">Historique</p>', unsafe_allow_html=True)
    h = core.historique()
    kb = core.charger_kb()
    if h.empty:
        st.info("Aucune analyse pour le moment.")
    for r in h.head(20).itertuples():
        d = pd.to_datetime(r.date).strftime("%d/%m/%Y %H:%M")
        st.markdown(H(f'<div class="card mcard" style="margin:0"><a href="?p=resultat&id={r.id}" target="_self">'
                      f'<b>{_h.escape(r.classe)}</b> — {r.confiance * 100:.0f} % {badge(str(kb.get(r.classe, {}).get("niveau") or ""))}'
                      f'<div class="muted">{d} · {r.source}</div></a></div>'), unsafe_allow_html=True)

# ============================================================ À PROPOS
else:
    I = core.INFOS
    st.markdown('<p class="mtitle">À propos</p>', unsafe_allow_html=True)
    st.markdown(H(f"""<div class="card"><div class="mlogo">{img('logo', height=90)}</div><br>
      <b>Données</b><br>{I['donnees']}<br><br><b>Modèle</b><br>{I['modele']}<br><br><b>Performance</b><br>{I['accuracy']}</div>
      <div class="avert">Limites : données de démonstration, confiance faible sur les phrases très courtes, résultats non définitifs.
      Ne remplace pas un médecin.</div>"""), unsafe_allow_html=True)