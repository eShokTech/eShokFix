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

# 12. Escala Adaptativa UIGlass v1

Esta regla define cómo debe comportarse visualmente eShokFix cuando cambia la resolución disponible del monitor.

## 12.1 Pantalla completa permanente

- eShokFix permanece en formato de pantalla completa.
- No existe un modo ventana/compacto manual para resolver diferencias de resolución.
- No se requiere configuración manual de escala por parte del usuario.
- Cuando Windows cambia la resolución disponible, la interfaz debe adaptarse automáticamente.

**Principio:** cambia la distribución, no cambia la identidad visual.

## 12.2 Escala física estable

Los controles principales conservan una escala física razonable independientemente de la resolución:

- botones principales: aproximadamente 40–42 px de altura
- inputs: aproximadamente 42 px
- iconos principales: aproximadamente 18–22 px de área útil
- status pills: aproximadamente 30 px de altura
- radios, bordes y proporciones mantienen coherencia
- los tiempos de animación no escalan con la resolución

Una resolución mayor no debe convertir controles normales en controles gigantes.

## 12.3 Elementos adaptativos

La interfaz puede adaptar automáticamente:

- márgenes exteriores
- separación entre grupos
- gaps entre controles
- ancho de zonas
- distribución de columnas
- espacio libre
- ancho de cards
- ancho de tablas
- distribución de formularios
- densidad de información cuando el espacio sea limitado

## 12.4 Prioridad de adaptación

Cuando disminuye el espacio disponible, se reduce primero:

1. espacio vacío
2. separaciones grandes
3. anchos flexibles
4. columnas secundarias
5. información secundaria

Nunca se debe sacrificar primero:

- legibilidad
- navegación
- acciones principales
- estados
- identificación del expediente
- información financiera importante

## 12.5 Resoluciones de referencia

### 1366 × 768

Referencia de espacio compacto.

Debe conservar la navegación y las acciones principales, reduciendo principalmente gaps, márgenes, anchos flexibles y espacio secundario.

### 1920 × 1080

**Referencia principal de composición.**

Representa la distribución estándar del sistema.

### 2560 × 1440

Referencia de espacio amplio.

El espacio adicional debe convertirse principalmente en respiración, contenido y columnas más cómodas, no en controles exageradamente grandes.

### 3840 × 2160

Referencia ultraespaciosa.

Debe aprovechar el espacio mediante composición y contenido, manteniendo la escala física del UIGlass.

## 12.6 Navegación adaptable

La jerarquía superior debe conservarse:

`Logo → Inicio → Clientes → Servicios → Caja → Emme/Search → espacio flexible → Notificaciones → Settings → Sesión`

La resolución puede modificar márgenes, gaps y ancho disponible de SearchControl, pero no debe:

- deformar los botones
- convertir las islas en una barra continua
- mandar los controles a otra fila
- ocultar arbitrariamente acciones principales
- romper el orden visual

Las islas Glass permanecen visualmente independientes.

## 12.7 Cards, paneles y formularios

Cards y paneles deben trabajar con un esquema de **mínimo → flexible → máximo**.

No deben crecer indefinidamente ni quedar comprimidos de forma incómoda.

Los formularios deben priorizar, en este orden:

1. lectura
2. alineación
3. jerarquía
4. acciones

Cuando falte espacio, pueden pasar de varias columnas a una distribución más compacta, pero sin reducir la legibilidad a niveles incómodos.

## 12.8 Tablas y Expediente

Las tablas deben proteger siempre:

- legibilidad
- encabezados
- estados
- información crítica

El Expediente tiene prioridad alta por concentración de información. Deben protegerse especialmente:

- Cliente
- Equipo
- Folio
- Técnico
- Estado
- Finanzas
- Diagnóstico
- Evidencia
- Garantía

Cuando falte espacio, se reduce primero el aire antes que la información crítica.

## 12.9 Tipografía e iconografía

La tipografía no escala libremente con la resolución. Mantiene su jerarquía y legibilidad.

Los iconos mantienen prácticamente el mismo tamaño físico y no crecen proporcionalmente con la resolución.

Esto aplica especialmente a Settings, Notifications, Session, Home y Emme.

## 12.10 Animaciones

El cambio de resolución no modifica los tiempos de animación establecidos en la sección 11.

La interfaz puede cambiar de tamaño y distribución, pero la física temporal del UIGlass permanece estable.

## 12.11 Márgenes y límites

Los márgenes exteriores deben ser adaptativos y conservar una composición equilibrada.

Los elementos flexibles deben tener, cuando corresponda:

- mínimo
- preferido
- máximo

La interfaz debe conocer hasta dónde puede comprimirse y hasta dónde puede crecer sin destruir la composición.

## 12.12 Cambio de resolución en caliente

Si Windows cambia de resolución mientras eShokFix está ejecutándose, la interfaz debe recomponerse automáticamente sin requerir:

- reinicio
- cierre de sesión
- cambio de configuración
- activación manual de un modo responsive

## 12.13 Regla maestra de Escala Adaptativa

**El responsive de UIGlass adapta espacio y distribución, no rediseña los componentes.**

Los componentes congelados permanecen iguales. Lo que cambia es cómo se acomodan entre ellos.

UIGlass debe verse como el mismo programa en 1366×768, 1920×1080, 2560×1440 y 3840×2160. Debe cambiar la respiración de la interfaz, no su personalidad visual.

> **Nota de evolución:** esta sección corresponde al estado inicial de Stage 18. Se ampliará y precisará progresivamente durante 18.1, 18.2, 18.3, 18.4 y 18.5, sin borrar las reglas ya aprobadas.

---

# 13. Auditoría obligatoria para nuevos componentes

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
- ¿La adaptación de resolución cambia distribución y espacio, pero no la identidad del componente?
- ¿Respeta mínimos y máximos cuando el componente es flexible?

Si alguna respuesta es no, el componente no está listo para congelarse.

---

# 14. Estado de congelación de UIGlass v1

Componentes visuales ya aprobados/congelados deben considerarse referencias, no oportunidades para rediseño accidental.

Una modificación posterior debe justificarse como:

1. corrección real
2. inconsistencia detectada por auditoría
3. requisito funcional que afecta directamente la presentación

No modificar componentes aprobados solamente por preferencia estética momentánea.

---

# 15. Principio final

**eShokFix no debe parecer una colección de controles bonitos. Debe parecer un solo sistema visual.**

Cada nueva pantalla, control o módulo debe poder reconocerse inmediatamente como parte del mismo UIGlass.
