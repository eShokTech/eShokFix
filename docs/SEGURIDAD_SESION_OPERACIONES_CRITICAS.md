# Seguridad de sesión y operaciones críticas

## Comportamiento de sesión

- Cada arranque en frío sigue mostrando el diálogo de autenticación.
- Se puede recordar el identificador y nombre del último usuario para facilitar la selección.
- No se persisten contraseñas, tokens ni sesiones autenticadas.
- El estado autenticado vive únicamente en memoria y se invalida al cerrar la aplicación.

## Operaciones protegidas

La aplicación comparte un registro en memoria entre sus ventanas. Los flujos críticos se registran con un contexto de vida limitado; al terminar o fallar, la protección se libera automáticamente.

El cierre normal se rechaza mientras el registro tenga operaciones activas. Esto evita cerrar la aplicación durante impresión o exportación. Para cerrar la aplicación, primero debe terminarse o cerrarse la operación activa.

Los módulos de cámara, WhatsApp y actualización no están presentes en esta rama de escritorio, por lo que deberán registrar sus propios flujos al integrarse.

## Biometría del administrador

La autenticación biométrica automática no se habilita en este cambio. Esta rama no contiene un mecanismo de propietario independiente ni una integración biométrica nativa que devuelva una identidad verificable distinta del simple resultado «biometría aceptada».

No es seguro convertir cualquier huella inscrita en un perfil Windows compartido en acceso a una cuenta ADMIN. Antes de activar esa función se requiere:

1. Designar y verificar al propietario independientemente del rol ADMIN.
2. Vincular al propietario a una identidad Windows individual y comprobable.
3. Permitir que el propietario autorice el ADMIN concreto que podrá desbloquearse.
4. Rechazar el acceso si la cuenta Windows se comparte entre empleados, la identidad no coincide o el proveedor biométrico no está disponible.
5. Mantener cancelación y acceso por contraseña como alternativa.

El nombre del último usuario recordado no constituye autorización.
