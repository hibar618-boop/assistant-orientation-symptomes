# backend/main.py
import sqlite3, time, joblib
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator

app = FastAPI(title="Assistant médical")
modele = joblib.load("modele.joblib")
DB = "historique.db"
SEUIL_CONFIANCE = 0.30   # en dessous : description jugée trop imprécise (à ajuster par tests)

def init_db():
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS analyses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT, donnees TEXT, classe TEXT,
            confiance REAL, duree_ms REAL)""")
init_db()

# Entrée : description des symptômes
class Symptomes(BaseModel):
    texte: str = Field(min_length=10, max_length=1000)

    @field_validator("texte")
    @classmethod
    def verifier(cls, v):
        v = v.strip()
        if len(v) < 10 or not any(ch.isalpha() for ch in v):
            raise ValueError("texte invalide")
        return v

@app.exception_handler(RequestValidationError)
async def erreur_validation(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={
        "message": "Décrivez les symptômes avec une phrase de 10 à 1000 caractères."})

@app.get("/sante")
def sante():
    return {"statut": "Le service fonctionne"}

@app.post("/predict")
def predict(s: Symptomes):
    debut = time.perf_counter()
    proba = modele.predict_proba([s.texte])[0]
    classes = modele.classes_
    ordre = proba.argsort()[::-1][:3]                       # 3 meilleures hypothèses
    top = [{"classe": str(classes[i]), "confiance": round(float(proba[i]), 3)} for i in ordre]
    duree = round((time.perf_counter() - debut) * 1000, 1)

    resultat = {
        "classe": top[0]["classe"],
        "confiance": top[0]["confiance"],
        "alternatives": top[1:],
        "fiable": top[0]["confiance"] >= SEUIL_CONFIANCE,
        "message": None if top[0]["confiance"] >= SEUIL_CONFIANCE else
                   "Description trop imprécise : ajoutez d'autres symptômes (durée, intensité, localisation).",
        "duree_ms": duree,
    }
    with sqlite3.connect(DB) as c:
        c.execute("INSERT INTO analyses(date,donnees,classe,confiance,duree_ms) VALUES(?,?,?,?,?)",
                  (datetime.now().isoformat(timespec="seconds"), s.texte,
                   top[0]["classe"], top[0]["confiance"], duree))
    return resultat

@app.get("/historique")
def historique(limite: int = 20):
    with sqlite3.connect(DB) as c:
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM analyses ORDER BY id DESC LIMIT ?", (limite,)).fetchall()
    return [dict(r) for r in rows]

@app.delete("/historique/{id}")
def supprimer(id: int):
    with sqlite3.connect(DB) as c:
        n = c.execute("DELETE FROM analyses WHERE id=?", (id,)).rowcount
    if n == 0:
        raise HTTPException(404, "Cette analyse n'existe plus.")
    return {"message": "Analyse supprimée"}
