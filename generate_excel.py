#!/usr/bin/env python3
"""
Genera un Excel con el análisis de los resultados
"""
import pandas as pd
from datetime import datetime

# ============================================
# CONFIGURACIÓN
# ============================================
RESULTS_FILE = "resultados_analisis.csv"
DATA_FILE = "datos_conversaciones.csv"
OUTPUT_FILE = "RIL_Analisis_Conversaciones.xlsx"

# Columnas del CSV de datos (sin headers)
CSV_COLUMNS = [
    'session_id', 'user_id', 'total_events', 'user_messages', 'agent_messages',
    'first_interaction', 'last_interaction', 'duracion_minutos', 'session_title',
    'user_first_name', 'user_last_name', 'user_area', 'user_sector', 'user_charge',
    'user_job_title', 'user_country', 'user_city', 'user_messages_text',
    'feedback_count', 'positive_feedback', 'negative_feedback', 'has_feedback',
    'feedback_comments', 'error_types'
]


def main():
    print("=" * 60)
    print("GENERANDO EXCEL DE ANÁLISIS")
    print("=" * 60)

    # Cargar datos
    print(f"\n📂 Cargando resultados desde: {RESULTS_FILE}")
    results = pd.read_csv(RESULTS_FILE)

    print(f"📂 Cargando datos originales desde: {DATA_FILE}")
    original = pd.read_csv(DATA_FILE, header=None, names=CSV_COLUMNS)

    # Filtrar válidos
    valid = results[results['_error'].isna()].copy()
    print(f"   Resultados válidos: {len(valid)} de {len(results)}")

    # Merge con datos originales
    merged = valid.merge(
        original[['session_id', 'session_title', 'user_first_name', 'user_last_name',
                  'user_area', 'user_charge', 'user_country', 'user_city',
                  'user_messages', 'agent_messages', 'duracion_minutos']],
        on='session_id', how='left'
    )

    # Crear Excel
    print(f"\n📝 Generando Excel: {OUTPUT_FILE}")

    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:

        # Hoja 1: Resumen ejecutivo
        print("   → Hoja: Resumen")
        resumen = pd.DataFrame({
            'Métrica': [
                'Total conversaciones analizadas',
                'Conversaciones válidas',
                'Errores de procesamiento',
                '',
                'Conversaciones sustantivas',
                'Conversaciones no sustantivas',
                '% sustantivas',
                '',
                'Con problema concreto mencionado',
                'Sin problema concreto',
                '',
                'Especificidad ALTA',
                'Especificidad MEDIA',
                'Especificidad BAJA'
            ],
            'Valor': [
                len(results),
                len(valid),
                len(results) - len(valid),
                '',
                valid['es_conversacion_sustantiva'].sum(),
                len(valid) - valid['es_conversacion_sustantiva'].sum(),
                f"{valid['es_conversacion_sustantiva'].mean()*100:.1f}%",
                '',
                valid['menciona_problema_concreto'].sum(),
                len(valid) - valid['menciona_problema_concreto'].sum(),
                '',
                (valid['nivel_especificidad'] == 'ALTO').sum(),
                (valid['nivel_especificidad'] == 'MEDIO').sum(),
                (valid['nivel_especificidad'] == 'BAJO').sum()
            ]
        })
        resumen.to_excel(writer, sheet_name='Resumen', index=False)

        # Hoja 2: Distribución por tipo de ayuda
        print("   → Hoja: Por_Tipo_Ayuda")
        tipo_ayuda = valid['tipo_ayuda'].value_counts().reset_index()
        tipo_ayuda.columns = ['Tipo de Ayuda', 'Cantidad']
        tipo_ayuda['Porcentaje'] = (tipo_ayuda['Cantidad'] / tipo_ayuda['Cantidad'].sum() * 100).round(1)
        tipo_ayuda['Porcentaje_Texto'] = tipo_ayuda['Porcentaje'].astype(str) + '%'
        tipo_ayuda.to_excel(writer, sheet_name='Por_Tipo_Ayuda', index=False)

        # Hoja 3: Distribución por área temática
        print("   → Hoja: Por_Area_Tematica")
        area_tematica = valid['area_tematica'].value_counts().reset_index()
        area_tematica.columns = ['Área Temática', 'Cantidad']
        area_tematica['Porcentaje'] = (area_tematica['Cantidad'] / area_tematica['Cantidad'].sum() * 100).round(1)
        area_tematica.to_excel(writer, sheet_name='Por_Area_Tematica', index=False)

        # Hoja 4: Cruce Tipo de Ayuda x Área del Usuario
        print("   → Hoja: Tipo_x_Area_Usuario")
        if 'user_area' in merged.columns:
            cross_tab = pd.crosstab(
                merged['tipo_ayuda'],
                merged['user_area'].fillna('No especificada'),
                margins=True
            )
            cross_tab.to_excel(writer, sheet_name='Tipo_x_Area_Usuario')

        # Hoja 5: Datos completos
        print("   → Hoja: Datos_Completos")
        cols_export = ['session_id', 'session_title', 'user_first_name', 'user_last_name',
                       'user_area', 'user_charge', 'resumen', 'objetivo_principal',
                       'tipo_ayuda', 'area_tematica', 'nivel_especificidad',
                       'es_conversacion_sustantiva', 'menciona_problema_concreto',
                       'problema_o_contexto', 'notas']
        cols_available = [c for c in cols_export if c in merged.columns]
        merged[cols_available].to_excel(writer, sheet_name='Datos_Completos', index=False)

        # Hoja 6: Ejemplos por tipo (3 de cada uno)
        print("   → Hoja: Ejemplos_Por_Tipo")
        ejemplos = []
        for tipo in valid['tipo_ayuda'].unique():
            subset = merged[merged['tipo_ayuda'] == tipo].head(3)
            for _, row in subset.iterrows():
                ejemplos.append({
                    'Tipo': tipo,
                    'Título': row.get('session_title', ''),
                    'Resumen': row.get('resumen', ''),
                    'Área Usuario': row.get('user_area', ''),
                    'Cargo': row.get('user_charge', '')
                })
        pd.DataFrame(ejemplos).to_excel(writer, sheet_name='Ejemplos_Por_Tipo', index=False)

        # Hoja 7: Errores (si los hay)
        errores = results[results['_error'].notna()]
        if len(errores) > 0:
            print("   → Hoja: Errores")
            errores[['session_id', '_error']].to_excel(writer, sheet_name='Errores', index=False)

    print(f"\n{'=' * 60}")
    print(f"✅ Excel generado: {OUTPUT_FILE}")
    print("=" * 60)

    # Mostrar resumen
    print(f"\n📊 RESUMEN:")
    print(f"   Total: {len(valid)} conversaciones")
    print(f"   Sustantivas: {valid['es_conversacion_sustantiva'].sum()} ({valid['es_conversacion_sustantiva'].mean()*100:.0f}%)")
    print(f"\n📊 DISTRIBUCIÓN POR TIPO:")
    for _, row in tipo_ayuda.iterrows():
        print(f"   {row['Tipo de Ayuda']:20} {row['Cantidad']:4} ({row['Porcentaje']}%)")


if __name__ == '__main__':
    main()
