from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
import sqlite3
from datetime import datetime, timedelta
import json
import random
import time
from threading import Thread
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import io

app = Flask(__name__)
CORS(app)

# Configuración
class DatabaseManager:
    def get_connection(self):
        try:
            conn = sqlite3.connect('database.db', check_same_thread=False)
            return conn
        except Exception as e:
            print(f"❌ Error BD: {e}")
            return None

db_manager = DatabaseManager()

def init_database():
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS RegistrosAmbientales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            distrito TEXT NOT NULL,
            pm25 REAL NOT NULL,
            ruido REAL,
            lat REAL,
            lon REAL,
            sensor_id TEXT,
            categoria TEXT,
            recomendacion TEXT,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Alertas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT,
            severidad TEXT,
            mensaje TEXT,
            distrito TEXT,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insertar datos iniciales si no existen
    cursor.execute("SELECT COUNT(*) FROM RegistrosAmbientales")
    if cursor.fetchone()[0] == 0:
        datos_iniciales = [
            ('Yanahuara', 15.5, 65.0, -16.3896, -71.5375, 'sensor_yanahuara', 'Buena', '✅ Condiciones iniciales - Sistema activado'),
            ('Cayma', 45.2, 70.0, -16.3964, -71.5358, 'sensor_cayma', 'Dañina', '⚠️ Monitoreo inicial - Precaución'),
            ('Cerro Colorado', 25.1, 60.0, -16.3736, -71.5372, 'sensor_cerro', 'Moderada', '🔍 Sistema en operación'),
            ('Sachaca', 35.8, 68.0, -16.4167, -71.5333, 'sensor_sachaca', 'Moderada', '📊 Monitoreo activo'),
            ('Jacobo Hunter', 75.3, 78.0, -16.4200, -71.6000, 'sensor_hunter', 'Muy Dañina', '🚨 Zona de atención')
        ]
        cursor.executemany('''
            INSERT INTO RegistrosAmbientales (distrito, pm25, ruido, lat, lon, sensor_id, categoria, recomendacion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', datos_iniciales)
        print("✅ Datos iniciales insertados")
    
    # Insertar algunas alertas iniciales
    cursor.execute("SELECT COUNT(*) FROM Alertas")
    if cursor.fetchone()[0] == 0:
        alertas_iniciales = [
            ('calidad_aire', 'alta', '🚨 Alerta Muy Dañina en Jacobo Hunter - PM2.5: 75.3 µg/m³', 'Jacobo Hunter'),
            ('calidad_aire', 'media', '⚠️ Alerta Dañina en Cayma - PM2.5: 45.2 µg/m³', 'Cayma'),
            ('ruido', 'media', '🔊 Alerta de ruido en Cerro Colorado - 78.0 dB', 'Cerro Colorado'),
            ('calidad_aire', 'alta', '🔥 Alerta Peligrosa en Sachaca - PM2.5: 165.8 µg/m³', 'Sachaca'),
            ('ruido', 'alta', '🔊 ALERTA RUIDO en Yanahuara - 92.3 dB', 'Yanahuara')
        ]
        cursor.executemany('''
            INSERT INTO Alertas (tipo, severidad, mensaje, distrito)
            VALUES (?, ?, ?, ?)
        ''', alertas_iniciales)
        print("✅ 5 alertas iniciales insertadas")
    
    conn.commit()
    conn.close()
    print("✅ Base de datos lista")

def clasificar_calidad_aire(pm25):
    if pm25 <= 12:
        return {"categoria": "Buena", "color": "success", "icono": "✅"}
    elif pm25 <= 35.4:
        return {"categoria": "Moderada", "color": "warning", "icono": "⚠️"}
    elif pm25 <= 55.4:
        return {"categoria": "Dañina", "color": "orange", "icono": "🚫"}
    elif pm25 <= 150.4:
        return {"categoria": "Muy Dañina", "color": "danger", "icono": "🛑"}
    else:
        return {"categoria": "Peligrosa", "color": "critical", "icono": "🚨"}

def generar_recomendacion(categoria, datos):
    recomendaciones = {
        "Buena": [
            "✅ Condiciones ideales para actividades al aire libre",
            "🌿 Excelente calidad de aire - mantener así",
            "💚 Perfecto para ejercicio y recreación al aire libre"
        ],
        "Moderada": [
            "⚠️ Grupos sensibles deben tener precaución",
            "🌫️ Considerar reducir actividades intensas al aire libre",
            "🔍 Mantener monitoreo de la calidad del aire"
        ],
        "Dañina": [
            "🚫 Evitar actividades prolongadas al aire libre",
            "😷 Usar mascarilla en exteriores",
            "🏠 Mantener ventanas cerradas en horas pico"
        ],
        "Muy Dañina": [
            "🛑 Limitar toda actividad al aire libre",
            "🏥 Usar purificadores de aire en interiores",
            "👶 Grupos vulnerables permanecer en interiores"
        ],
        "Peligrosa": [
            "🚨 EMERGENCIA - Permanecer en interiores",
            "📱 Seguir instrucciones de autoridades sanitarias",
            "💨 Usar sistemas de purificación de aire"
        ]
    }
    
    rec = random.choice(recomendaciones.get(categoria, ["Mantener precaución general"]))
    
    if datos.get('ruido') and datos['ruido'] > 85:
        rec += " | 🔇 Nivel de ruido peligroso"
    
    return rec

# ==================== NUEVOS PROCESOS ADICIONALES ====================

def analizar_tendencias(distrito, dias=7):
    """PROCESO 1: Análisis de tendencias temporales de contaminación"""
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT fecha, pm25 
        FROM RegistrosAmbientales 
        WHERE distrito = ? AND fecha >= datetime('now', '-' || ? || ' days')
        ORDER BY fecha
    ''', (distrito, dias))
    
    datos = cursor.fetchall()
    conn.close()
    
    if len(datos) < 2:
        return "📊 Datos insuficientes para análisis de tendencias"
    
    # Calcular tendencia
    primer_valor = datos[0][1]
    ultimo_valor = datos[-1][1]
    
    # Evitar división por cero
    if primer_valor == 0:
        return "📊 Tendencia: Datos iniciales en proceso"
    
    variacion = ((ultimo_valor - primer_valor) / primer_valor) * 100
    
    if variacion > 15:
        return f"📈 TENDENCIA AL ALZA: Aumento del {variacion:.1f}% en {dias} días - Mayor precaución"
    elif variacion < -15:
        return f"📉 TENDENCIA A LA BAJA: Mejora del {abs(variacion):.1f}% en {dias} días - Situación favorable"
    else:
        return f"➡️ TENDENCIA ESTABLE: Variación del {variacion:.1f}% en {dias} días - Mantener monitoreo"

def generar_recomendaciones_avanzadas(categoria, pm25, ruido, distrito, hora_actual=None):
    """PROCESO 2: Recomendaciones contextuales basadas en múltiples factores"""
    if hora_actual is None:
        hora_actual = datetime.now().hour
    
    recomendaciones = []
    
    # Recomendaciones por horario
    if 6 <= hora_actual <= 9:
        recomendaciones.append("🌅 Horario matutino: Evitar ejercicio intenso al aire libre si la calidad es mala")
    elif 12 <= hora_actual <= 14:
        recomendaciones.append("☀️ Horario medio día: Ideal para ventilación de espacios si la calidad del aire es buena")
    elif 17 <= hora_actual <= 20:
        recomendaciones.append("🌇 Horario vespertino: Tráfico intenso - considerar rutas alternativas")
    elif 21 <= hora_actual <= 5:
        recomendaciones.append("🌙 Horario nocturno: Buen momento para actividades exteriores si la calidad lo permite")
    
    # Recomendaciones específicas por niveles de PM2.5
    if pm25 > 55.4:
        recomendaciones.append("🏠 Usar purificadores de aire en interiores")
        if ruido and ruido > 75:
            recomendaciones.append("🔇 Contaminación acústica y del aire - usar protección auditiva y respiratoria")
    
    # Recomendaciones para grupos sensibles según categoría
    if categoria in ["Dañina", "Muy Dañina", "Peligrosa"]:
        recomendaciones.extend([
            "👵 Personas mayores: Limitar tiempo al aire libre",
            "👶 Niños: Evitar actividades exteriores prolongadas", 
            "🫁 Personas con asma: Tener medicación a mano",
            "🚗 Reducir uso de vehículos particulares"
        ])
    
    # Recomendaciones específicas por distrito
    if distrito in ['Cerro Colorado', 'Jacobo Hunter']:
        recomendaciones.append("🏭 Zona industrial: Verificar fuentes de emisión locales")
    elif distrito == 'Yanahuara':
        recomendaciones.append("🏛️ Zona monumental: Reportar anomalías ambientales")
    elif distrito == 'Cayma':
        recomendaciones.append("🛣️ Zona de alto tráfico: Considerar transporte alternativo")
    
    # Recomendaciones basadas en valores específicos
    if pm25 > 100:
        recomendaciones.append("🔴 NIVEL CRÍTICO: Contactar autoridades ambientales")
    elif pm25 > 70:
        recomendaciones.append("🟡 NIVEL ELEVADO: Activar protocolos de contingencia")
    
    return recomendaciones

# ==================== SIMULADOR AUTOMÁTICO MEJORADO ====================
def simulador_automatico():
    """Simulador que genera datos automáticamente cada 5 segundos"""
    distritos = ['Yanahuara', 'Cayma', 'Cerro Colorado', 'Sachaca', 'Jacobo Hunter']
    
    while True:
        try:
            distrito = random.choice(distritos)
            
            # Generar datos realistas con tendencias - MÁS PROBABILIDAD DE VALORES ALTOS
            pm25 = round(random.uniform(30, 200), 2)  # MÍNIMO 30 para más alertas
            ruido = round(random.uniform(60, 95), 2)   # MÍNIMO 60 para más alertas
            
            datos = {
                "distrito": distrito,
                "pm25": pm25,
                "ruido": ruido,
                "sensor_id": f"sensor_{distrito.lower()}"
            }
            
            # Enviar datos al propio backend
            with app.test_client() as client:
                response = client.post('/api/registro', 
                                    json=datos,
                                    content_type='application/json')
                
                if response.status_code == 201:
                    result = response.get_json()
                    print(f"📊 {datetime.now().strftime('%H:%M:%S')} | {distrito:15} | "
                          f"PM2.5: {pm25:6.1f} | Categoría: {result['data']['categoria']:12}")
                    
                    # Mostrar análisis avanzado si es peligroso
                    if result['data']['categoria'] in ['Dañina', 'Muy Dañina', 'Peligrosa']:
                        print(f"   🚨 ALERTA: {result['data']['categoria']} en {distrito}")
                        # Mostrar tendencia para alertas
                        tendencia = analizar_tendencias(distrito, 3)  # Últimos 3 días
                        print(f"   📈 {tendencia}")
                
            time.sleep(5)  # Esperar 5 segundos
            
        except Exception as e:
            print(f"❌ Error en simulador: {e}")
            time.sleep(10)

# ==================== RUTA PARA GENERAR PDF ====================
@app.route('/generar-pdf')
def generar_pdf():
    try:
        # Obtener parámetros
        tipo_reporte = request.args.get('tipo', 'general')
        distrito = request.args.get('distrito', '')
        
        # Crear PDF en memoria
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30)
        elements = []
        
        # Estilos
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1,  # Centrado
            textColor=colors.HexColor('#2c3e50')
        )
        
        # Título
        titulo = "REPORTE AMBIENTAL - AREQUIPA"
        elements.append(Paragraph(titulo, title_style))
        elements.append(Spacer(1, 20))
        
        # Información del reporte
        fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        info_text = f"""
        <b>Fecha de generación:</b> {fecha_actual}<br/>
        <b>Tipo de reporte:</b> {tipo_reporte.upper()}<br/>
        <b>Distrito:</b> {distrito if distrito else 'Todos'}<br/>
        """
        elements.append(Paragraph(info_text, styles["Normal"]))
        elements.append(Spacer(1, 30))
        
        # Obtener datos de la base de datos
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        # Datos para el PDF según el tipo de reporte
        if tipo_reporte == 'alertas':
            # Reporte de alertas recientes
            if distrito:
                cursor.execute('''
                    SELECT tipo, severidad, mensaje, distrito, fecha 
                    FROM Alertas 
                    WHERE distrito = ?
                    ORDER BY fecha DESC 
                    LIMIT 20
                ''', (distrito,))
            else:
                cursor.execute('''
                    SELECT tipo, severidad, mensaje, distrito, fecha 
                    FROM Alertas 
                    ORDER BY fecha DESC 
                    LIMIT 20
                ''')
            
            alertas = cursor.fetchall()
            
            # Título de sección
            elements.append(Paragraph("<b>ALERTAS RECIENTES</b>", styles["Heading2"]))
            elements.append(Spacer(1, 15))
            
            if alertas:
                # Tabla de alertas
                data = [['Tipo', 'Severidad', 'Distrito', 'Fecha', 'Mensaje']]
                
                for alerta in alertas:
                    # Acortar mensaje si es muy largo
                    mensaje = alerta[2]
                    if len(mensaje) > 50:
                        mensaje = mensaje[:47] + "..."
                    
                    data.append([
                        alerta[0].replace('_', ' ').title(),
                        alerta[1].upper(),
                        alerta[3],
                        alerta[4][:16] if alerta[4] else 'N/A',
                        mensaje
                    ])
                
                tabla = Table(data, colWidths=[1*inch, 0.8*inch, 1*inch, 1*inch, 2.5*inch])
                tabla.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                ]))
                
                elements.append(tabla)
            else:
                elements.append(Paragraph("<i>No hay alertas recientes</i>", styles["Italic"]))
                
        elif tipo_reporte == 'estadisticas':
            # Reporte de estadísticas
            elements.append(Paragraph("<b>ESTADÍSTICAS GENERALES</b>", styles["Heading2"]))
            elements.append(Spacer(1, 15))
            
            # Obtener estadísticas
            cursor.execute("SELECT COUNT(*) FROM RegistrosAmbientales")
            total_registros = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT distrito) FROM RegistrosAmbientales")
            total_distritos = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM Alertas WHERE fecha >= datetime('now', '-24 hours')")
            alertas_24h = cursor.fetchone()[0]
            
            cursor.execute("SELECT AVG(pm25) FROM RegistrosAmbientales")
            promedio_pm25 = cursor.fetchone()[0] or 0
            
            # Datos estadísticos
            stats_data = [
                ['Métrica', 'Valor'],
                ['Total de Registros', f'{total_registros:,}'],
                ['Distritos Monitoreados', str(total_distritos)],
                ['Alertas (24h)', str(alertas_24h)],
                ['PM2.5 Promedio', f'{promedio_pm25:.2f} µg/m³']
            ]
            
            tabla = Table(stats_data, colWidths=[3*inch, 2*inch])
            tabla.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1')),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdc3c7')),
            ]))
            
            elements.append(tabla)
            
        else:
            # Reporte general - últimos registros
            if distrito:
                cursor.execute('''
                    SELECT distrito, pm25, ruido, categoria, fecha 
                    FROM RegistrosAmbientales 
                    WHERE distrito = ?
                    ORDER BY fecha DESC 
                    LIMIT 15
                ''', (distrito,))
            else:
                cursor.execute('''
                    SELECT distrito, pm25, ruido, categoria, fecha 
                    FROM RegistrosAmbientales 
                    ORDER BY fecha DESC 
                    LIMIT 15
                ''')
            
            registros = cursor.fetchall()
            
            elements.append(Paragraph("<b>ÚLTIMOS REGISTROS AMBIENTALES</b>", styles["Heading2"]))
            elements.append(Spacer(1, 15))
            
            if registros:
                data = [['Distrito', 'PM2.5', 'Ruido', 'Categoría', 'Fecha']]
                
                for registro in registros:
                    ruido_str = f"{registro[2]:.1f} dB" if registro[2] else "N/A"
                    data.append([
                        registro[0],
                        f"{registro[1]:.1f} µg/m³",
                        ruido_str,
                        registro[3],
                        registro[4][:16] if registro[4] else 'N/A'
                    ])
                
                tabla = Table(data, colWidths=[1.2*inch, 1*inch, 0.8*inch, 1*inch, 1.2*inch])
                tabla.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                ]))
                
                elements.append(tabla)
            else:
                elements.append(Paragraph("<i>No hay registros disponibles</i>", styles["Italic"]))
        
        conn.close()
        
        # Pie de página
        elements.append(Spacer(1, 40))
        elements.append(Paragraph(
            "<i>Sistema de Monitoreo Ambiental Arequipa - Reporte generado automáticamente</i>", 
            styles["Italic"]
        ))
        
        # Generar PDF
        doc.build(elements)
        
        # Preparar respuesta
        buffer.seek(0)
        return Response(
            buffer.getvalue(),
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=reporte_ambiental_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            }
        )
        
    except Exception as e:
        print(f"❌ Error generando PDF: {e}")
        return f"Error generando PDF: {str(e)}", 500

# ==================== RUTAS PRINCIPALES ====================

@app.route('/')
def index():
    """Página principal con dashboard"""
    return render_template('index.html')

@app.route('/registros')
def registros():
    """Página de registros con tabla de datos"""
    try:
        distrito_filtro = request.args.get('distrito', 'all')
        
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        if distrito_filtro and distrito_filtro != 'all':
            cursor.execute('''
                SELECT id, distrito, pm25, ruido, categoria, recomendacion, fecha, sensor_id
                FROM RegistrosAmbientales 
                WHERE distrito = ?
                ORDER BY fecha DESC 
                LIMIT 50
            ''', (distrito_filtro,))
        else:
            cursor.execute('''
                SELECT id, distrito, pm25, ruido, categoria, recomendacion, fecha, sensor_id
                FROM RegistrosAmbientales 
                ORDER BY fecha DESC 
                LIMIT 50
            ''')
        
        registros_data = []
        for row in cursor.fetchall():
            # Formatear fecha para mostrar
            fecha_str = row[6]
            fecha_formateada = formatear_fecha(fecha_str)
            
            registros_data.append({
                'id': row[0],
                'distrito': row[1],
                'calidadAire': float(row[2]),
                'ruido': float(row[3]) if row[3] else None,
                'clasificacion': row[4].lower().replace(' ', '-'),
                'recomendacion': row[5],
                'fechaHora': fecha_formateada,
                'sensor': row[7]
            })
        
        conn.close()
        return render_template('registros.html', registros=registros_data, now=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
    except Exception as e:
        print(f"❌ Error en página registros: {e}")
        return render_template('registros.html', registros=[], now=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

@app.route('/reportes')
def reportes():
    """Página de reportes con gráficos"""
    return render_template('reportes.html')

@app.route('/alertas')
def alertas():
    """Página de alertas con filtros funcionales"""
    try:
        # Obtener parámetros de filtro
        severidad_filtro = request.args.get('severidad', '')
        distrito_filtro = request.args.get('distrito', '')
        
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        query = 'SELECT tipo, severidad, mensaje, distrito, fecha FROM Alertas'
        params = []
        
        # Aplicar filtros si existen
        where_conditions = []
        if severidad_filtro:
            where_conditions.append('severidad = ?')
            params.append(severidad_filtro)
        if distrito_filtro:
            where_conditions.append('distrito = ?')
            params.append(distrito_filtro)
        
        if where_conditions:
            query += ' WHERE ' + ' AND '.join(where_conditions)
        
        query += ' ORDER BY fecha DESC LIMIT 20'
        
        cursor.execute(query, params)
        
        alertas_data = []
        for row in cursor.fetchall():
            # Formatear fecha
            fecha_str = row[4]
            fecha_formateada = formatear_fecha(fecha_str)
            
            alertas_data.append({
                'tipo': row[0],
                'severidad': row[1],
                'mensaje': row[2],
                'distrito': row[3],
                'fecha': fecha_formateada
            })
        
        conn.close()
        
        # Pasar los filtros actuales al template
        return render_template('alertas.html', 
                             alertas=alertas_data, 
                             now=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                             severidad_filtro=severidad_filtro,
                             distrito_filtro=distrito_filtro)
        
    except Exception as e:
        print(f"❌ Error en página alertas: {e}")
        return render_template('alertas.html', 
                             alertas=[], 
                             now=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                             severidad_filtro='',
                             distrito_filtro='')

def formatear_fecha(fecha_str):
    """Formatear fecha para mostrar en templates"""
    if not fecha_str:
        return "N/A"
    
    try:
        if 'T' in fecha_str:
            fecha_obj = datetime.fromisoformat(fecha_str.replace('Z', '+00:00'))
            return fecha_obj.strftime('%Y-%m-%d %H:%M:%S')
        else:
            # Si ya está en formato string, devolver como está
            return str(fecha_str)[:19]
    except:
        return str(fecha_str)[:19]

# ==================== ENDPOINTS API MEJORADOS ====================

@app.route('/api/registro', methods=['POST'])
def api_crear_registro():
    try:
        data = request.get_json()
        distrito = data['distrito']
        pm25 = float(data['pm25'])
        ruido = data.get('ruido')
        
        clasificacion = clasificar_calidad_aire(pm25)
        recomendacion_base = generar_recomendacion(clasificacion['categoria'], {'ruido': ruido})
        
        # ✅ ========== NUEVOS PROCESOS ADICIONALES ==========
        tendencia = analizar_tendencias(distrito)
        recomendaciones_avanzadas = generar_recomendaciones_avanzadas(
            clasificacion['categoria'], pm25, ruido, distrito
        )
        
        # Combinar todas las recomendaciones
        recomendacion_completa = f"{recomendacion_base} | {tendencia}"
        if recomendaciones_avanzadas:
            recomendacion_completa += " | " + " | ".join(recomendaciones_avanzadas)
        # ✅ ========== FIN NUEVOS PROCESOS ==========
        
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO RegistrosAmbientales 
            (distrito, pm25, ruido, sensor_id, categoria, recomendacion)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (distrito, pm25, ruido, data.get('sensor_id', 'simulator'), 
              clasificacion['categoria'], recomendacion_completa))
        
        nuevo_id = cursor.lastrowid
        
        # ✅ ========== SISTEMA MEJORADO DE ALERTAS ==========
        alerta_generada = False

        # Alertas por calidad de aire - CON MÁS PROBABILIDAD
        if clasificacion['categoria'] in ['Dañina', 'Muy Dañina', 'Peligrosa']:
            if clasificacion['categoria'] == 'Peligrosa':
                severidad = 'alta'
                icono = '🔥'
            elif clasificacion['categoria'] == 'Muy Dañina':
                severidad = 'alta' 
                icono = '🚨'
            else:
                severidad = 'media'
                icono = '⚠️'
            
            cursor.execute('''
                INSERT INTO Alertas (tipo, severidad, mensaje, distrito)
                VALUES (?, ?, ?, ?)
            ''', ('calidad_aire', severidad, 
                  f"{icono} Alerta {clasificacion['categoria']} en {distrito} - PM2.5: {pm25} µg/m³", distrito))
            alerta_generada = True
            print(f"🚨 ALERTA GENERADA: {clasificacion['categoria']} en {distrito} - PM2.5: {pm25}")

        # Alertas por ruido excesivo - CON UMBRAL MÁS BAJO
        if ruido and ruido > 70:  # Bajé el umbral a 70 dB para MÁS alertas
            severidad_ruido = 'alta' if ruido > 85 else 'media'
            cursor.execute('''
                INSERT INTO Alertas (tipo, severidad, mensaje, distrito)
                VALUES (?, ?, ?, ?)
            ''', ('ruido', severidad_ruido, 
                  f"🔊 Alerta de ruido en {distrito} - {ruido} dB", distrito))
            alerta_generada = True
            print(f"🔊 ALERTA DE RUIDO: {ruido} dB en {distrito}")
        # ✅ ========== FIN SISTEMA MEJORADO DE ALERTAS ==========
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "data": {
                "id": nuevo_id,
                "categoria": clasificacion['categoria'],
                "recomendacion": recomendacion_completa,
                "icono": clasificacion['icono'],
                "alerta_generada": alerta_generada,
                "tendencia": tendencia,
                "recomendaciones_avanzadas": recomendaciones_avanzadas
            }
        }), 201
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/registros', methods=['GET'])
def api_obtener_registros():
    try:
        distrito = request.args.get('distrito')
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        if distrito and distrito != 'all':
            cursor.execute('''
                SELECT id, distrito, pm25, ruido, lat, lon, sensor_id, categoria, recomendacion, fecha
                FROM RegistrosAmbientales 
                WHERE distrito = ?
                ORDER BY fecha DESC
                LIMIT 100
            ''', (distrito,))
        else:
            cursor.execute('''
                SELECT id, distrito, pm25, ruido, lat, lon, sensor_id, categoria, recomendacion, fecha
                FROM RegistrosAmbientales 
                ORDER BY fecha DESC
                LIMIT 100
            ''')
        
        registros = []
        for row in cursor.fetchall():
            registros.append({
                "id": row[0],
                "distrito": row[1],
                "pm25": float(row[2]),
                "ruido": float(row[3]) if row[3] else None,
                "lat": float(row[4]) if row[4] else None,
                "lon": float(row[5]) if row[5] else None,
                "sensor_id": row[6],
                "categoria": row[7],
                "recomendacion": row[8],
                "fecha": row[9]
            })
        
        conn.close()
        return jsonify({"success": True, "data": registros}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ultimos', methods=['GET'])
def api_obtener_ultimos():
    try:
        distrito = request.args.get('distrito')
        n = int(request.args.get('n', 20))
        
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        if distrito:
            cursor.execute('''
                SELECT pm25, ruido, fecha
                FROM RegistrosAmbientales 
                WHERE distrito = ?
                ORDER BY fecha DESC
                LIMIT ?
            ''', (distrito, n))
        else:
            cursor.execute('''
                SELECT pm25, ruido, fecha
                FROM RegistrosAmbientales 
                ORDER BY fecha DESC
                LIMIT ?
            ''', (n,))
        
        datos = cursor.fetchall()
        datos.reverse()  # Orden cronológico
        
        resultado = []
        for row in datos:
            fecha_str = row[2]
            hora = "00:00:00"
            
            if isinstance(fecha_str, str):
                try:
                    if 'T' in fecha_str:
                        fecha_obj = datetime.fromisoformat(fecha_str.replace('Z', '+00:00'))
                        hora = fecha_obj.strftime('%H:%M:%S')
                    else:
                        hora = fecha_str[11:19] if len(fecha_str) > 10 else fecha_str
                except:
                    hora = "12:00:00"
            
            resultado.append({
                "pm25": float(row[0]),
                "ruido": float(row[1]) if row[1] else 0,
                "fecha": hora
            })
        
        conn.close()
        return jsonify({"success": True, "data": resultado}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/alertas-recientes', methods=['GET'])
def api_obtener_alertas():
    try:
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT tipo, severidad, mensaje, distrito, fecha
            FROM Alertas 
            ORDER BY fecha DESC
            LIMIT 10
        ''')
        
        alertas = []
        for row in cursor.fetchall():
            fecha_str = row[4]
            if isinstance(fecha_str, str):
                try:
                    if 'T' in fecha_str:
                        fecha_obj = datetime.fromisoformat(fecha_str.replace('Z', '+00:00'))
                        fecha_formateada = fecha_obj.strftime('%H:%M:%S')
                    else:
                        fecha_formateada = fecha_str[11:19] if len(fecha_str) > 10 else fecha_str
                except:
                    fecha_formateada = "00:00:00"
            else:
                fecha_formateada = "00:00:00"
            
            alertas.append({
                "tipo": row[0],
                "severidad": row[1],
                "mensaje": row[2],
                "distrito": row[3],
                "fecha": fecha_formateada
            })
        
        conn.close()
        return jsonify({"success": True, "alertas": alertas}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/estadisticas', methods=['GET'])
def api_estadisticas():
    try:
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM RegistrosAmbientales")
        total_registros = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT distrito) FROM RegistrosAmbientales")
        total_distritos = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM Alertas WHERE fecha >= datetime('now', '-1 hour')")
        alertas_recientes = cursor.fetchone()[0]
        
        cursor.execute("SELECT MAX(fecha) FROM RegistrosAmbientales")
        ultima_actualizacion = cursor.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            "success": True,
            "estadisticas": {
                "total_registros": total_registros,
                "total_distritos": total_distritos,
                "alertas_recientes": alertas_recientes,
                "ultima_actualizacion": ultima_actualizacion or datetime.now().isoformat()
            }
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/simulate', methods=['POST'])
def api_simular_registro():
    """Endpoint para simular un registro manualmente"""
    distritos = ['Yanahuara', 'Cayma', 'Cerro Colorado', 'Sachaca', 'Jacobo Hunter']
    
    data = {
        "distrito": random.choice(distritos),
        "pm25": round(random.uniform(30, 200), 2),  # Más probabilidad de alertas
        "ruido": round(random.uniform(60, 95), 2),   # Más probabilidad de alertas
        "sensor_id": f"sensor_{random.randint(1, 10)}"
    }
    
    return api_crear_registro()

# ==================== NUEVO ENDPOINT PARA ANÁLISIS AVANZADO ====================

@app.route('/api/analisis-avanzado/<distrito>', methods=['GET'])
def api_analisis_avanzado(distrito):
    """Endpoint específico para obtener análisis avanzado de un distrito"""
    try:
        # Obtener último registro del distrito
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT pm25, ruido, categoria, fecha 
            FROM RegistrosAmbientales 
            WHERE distrito = ? 
            ORDER BY fecha DESC 
            LIMIT 1
        ''', (distrito,))
        
        ultimo_registro = cursor.fetchone()
        conn.close()
        
        if not ultimo_registro:
            return jsonify({
                "success": False, 
                "error": f"No hay datos para el distrito {distrito}"
            }), 404
        
        pm25, ruido, categoria, fecha = ultimo_registro
        
        # Aplicar nuevos procesos
        tendencia_7dias = analizar_tendencias(distrito, 7)
        tendencia_3dias = analizar_tendencias(distrito, 3)
        recomendaciones_avanzadas = generar_recomendaciones_avanzadas(
            categoria, pm25, ruido, distrito
        )
        
        return jsonify({
            "success": True,
            "distrito": distrito,
            "analisis": {
                "ultimo_registro": {
                    "pm25": pm25,
                    "ruido": ruido,
                    "categoria": categoria,
                    "fecha": fecha
                },
                "tendencias": {
                    "corto_plazo": tendencia_3dias,
                    "largo_plazo": tendencia_7dias
                },
                "recomendaciones_avanzadas": recomendaciones_avanzadas,
                "total_recomendaciones": len(recomendaciones_avanzadas)
            }
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    print("🚀 Iniciando Monitoreo Ambiental...")
    print("📊 Con procesos avanzados de análisis y recomendaciones")
    print("🚨 SISTEMA MEJORADO DE ALERTAS ACTIVADO")
    print("📄 SISTEMA DE REPORTES PDF ACTIVADO")
    init_database()
    
    # Iniciar simulador automático en segundo plano
    print("📊 Iniciando simulador automático...")
    simulador_thread = Thread(target=simulador_automatico, daemon=True)
    simulador_thread.start()
    
    print("✅ Sistema listo - Datos simulados automáticos ACTIVADOS")
    print("🌐 Servidor: http://localhost:5000")
    print("📈 Gráficas en tiempo real: http://localhost:5000/reportes")
    print("🚨 Alertas automáticas: http://localhost:5000/alertas")
    print("📄 Reportes PDF: http://localhost:5000/reportes")
    print("\n📊 El simulador genera datos cada 5 segundos automáticamente")
    print("🎯 NUEVOS PROCESOS ACTIVADOS:")
    print("   1. 📈 Análisis de tendencias temporales")
    print("   2. 🎯 Recomendaciones avanzadas contextuales")
    print("   3. 🚨 Sistema mejorado de alertas (más probabilidad)")
    print("   4. 📄 Generación de reportes PDF")
    
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)