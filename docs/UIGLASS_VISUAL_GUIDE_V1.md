# UIGlass Visual Guide v1

**Proyecto:** eShokFix  
**Rama de referencia:** `c3-evidencia`  
**Checkpoint visual:** `1ea4619`  
**Estado:** guía oficial del lenguaje visual UIGlass v1

---

## 1. Propósito

UIGlass es el lenguaje visual oficial de eShokFix. Define cómo deben verse los controles, superficies, navegación, iconografía, estados, iluminación, profundidad y microinteracciones.

Esta guía es una regla de diseño permanente, no una sugerencia.

Antes de crear o modificar cualquier componente UIGlass se debe revisar esta guía y comparar el resultado contra los primeros componentes Glass aprobados.

---

## 2. Regla maestra de continuidad

**SIEMPRE comprobar los primeros Glass aprobados antes de crear o modificar cualquier componente UIGlass.**

Las referencias principales son:

- `glass_button.py`
- `glass_card.py`
- `glass_nav_item.py`
- `glass_header.py` / `SettingsButton`

No se debe inventar una estética nueva para un componente aislado si ya existe un patrón aprobado.

La nueva pieza debe parecer parte del mismo sistema: misma luz, profundidad, reflexión, proporciones, suavidad y comportamiento físico.

---

## 3. Identidad visual

### Base

- Blanco dominante.
- Lila y púrpura como identidad de eShokFix.
- Superficies translúcidas.
- Bordes finos.
- Reflejos superiores suaves.
- Profundidad ligera.
- Geometría redondeada.
- Apariencia moderna, limpia, sofisticada y amigable.

### Evitar

- Negro como color principal de controles.
- Sombras fuertes.
- Glow exagerado.
- Gradientes saturados sin propósito.
- Neón agresivo.
- Skeuomorfismo pesado.
- Iconos genéricos que parezcan pertenecer a otra aplicación.
- Animaciones llamativas sin función visual clara.

---

## 4. Superficie Glass

Toda superficie UIGlass debe mantener una combinación coherente de:

1. translucidez
2. gradiente vertical suave
3. reflexión superior
4. borde fino
5. borde interno sutil cuando corresponda
6. iluminación localizada mediante hover cuando el control lo requiera
7. profundidad física mínima

La profundidad debe sentirse, no anunciarse.

---

## 5. Interacción

La interacción debe ser suave y física.

Patrones aprobados:

- Hover generalmente entre 150 y 220 ms.
- Press generalmente entre 110 y 120 ms.
- Easing preferido: `OutCubic` para entradas y respuestas cortas.
- Iluminación interna breve al click.
- Pequeño lift al hover.
- Pequeño sink al presionar.
- Iluminación que puede seguir al puntero cuando el componente lo justifica.

Nunca usar animación solamente para llamar la atención.

---

# 6. Iconografía UIGlass v1

## Regla principal

Los iconos de interfaz deben ser **vectoriales, propios, simples y coherentes entre sí** cuando representen controles del sistema.

No se debe crear un componente genérico `GlassIcon` para contenerlos. Cada icono debe pertenecer al control o componente que le da significado.

### Características

- Geometría limpia.
- Trazos y masas visuales consistentes.
- Escala compacta.
- Sin detalles innecesarios.
- Sin sombras negras.
- Sin 3D.
- Sin apariencia de librería externa.
- Color dentro de la familia lila/púrpura de eShokFix.

### Tamaño de referencia

Para controles de aproximadamente 40 px:

- área útil aproximada: 18 a 22 px
- nunca llenar visualmente todo el control
- mantener respiración alrededor del icono

### Color de referencia

Familia principal:

- `#A474DB`
- `#8B58C7`
- `#7042A8`
- `#633FA0`

El blanco puede utilizarse para contraste sobre superficies activas cuando sea necesario.

---

# 7. Iconos aprobados y congelados

## ⚙ Settings

`SettingsButton` utiliza un engrane vectorial propio.

Características aprobadas:

- 40 × 40 px
- fondo transparente del control
- engrane vectorial propio
- hover con rotación suave
- click con rotación adicional
- iluminación muy sutil
- color púrpura

**No rediseñar.**

## 🔔 Notifications

`GlassNotificationButton` utiliza una campana vectorial propia integrada en Glass.

Características aprobadas:

- 40 × 40 px
- superficie Glass
- reflexión
- borde fino
- iluminación siguiendo el puntero
- respiración continua cuando existen notificaciones
- transición lila/púrpura
- contador integrado

**No rediseñar.**

## 👤 Session

`GlassSessionButton` utiliza un icono vectorial propio de usuario.

Características aprobadas:

- cabeza y hombros geométricos
- centrado
- Glass integrado
- hover suave
- respuesta física mínima
- iluminación localizada
- click illumination

**No rediseñar.**

## 🟣 Emme

Emme no utiliza un icono convencional.

Su identidad es un núcleo visual propio con:

- halo
- burbuja Glass
- núcleo central púrpura
- estados animados
- waveform cuando corresponde

Emme debe conservar personalidad propia y no convertirse en un icono convencional del sistema.

**No rediseñar.**

## › Breadcrumb

El símbolo `›` se considera un separador jerárquico, no un icono de acción.

Debe mantenerse discreto, pequeño y dentro de la gama lila.

**No convertirlo en un icono decorativo.**

---

# 8. Navegación principal

La navegación principal utiliza islas independientes.

Distribución oficial:

`Logo → Inicio → Clientes → Servicios → Caja → Emme/Search → espacio flexible → Notificaciones → Settings → Sesión`

Reglas:

- `Inicio` puede tener icono.
- `Clientes`, `Servicios` y `Caja` permanecen tipográficos.
- No convertir toda la navegación en una barra de iconos.
- No volver a una cápsula continua.
- Cada isla mantiene su propio Glass.

### Inicio

El símbolo tipográfico `⌂` utilizado provisionalmente queda **fuera del estándar UIGlass v1**.

Debe sustituirse por un icono de casa vectorial propio, simple y coherente con Settings, Notifications y Session.

La casa debe integrarse en `GlassNavItem` sin crear un sistema genérico de iconos.

---

# 9. Tipografía

Referencia general:

- Segoe UI.
- Texto limpio y legible.
- Pesos medios/semi-bold para acciones importantes.
- Evitar tipografías decorativas.

La iconografía no debe competir con la tipografía.

---

# 10. Reglas de composición

- El espacio en blanco es parte del diseño.
- Los controles no deben amontonarse.
- Las islas deben conservar separación visual.
- La navegación debe sentirse ligera.
- Los controles de 40-42 px forman la escala base de interacción.
- Los componentes especiales pueden romper esta escala únicamente cuando exista una razón visual o funcional.

---

# 11. Animación UIGlass v1

La animación debe sentirse **viva pero contenida**. Su función es comunicar interacción, estado o profundidad, nunca competir con el contenido.

### Regla maestra

**La animación debe comunicar estado o interacción. Si no aporta información visual, no debe existir.**

### Física base aprobada

- Hover: **150–180 ms**, preferentemente `OutCubic`.
- Press: **110–120 ms**, preferentemente `OutCubic`.
- Glow/iluminación de click: aproximadamente **230–240 ms**, `OutCubic`.
- Cambios de estado/selección: aproximadamente **180 ms**, `OutCubic`.
- Hover puede incluir un lift físico mínimo.
- Press puede incluir un sink o microcompresión.
- La iluminación puede seguir al puntero cuando el componente lo justifique.
- El click debe sentirse mediante iluminación y microcompresión, no mediante desplazamientos exagerados.

No se deben normalizar todos los componentes a un único tiempo exacto. Los rangos anteriores forman una familia coherente y permiten pequeñas diferencias según la función del control.

### Animaciones especiales aprobadas

Estas animaciones son excepciones deliberadas y quedan congeladas como parte del lenguaje UIGlass:

- **GlassList:** reflexión de selección de una sola pasada, **720 ms `InOutCubic`**. Es un feedback especial de selección, no un timing global.
- **GlassNotificationButton:** respiración continua de **1250 ms `InOutSine`**, únicamente mientras existen notificaciones sin leer.
- **GlassToast:** pulso continuo de **520 ms `InOutSine`** únicamente mientras el toast permanece visible.
- **SettingsButton:** rotación semántica del engrane. Hover de **260 ms `OutCubic`**, rotación aproximada de **+42°**; click con rotación adicional de **+360° en 560 ms `OutCubic`**. La rotación es una excepción porque comunica directamente la función de configuración.

### Contención

La personalidad de las animaciones de eShokFix es **CONTENCIÓN**:

- nada debe sentirse nervioso
- nada debe saltar sin motivo
- nada debe girar únicamente para llamar la atención
- los iconos no deben recibir animaciones independientes agresivas salvo las excepciones aprobadas
- la mayoría de los controles deben expresar la interacción mediante la superficie Glass, la luz y la física mínima

### Elementos que no requieren animación

No agregar animaciones por defecto a:

- Breadcrumbs
- Section headers
- etiquetas estáticas
- texto estático
- Cards puramente informativas
- elementos cuya función no cambia visualmente con la interacción

### Estado de la auditoría

La auditoría de animaciones de UIGlass v1 concluye que **el sistema actual es coherente y no requiere una reescritura general**.

Los componentes ya aprobados deben conservar sus animaciones actuales. Las reglas de esta sección sirven como estándar para nuevos componentes y como criterio de auditoría, no como motivo para rediseñar controles congelados.

---

# 12. Auditoría obligatoria para nuevos componentes

Antes de aprobar un nuevo componente UIGlass comprobar:

- ¿Usa la misma familia de superficies?
- ¿Tiene la misma calidad de reflexión?
- ¿El borde pertenece al mismo lenguaje?
- ¿La profundidad es contenida?
- ¿El hover sigue la física existente?
- ¿La animación tiene propósito?
- ¿La animación cae dentro de la familia temporal aprobada o tiene una justificación clara como excepción?
- ¿La escala coincide con los componentes aprobados?
- ¿La iconografía parece propia de eShokFix?
- ¿Evita sombras y glows excesivos?
- ¿Fue comparado contra `glass_button.py` y `glass_nav_item.py`?

Si alguna respuesta es no, el componente no está listo para congelarse.

---

# 13. Estado de congelación de UIGlass v1

Componentes visuales ya aprobados/congelados deben considerarse referencias, no oportunidades para rediseño accidental.

Una modificación posterior debe justificarse como:

1. corrección real
2. inconsistencia detectada por auditoría
3. requisito funcional que afecta directamente la presentación

No modificar componentes aprobados solamente por preferencia estética momentánea.

---

# 14. Principio final

**eShokFix no debe parecer una colección de controles bonitos. Debe parecer un solo sistema visual.**

Cada nueva pantalla, control o módulo debe poder reconocerse inmediatamente como parte del mismo UIGlass.
