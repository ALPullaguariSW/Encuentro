-- =====================================================
-- PLATAFORMA ENCUENTRO - ESQUEMA COMPLETO DE BASE DE DATOS
-- =====================================================
-- Descripción: Esquema completo para gestión de eventos, localidades, compras y notificaciones
-- Autor: Sistema Automatizado
-- Fecha: 2025
-- =====================================================

-- Configuración inicial
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SET check_function_bodies = false;
SET client_min_messages = warning;

-- =====================================================
-- CREACIÓN DE ESQUEMAS
-- =====================================================
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS eventos;
CREATE SCHEMA IF NOT EXISTS localidades;
CREATE SCHEMA IF NOT EXISTS compras;
CREATE SCHEMA IF NOT EXISTS notificaciones;
CREATE SCHEMA IF NOT EXISTS sync;

-- =====================================================
-- ESQUEMA: AUTH (Autenticación y Usuarios)
-- =====================================================
SET search_path TO auth, public;

-- Tabla de roles del sistema
CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE,
    descripcion TEXT,
    permisos JSONB DEFAULT '{}',
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de usuarios
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    telefono VARCHAR(20),
    fecha_nacimiento DATE,
    genero VARCHAR(10) CHECK (genero IN ('M', 'F', 'O')),
    documento_identidad VARCHAR(20) UNIQUE,
    tipo_documento VARCHAR(10) DEFAULT 'CEDULA',
    direccion TEXT,
    ciudad VARCHAR(100),
    pais VARCHAR(100) DEFAULT 'Ecuador',
    codigo_postal VARCHAR(10),
    avatar_url TEXT,
    email_verificado BOOLEAN DEFAULT false,
    telefono_verificado BOOLEAN DEFAULT false,
    activo BOOLEAN DEFAULT true,
    ultimo_acceso TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de relación usuario-rol
CREATE TABLE IF NOT EXISTS usuario_roles (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    rol_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(usuario_id, rol_id)
);

-- Tabla de sesiones activas
CREATE TABLE IF NOT EXISTS sesiones (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL UNIQUE,
    ip_address INET,
    user_agent TEXT,
    expira_en TIMESTAMP WITH TIME ZONE NOT NULL,
    activa BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de códigos de verificación
CREATE TABLE IF NOT EXISTS codigos_verificacion (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    codigo VARCHAR(10) NOT NULL,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('EMAIL', 'TELEFONO', 'RESET_PASSWORD')),
    expira_en TIMESTAMP WITH TIME ZONE NOT NULL,
    usado BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- ESQUEMA: EVENTOS (Gestión de Eventos)
-- =====================================================
SET search_path TO eventos, public;

-- Tabla de categorías de eventos
CREATE TABLE IF NOT EXISTS categorias_eventos (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion TEXT,
    icono VARCHAR(100),
    color VARCHAR(7) DEFAULT '#007bff',
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de organizadores
CREATE TABLE IF NOT EXISTS organizadores (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES auth.usuarios(id) ON DELETE CASCADE,
    nombre_organizacion VARCHAR(200) NOT NULL,
    descripcion TEXT,
    logo_url TEXT,
    sitio_web VARCHAR(255),
    telefono VARCHAR(20),
    email_contacto VARCHAR(255),
    direccion TEXT,
    ciudad VARCHAR(100),
    pais VARCHAR(100) DEFAULT 'Ecuador',
    ruc VARCHAR(20),
    activo BOOLEAN DEFAULT true,
    verificado BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de eventos
CREATE TABLE IF NOT EXISTS eventos (
    id SERIAL PRIMARY KEY,
    organizador_id INTEGER NOT NULL REFERENCES organizadores(id) ON DELETE CASCADE,
    categoria_id INTEGER NOT NULL REFERENCES categorias_eventos(id),
    titulo VARCHAR(200) NOT NULL,
    descripcion TEXT,
    descripcion_corta VARCHAR(500),
    fecha_inicio TIMESTAMP WITH TIME ZONE NOT NULL,
    fecha_fin TIMESTAMP WITH TIME ZONE NOT NULL,
    hora_inicio TIME,
    hora_fin TIME,
    ubicacion VARCHAR(200) NOT NULL,
    direccion TEXT,
    ciudad VARCHAR(100),
    pais VARCHAR(100) DEFAULT 'Ecuador',
    coordenadas_lat DECIMAL(10, 8),
    coordenadas_lng DECIMAL(11, 8),
    imagen_principal TEXT,
    imagenes_adicionales TEXT[],
    precio_minimo DECIMAL(10, 2),
    precio_maximo DECIMAL(10, 2),
    moneda VARCHAR(3) DEFAULT 'USD',
    capacidad_maxima INTEGER,
    capacidad_disponible INTEGER,
    estado VARCHAR(20) DEFAULT 'BORRADOR' CHECK (estado IN ('BORRADOR', 'PUBLICADO', 'EN_VENTA', 'AGOTADO', 'CANCELADO', 'FINALIZADO')),
    destacado BOOLEAN DEFAULT false,
    tags TEXT[],
    configuracion JSONB DEFAULT '{}',
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de fechas de eventos (para eventos recurrentes)
CREATE TABLE IF NOT EXISTS fechas_eventos (
    id SERIAL PRIMARY KEY,
    evento_id INTEGER NOT NULL REFERENCES eventos(id) ON DELETE CASCADE,
    fecha_evento DATE NOT NULL,
    hora_inicio TIME,
    hora_fin TIME,
    capacidad_disponible INTEGER,
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- ESQUEMA: LOCALIDADES (Gestión de Asientos y Zonas)
-- =====================================================
SET search_path TO localidades, public;

-- Tabla de tipos de localidad
CREATE TABLE IF NOT EXISTS tipos_localidad (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT,
    color VARCHAR(7) DEFAULT '#6c757d',
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de zonas de localidades
CREATE TABLE IF NOT EXISTS zonas_localidades (
    id SERIAL PRIMARY KEY,
    evento_id INTEGER NOT NULL REFERENCES eventos.eventos(id) ON DELETE CASCADE,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT,
    tipo_localidad_id INTEGER NOT NULL REFERENCES tipos_localidad(id),
    precio DECIMAL(10, 2) NOT NULL,
    capacidad_total INTEGER NOT NULL,
    capacidad_disponible INTEGER NOT NULL,
    filas INTEGER,
    asientos_por_fila INTEGER,
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de localidades individuales
CREATE TABLE IF NOT EXISTS localidades (
    id SERIAL PRIMARY KEY,
    zona_id INTEGER NOT NULL REFERENCES zonas_localidades(id) ON DELETE CASCADE,
    numero_localidad VARCHAR(20) NOT NULL,
    fila VARCHAR(10),
    asiento VARCHAR(10),
    estado VARCHAR(20) DEFAULT 'DISPONIBLE' CHECK (estado IN ('DISPONIBLE', 'RESERVADO', 'VENDIDO', 'BLOQUEADO', 'MANTENIMIENTO')),
    precio_especial DECIMAL(10, 2),
    caracteristicas JSONB DEFAULT '{}',
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(zona_id, numero_localidad)
);

-- Tabla de reservas temporales
CREATE TABLE IF NOT EXISTS reservas_temporales (
    id SERIAL PRIMARY KEY,
    localidad_id INTEGER NOT NULL REFERENCES localidades(id) ON DELETE CASCADE,
    usuario_id INTEGER NOT NULL REFERENCES auth.usuarios(id) ON DELETE CASCADE,
    expira_en TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- ESQUEMA: COMPRAS (Gestión de Transacciones)
-- =====================================================
SET search_path TO compras, public;

-- Tabla de métodos de pago
CREATE TABLE IF NOT EXISTS metodos_pago (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion TEXT,
    tipo VARCHAR(50) NOT NULL CHECK (tipo IN ('TARJETA', 'TRANSFERENCIA', 'EFECTIVO', 'CRIPTOMONEDA', 'BILLETERA_DIGITAL')),
    activo BOOLEAN DEFAULT true,
    configuracion JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de compras
CREATE TABLE IF NOT EXISTS compras (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES auth.usuarios(id) ON DELETE CASCADE,
    evento_id INTEGER NOT NULL REFERENCES eventos.eventos(id) ON DELETE CASCADE,
    metodo_pago_id INTEGER NOT NULL REFERENCES metodos_pago(id),
    numero_compra VARCHAR(50) NOT NULL UNIQUE,
    subtotal DECIMAL(10, 2) NOT NULL,
    impuestos DECIMAL(10, 2) DEFAULT 0,
    descuentos DECIMAL(10, 2) DEFAULT 0,
    total DECIMAL(10, 2) NOT NULL,
    moneda VARCHAR(3) DEFAULT 'USD',
    estado VARCHAR(20) DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'PROCESANDO', 'COMPLETADA', 'FALLIDA', 'CANCELADA', 'REEMBOLSADA')),
    fecha_compra TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    fecha_pago TIMESTAMP WITH TIME ZONE,
    referencia_pago VARCHAR(255),
    notas TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de detalles de compra
CREATE TABLE IF NOT EXISTS detalles_compra (
    id SERIAL PRIMARY KEY,
    compra_id INTEGER NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    localidad_id INTEGER NOT NULL REFERENCES localidades.localidades(id) ON DELETE CASCADE,
    precio_unitario DECIMAL(10, 2) NOT NULL,
    descuento DECIMAL(10, 2) DEFAULT 0,
    total DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de facturas
CREATE TABLE IF NOT EXISTS facturas (
    id SERIAL PRIMARY KEY,
    compra_id INTEGER NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    numero_factura VARCHAR(50) NOT NULL UNIQUE,
    fecha_emision TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    subtotal DECIMAL(10, 2) NOT NULL,
    impuestos DECIMAL(10, 2) NOT NULL,
    total DECIMAL(10, 2) NOT NULL,
    estado VARCHAR(20) DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'EMITIDA', 'ANULADA')),
    datos_cliente JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- ESQUEMA: NOTIFICACIONES (Sistema de Notificaciones)
-- =====================================================
SET search_path TO notificaciones, public;

-- Tabla de tipos de notificación
CREATE TABLE IF NOT EXISTS tipos_notificacion (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion TEXT,
    plantilla_asunto VARCHAR(200),
    plantilla_cuerpo TEXT,
    canales TEXT[] DEFAULT '{}',
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de notificaciones
CREATE TABLE IF NOT EXISTS notificaciones (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES auth.usuarios(id) ON DELETE CASCADE,
    tipo_id INTEGER NOT NULL REFERENCES tipos_notificacion(id),
    titulo VARCHAR(200) NOT NULL,
    mensaje TEXT NOT NULL,
    datos_adicionales JSONB DEFAULT '{}',
    leida BOOLEAN DEFAULT false,
    fecha_envio TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    fecha_lectura TIMESTAMP WITH TIME ZONE,
    canal VARCHAR(20) DEFAULT 'SISTEMA' CHECK (canal IN ('SISTEMA', 'EMAIL', 'SMS', 'TELEGRAM', 'PUSH')),
    estado VARCHAR(20) DEFAULT 'ENVIADA' CHECK (estado IN ('PENDIENTE', 'ENVIADA', 'ENTREGADA', 'FALLIDA')),
    intentos_envio INTEGER DEFAULT 0,
    max_intentos INTEGER DEFAULT 3,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de configuración de notificaciones por usuario
CREATE TABLE IF NOT EXISTS configuracion_notificaciones (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES auth.usuarios(id) ON DELETE CASCADE,
    tipo_notificacion_id INTEGER NOT NULL REFERENCES tipos_notificacion(id),
    email BOOLEAN DEFAULT true,
    sms BOOLEAN DEFAULT false,
    telegram BOOLEAN DEFAULT false,
    push BOOLEAN DEFAULT true,
    activo BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(usuario_id, tipo_notificacion_id)
);

-- =====================================================
-- ESQUEMA: SYNC (Sincronización y Auditoría)
-- =====================================================
SET search_path TO sync, public;

-- Tabla de logs de sincronización
CREATE TABLE IF NOT EXISTS logs_sincronizacion (
    id SERIAL PRIMARY KEY,
    servicio_origen VARCHAR(100) NOT NULL,
    servicio_destino VARCHAR(100) NOT NULL,
    tipo_operacion VARCHAR(50) NOT NULL,
    datos_enviados JSONB,
    respuesta_recibida JSONB,
    estado VARCHAR(20) DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'EXITOSA', 'FALLIDA', 'REINTENTO')),
    error_mensaje TEXT,
    intentos INTEGER DEFAULT 0,
    max_intentos INTEGER DEFAULT 3,
    proximo_reintento TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de auditoría de cambios
CREATE TABLE IF NOT EXISTS auditoria_cambios (
    id SERIAL PRIMARY KEY,
    tabla VARCHAR(100) NOT NULL,
    esquema VARCHAR(100) NOT NULL,
    operacion VARCHAR(10) NOT NULL CHECK (operacion IN ('INSERT', 'UPDATE', 'DELETE')),
    registro_id INTEGER,
    datos_anteriores JSONB,
    datos_nuevos JSONB,
    usuario_id INTEGER REFERENCES auth.usuarios(id),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- ÍNDICES PARA OPTIMIZACIÓN
-- =====================================================

-- Índices para auth
CREATE INDEX IF NOT EXISTS idx_usuarios_email ON auth.usuarios(email);
CREATE INDEX IF NOT EXISTS idx_usuarios_documento ON auth.usuarios(documento_identidad);
CREATE INDEX IF NOT EXISTS idx_sesiones_token ON auth.sesiones(token_hash);
CREATE INDEX IF NOT EXISTS idx_sesiones_usuario ON auth.sesiones(usuario_id);
CREATE INDEX IF NOT EXISTS idx_codigos_verificacion_usuario ON auth.codigos_verificacion(usuario_id);

-- Índices para eventos
CREATE INDEX IF NOT EXISTS idx_eventos_organizador ON eventos.eventos(organizador_id);
CREATE INDEX IF NOT EXISTS idx_eventos_categoria ON eventos.eventos(categoria_id);
CREATE INDEX IF NOT EXISTS idx_eventos_fecha ON eventos.eventos(fecha_inicio);
CREATE INDEX IF NOT EXISTS idx_eventos_estado ON eventos.eventos(estado);
CREATE INDEX IF NOT EXISTS idx_eventos_ciudad ON eventos.eventos(ciudad);
CREATE INDEX IF NOT EXISTS idx_fechas_eventos_evento ON eventos.fechas_eventos(evento_id);

-- Índices para localidades
CREATE INDEX IF NOT EXISTS idx_zonas_evento ON localidades.zonas_localidades(evento_id);
CREATE INDEX IF NOT EXISTS idx_localidades_zona ON localidades.localidades(zona_id);
CREATE INDEX IF NOT EXISTS idx_localidades_estado ON localidades.localidades(estado);
CREATE INDEX IF NOT EXISTS idx_reservas_temporales_localidad ON localidades.reservas_temporales(localidad_id);
CREATE INDEX IF NOT EXISTS idx_reservas_temporales_usuario ON localidades.reservas_temporales(usuario_id);

-- Índices para compras
CREATE INDEX IF NOT EXISTS idx_compras_usuario ON compras.compras(usuario_id);
CREATE INDEX IF NOT EXISTS idx_compras_evento ON compras.compras(evento_id);
CREATE INDEX IF NOT EXISTS idx_compras_estado ON compras.compras(estado);
CREATE INDEX IF NOT EXISTS idx_compras_numero ON compras.compras(numero_compra);
CREATE INDEX IF NOT EXISTS idx_detalles_compra_compra ON compras.detalles_compra(compra_id);

-- Índices para notificaciones
CREATE INDEX IF NOT EXISTS idx_notificaciones_usuario ON notificaciones.notificaciones(usuario_id);
CREATE INDEX IF NOT EXISTS idx_notificaciones_tipo ON notificaciones.notificaciones(tipo_id);
CREATE INDEX IF NOT EXISTS idx_notificaciones_estado ON notificaciones.notificaciones(estado);
CREATE INDEX IF NOT EXISTS idx_notificaciones_fecha ON notificaciones.notificaciones(fecha_envio);

-- Índices para sync
CREATE INDEX IF NOT EXISTS idx_logs_sync_origen ON sync.logs_sincronizacion(servicio_origen);
CREATE INDEX IF NOT EXISTS idx_logs_sync_destino ON sync.logs_sincronizacion(servicio_destino);
CREATE INDEX IF NOT EXISTS idx_logs_sync_estado ON sync.logs_sincronizacion(estado);
CREATE INDEX IF NOT EXISTS idx_auditoria_tabla ON sync.auditoria_cambios(tabla);
CREATE INDEX IF NOT EXISTS idx_auditoria_usuario ON sync.auditoria_cambios(usuario_id);

-- =====================================================
-- FUNCIONES Y TRIGGERS
-- =====================================================

-- Función para actualizar updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Función para limpiar reservas temporales expiradas
CREATE OR REPLACE FUNCTION limpiar_reservas_temporales()
RETURNS void AS $$
BEGIN
    DELETE FROM localidades.reservas_temporales 
    WHERE expira_en < CURRENT_TIMESTAMP;
END;
$$ language 'plpgsql';

-- Función para actualizar capacidad disponible
CREATE OR REPLACE FUNCTION actualizar_capacidad_disponible()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE localidades.zonas_localidades 
        SET capacidad_disponible = capacidad_disponible - 1
        WHERE id = (SELECT zona_id FROM localidades.localidades WHERE id = NEW.localidad_id);
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE localidades.zonas_localidades 
        SET capacidad_disponible = capacidad_disponible + 1
        WHERE id = (SELECT zona_id FROM localidades.localidades WHERE id = OLD.localidad_id);
    END IF;
    RETURN COALESCE(NEW, OLD);
END;
$$ language 'plpgsql';

-- Aplicar triggers de updated_at
CREATE TRIGGER update_usuarios_updated_at BEFORE UPDATE ON auth.usuarios FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_eventos_updated_at BEFORE UPDATE ON eventos.eventos FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_zonas_localidades_updated_at BEFORE UPDATE ON localidades.zonas_localidades FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_localidades_updated_at BEFORE UPDATE ON localidades.localidades FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_compras_updated_at BEFORE UPDATE ON compras.compras FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_facturas_updated_at BEFORE UPDATE ON compras.facturas FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_configuracion_notificaciones_updated_at BEFORE UPDATE ON notificaciones.configuracion_notificaciones FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_logs_sincronizacion_updated_at BEFORE UPDATE ON sync.logs_sincronizacion FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Aplicar trigger para actualizar capacidad
CREATE TRIGGER update_capacidad_disponible AFTER INSERT OR DELETE ON compras.detalles_compra FOR EACH ROW EXECUTE FUNCTION actualizar_capacidad_disponible();

-- =====================================================
-- DATOS INICIALES
-- =====================================================

-- Insertar roles básicos
INSERT INTO auth.roles (nombre, descripcion, permisos) VALUES
('ADMIN', 'Administrador del sistema con acceso completo', '{"all": true}'),
('ORGANIZADOR', 'Organizador de eventos con permisos de gestión', '{"eventos": {"create": true, "read": true, "update": true, "delete": true}, "localidades": {"read": true, "update": true}}'),
('USUARIO', 'Usuario estándar con permisos básicos', '{"eventos": {"read": true}, "compras": {"create": true, "read": true}}'),
('MODERADOR', 'Moderador con permisos de revisión', '{"eventos": {"read": true, "update": true}, "usuarios": {"read": true}}')
ON CONFLICT (nombre) DO NOTHING;

-- Insertar tipos de localidad
INSERT INTO localidades.tipos_localidad (nombre, descripcion, color) VALUES
('VIP', 'Localidades premium con servicios especiales', '#FFD700'),
('PLATEA', 'Localidades principales con mejor vista', '#007bff'),
('GALERIA', 'Localidades elevadas con vista general', '#6c757d'),
('GENERAL', 'Localidades estándar', '#28a745'),
('DISCAPACITADOS', 'Localidades adaptadas para personas con discapacidad', '#17a2b8')
ON CONFLICT DO NOTHING;

-- Insertar categorías de eventos
INSERT INTO eventos.categorias_eventos (nombre, descripcion, icono, color) VALUES
('MUSICA', 'Conciertos, recitales y eventos musicales', '🎵', '#FF6B6B'),
('DEPORTES', 'Eventos deportivos y competencias', '⚽', '#4ECDC4'),
('TEATRO', 'Obras de teatro y presentaciones artísticas', '🎭', '#45B7D1'),
('CONFERENCIAS', 'Seminarios, talleres y eventos educativos', '🎓', '#96CEB4'),
('EXPOSICIONES', 'Ferias, muestras y exposiciones', '🎨', '#FFEAA7'),
('CORPORATIVOS', 'Eventos empresariales y corporativos', '🏢', '#DDA0DD'),
('RELIGIOSOS', 'Eventos religiosos y ceremonias', '⛪', '#98D8C8'),
('OTROS', 'Otros tipos de eventos', '🎪', '#F7DC6F')
ON CONFLICT (nombre) DO NOTHING;

-- Insertar métodos de pago
INSERT INTO compras.metodos_pago (nombre, descripcion, tipo, configuracion) VALUES
('TARJETA_CREDITO', 'Pago con tarjeta de crédito', 'TARJETA', '{"procesadores": ["visa", "mastercard", "american_express"]}'),
('TARJETA_DEBITO', 'Pago con tarjeta de débito', 'TARJETA', '{"procesadores": ["visa", "mastercard"]}'),
('TRANSFERENCIA_BANCARIA', 'Transferencia bancaria directa', 'TRANSFERENCIA', '{"bancos": ["Banco Pichincha", "Banco de Guayaquil", "Produbanco"]}'),
('EFECTIVO', 'Pago en efectivo en puntos autorizados', 'EFECTIVO', '{"puntos_venta": ["oficinas", "kioscos"]}'),
('PAYPAL', 'Pago a través de PayPal', 'BILLETERA_DIGITAL', '{"monedas": ["USD", "EUR"]}'),
('CRYPTO', 'Pago con criptomonedas', 'CRIPTOMONEDA', '{"monedas": ["BTC", "ETH", "USDT"]}')
ON CONFLICT (nombre) DO NOTHING;

-- Insertar tipos de notificación
INSERT INTO notificaciones.tipos_notificacion (nombre, descripcion, plantilla_asunto, plantilla_cuerpo, canales) VALUES
('COMPRA_EXITOSA', 'Notificación de compra exitosa', '¡Compra exitosa! - {evento_titulo}', 'Tu compra para {evento_titulo} ha sido procesada exitosamente. Número de compra: {numero_compra}', '{"SISTEMA", "EMAIL", "TELEGRAM"}'),
('RESERVA_TEMPORAL', 'Notificación de reserva temporal', 'Reserva temporal - {evento_titulo}', 'Has reservado temporalmente localidades para {evento_titulo}. Tienes 15 minutos para completar la compra.', '{"SISTEMA", "EMAIL"}'),
('EVENTO_PROXIMO', 'Recordatorio de evento próximo', 'Recordatorio: {evento_titulo} en {tiempo_restante}', 'Tu evento {evento_titulo} comenzará en {tiempo_restante}. ¡No olvides asistir!', '{"SISTEMA", "EMAIL", "SMS"}'),
('CAMBIO_EVENTO', 'Notificación de cambio en evento', 'Cambio en evento - {evento_titulo}', 'Se han realizado cambios en el evento {evento_titulo}. Revisa los detalles actualizados.', '{"SISTEMA", "EMAIL"}'),
('CANCELACION_EVENTO', 'Notificación de cancelación de evento', 'Evento cancelado - {evento_titulo}', 'El evento {evento_titulo} ha sido cancelado. Se procesará el reembolso automáticamente.', '{"SISTEMA", "EMAIL", "SMS"}')
ON CONFLICT (nombre) DO NOTHING;

-- =====================================================
-- VISTAS ÚTILES
-- =====================================================

-- Vista de eventos con información completa
CREATE OR REPLACE VIEW eventos.vista_eventos_completa AS
SELECT 
    e.id,
    e.titulo,
    e.descripcion,
    e.fecha_inicio,
    e.fecha_fin,
    e.ubicacion,
    e.ciudad,
    e.estado,
    e.precio_minimo,
    e.precio_maximo,
    e.capacidad_maxima,
    e.capacidad_disponible,
    c.nombre as categoria,
    c.color as categoria_color,
    o.nombre_organizacion,
    o.verificado as organizador_verificado
FROM eventos.eventos e
JOIN eventos.categorias_eventos c ON e.categoria_id = c.id
JOIN eventos.organizadores o ON e.organizador_id = o.id
WHERE e.activo = true;

-- Vista de localidades disponibles por evento
CREATE OR REPLACE VIEW localidades.vista_localidades_disponibles AS
SELECT 
    l.id,
    l.numero_localidad,
    l.fila,
    l.asiento,
    l.estado,
    z.nombre as zona,
    z.precio,
    t.nombre as tipo_localidad,
    t.color as tipo_color,
    e.titulo as evento_titulo,
    e.fecha_inicio
FROM localidades.localidades l
JOIN localidades.zonas_localidades z ON l.zona_id = z.id
JOIN localidades.tipos_localidad t ON z.tipo_localidad_id = t.id
JOIN eventos.eventos e ON z.evento_id = e.id
WHERE l.estado = 'DISPONIBLE' AND l.activo = true AND e.activo = true;

-- Vista de compras con detalles
CREATE OR REPLACE VIEW compras.vista_compras_completa AS
SELECT 
    c.id,
    c.numero_compra,
    c.total,
    c.estado,
    c.fecha_compra,
    u.nombre || ' ' || u.apellido as cliente,
    u.email as cliente_email,
    e.titulo as evento_titulo,
    e.fecha_inicio,
    mp.nombre as metodo_pago
FROM compras.compras c
JOIN auth.usuarios u ON c.usuario_id = u.id
JOIN eventos.eventos e ON c.evento_id = e.id
JOIN compras.metodos_pago mp ON c.metodo_pago_id = mp.id;

-- =====================================================
-- PERMISOS Y SEGURIDAD
-- =====================================================

-- Crear usuario de aplicación para conexiones
CREATE USER IF NOT EXISTS encuentro_app WITH PASSWORD 'encuentro_app_password';

-- Otorgar permisos por esquema
GRANT USAGE ON SCHEMA auth TO encuentro_app;
GRANT USAGE ON SCHEMA eventos TO encuentro_app;
GRANT USAGE ON SCHEMA localidades TO encuentro_app;
GRANT USAGE ON SCHEMA compras TO encuentro_app;
GRANT USAGE ON SCHEMA notificaciones TO encuentro_app;
GRANT USAGE ON SCHEMA sync TO encuentro_app;

-- Otorgar permisos de lectura/escritura
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA auth TO encuentro_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA eventos TO encuentro_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA localidades TO encuentro_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA compras TO encuentro_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA notificaciones TO encuentro_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA sync TO encuentro_app;

-- Otorgar permisos en secuencias
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA auth TO encuentro_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA eventos TO encuentro_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA localidades TO encuentro_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA compras TO encuentro_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA notificaciones TO encuentro_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA sync TO encuentro_app;

-- Otorgar permisos en vistas
GRANT SELECT ON ALL TABLES IN SCHEMA eventos TO encuentro_app;
GRANT SELECT ON ALL TABLES IN SCHEMA localidades TO encuentro_app;
GRANT SELECT ON ALL TABLES IN SCHEMA compras TO encuentro_app;

-- =====================================================
-- FINALIZACIÓN
-- =====================================================

-- Configurar search_path por defecto
SET search_path TO public;

-- Mensaje de confirmación
DO $$
BEGIN
    RAISE NOTICE 'Esquema de base de datos "Plataforma Encuentro" creado exitosamente!';
    RAISE NOTICE 'Esquemas creados: auth, eventos, localidades, compras, notificaciones, sync';
    RAISE NOTICE 'Datos iniciales insertados: roles, tipos_localidad, categorias_eventos, metodos_pago, tipos_notificacion';
    RAISE NOTICE 'Índices, triggers y vistas creados para optimización';
    RAISE NOTICE 'Usuario encuentro_app creado con permisos completos';
END $$;
