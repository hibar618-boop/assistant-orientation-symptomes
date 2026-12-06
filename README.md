# MediGuide AI

## Présentation du projet

MediGuide AI est une application intelligente d'orientation médicale basée sur l'intelligence artificielle.

Elle aide l'utilisateur à mieux comprendre ses symptômes et à obtenir une orientation indicative selon les informations saisies.

**Important :** Cette application est un outil d'orientation et ne remplace pas une consultation médicale ni un diagnostic réalisé par un professionnel de santé.

## Objectifs

- Faciliter l'orientation de l'utilisateur selon ses symptômes.
- Exploiter un modèle d'intelligence artificielle.
- Proposer une interface simple et accessible.
- Organiser les informations pour faciliter leur consultation.

## Technologies utilisées

- Python
- Streamlit
- Machine Learning
- Fichiers JSON
- Modèle sauvegardé au format Joblib

## Structure du projet

```text
assistant-orientation-symptomes/
│
├── backend/
│   ├── main.py
│   ├── modele.joblib
│   ├── requirements.txt
│   └── notebook4abae5040.ipynb
│
├── frontend/
│   ├── decouper.py
│   └── medai2/
│       ├── app.py
│       ├── assets_data.py
│       ├── core.py
│       ├── mobile.py
│       ├── base_connaissances.json
│       └── ui.py
│
├── docs/
├── .gitignore
└── README.md
```

## Installation

Installer les dépendances du projet à partir du fichier `requirements.txt` :

```bash
pip install -r backend/requirements.txt
```

## Lancement de l'application

Depuis le dossier principal du projet :

```bash
streamlit run frontend/medai2/app.py
```

## Auteur

Projet universitaire – Génie Biomédical

## Licence

Projet réalisé dans un cadre pédagogique.
