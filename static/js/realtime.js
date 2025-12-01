// Configuración
const API_BASE = '/api';

// Inicialización
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Iniciando sistema de monitoreo...');
    loadInitialData();
    startRealTimeUpdates();
});

// Cargar datos iniciales
async function loadInitialData() {
    await loadStats();
    await loadAlerts();
    await loadRecentRecords();
}

// Estadísticas en tiempo real
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/estadisticas`);
        const data = await response.json();
        
        if (data.success) {
            document.getElementById('totalRegistros').textContent = data.estadisticas.total_registros;
            document.getElementById('totalDistritos').textContent = data.estadisticas.total_distritos;
            document.getElementById('alertasRecientes').textContent = data.estadisticas.alertas_recientes;
            
            if (data.estadisticas.alertas_recientes > 0) {
                document.getElementById('alertasRecientes').style.color = '#e74c3c';
            }
            
            const fecha = new Date(data.estadisticas.ultima_actualizacion);
            document.getElementById('ultimaActualizacion').textContent = 
                fecha.toLocaleTimeString('es-ES');
        }
    } catch (error) {
        console.error('Error cargando estadísticas:', error);
    }
}

// Cargar alertas
async function loadAlerts() {
    try {
        const response = await fetch(`${API_BASE}/alertas-recientes`);
        const data = await response.json();
        
        const container = document.getElementById('alertasList');
        
        if (data.success && data.alertas.length > 0) {
            container.innerHTML = data.alertas.map(alerta => `
                <div class="alert-item ${alerta.severidad}">
                    <div class="alert-icon">${alerta.severidad === 'alta' ? '🚨' : '⚠️'}</div>
                    <div class="alert-content">
                        <div class="alert-message">${alerta.mensaje}</div>
                        <div class="alert-meta">
                            ${alerta.distrito} • ${alerta.fecha}
                        </div>
                    </div>
                </div>
            `).join('');
            
            // Mostrar banner con la última alerta
            const ultimaAlerta = data.alertas[0];
            if (ultimaAlerta.severidad === 'alta') {
                showAlertBanner(ultimaAlerta.mensaje);
            }
        } else {
            container.innerHTML = '<div class="no-alerts">✅ No hay alertas activas</div>';
        }
    } catch (error) {
        console.error('Error cargando alertas:', error);
        container.innerHTML = '<div class="no-alerts">❌ Error cargando alertas</div>';
    }
}

// Cargar registros recientes
async function loadRecentRecords() {
    try {
        const response = await fetch(`${API_BASE}/registros?distrito=all`);
        const data = await response.json();
        
        const container = document.getElementById('ultimosRegistros');
        
        if (data.success && data.data.length > 0) {
            const ultimos = data.data.slice(0, 6);
            container.innerHTML = ultimos.map(registro => `
                <div class="record-card ${registro.categoria.replace(' ', '-')}">
                    <div class="record-header">
                        <span class="record-distrito">${registro.distrito}</span>
                        <span class="record-categoria">${registro.categoria}</span>
                    </div>
                    <div class="record-data">
                        PM2.5: ${registro.pm25.toFixed(1)} µg/m³<br>
                        ${registro.ruido ? `Ruido: ${registro.ruido.toFixed(1)} dB<br>` : ''}
                        ${formatFecha(registro.fecha)}
                    </div>
                </div>
            `).join('');
        } else {
            container.innerHTML = '<p>No hay registros recientes</p>';
        }
    } catch (error) {
        console.error('Error cargando registros:', error);
    }
}

function formatFecha(fechaStr) {
    try {
        if (fechaStr.includes('T')) {
            const fecha = new Date(fechaStr);
            return fecha.toLocaleString('es-ES');
        }
        return fechaStr;
    } catch {
        return fechaStr;
    }
}

// Banner de alertas
function showAlertBanner(message) {
    const banner = document.getElementById('alertBanner');
    const messageEl = document.getElementById('alertMessage');
    
    messageEl.textContent = `🚨 ${message}`;
    banner.classList.remove('hidden');
    
    // Auto-ocultar después de 10 segundos
    setTimeout(() => {
        closeAlert();
    }, 10000);
}

function closeAlert() {
    document.getElementById('alertBanner').classList.add('hidden');
}

// Simular registro manual
async function simularRegistro() {
    try {
        const response = await fetch(`${API_BASE}/simulate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            alert('✅ Registro simulado creado!\n' + 
                  `Categoría: ${data.data.categoria}\n` +
                  `Recomendación: ${data.data.recomendacion}`);
            
            // Recargar datos
            loadInitialData();
        } else {
            alert('❌ Error: ' + data.error);
        }
    } catch (error) {
        alert('❌ Error de conexión');
    }
}

// Actualizaciones en tiempo real
function startRealTimeUpdates() {
    // Actualizar cada 5 segundos
    setInterval(loadStats, 5000);
    setInterval(loadAlerts, 5000);
    setInterval(loadRecentRecords, 10000);
}

console.log('✅ Frontend cargado correctamente');