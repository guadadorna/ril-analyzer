#!/usr/bin/env python3
"""
Análisis de conversaciones RIL usando Gemini 2.5 Flash via Vertex AI
Corre localmente con credenciales de gcloud
"""
import json
import time
import pandas as pd
from datetime import datetime
import vertexai
from vertexai.generative_models import GenerativeModel

# ============================================
# CONFIGURACIÓN - Modificar si es necesario
# ============================================
PROJECT_ID = "ril-admin"
LOCATION = "us-central1"
MODEL_ID = "gemini-2.0-flash-001"  # Modelo estable disponible
INPUT_FILE = "datos_conversaciones.csv"
OUTPUT_FILE = "resultados_analisis.csv"
SAMPLE_SIZE = None  # None = procesar todo, o poner número (ej: 100)

# Columnas del CSV (el archivo no tiene headers)
CSV_COLUMNS = [
    'session_id', 'user_id', 'total_events', 'user_messages', 'agent_messages',
    'first_interaction', 'last_interaction', 'duracion_minutos', 'session_title',
    'user_first_name', 'user_last_name', 'user_area', 'user_sector', 'user_charge',
    'user_job_title', 'user_country', 'user_city', 'user_messages_text',
    'feedback_count', 'positive_feedback', 'negative_feedback', 'has_feedback',
    'feedback_comments', 'error_types'
]

# ============================================
# PROMPT DE ANÁLISIS
# ============================================
SUMMARY_PROMPT = """Analiza esta conversación entre un funcionario público municipal y un asistente de IA de la Red de Innovación Local (RIL).

CONTEXTO DEL USUARIO:
- Nombre: {user_name}
- Área: {user_area}
- Cargo: {user_charge}

TÍTULO DE LA SESIÓN (generado automáticamente):
{session_title}

MENSAJES DEL USUARIO (primeros mensajes de la conversación):
{user_messages}

---

Extrae información estructurada sobre esta conversación. Responde ÚNICAMENTE con un JSON válido:

{{
  "resumen": "Descripción concisa (1-2 oraciones) de qué quiere lograr el usuario",
  "objetivo_principal": "El objetivo específico que busca el usuario",
  "tipo_ayuda": "UNA de: INFORMACION | PLANIFICACION | DOCUMENTO | CASOS_EJEMPLOS | ANALISIS_TECNICO | EXPLORACION | OTRO",
  "area_tematica": "Tema principal. Ej: 'comunicación ciudadana', 'gestión de residuos'",
  "nivel_especificidad": "ALTO | MEDIO | BAJO",
  "menciona_problema_concreto": true/false,
  "problema_o_contexto": "Descripción breve o null",
  "es_conversacion_sustantiva": true/false,
  "notas": "Observaciones relevantes"
}}

DEFINICIONES:
- INFORMACION: Busca entender un concepto, dato o proceso
- PLANIFICACION: Quiere desarrollar un plan, estrategia o proyecto
- DOCUMENTO: Necesita redactar algo específico
- CASOS_EJEMPLOS: Busca experiencias de otros municipios
- ANALISIS_TECNICO: Pide análisis de un problema específico
- EXPLORACION: Está probando la herramienta
- OTRO: No encaja en las anteriores

JSON:"""


def process_conversation(model, row):
    """Procesa una conversación y retorna el resultado estructurado"""
    user_name = f"{row.get('user_first_name', '')} {row.get('user_last_name', '') or ''}".strip()
    user_area = str(row.get('user_area', 'No especificada')) if pd.notna(row.get('user_area')) else "No especificada"
    user_charge = str(row.get('user_charge', 'No especificado')) if pd.notna(row.get('user_charge')) else "No especificado"

    prompt = SUMMARY_PROMPT.format(
        user_name=user_name,
        user_area=user_area,
        user_charge=user_charge,
        session_title=str(row.get('session_title', 'Sin título')),
        user_messages=str(row.get('user_messages_text', ''))[:2000]
    )

    try:
        response = model.generate_content(prompt)
        text = response.text
        json_start = text.find('{')
        json_end = text.rfind('}') + 1
        if json_start != -1 and json_end > json_start:
            data = json.loads(text[json_start:json_end])
            data['session_id'] = row['session_id']
            data['_error'] = None
            return data
        else:
            return {'session_id': row['session_id'], '_error': 'No JSON found in response'}
    except Exception as e:
        return {'session_id': row['session_id'], '_error': str(e)}


def main():
    print("=" * 60)
    print("ANÁLISIS DE CONVERSACIONES RIL")
    print("=" * 60)

    # Inicializar Vertex AI
    print(f"\n🔧 Conectando a Vertex AI (proyecto: {PROJECT_ID})...")
    vertexai.init(project=PROJECT_ID, location=LOCATION)
    model = GenerativeModel(MODEL_ID)
    print(f"✅ Modelo: {MODEL_ID}")

    # Cargar datos (sin headers, los agregamos)
    print(f"\n📂 Cargando datos desde: {INPUT_FILE}")
    df = pd.read_csv(INPUT_FILE, header=None, names=CSV_COLUMNS)
    print(f"   Total conversaciones: {len(df)}")

    # Muestra si está configurado
    if SAMPLE_SIZE and SAMPLE_SIZE < len(df):
        df = df.sample(SAMPLE_SIZE, random_state=42)
        print(f"   Usando muestra de: {len(df)}")

    # Procesar
    print(f"\n🚀 Procesando {len(df)} conversaciones...")
    results = []
    errors = 0
    start = datetime.now()

    for idx, (_, row) in enumerate(df.iterrows()):
        result = process_conversation(model, row)
        results.append(result)

        if result.get('_error'):
            errors += 1

        # Progress cada 20
        if (idx + 1) % 20 == 0:
            elapsed = (datetime.now() - start).seconds
            print(f"   [{idx+1}/{len(df)}] ✓ ({elapsed}s, {errors} errores)")
            # Guardar parcial
            pd.DataFrame(results).to_csv(OUTPUT_FILE, index=False)

        time.sleep(0.2)  # Pequeño delay

    # Guardar final
    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_FILE, index=False)

    # Estadísticas
    valid = results_df[results_df['_error'].isna()]
    elapsed_total = (datetime.now() - start).seconds

    print(f"\n{'=' * 60}")
    print("✅ PROCESAMIENTO COMPLETADO")
    print("=" * 60)
    print(f"   Total procesadas: {len(results_df)}")
    print(f"   Exitosas: {len(valid)}")
    print(f"   Errores: {errors}")
    print(f"   Tiempo: {elapsed_total}s ({elapsed_total/60:.1f} min)")
    print(f"\n📁 Resultados guardados en: {OUTPUT_FILE}")

    if len(valid) > 0 and 'tipo_ayuda' in valid.columns:
        print(f"\n📊 DISTRIBUCIÓN POR TIPO DE AYUDA:")
        print(valid['tipo_ayuda'].value_counts().to_string())

        print(f"\n📊 CONVERSACIONES SUSTANTIVAS:")
        sust = valid['es_conversacion_sustantiva'].sum()
        print(f"   Sí: {sust} ({sust/len(valid)*100:.0f}%)")
        print(f"   No: {len(valid)-sust} ({(len(valid)-sust)/len(valid)*100:.0f}%)")


if __name__ == '__main__':
    main()
