# 🌍 Monitoreo Ambiental Arequipa

Sistema de monitoreo ambiental en tiempo real para la ciudad de Arequipa, que registra calidad del aire (PM2.5) y niveles de ruido por distrito.

## 🚀 Características

- **Monitoreo en Tiempo Real**: Datos ambientales actualizados cada 20 segundos
- **Clasificación Automática**: 5 categorías de calidad del aire (Buena a Peligrosa)
- **Sistema de Alertas**: Notificaciones automáticas cuando se superan umbrales
- **Mapa Interactivo**: Visualización geográfica con Leaflet
- **Gráficos en Tiempo Real**: Evolución de PM2.5 y ruido con Chart.js
- **Reportes Exportables**: Descarga de reportes en PDF
- **Simulador Integrado**: Generación automática de datos de prueba

## 🛠️ Instalación y Ejecución

### Prerrequisitos
- Python 3.8+
- SQL Server (opcional, sino usa SQLite automáticamente)
- Navegador web moderno

### 1. Clonar y Configurar
```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual (Windows)
.\venv\Scripts\Activate.ps1
# O para CMD:
venv\Scripts\activate.bat

# Instalar dependencias
pip install -r requirements.txt