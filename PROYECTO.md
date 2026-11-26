

# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



# **PRÁCTICA GRUPAL SEMANA 13** 

**Asignatura:** Desarrollo de Aplicaciones Web (IS093A) **Unidad II:** Desarrollo Web Fullstack **Tema:** Diseño de APIs RESTful con Django REST Framework **Fecha:** 26.11.2026 **Modalidad:** Grupal (2 alumnos máximo) **Duración:** 90 minutos 

APELLIDOS Y NOMBRES: ______________________________________________ 

# **INSTRUCCIONES GENERALES** 

Cada grupo deberá **desarrollar los dos casos** presentados a continuación y desarrollar la solución completa aplicando todos los conceptos de la Semana 13: Diseño de APIs RESTful con Django REST Framework. 

Máximo 2 integrantes por grupo 

# **CASO 1: API REST PARA SISTEMA DE GESTIÓN DE BIBLIOTECA UNIVERSITARIA** 

**Contexto del Problema** 

La **Biblioteca Central de la UNCP** cuenta con más de 50,000 libros, 200 revistas científicas y 5,000 usuarios activos (estudiantes, docentes e investigadores). Actualmente, el sistema de gestión bibliotecaria es monolítico y no permite integración con otras plataformas universitarias (campus virtual, sistema de investigación, repositorio digital). 

La Dirección de Biblioteca solicita desarrollar una **API RESTful moderna** que permita: 

- Integración con el campus virtual para préstamos automáticos 

- Desarrollo de aplicaciones móviles para consulta de catálogo 

- Interoperabilidad con sistemas externos (Mendeley, Zotero, Google Scholar) 

- Escalabilidad para soportar 10,000 consultas diarias 

- Documentación automática para desarrolladores externos 

# **Actores del Sistema (Consumidores de la API)** 

|**Actor**|**Descripción**|**Permisos de API**|
|---|---|---|





# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



|**Administrador**|Bibliotecario jefe|CRUD completo de libros,<br>usuarios, préstamos|
|---|---|---|
|**Bibliotecario**|Personal de atención|Crear/actualizar préstamos,<br>consultar catálogo|
|**Estudiante**|Usuario con carnet<br>activo|Consultar catálogo, ver<br>historial de préstamos|
|**Docente/Investigador**|Usuario con permisos<br>extendidos|Reservar libros, solicitar<br>adquisiciones|
|**Sistema Externo**|Campus virtual, apps<br>móviles|Solo lectura de catálogo<br>público|



**Requisitos Funcionales de la API** 

# **RF1 - Gestión de Libros (Resource: /api/libros/)** 

- **Serialización avanzada:** 

   - Campos: ISBN, título, autor, editorial, año, categoría, stock, ubicación (estante/piso) 

   - Campo calculado: disponible (booleano basado en stock > 0) 

   - Campo hipervinculado: url hacia detalle del libro (HATEOAS) 

   - Nested serialization: incluir autor completo (nombre, nacionalidad, biografía) 

- **ViewSet completo:** 

   - GET /api/libros/ - Listar con paginación (20 por página) 

   - GET /api/libros/{id}/ - Detalle con información completa 

   - POST /api/libros/ - Crear (solo admin/bibliotecario) 

   - PUT/PATCH /api/libros/{id}/ - Actualizar (solo admin/bibliotecario) 

   - DELETE /api/libros/{id}/ - Eliminar (solo admin) 

- **Filtrado:** 

   - Por categoría: ?categoria=ingenieria 

   - Por año: ?año__gte=2020 

   - Por disponibilidad: ?disponible=true 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





- Búsqueda por título/autor: ?search=algoritmos 

- Ordenamiento: ?ordering=-año o ?ordering=título 

**RF2 - Gestión de Préstamos (Resource: /api/prestamos/)** 

- **Serialización con validación:** 

   - Campos: usuario, libro, fecha_préstamo, fecha_devolución, estado (activo/devuelto/vencido) 

   - Validación: usuario no puede tener más de 5 préstamos activos 

   - Validación: libro debe tener stock disponible 

   - Campo calculado: dias_restantes (fecha_devolución - hoy) 

   - Campo calculado: multa (si está vencido, S/ 2.00 por día) 

- **Endpoints personalizados:** 

   - POST /api/prestamos/ - Registrar nuevo préstamo 

   - POST /api/prestamos/{id}/devolver/ - Marcar como devuelto (@action) 

   - GET /api/prestamos/vencidos/ - Listar préstamos vencidos (@action) 

- **Permisos:** 

   - Crear: bibliotecario o admin 

   - Consultar: propietario del préstamo o admin 

   - Devolver: bibliotecario o admin 

**RF3 - Gestión de Usuarios (Resource: /api/usuarios/)** 

- **Serialización diferenciada:** 

   - Vista pública: solo nombre, tipo (estudiante/docente), carrera 

   - Vista privada (autenticado): email, teléfono, historial de préstamos 

   - Campo readonly: prestamos_activos (count) 

- **Endpoints:** 

   - GET /api/usuarios/ - Listar (solo admin) 

   - GET /api/usuarios/{id}/ - Detalle (propio o admin) 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





`o` GET /api/usuarios/perfil/ - Perfil del usuario autenticado (@action) 

**RF4 - Autenticación y Autorización** 

- **Autenticación:** 

`o` Token-based authentication (DRF default) 

`o` Session authentication para admin web 

- **Permisos:** 

   - IsAuthenticated para endpoints privados 

   - IsAdminUser para operaciones destructivas 

   - IsOwnerOrReadOnly para recursos de usuario 

   - Custom permission: PuedeCrearPrestamo (verificar límite de 5 préstamos) 

- **Throttling:** 

   - AnonRateThrottle: 100 requests/hour (catálogo público) 

   - UserRateThrottle: 1000 requests/hour (usuarios autenticados) 

   - BurstRateThrottle: 20 requests/minute (prevenir scraping) 

**RF5 - Paginación y Filtrado Avanzado** 

- **Paginación:** 

   - PageNumberPagination por defecto (20 items/page) 

   - LimitOffsetPagination para endpoints específicos 

   - Configurar PAGE_SIZE en settings 

- **Filtrado:** 

   - DjangoFilterBackend para filtros exactos 

   - SearchFilter para búsqueda full-text 

   - OrderingFilter para ordenamiento dinámico 

- **Documentación:** 

   - drf-spectacular para OpenAPI 3.0 

   - Swagger UI en /api/docs/ 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





`o` ReDoc en /api/redoc/ 

# **RF6 - CORS y Seguridad** 

- **CORS:** 

   - Permitir orígenes específicos (campus.uncp.edu.pe, appmovil.uncp.edu.pe) 

   - Configurar CORS_ALLOWED_ORIGINS 

   - Habilitar CORS_ALLOW_CREDENTIALS para autenticación 

- **CSRF:** 

   - Exempt para endpoints de API (usar tokens) 

`o` Mantener para admin web 

- **Rate Limiting:** 

`o` Prevenir abuso de endpoints públicos 

`o` Logs de throttling para monitoreo 

# **Requisitos No Funcionales** 

- **Performance:** Respuesta < 200ms para consultas simples, < 500ms para queries complejas 

- **Escalabilidad:** Soportar 10,000 requests/hour sin degradación 

- **Documentación:** OpenAPI completo con ejemplos de request/response 

- **Seguridad:** HTTPS obligatorio, tokens con expiración, logs de auditoría 

- **Mantenibilidad:** Código modular, tests unitarios, CI/CD ready 

# **CASO 2: API REST PARA PLATAFORMA DE E-COMMERCE DE PRODUCTOS TECNOLÓGICOS** 

# **Contexto del Problema** 

**"TecnoMarket Perú"** es una startup limeña que vende productos tecnológicos (laptops, smartphones, componentes, accesorios) a nivel nacional. Actualmente operan con una tienda en Shopify básica, pero necesitan una **API RESTful propia** para: 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





- Desarrollar aplicación móvil nativa (iOS/Android) 

- Integrarse con pasarelas de pago (Culqi, MercadoPago, Niubiz) 

- Conectar con sistemas de logística (Olva Courier, Shalom) 

- Implementar programa de fidelidad con puntos 

- Analizar comportamiento de compra con machine learning 

- Expandirse a marketplace (vendedores terceros) 

El CTO solicita una API escalable, documentada y segura que soporte 50,000 usuarios y 100,000 productos en el primer año. 

# **Actores del Sistema (Consumidores de la API)** 

|**Actor**|**Descripción**|**Permisos de API**|
|---|---|---|
|**Administrador**|Owner de la plataforma|CRUD completo, reportes,<br>configuración|
|**Vendedor**|Tienda registrada en<br>marketplace|Gestionar propios productos y<br>órdenes|
|**Cliente**|Usuario registrado|Comprar, ver historial, gestionar<br>perfil|
|**Invitado**|Usuario no autenticado|Solo consultar catálogo público|
|**Sistema**|Pasarelas de pago,|Webhooks específicos|
|**Externo**|logística||



**Requisitos Funcionales de la API** 

**RF1 - Catálogo de Productos (Resource: /api/productos/)** 

- **Serialización avanzada:** 

   - Campos: SKU, nombre, descripción, marca, categoría, precio, stock, imágenes (múltiples), especificaciones técnicas (JSON) 

   - Campo calculado: precio_con_descuento (aplicar descuento si existe) 

   - Campo calculado: rating_promedio (promedio de reseñas) 

   - Campo calculado: disponible (stock > 0) 



# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



   - Nested serialization: incluir categoría completa (nombre, descripción, imagen) 

   - HyperlinkedRelatedField: enlaces a vendedor, reseñas 

- **ViewSet completo:** 

   - GET /api/productos/ - Listar con paginación (24 por página) 

   - GET /api/productos/{id}/ - Detalle con especificaciones completas 

   - POST /api/productos/ - Crear (solo admin/vendedor) 

   - PUT/PATCH /api/productos/{id}/ - Actualizar (propio o admin) 

   - DELETE /api/productos/{id}/ - Eliminar (solo admin) 

- **Filtrado avanzado:** 

   - Por categoría: ?categoria=laptops 

   - Por marca: ?marca=dell 

   - Por rango de precio: ?precio_min=500&precio_max=2000 

   - Por disponibilidad: ?disponible=true 

   - Búsqueda full-text: ?search=gaming laptop 

   - Ordenamiento: ?ordering=-precio, ?ordering=rating_promedio, ?ordering=-fecha_creacion 

# **RF2 - Carrito de Compras (Resource: /api/carrito/)** 

- **Serialización con lógica de negocio:** 

   - Campos: usuario, items (lista de producto + cantidad), subtotal, impuestos, total 

   - Validación: cantidad no puede exceder stock disponible 

   - Validación: usuario no puede tener más de 1 carrito activo 

   - Campo calculado: total_con_descuento (aplicar cupones si existen) 

   - Campo calculado: cantidad_items (suma de cantidades) 

- **Endpoints personalizados:** 

   - GET /api/carrito/ - Ver carrito actual 

   - POST /api/carrito/agregar/ - Agregar producto (@action) 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





   - POST /api/carrito/eliminar/ - Eliminar producto (@action) 

   - POST /api/carrito/actualizar/ - Actualizar cantidad (@action) 

   - POST /api/carrito/vaciar/ - Vaciar carrito completo (@action) 

   - POST /api/carrito/checkout/ - Convertir carrito en orden (@action) 

- **Permisos:** 

   - Solo usuario propietario puede modificar su carrito 

# **RF3 - Órdenes de Compra (Resource: /api/ordenes/)** 

- **Serialización compleja:** 

   - Campos: usuario, items (snapshot al momento de compra), dirección_envío, método_pago, estado (pendiente/pagada/enviada/entregada/cancelada), total, fecha_creacion 

   - Campo calculado: tiempo_estimado_entrega (fecha_creacion + 3-5 días) 

   - Campo readonly: numero_seguimiento (generado al cambiar a "enviada") 

   - Nested serialization: items con precio al momento de compra (no precio actual) 

- **Flujo de estados:** 

   - POST /api/ordenes/ - Crear orden desde carrito 

   - PATCH /api/ordenes/{id}/ - Actualizar estado (admin/vendedor) 

   - POST /api/ordenes/{id}/cancelar/ - Cancelar orden (@action, solo si está "pendiente") 

   - GET /api/ordenes/mis-ordenes/ - Órdenes del usuario autenticado (@action) 

- **Permisos:** 

   - Crear: cliente autenticado 

   - Consultar: propietario o admin 

   - Actualizar estado: admin o vendedor del producto 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





- **RF4 - Reseñas y Calificaciones (Resource: /api/reseñas/)** 

   - **Serialización con validaciones:** 

      - Campos: usuario, producto, calificación (1-5), título, comentario, fecha 

      - Validación: usuario solo puede reseñar productos que ha comprado 

      - Validación: calificación debe estar entre 1 y 5 

      - Campo calculado: es_compra_verificada (booleano) 

      - Campo readonly: fecha_creacion (auto) 

   - **Endpoints:** 

      - GET /api/reseñas/ - Listar (público) 

      - POST /api/reseñas/ - Crear (cliente autenticado) 

      - DELETE /api/reseñas/{id}/ - Eliminar (propio o admin) 

      - GET /api/productos/{id}/reseñas/ - Reseñas de un producto (@action en productos) 

# **RF5 - Autenticación y Autorización** 

- **Autenticación:** 

   - Token-based authentication (DRF default) 

   - JWT opcional (django-rest-framework-simplejwt) para mobile 

   - Session authentication para admin web 

- **Permisos:** 

`o` IsAuthenticated para carrito, órdenes, perfil 

   - IsAdminUser para gestión de productos (admin) 

   - IsOwnerOrReadOnly para reseñas, órdenes 

   - Custom permission: EsCompradorVerificado (para reseñas) 

   - Custom permission: PuedeVender (para vendedores de marketplace) 

- **Throttling:** 

   - AnonRateThrottle: 60 requests/hour (catálogo) 



# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



- UserRateThrottle: 2000 requests/hour (usuarios autenticados) 

- CheckoutRateThrottle: 10 requests/hour (prevenir abuso de checkout) 

- SearchRateThrottle: 100 requests/hour (búsquedas) 

# **RF6 - Paginación, Filtrado y Documentación** 

- **Paginación:** 

   - PageNumberPagination por defecto (24 items/page para productos) 

   - LimitOffsetPagination para órdenes (50 items/page) 

   - Configurar PAGE_SIZE en settings 

- **Filtrado:** 

   - DjangoFilterBackend para filtros exactos y rangos 

   - SearchFilter para búsqueda full-text en productos 

   - OrderingFilter para ordenamiento dinámico 

- **Documentación:** 

   - drf-spectacular para OpenAPI 3.0 

   - Swagger UI en /api/docs/ 

   - ReDoc en /api/redoc/ 

   - Ejemplos de request/response para cada endpoint 

# **RF7 - CORS y Seguridad** 

- **CORS:** 

   - Permitir orígenes: https://tecnomarket.pe, https://app.tecnomarket.pe, https://admin.tecnomarket.pe 

   - Configurar CORS_ALLOWED_ORIGINS 

   - Habilitar CORS_ALLOW_CREDENTIALS 

- **CSRF:** 

   - Exempt para endpoints de API 

   - Mantener para admin web 

**UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 





- **Rate Limiting:** 

   - Prevenir scraping de precios 

   - Prevenir abuso de checkout 

   - Logs de throttling para análisis 

# **Requisitos No Funcionales** 

- **Performance:** Respuesta < 150ms para catálogo, < 300ms para checkout 

- **Escalabilidad:** Soportar 50,000 usuarios concurrentes en eventos (Cyber Wow, Black Friday) 

- **Disponibilidad:** 99.9% uptime (SLA) 

- **Seguridad:** HTTPS, tokens con expiración, validación de entrada, logs de auditoría 

- **Mantenibilidad:** Código modular, tests unitarios (>80% coverage), CI/CD ready 

- **Documentación:** OpenAPI completo, ejemplos de integración, SDK para mobile 

# **RÚBRICA DE EVALUACIÓN COMÚN (Para ambos casos)** 

|**N°**|**Criterio**|**Puntaje**<br>**Máximo**|**Descripción**|
|---|---|---|---|
|1|**Serialización**<br>**Avanzada**|3 pts|ModelSerializer, campos calculados,<br>nested serialization, HATEOAS,<br>validación|
|2|**ViewSets y**<br>**Routers**|3 pts|ModelViewSet completo, @action<br>custom, routing automático, queryset<br>optimizado|
|3|**Filtrado y**<br>**Paginación**|3 pts|DjangoFilterBackend, SearchFilter,<br>OrderingFilter, paginación configurada|
|4|**Autenticación y**<br>**Permisos**|3 pts|Token auth, permisos custom, throttling,<br>CORS configurado|





# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



|5|**Documentación**|2 pts|Swagger UI funcional, OpenAPI<br>completo, ejemplos de<br>request/response|
|---|---|---|---|
|6|**Git/GitHub**<br>**Workflow**|2 pts|Ramas, PRs, code review, merge sin<br>conflictos|
|7|**Datos de Prueba**|1 pt|Población automática, datos realistas,<br>coverage de casos|
|8|**Trabajo**<br>**Colaborativo**|1 pt|Contribución equitativa, code review<br>efectivo|
|9|**Calidad del**<br>**Código**|2 pts|Código limpio, comentado, buenas<br>prácticas DRF, tests|
||**TOTAL**|**20 pts**||



**Escala de Calificación:** 

- **18-20 pts:** (Excelente) 

- **16-17 pts:** (Muy Bueno) 

- **13-15 pts:** (Bueno) 

- **10-12 pts:** (Regular) 

- **<10 pts:** (Insuficiente) 

# **INSTRUCCIONES PARA LA ENTREGA** 

**Fecha límite:** Jueves 26 de Nov. de 26 hasta las 11:15 am ADESA UNCP 

# **Formato de entrega:** 

# **1. Informe Técnico (PDF)** 

Documento que contenga: 

- **Carátula:** Nombres completos, códigos de estudiante, ambos casos, fecha 

- **Introducción:** Descripción breve del caso seleccionado y objetivos 

- **Arquitectura de la API:** Diagrama de la estructura del proyecto 

- **Evidencias por fase:** Capturas de pantalla organizadas de cada paso: 



# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



   - Configuración inicial (settings.py, INSTALLED_APPS) 

   - Serializadores implementados 

   - ViewSets y routers configurados 

   - Endpoints probados en Postman/Thunder Client (request + response) 

   - Swagger UI funcional (/api/docs/) 

   - Filtrado y paginación en acción 

   - Throttling demostrado (respuesta 429) 

   - CORS configurado (headers en DevTools) 

   - Autenticación con tokens 

- **Reflexión individual:** Cada integrante escribe 2-3 párrafos sobre: 

   - Aprendizajes técnicos obtenidos 

   - Dificultades encontradas y cómo las resolvieron 

   - Decisiones de diseño tomadas 

- **Conclusiones:** Resumen de logros y mejoras futuras 

# **2. Repositorio GitHub** 

Enlace público del repositorio que contenga: 

- Código completo de la API 

- README.md con: 

   - Instrucciones de instalación paso a paso 

   - Lista de endpoints con ejemplos 

   - Diagrama de arquitectura 

   - Decisiones de diseño documentadas 

- requirements.txt actualizado 

- .gitignore configurado (sin db.sqlite3 ni venv/) 

- Ramas dev/integrante-1 y dev/integrante-2 visibles 

- Pull Requests con code review aprobado 



# **UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ FACULTAD DE INGENIERÍA DE SISTEMAS DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS PROGRAMA DE INGENIERÍA DE SISTEMAS** 



   - Script populate_data.py para generar datos de prueba 

   - Colección de Postman exportada (.json) 

**3. Base de Datos con Datos de Prueba** 

   - **Caso 1 (Biblioteca):** Mínimo 50 libros, 10 usuarios, 30 préstamos 

   - **Caso 2 (E-commerce):** Mínimo 100 productos, 20 usuarios, 50 órdenes, 100 reseñas 

**¡Éxitos en el desarrollo de su API RESTful!** 

_Recuerden: Una buena API no solo funciona, sino que es documentada, segura, escalable y fácil de usar para otros desarrolladores. La calidad de la API que entreguen hoy será el reflejo de su profesionalismo como futuros ingenieros de sistemas._ 

