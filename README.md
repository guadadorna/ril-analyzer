# RIL Conversation Analyzer

Analiza conversaciones de la IA de RIL para identificar casos de uso.

## Requisitos

- Python 3.10+
- Cuenta de Google Cloud con acceso al proyecto `ril-admin`
- `gcloud` CLI instalado y autenticado

## Instalación

```bash
pip install -r requirements.txt
```

## Configuración

1. Autenticarse con Google Cloud:
```bash
gcloud auth application-default login
```

2. Colocar el archivo `datos_conversaciones.csv` en esta carpeta (exportado desde DataGrip)

## Uso

```bash
python run_analysis.py
```

## Output

- `resultados_analisis.csv`: Clasificación de cada conversación

## Campos extraídos

| Campo | Descripción |
|-------|-------------|
| resumen | Qué quiere lograr el usuario |
| objetivo_principal | Objetivo específico |
| tipo_ayuda | INFORMACION, PLANIFICACION, DOCUMENTO, CASOS_EJEMPLOS, ANALISIS_TECNICO, EXPLORACION, OTRO |
| area_tematica | Tema principal |
| nivel_especificidad | ALTO, MEDIO, BAJO |
| es_conversacion_sustantiva | Si tiene contenido real o son solo saludos |
