# 🎉 Plataforma Encuentro - Frontend

Frontend moderno y responsive para la Plataforma Encuentro, construido con React y Tailwind CSS.

## 🚀 Características

- **Diseño Moderno**: Interfaz limpia y atractiva con Tailwind CSS
- **Responsive**: Optimizado para todos los dispositivos
- **Autenticación**: Sistema completo de login/registro
- **Navegación**: Routing con React Router
- **Componentes Reutilizables**: Arquitectura modular y escalable
- **Iconos**: Heroicons para una experiencia visual consistente
- **Estado Global**: Context API para manejo de autenticación

## 🛠️ Tecnologías Utilizadas

- **React 18**: Biblioteca de interfaz de usuario
- **Tailwind CSS 3**: Framework CSS utility-first
- **React Router DOM**: Enrutamiento de la aplicación
- **Axios**: Cliente HTTP para llamadas a la API
- **Heroicons**: Iconos SVG de alta calidad

## 📱 Páginas Implementadas

### 🏠 Página de Inicio
- Hero section atractivo
- Características principales de la plataforma
- Call-to-action para registro/login

### 🔐 Autenticación
- **Login**: Formulario de inicio de sesión con validaciones
- **Registro**: Formulario completo de registro de usuarios
- Integración con el microservicio de autenticación

### 📊 Dashboard
- Estadísticas del usuario
- Eventos recientes
- Acciones rápidas
- Tabla de eventos con acciones

### 🎯 Eventos
- Listado de eventos con filtros
- Búsqueda por texto y categorías
- Tarjetas de eventos con información completa
- Estado de carga y manejo de errores

### 👤 Perfil de Usuario
- Información personal editable
- Estadísticas del usuario
- Configuración de cuenta
- Zona de peligro para eliminación

## 🎨 Componentes Principales

### Navbar
- Navegación responsive
- Menú móvil
- Estado de autenticación
- Logo y branding

### AuthContext
- Manejo de estado de autenticación
- Funciones de login/registro/logout
- Persistencia de token
- Configuración de headers HTTP

## 🚀 Instalación y Uso

### Prerrequisitos
- Node.js 16+ 
- npm o yarn

### Instalación
```bash
# Clonar el repositorio
git clone <repository-url>
cd frontend-plataforma-encuentro

# Instalar dependencias
npm install

# Iniciar en modo desarrollo
npm start
```

### Scripts Disponibles
```bash
npm start          # Inicia el servidor de desarrollo
npm run build      # Construye la aplicación para producción
npm test           # Ejecuta las pruebas
npm run eject      # Expone la configuración de webpack
```

## 🔧 Configuración

### Variables de Entorno
El frontend se conecta a los siguientes microservicios:

- **API Gateway**: `http://localhost:8000`
- **ms-auth**: `http://localhost:8001` (Autenticación)
- **ms-sync**: `http://localhost:8006` (Sincronización)

### Tailwind CSS
- Configuración personalizada en `tailwind.config.js`
- Colores primarios y secundarios definidos
- Componentes CSS personalizados en `src/index.css`

## 📱 Responsive Design

La aplicación está optimizada para:
- **Mobile**: 320px - 768px
- **Tablet**: 768px - 1024px
- **Desktop**: 1024px+

## 🎯 Funcionalidades Clave

### Sistema de Autenticación
- Login con email/password
- Registro de nuevos usuarios
- Persistencia de sesión
- Protección de rutas

### Gestión de Eventos
- Listado con filtros
- Búsqueda en tiempo real
- Categorización
- Información detallada

### Perfil de Usuario
- Edición de información personal
- Estadísticas de actividad
- Configuración de preferencias
- Gestión de cuenta

## 🔒 Seguridad

- Validación de formularios
- Manejo seguro de tokens
- Headers de autorización automáticos
- Protección de rutas privadas

## 📊 Estado de la Aplicación

- **Context API** para estado global
- **useState** para estado local
- **useEffect** para efectos secundarios
- **useNavigate** para navegación programática

## 🎨 Paleta de Colores

### Colores Primarios
- `primary-50` a `primary-900`: Azules para elementos principales
- `secondary-50` a `secondary-900`: Grises para elementos secundarios

### Estados
- `green-*`: Éxito y confirmación
- `red-*`: Errores y peligro
- `yellow-*`: Advertencias y destacados
- `blue-*`: Información y enlaces

## 📁 Estructura del Proyecto

```
src/
├── components/          # Componentes reutilizables
│   └── Navbar.js      # Barra de navegación
├── contexts/           # Contextos de React
│   └── AuthContext.js # Contexto de autenticación
├── pages/              # Páginas de la aplicación
│   ├── Home.js        # Página de inicio
│   ├── Login.js       # Página de login
│   ├── Register.js    # Página de registro
│   ├── Dashboard.js   # Dashboard del usuario
│   ├── Events.js      # Listado de eventos
│   └── Profile.js     # Perfil del usuario
├── App.js             # Componente principal
├── index.js           # Punto de entrada
└── index.css          # Estilos globales y Tailwind
```

## 🚀 Despliegue

### Construcción para Producción
```bash
npm run build
```

### Servidor de Producción
```bash
# Instalar serve globalmente
npm install -g serve

# Servir la aplicación construida
serve -s build -l 3000
```

## 🔮 Próximas Funcionalidades

- [ ] Creación de eventos
- [ ] Sistema de reservas
- [ ] Notificaciones en tiempo real
- [ ] Chat entre usuarios
- [ ] Sistema de reseñas
- [ ] Integración con mapas
- [ ] PWA (Progressive Web App)

## 🤝 Contribución

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 📞 Contacto

- **Desarrollador**: [Tu Nombre]
- **Email**: [tu@email.com]
- **Proyecto**: [https://github.com/usuario/plataforma-encuentro]

---

⭐ **¡No olvides dar una estrella al proyecto si te gustó!**
