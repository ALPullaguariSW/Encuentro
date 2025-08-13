"""
Servicio de autenticación para el microservicio.
"""

import asyncio
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_jwt_config, get_security_config, get_verification_config
from ..models import (
    AuditLog,
    CodigoVerificacion,
    LoginAttempt,
    PasswordHistory,
    Role,
    Sesion,
    Usuario,
    UsuarioRole,
)
from ..schemas import (
    LoginRequest,
    UsuarioCreate,
    UsuarioUpdate,
    VerificacionCodigoRequest,
)

# Configuración de seguridad
security_config = get_security_config()
jwt_config = get_jwt_config()
verification_config = get_verification_config()

# Contexto de encriptación de contraseñas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Servicio principal de autenticación."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # =====================================================
    # MÉTODOS DE CONTRASEÑA
    # =====================================================

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verifica si una contraseña coincide con su hash.
        
        Args:
            plain_password: Contraseña en texto plano
            hashed_password: Hash de la contraseña
            
        Returns:
            bool: True si la contraseña coincide
        """
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """
        Genera el hash de una contraseña.
        
        Args:
            password: Contraseña en texto plano
            
        Returns:
            str: Hash de la contraseña
        """
        return pwd_context.hash(password)

    def validate_password_strength(self, password: str) -> Tuple[bool, str]:
        """
        Valida la fortaleza de una contraseña.
        
        Args:
            password: Contraseña a validar
            
        Returns:
            Tuple[bool, str]: (es_valida, mensaje_error)
        """
        if len(password) < security_config["password_min_length"]:
            return False, f"La contraseña debe tener al menos {security_config['password_min_length']} caracteres"
        
        if not any(c.isupper() for c in password):
            return False, "La contraseña debe contener al menos una mayúscula"
        
        if not any(c.islower() for c in password):
            return False, "La contraseña debe contener al menos una minúscula"
        
        if not any(c.isdigit() for c in password):
            return False, "La contraseña debe contener al menos un número"
        
        return True, ""

    # =====================================================
    # MÉTODOS DE JWT
    # =====================================================

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        Crea un token de acceso JWT.
        
        Args:
            data: Datos a incluir en el token
            expires_delta: Tiempo de expiración personalizado
            
        Returns:
            str: Token JWT
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(
                minutes=jwt_config["access_token_expire_minutes"]
            )
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode, 
            jwt_config["secret_key"], 
            algorithm=jwt_config["algorithm"]
        )
        return encoded_jwt

    def create_refresh_token(self, data: dict) -> str:
        """
        Crea un token de refresco JWT.
        
        Args:
            data: Datos a incluir en el token
            
        Returns:
            str: Token de refresco JWT
        """
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(
            days=jwt_config["refresh_token_expire_days"]
        )
        
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(
            to_encode, 
            jwt_config["secret_key"], 
            algorithm=jwt_config["algorithm"]
        )
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[dict]:
        """
        Verifica y decodifica un token JWT.
        
        Args:
            token: Token JWT a verificar
            
        Returns:
            Optional[dict]: Datos del token si es válido, None en caso contrario
        """
        try:
            payload = jwt.decode(
                token, 
                jwt_config["secret_key"], 
                algorithms=[jwt_config["algorithm"]]
            )
            return payload
        except JWTError:
            return None

    # =====================================================
    # MÉTODOS DE USUARIO
    # =====================================================

    async def create_user(self, user_data: UsuarioCreate) -> Usuario:
        """
        Crea un nuevo usuario.
        
        Args:
            user_data: Datos del usuario a crear
            
        Returns:
            Usuario: Usuario creado
            
        Raises:
            ValueError: Si el email ya existe o la contraseña es débil
        """
        # Verificar si el email ya existe
        existing_user = await self.get_user_by_email(user_data.email)
        if existing_user:
            raise ValueError("El email ya está registrado")
        
        # Validar fortaleza de la contraseña
        is_valid, error_message = self.validate_password_strength(user_data.password)
        if not is_valid:
            raise ValueError(error_message)
        
        # Crear hash de la contraseña
        hashed_password = self.get_password_hash(user_data.password)
        
        # Crear usuario
        db_user = Usuario(
            email=user_data.email,
            password_hash=hashed_password,
            nombre=user_data.nombre,
            apellido=user_data.apellido,
            telefono=user_data.telefono,
            fecha_nacimiento=user_data.fecha_nacimiento,
            genero=user_data.genero,
            documento_identidad=user_data.documento_identidad,
            tipo_documento=user_data.tipo_documento,
            direccion=user_data.direccion,
            ciudad=user_data.ciudad,
            pais=user_data.pais,
            codigo_postal=user_data.codigo_postal,
        )
        
        self.db.add(db_user)
        await self.db.commit()
        await self.db.refresh(db_user)
        
        # Asignar rol de usuario por defecto
        await self.assign_default_role(db_user.id)
        
        # Registrar en auditoría
        await self.log_audit_action(
            usuario_id=db_user.id,
            accion="REGISTRO_USUARIO",
            resultado="EXITOSO",
            detalles={"email": user_data.email}
        )
        
        return db_user

    async def get_user_by_email(self, email: str) -> Optional[Usuario]:
        """
        Obtiene un usuario por su email.
        
        Args:
            email: Email del usuario
            
        Returns:
            Optional[Usuario]: Usuario si existe, None en caso contrario
        """
        result = await self.db.execute(
            select(Usuario).where(Usuario.email == email)
        )
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> Optional[Usuario]:
        """
        Obtiene un usuario por su ID.
        
        Args:
            user_id: ID del usuario
            
        Returns:
            Optional[Usuario]: Usuario si existe, None en caso contrario
        """
        result = await self.db.execute(
            select(Usuario).where(Usuario.id == user_id)
        )
        return result.scalar_one_or_none()

    async def update_user(self, user_id: int, user_data: UsuarioUpdate) -> Optional[Usuario]:
        """
        Actualiza un usuario existente.
        
        Args:
            user_id: ID del usuario a actualizar
            user_data: Datos a actualizar
            
        Returns:
            Optional[Usuario]: Usuario actualizado, None si no existe
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Actualizar campos
        update_data = user_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        
        user.updated_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(user)
        
        # Registrar en auditoría
        await self.log_audit_action(
            usuario_id=user_id,
            accion="ACTUALIZAR_USUARIO",
            resultado="EXITOSO",
            detalles=update_data
        )
        
        return user

    async def delete_user(self, user_id: int) -> bool:
        """
        Elimina un usuario (desactiva).
        
        Args:
            user_id: ID del usuario a eliminar
            
        Returns:
            bool: True si se eliminó exitosamente
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        # Desactivar usuario
        user.activo = False
        user.updated_at = datetime.now(timezone.utc)
        
        # Cerrar todas las sesiones activas
        await self.close_user_sessions(user_id)
        
        await self.db.commit()
        
        # Registrar en auditoría
        await self.log_audit_action(
            usuario_id=user_id,
            accion="ELIMINAR_USUARIO",
            resultado="EXITOSO",
            detalles={"email": user.email}
        )
        
        return True

    # =====================================================
    # MÉTODOS DE AUTENTICACIÓN
    # =====================================================

    async def authenticate_user(self, login_data: LoginRequest, ip_address: str, user_agent: str) -> Optional[Usuario]:
        """
        Autentica un usuario.
        
        Args:
            login_data: Datos de login
            ip_address: Dirección IP del cliente
            user_agent: User agent del cliente
            
        Returns:
            Optional[Usuario]: Usuario autenticado, None si falla
        """
        # Verificar si la cuenta está bloqueada
        if await self.is_account_locked(login_data.email, ip_address):
            await self.log_login_attempt(
                login_data.email, ip_address, user_agent, False, "CUENTA_BLOQUEADA"
            )
            raise ValueError("Cuenta temporalmente bloqueada por múltiples intentos fallidos")
        
        # Buscar usuario
        user = await self.get_user_by_email(login_data.email)
        if not user:
            await self.log_login_attempt(
                login_data.email, ip_address, user_agent, False, "USUARIO_NO_EXISTE"
            )
            return None
        
        # Verificar si el usuario está activo
        if not user.activo:
            await self.log_login_attempt(
                login_data.email, ip_address, user_agent, False, "CUENTA_DESACTIVADA"
            )
            raise ValueError("Cuenta desactivada")
        
        # Verificar contraseña
        if not self.verify_password(login_data.password, user.password_hash):
            await self.log_login_attempt(
                login_data.email, ip_address, user_agent, False, "CREDENCIALES_INVALIDAS"
            )
            return None
        
        # Login exitoso
        await self.log_login_attempt(
            login_data.email, ip_address, user_agent, True, "EXITOSO"
        )
        
        # Actualizar último acceso
        user.ultimo_acceso = datetime.now(timezone.utc)
        await self.db.commit()
        
        return user

    async def create_user_session(
        self, 
        user_id: int, 
        ip_address: str, 
        user_agent: str,
        remember_me: bool = False
    ) -> Tuple[str, str]:
        """
        Crea una nueva sesión para un usuario.
        
        Args:
            user_id: ID del usuario
            ip_address: Dirección IP del cliente
            user_agent: User agent del cliente
            remember_me: Si debe recordar la sesión
            
        Returns:
            Tuple[str, str]: (access_token, refresh_token)
        """
        # Generar tokens
        access_token = self.create_access_token(data={"sub": str(user_id)})
        refresh_token = self.create_refresh_token(data={"sub": str(user_id)})
        
        # Calcular tiempo de expiración
        if remember_me:
            expires_in = datetime.now(timezone.utc) + timedelta(days=30)
        else:
            expires_in = datetime.now(timezone.utc) + timedelta(
                minutes=jwt_config["access_token_expire_minutes"]
            )
        
        # Crear sesión en base de datos
        session = Sesion(
            usuario_id=user_id,
            token_hash=self.hash_token(refresh_token),
            ip_address=ip_address,
            user_agent=user_agent,
            expira_en=expires_in,
        )
        
        self.db.add(session)
        await self.db.commit()
        
        return access_token, refresh_token

    async def refresh_user_session(self, refresh_token: str) -> Optional[str]:
        """
        Refresca la sesión de un usuario.
        
        Args:
            refresh_token: Token de refresco
            
        Returns:
            Optional[str]: Nuevo access token, None si falla
        """
        # Verificar token
        payload = self.verify_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            return None
        
        user_id = int(payload.get("sub"))
        
        # Verificar si la sesión existe y está activa
        session = await self.get_session_by_token(refresh_token)
        if not session or not session.activa or session.expirada:
            return None
        
        # Generar nuevo access token
        new_access_token = self.create_access_token(data={"sub": str(user_id)})
        
        return new_access_token

    async def logout_user(self, refresh_token: str) -> bool:
        """
        Cierra la sesión de un usuario.
        
        Args:
            refresh_token: Token de refresco
            
        Returns:
            bool: True si se cerró exitosamente
        """
        # Verificar token
        payload = self.verify_token(refresh_token)
        if not payload:
            return False
        
        user_id = int(payload.get("sub"))
        
        # Buscar y desactivar sesión
        session = await self.get_session_by_token(refresh_token)
        if session:
            session.activa = False
            await self.db.commit()
        
        # Registrar en auditoría
        await self.log_audit_action(
            usuario_id=user_id,
            accion="LOGOUT",
            resultado="EXITOSO"
        )
        
        return True

    # =====================================================
    # MÉTODOS DE VERIFICACIÓN
    # =====================================================

    async def create_verification_code(
        self, 
        user_id: int, 
        tipo: str,
        email: str = None,
        telefono: str = None
    ) -> str:
        """
        Crea un código de verificación.
        
        Args:
            user_id: ID del usuario
            tipo: Tipo de verificación (EMAIL, TELEFONO, RESET_PASSWORD)
            email: Email para verificación
            telefono: Teléfono para verificación
            
        Returns:
            str: Código de verificación generado
        """
        # Generar código aleatorio
        code = secrets.token_urlsafe(6)[:6].upper()
        
        # Calcular tiempo de expiración
        expires_in = datetime.now(timezone.utc) + timedelta(
            minutes=verification_config["code_expire_minutes"]
        )
        
        # Crear código de verificación
        verification_code = CodigoVerificacion(
            usuario_id=user_id,
            codigo=code,
            tipo=tipo,
            expira_en=expires_in,
        )
        
        self.db.add(verification_code)
        await self.db.commit()
        
        return code

    async def verify_code(
        self, 
        verification_data: VerificacionCodigoRequest
    ) -> bool:
        """
        Verifica un código de verificación.
        
        Args:
            verification_data: Datos de verificación
            
        Returns:
            bool: True si el código es válido
        """
        # Buscar usuario
        user = await self.get_user_by_email(verification_data.email)
        if not user:
            return False
        
        # Buscar código de verificación
        result = await self.db.execute(
            select(CodigoVerificacion).where(
                and_(
                    CodigoVerificacion.usuario_id == user.id,
                    CodigoVerificacion.codigo == verification_data.codigo,
                    CodigoVerificacion.tipo == verification_data.tipo,
                    CodigoVerificacion.usado == False,
                    CodigoVerificacion.expira_en > datetime.now(timezone.utc)
                )
            )
        )
        
        verification_code = result.scalar_one_or_none()
        if not verification_code:
            return False
        
        # Marcar código como usado
        verification_code.usado = True
        await self.db.commit()
        
        # Actualizar estado de verificación del usuario
        if verification_data.tipo == "EMAIL":
            user.email_verificado = True
        elif verification_data.tipo == "TELEFONO":
            user.telefono_verificado = True
        
        user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        
        return True

    # =====================================================
    # MÉTODOS DE ROLES
    # =====================================================

    async def assign_default_role(self, user_id: int) -> bool:
        """
        Asigna el rol por defecto a un usuario.
        
        Args:
            user_id: ID del usuario
            
        Returns:
            bool: True si se asignó exitosamente
        """
        # Buscar rol de usuario
        result = await self.db.execute(
            select(Role).where(Role.nombre == "USUARIO")
        )
        default_role = result.scalar_one_or_none()
        
        if not default_role:
            return False
        
        # Asignar rol
        user_role = UsuarioRole(
            usuario_id=user_id,
            rol_id=default_role.id,
        )
        
        self.db.add(user_role)
        await self.db.commit()
        
        return True

    async def get_user_roles(self, user_id: int) -> list[Role]:
        """
        Obtiene los roles de un usuario.
        
        Args:
            user_id: ID del usuario
            
        Returns:
            list[Role]: Lista de roles del usuario
        """
        result = await self.db.execute(
            select(Role)
            .join(UsuarioRole, Role.id == UsuarioRole.rol_id)
            .where(
                and_(
                    UsuarioRole.usuario_id == user_id,
                    UsuarioRole.activo == True,
                    Role.activo == True
                )
            )
        )
        
        return result.scalars().all()

    # =====================================================
    # MÉTODOS DE SEGURIDAD
    # =====================================================

    async def is_account_locked(self, email: str, ip_address: str) -> bool:
        """
        Verifica si una cuenta está bloqueada.
        
        Args:
            email: Email del usuario
            ip_address: Dirección IP del cliente
            
        Returns:
            bool: True si la cuenta está bloqueada
        """
        # Contar intentos fallidos recientes
        lockout_time = datetime.now(timezone.utc) - timedelta(
            minutes=security_config["lockout_duration_minutes"]
        )
        
        result = await self.db.execute(
            select(LoginAttempt).where(
                and_(
                    LoginAttempt.email == email,
                    LoginAttempt.ip_address == ip_address,
                    LoginAttempt.exito == False,
                    LoginAttempt.created_at > lockout_time
                )
            )
        )
        
        failed_attempts = result.scalars().all()
        return len(failed_attempts) >= security_config["max_login_attempts"]

    async def log_login_attempt(
        self, 
        email: str, 
        ip_address: str, 
        user_agent: str, 
        exito: bool, 
        motivo_fallo: str = None
    ) -> None:
        """
        Registra un intento de login.
        
        Args:
            email: Email del usuario
            ip_address: Dirección IP del cliente
            user_agent: User agent del cliente
            exito: Si el login fue exitoso
            motivo_fallo: Motivo del fallo si no fue exitoso
        """
        login_attempt = LoginAttempt(
            email=email,
            ip_address=ip_address,
            user_agent=user_agent,
            exito=exito,
            motivo_fallo=motivo_fallo if not exito else None,
        )
        
        self.db.add(login_attempt)
        await self.db.commit()

    async def log_audit_action(
        self, 
        usuario_id: int, 
        accion: str, 
        resultado: str, 
        detalles: dict = None,
        ip_address: str = None,
        user_agent: str = None
    ) -> None:
        """
        Registra una acción en el log de auditoría.
        
        Args:
            usuario_id: ID del usuario
            accion: Acción realizada
            resultado: Resultado de la acción
            detalles: Detalles adicionales
            ip_address: Dirección IP del cliente
            user_agent: User agent del cliente
        """
        audit_log = AuditLog(
            usuario_id=usuario_id,
            accion=accion,
            resultado=resultado,
            detalles=detalles or {},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        self.db.add(audit_log)
        await self.db.commit()

    # =====================================================
    # MÉTODOS AUXILIARES
    # =====================================================

    def hash_token(self, token: str) -> str:
        """
        Genera un hash de un token.
        
        Args:
            token: Token a hashear
            
        Returns:
            str: Hash del token
        """
        return hashlib.sha256(token.encode()).hexdigest()

    async def get_session_by_token(self, token: str) -> Optional[Sesion]:
        """
        Obtiene una sesión por su token.
        
        Args:
            token: Token de la sesión
            
        Returns:
            Optional[Sesion]: Sesión si existe, None en caso contrario
        """
        token_hash = self.hash_token(token)
        result = await self.db.execute(
            select(Sesion).where(Sesion.token_hash == token_hash)
        )
        return result.scalar_one_or_none()

    async def close_user_sessions(self, user_id: int) -> None:
        """
        Cierra todas las sesiones de un usuario.
        
        Args:
            user_id: ID del usuario
        """
        await self.db.execute(
            update(Sesion)
            .where(Sesion.usuario_id == user_id)
            .values(activa=False)
        )
        await self.db.commit()

    async def cleanup_expired_sessions(self) -> int:
        """
        Limpia las sesiones expiradas.
        
        Returns:
            int: Número de sesiones eliminadas
        """
        result = await self.db.execute(
            select(Sesion).where(
                and_(
                    Sesion.expira_en < datetime.now(timezone.utc),
                    Sesion.activa == True
                )
            )
        )
        
        expired_sessions = result.scalars().all()
        count = len(expired_sessions)
        
        for session in expired_sessions:
            session.activa = False
        
        await self.db.commit()
        return count

    async def cleanup_expired_codes(self) -> int:
        """
        Limpia los códigos de verificación expirados.
        
        Returns:
            int: Número de códigos eliminados
        """
        result = await self.db.execute(
            select(CodigoVerificacion).where(
                CodigoVerificacion.expira_en < datetime.now(timezone.utc)
            )
        )
        
        expired_codes = result.scalars().all()
        count = len(expired_codes)
        
        for code in expired_codes:
            await self.db.delete(code)
        
        await self.db.commit()
        return count
