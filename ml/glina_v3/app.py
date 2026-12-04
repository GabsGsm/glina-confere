from pathlib import Path
import sys
import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"src"))
from predict import predict
secondary=joblib.load(ROOT/"models"/"mensagens_v3_ponderado.joblib")
app=FastAPI(title="GLINA SHIELD AI - prototipo local")
class Input(BaseModel):
    text: str | None = Field(default=None,max_length=10000)
    url: str | None = Field(default=None,max_length=10000)
@app.post("/analyze")
def analyze(data: Input):
    text=(data.text or "").strip() or None
    url=(data.url or "").strip() or None
    if text is None and url is None:
        raise HTTPException(422,"Informe texto ou URL")
    try:
        result=predict(text=text,url=url)
        if text:
            score=float(secondary["estimator"].predict_proba([text])[0,1])
            alert=bool(score>=secondary["threshold"])
            result["analises"]["mensagens_v3"]={"score_modelo":score,"limiar":secondary["threshold"],"alerta":alert,"uso":"SEGUNDA_OPINIAO_EXPERIMENTAL"}
            result["discordancia_modelos"]=alert!=result["analises"]["mensagens"]["alerta"]
        return result
    except ValueError:
        raise HTTPException(422,"Entrada invalida")
