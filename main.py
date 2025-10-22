from fastapi import FastAPI, Request
from pydantic import BaseModel
from google.oauth2 import service_account
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import os

app = FastAPI(title="Servidor MCP Recepcionista")

# --- Configuración Google Calendar ---
CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID")

# Cargar credenciales desde variable de entorno (JSON)
credentials_info = os.getenv("GOOGLE_CREDENTIALS")
if not credentials_info:
    raise ValueError("No se encontró la variable GOOGLE_CREDENTIALS")

import json
creds = service_account.Credentials.from_service_account_info(
    json.loads(credentials_info),
    scopes=["https://www.googleapis.com/auth/calendar"]
)
service = build("calendar", "v3", credentials=creds)

# --- Modelos de entrada ---
class Cita(BaseModel):
    nombre: str
    telefono: str
    fecha: str  # formato ISO 8601 (ejemplo: 2025-10-23T10:30:00)
    motivo: str = "Consulta general"

class FechaConsulta(BaseModel):
    fecha: str

# --- Ruta para agendar cita ---
@app.post("/agendarCita")
def agendar_cita(cita: Cita):
    try:
        start_time = datetime.fromisoformat(cita.fecha)
        end_time = start_time + timedelta(minutes=30)

        evento = {
            "summary": f"Cita con {cita.nombre}",
            "description": f"Motivo: {cita.motivo}\nTeléfono: {cita.telefono}",
            "start": {"dateTime": start_time.isoformat(), "timeZone": "Europe/Madrid"},
            "end": {"dateTime": end_time.isoformat(), "timeZone": "Europe/Madrid"},
        }

        service.events().insert(calendarId=CALENDAR_ID, body=evento).execute()
        return {"status": "ok", "mensaje": f"Cita agendada para {cita.nombre} el {cita.fecha}"}
    except Exception as e:
        return {"status": "error", "mensaje": str(e)}

# --- Ruta para consultar disponibilidad ---
@app.post("/consultarDisponibilidad")
def consultar_disponibilidad(data: FechaConsulta):
    try:
        fecha = datetime.fromisoformat(data.fecha)
        siguiente_dia = fecha + timedelta(days=1)

        eventos = service.events().list(
            calendarId=CALENDAR_ID,
            timeMin=fecha.isoformat() + "Z",
            timeMax=siguiente_dia.isoformat() + "Z",
            singleEvents=True,
            orderBy="startTime"
        ).execute()

        lista = [
            {
                "inicio": e["start"].get("dateTime"),
                "fin": e["end"].get("dateTime")
            } for e in eventos.get("items", [])
        ]

        return {"status": "ok", "eventos": lista}
    except Exception as e:
        return {"status": "error", "mensaje": str(e)}

# --- Ruta raíz ---
@app.get("/")
def root():
    return {"mensaje": "Servidor MCP Recepcionista activo 🚀"}
