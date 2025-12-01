// Gráficos en tiempo real
let pm25Chart, ruidoChart;
let currentDistrito = '';
let chartInterval;

// Inicializar gráficos
function initCharts() {
    if (pm25Chart) pm25Chart.destroy();
    if (ruidoChart) ruidoChart.destroy();
    
    createPM25Chart();
    createRuidoChart();
    startChartUpdates();
}

// Crear gráfico PM2.5
function createPM25Chart() {
    const ctx = document.getElementById('pm25Chart').getContext('2d');
    
    pm25Chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'PM2.5 (µg/m³)',
                data: [],
                borderColor: '#e74c3c',
                backgroundColor: 'rgba(231, 76, 60, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#e74c3c',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                duration: 1000,
                easing: 'easeInOutQuart'
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: 'PM2.5 en Tiempo Real',
                    font: { size: 16, weight: 'bold' }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'µg/m³',
                        font: { weight: 'bold' }
                    },
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Tiempo',
                        font: { weight: 'bold' }
                    },
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                }
            },
            interaction: {
                intersect: false,
                mode: 'nearest'
            }
        }
    });
}

// Crear gráfico de ruido
function createRuidoChart() {
    const ctx = document.getElementById('ruidoChart').getContext('2d');
    
    ruidoChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Ruido (dB)',
                data: [],
                borderColor: '#3498db',
                backgroundColor: 'rgba(52, 152, 219, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#3498db',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                duration: 1000,
                easing: 'easeInOutQuart'
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: 'Nivel de Ruido en Tiempo Real',
                    font: { size: 16, weight: 'bold' }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Decibelios (dB)',
                        font: { weight: 'bold' }
                    },
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Tiempo',
                        font: { weight: 'bold' }
                    },
                    grid: {
                        color: 'rgba(0,0,0,0.1)'
                    }
                }
            },
            interaction: {
                intersect: false,
                mode: 'nearest'
            }
        }
    });
}

// Actualizar datos de gráficos
async function updateChartData() {
    if (!currentDistrito) return;
    
    try {
        const response = await fetch(`/api/ultimos?distrito=${currentDistrito}&n=20`);
        const data = await response.json();
        
        if (data.success && data.data.length > 0) {
            const labels = data.data.map(item => item.fecha);
            const pm25Data = data.data.map(item => item.pm25);
            const ruidoData = data.data.map(item => item.ruido || 0);
            
            // Actualizar gráfico PM2.5
            if (pm25Chart) {
                pm25Chart.data.labels = labels;
                pm25Chart.data.datasets[0].data = pm25Data;
                pm25Chart.update('active');
            }
            
            // Actualizar gráfico de ruido
            if (ruidoChart) {
                ruidoChart.data.labels = labels;
                ruidoChart.data.datasets[0].data = ruidoData;
                ruidoChart.update('active');
            }
            
            console.log('📊 Gráficos actualizados:', data.data.length, 'puntos');
        }
    } catch (error) {
        console.error('Error actualizando gráficos:', error);
    }
}

// Iniciar actualizaciones automáticas
function startChartUpdates() {
    // Detener intervalo anterior si existe
    if (chartInterval) clearInterval(chartInterval);
    
    // Actualizar cada 3 segundos
    chartInterval = setInterval(updateChartData, 3000);
    
    // Primera actualización inmediata
    updateChartData();
}

// Cargar reporte del distrito
async function cargarReporte() {
    const distritoSelect = document.getElementById('distritoSelect');
    currentDistrito = distritoSelect.value;
    
    if (!currentDistrito) {
        alert('Por favor selecciona un distrito');
        return;
    }
    
    // Mostrar secciones
    document.getElementById('distritoInfo').classList.remove('hidden');
    document.getElementById('graficosSection').classList.remove('hidden');
    document.getElementById('tablaSection').classList.remove('hidden');
    
    // Cargar datos
    await loadDistritoInfo();
    await loadRegistrosTable();
    
    // Inicializar gráficos
    initCharts();
    
    console.log('📈 Gráficos iniciados para:', currentDistrito);
}

// Cargar información del distrito
async function loadDistritoInfo() {
    try {
        const response = await fetch(`/api/registros?distrito=${currentDistrito}`);
        const data = await response.json();
        
        if (data.success && data.data.length > 0) {
            const ultimo = data.data[0];
            
            document.getElementById('distritoNombre').textContent = `Distrito: ${currentDistrito}`;
            document.getElementById('calidadActual').textContent = ultimo.categoria;
            document.getElementById('calidadActual').className = `calidad-indicator ${ultimo.categoria.replace(' ', '-')}`;
            document.getElementById('calidadDescripcion').textContent = getDescripcionCategoria(ultimo.categoria);
            document.getElementById('recomendacionActual').textContent = ultimo.recomendacion;
            document.getElementById('ultimaMedicion').textContent = ultimo.pm25.toFixed(1);
        }
    } catch (error) {
        console.error('Error cargando info del distrito:', error);
    }
}

function getDescripcionCategoria(categoria) {
    const descripciones = {
        'Buena': 'Calidad del aire satisfactoria - Riesgo mínimo',
        'Moderada': 'Calidad del aire aceptable - Riesgo moderado para grupos sensibles',
        'Dañina': 'Calidad del aire poco saludable - Riesgo para la población general',
        'Muy Dañina': 'Calidad del aire muy poco saludable - Riesgo alto para la salud',
        'Peligrosa': 'Calidad del aire peligrosa - Emergencia de salud pública'
    };
    return descripciones[categoria] || 'Información no disponible';
}

// Cargar tabla de registros
async function loadRegistrosTable() {
    try {
        const response = await fetch(`/api/registros?distrito=${currentDistrito}`);
        const data = await response.json();
        
        const tbody = document.getElementById('registrosBody');
        
        if (data.success && data.data.length > 0) {
            tbody.innerHTML = data.data.slice(0, 10).map(registro => `
                <tr>
                    <td>${formatFecha(registro.fecha)}</td>
                    <td>${registro.pm25.toFixed(1)}</td>
                    <td>${registro.ruido ? registro.ruido.toFixed(1) : 'N/A'}</td>
                    <td><span class="badge ${registro.categoria.replace(' ', '-')}">${registro.categoria}</span></td>
                    <td>${registro.recomendacion}</td>
                    <td>${registro.sensor_id}</td>
                </tr>
            `).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="6">No hay registros para este distrito</td></tr>';
        }
    } catch (error) {
        console.error('Error cargando tabla:', error);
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

// Exportar a PDF
async function exportarPDF() {
    if (!currentDistrito) {
        alert('Primero selecciona un distrito y carga el reporte');
        return;
    }
    
    try {
        alert('📄 Generando PDF... (Esta función requiere html2canvas y jsPDF)');
        // Aquí iría el código para generar PDF
    } catch (error) {
        console.error('Error generando PDF:', error);
        alert('Error al generar el PDF');
    }
}

// Inicializar cuando la página cargue
document.addEventListener('DOMContentLoaded', function() {
    console.log('📊 Sistema de gráficos listo');
    // Los gráficos se inicializan cuando se selecciona un distrito
});