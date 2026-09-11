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

- **GlassList:** reflexión de selección de una sola pasada, **720 ms `InOutCubic`**.
- **GlassNotificationButton:** respiración continua de **1250 ms `InOutSine`**, únicamente mientras existen notificaciones sin leer.
- **GlassToast:** pulso continuo de **520 ms `InOutSine`** únicamente mientras el toast permanece visible.
- **SettingsButton:** hover de **260 ms `OutCubic`**, rotación aproximada de **+42°**; click con rotación adicional de **+360° en 560 ms `OutCubic`**.

### Contención

La personalidad de las animaciones de eShokFix es **CONTENCIÓN**:

- nada debe sentirse nervioso
- nada debe saltar sin motivo
- nada debe girar únicamente para llamar la atención
- los iconos no deben recibir animaciones independientes agresivas salvo las excepciones aprobadas
- la mayoría de los controles deben expresar la interacción mediante la superficie Glass, la luz y la física mínima

### Elementos que no requieren animación

No agregar animaciones por defecto a Breadcrumbs, Section headers, etiquetas estáticas, texto estático, Cards puramente informativas o elementos cuya función no cambia visualmente con la interacción.

### Estado de la auditoría

El sistema actual de animaciones es coherente y no requiere una reescritura general. Los componentes aprobados deben conservar sus animaciones actuales.

---

# 12. Escala Adaptativa UIGlass v1

Estas reglas se aplican **únicamente a la adaptación automática cuando cambia la resolución o el espacio disponible del monitor**. eShokFix continúa siendo una aplicación de pantalla completa permanente.

**Regla maestra:** la resolución cambia el espacio y la distribución. No cambia la identidad de eShokFix.

## 12.1 Escala física estable

Los controles mantienen una escala física razonable en todas las resoluciones:

- botones principales: aproximadamente 40–42 px de altura
- inputs: aproximadamente 42 px
- navegación: aproximadamente 38–42 px de altura
- Session / Notifications / Settings: 40 × 40 px
- iconos principales: aproximadamente 18–22 px de área útil
- status pills: aproximadamente 30 px de altura
- bordes: aproximadamente 1 px
- radios y proporciones coherentes
- tiempos de animación independientes de la resolución

Una resolución mayor no debe convertir los controles normales en controles gigantes.

Lo que sí puede crecer es el ancho de cards, formularios, áreas de trabajo, columnas, zonas de contenido y separación entre grupos.

## 12.2 Espaciado adaptativo

El espacio disponible es el principal mecanismo responsive.

Cuando hay poco espacio se reducen primero:

1. espacio vacío
2. separaciones grandes
3. anchos flexibles
4. separación entre grupos
5. información secundaria cuando sea estrictamente necesario

Cuando hay más espacio se aumenta la respiración visual y el área útil de contenido, sin inflar controles básicos.

Nunca se reduce primero la legibilidad, las acciones principales, los estados, la navegación ni la información financiera crítica.

## 12.3 Distribución horizontal

La jerarquía superior oficial es:

`LOGO | Inicio | Clientes | Servicios | Caja | Emme/Search | espacio flexible | Notificaciones | Settings | Sesión`

El espacio flexible absorbe las diferencias entre resoluciones.

La navegación no debe deformarse, envolverse en otra fila, convertirse en una barra continua ni ocultar arbitrariamente acciones principales.

**Zona izquierda:** marca y navegación.  
**Zona central:** Emme/Search.  
**Zona derecha:** notificaciones, configuración y sesión.

Las islas Glass permanecen visualmente independientes.

## 12.4 Contenido interno

Cards, paneles, formularios, tablas, listas, Expediente, Evidencia, Caja y futuros reportes utilizan la lógica:

**mínimo → flexible → máximo**

Las cards pueden crecer sin alterar su jerarquía interna.

Cuando varias columnas dejan de ser cómodas, la composición puede pasar de 3 → 2 → 1 columnas, preservando legibilidad y jerarquía.

### Expediente

Por su concentración de información, tiene prioridad alta. Deben protegerse especialmente:

- Cliente
- Equipo
- Folio
- Técnico
- Estado
- Finanzas
- Diagnóstico
- Evidencia
- Garantía

Cuando falta espacio se reduce primero el aire antes que la información crítica.

### Tablas

Deben proteger siempre legibilidad, encabezados, estados e información crítica.

## 12.5 Límites mínimos y máximos

Todo componente flexible debe entenderse conceptualmente como:

**MIN ← PREFERRED → MAX**

Flexible no significa infinito.

Ejemplo aprobado:

- `SearchControl`: mínimo aproximado **300 px**
- preferencia visual aproximada: **400 px**
- máximo aproximado: **520 px**

Los límites existen para evitar tanto el amontonamiento como el desperdicio excesivo de espacio.

## 12.6 Tipografía e iconografía

La tipografía mantiene su jerarquía y legibilidad. No escala libremente con la resolución.

Los iconos mantienen prácticamente el mismo tamaño físico y no crecen proporcionalmente con la resolución.

Esto aplica especialmente a Settings, Notifications, Session, Home y Emme.

La resolución modifica principalmente el espacio alrededor de estos elementos, no su identidad.

## 12.7 Animaciones

El cambio de resolución no modifica los tiempos establecidos en la sección 11.

La interfaz puede cambiar de tamaño y distribución, pero la física temporal del UIGlass permanece estable.

## 12.8 Resoluciones de referencia

### 1366 × 768

Referencia de espacio compacto. Debe conservar navegación y acciones principales reduciendo principalmente gaps, márgenes, anchos flexibles y espacio secundario.

### 1600 × 900

Referencia intermedia. Debe funcionar como transición natural entre el escenario compacto y la referencia principal, sin saltos visuales.

### 1920 × 1080

**Referencia principal de composición.** Representa la distribución estándar del sistema.

### 2560 × 1440

Referencia de espacio amplio. El espacio adicional se convierte principalmente en respiración, contenido y columnas más cómodas, no en controles exageradamente grandes.

### 3840 × 2160

Referencia ultraespaciosa. Debe aprovechar el espacio mediante composición y contenido, manteniendo la escala física del UIGlass.

## 12.9 Cambio de resolución en caliente

Si Windows cambia de resolución mientras eShokFix está ejecutándose, la interfaz debe recomponerse automáticamente sin requerir reinicio, cierre de sesión, configuración manual ni activación de un modo responsive.

## 12.10 Prueba multiresolución obligatoria

La validación de Stage 18 debe comprobar como mínimo:

1. **1366 × 768**
2. **1600 × 900**
3. **1920 × 1080**
4. **2560 × 1440**
5. **3840 × 2160**

También debe probarse el cambio dinámico sin reiniciar:

`1920 × 1080 → 1366 × 768 → 2560 × 1440 → 1920 × 1080`

La interfaz debe conservar identidad visual, jerarquía, navegación, legibilidad, proporciones físicas, separación de islas y comportamiento de controles.

### Regla final de Stage 18

**El responsive de UIGlass adapta espacio y distribución, no rediseña los componentes.**

El mismo UIGlass debe sentirse como el mismo producto en todas las resoluciones, no como cuatro versiones diferentes de la aplicación.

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
