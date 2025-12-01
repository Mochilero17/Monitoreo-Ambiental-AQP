-- Script para crear la base de datos en SQL Server EXACTO
USE master;
GO

-- Crear base de datos si no existe
IF NOT EXISTS(SELECT * FROM sys.databases WHERE name = 'monitoreo_ambiental')
BEGIN
    CREATE DATABASE monitoreo_ambiental;
    PRINT '✅ Base de datos monitoreo_ambiental creada';
END
ELSE
BEGIN
    PRINT 'ℹ️ Base de datos monitoreo_ambiental ya existe';
END
GO

USE monitoreo_ambiental;
GO

-- Tabla de registros ambientales
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='RegistrosAmbientales' AND xtype='U')
BEGIN
    CREATE TABLE RegistrosAmbientales (
        id INT IDENTITY(1,1) PRIMARY KEY,
        distrito NVARCHAR(100) NOT NULL,
        pm25 DECIMAL(5,2) NOT NULL,
        ruido DECIMAL(5,2),
        lat DECIMAL(9,6),
        lon DECIMAL(9,6),
        sensor_id NVARCHAR(100),
        categoria NVARCHAR(50),
        recomendacion NVARCHAR(500),
        fecha DATETIME DEFAULT GETDATE()
    );
    
    -- Índices para mejor performance
    CREATE INDEX idx_registros_distrito ON RegistrosAmbientales(distrito);
    CREATE INDEX idx_registros_fecha ON RegistrosAmbientales(fecha);
    CREATE INDEX idx_registros_categoria ON RegistrosAmbientales(categoria);
    
    PRINT '✅ Tabla RegistrosAmbientales creada';
END
ELSE
BEGIN
    PRINT 'ℹ️ Tabla RegistrosAmbientales ya existe';
END
GO

-- Tabla de alertas
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Alertas' AND xtype='U')
BEGIN
    CREATE TABLE Alertas (
        id INT IDENTITY(1,1) PRIMARY KEY,
        tipo NVARCHAR(50),
        severidad NVARCHAR(20),
        mensaje NVARCHAR(500),
        distrito NVARCHAR(100),
        fecha DATETIME DEFAULT GETDATE()
    );
    
    CREATE INDEX idx_alertas_fecha ON Alertas(fecha);
    CREATE INDEX idx_alertas_severidad ON Alertas(severidad);
    
    PRINT '✅ Tabla Alertas creada';
END
ELSE
BEGIN
    PRINT 'ℹ️ Tabla Alertas ya existe';
END
GO

-- Insertar datos de ejemplo SOLO si las tablas están vacías
IF NOT EXISTS (SELECT 1 FROM RegistrosAmbientales)
BEGIN
    INSERT INTO RegistrosAmbientales (distrito, pm25, ruido, lat, lon, sensor_id, categoria, recomendacion)
    VALUES 
        ('Yanahuara', 15.5, 65.0, -16.3896, -71.5375, 'sensor_yanahuara_1', 'Buena', '✅ Condiciones ideales para actividades al aire libre'),
        ('Cayma', 45.2, 70.0, -16.3964, -71.5358, 'sensor_cayma_1', 'Dañina', '🚫 Evitar actividades prolongadas al aire libre'),
        ('Cerro Colorado', 85.7, 75.0, -16.3736, -71.5372, 'sensor_cerro_1', 'Muy Dañina', '🛑 Limitar toda actividad al aire libre'),
        ('Sachaca', 25.1, 60.0, -16.4167, -71.5333, 'sensor_sachaca_1', 'Moderada', '⚠️ Grupos sensibles deben tener precaución'),
        ('Jacobo Hunter', 120.3, 80.0, -16.4200, -71.6000, 'sensor_hunter_1', 'Peligrosa', '🚨 EMERGENCIA - Permanecer en interiores');
    
    PRINT '✅ Datos de ejemplo insertados en RegistrosAmbientales';
END

IF NOT EXISTS (SELECT 1 FROM Alertas)
BEGIN
    INSERT INTO Alertas (tipo, severidad, mensaje, distrito)
    VALUES 
        ('calidad_aire', 'media', 'Alerta Dañina en Cayma - PM2.5: 45.2 µg/m³', 'Cayma'),
        ('calidad_aire', 'alta', 'Alerta Muy Dañina en Cerro Colorado - PM2.5: 85.7 µg/m³', 'Cerro Colorado'),
        ('calidad_aire', 'critica', 'Alerta Peligrosa en Jacobo Hunter - PM2.5: 120.3 µg/m³', 'Jacobo Hunter');
    
    PRINT '✅ Datos de ejemplo insertados en Alertas';
END

PRINT '';
PRINT '🎉 CONFIGURACIÓN COMPLETADA EXITOSAMENTE';
PRINT '📍 Servidor: DESKTOP-7O8AAD8\SQLEXPRESS';
PRINT '🗄️ Base de datos: monitoreo_ambiental';
PRINT '📊 Tablas: RegistrosAmbientales, Alertas';
PRINT '';
PRINT '✅ Ya puedes ejecutar el proyecto Flask';
GO