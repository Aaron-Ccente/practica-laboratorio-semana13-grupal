"""Genera el Informe Técnico en Word con las evidencias embebidas.

Uso: python scripts/generar_informe.py
Salida: informe/Informe_Tecnico.docx

Los nombres y códigos de los integrantes se dejan como campos editables
(subrayados) para que cada estudiante los complete antes de entregar.
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
EVIDENCIAS = BASE / "evidencias"
SALIDA = BASE / "informe" / "Informe_Tecnico.docx"

AZUL = RGBColor(0x1F, 0x3B, 0x63)
GRIS = RGBColor(0x55, 0x5F, 0x6D)


def add_campo(parrafo, texto):
    run = parrafo.add_run(texto)
    run.underline = True
    run.font.color.rgb = AZUL
    return run


def configurar_estilos(documento):
    normal = documento.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Calibri")

    for nombre, tamano in (("Title", 24), ("Heading 1", 15), ("Heading 2", 12)):
        estilo = documento.styles[nombre]
        estilo.font.name = "Calibri"
        estilo.font.size = Pt(tamano)
        estilo.font.bold = True
        estilo.font.color.rgb = AZUL
        estilo.paragraph_format.space_before = Pt(12)
        estilo.paragraph_format.space_after = Pt(6)


def add_field_pagina(parrafo):
    ejecucion = parrafo.add_run()
    inicio = OxmlElement("w:fldChar")
    inicio.set(qn("w:fldCharType"), "begin")
    instruccion = OxmlElement("w:instrText")
    instruccion.set(qn("xml:space"), "preserve")
    instruccion.text = " PAGE "
    fin = OxmlElement("w:fldChar")
    fin.set(qn("w:fldCharType"), "end")
    ejecucion._r.append(inicio)
    ejecucion._r.append(instruccion)
    ejecucion._r.append(fin)


def configurar_seccion(documento):
    seccion = documento.sections[0]
    seccion.top_margin = Inches(0.8)
    seccion.bottom_margin = Inches(0.8)
    seccion.left_margin = Inches(0.85)
    seccion.right_margin = Inches(0.85)

    cabecera = seccion.header.paragraphs[0]
    cabecera.text = (
        "UNCP · Facultad de Ingeniería de Sistemas · Desarrollo de Aplicaciones Web (IS093A)"
    )
    cabecera.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in cabecera.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = GRIS

    pie = seccion.footer.paragraphs[0]
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pie.add_run("Práctica Grupal Semana 13 · API REST UNCP   |   Página ").font.size = Pt(8)
    add_field_pagina(pie)
    for run in pie.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = GRIS


def parrafo(documento, texto, *, centrado=False, cursiva=False, negrita=False):
    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if centrado else WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(texto)
    run.italic = cursiva
    run.bold = negrita
    return p


def lista(documento, elementos):
    for elemento in elementos:
        documento.add_paragraph(elemento, style="List Bullet")


def tabla(documento, cabeceras, filas, anchos=None):
    t = documento.add_table(rows=1, cols=len(cabeceras))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, texto in enumerate(cabeceras):
        celda = t.rows[0].cells[i]
        celda.text = ""
        run = celda.paragraphs[0].add_run(texto)
        run.bold = True
        run.font.color.rgb = AZUL
    for fila in filas:
        celdas = t.add_row().cells
        for i, texto in enumerate(fila):
            celdas[i].text = str(texto)
    if anchos:
        for fila in t.rows:
            for i, ancho in enumerate(anchos):
                fila.cells[i].width = Inches(ancho)
    documento.add_paragraph()
    return t


def imagen(documento, nombre, ancho_max=6.3, alto_max=4.2):
    ruta = EVIDENCIAS / nombre
    if not ruta.exists():
        raise FileNotFoundError(f"Falta la evidencia: {ruta}")
    with Image.open(ruta) as img:
        ancho_px, alto_px = img.size
    escala = min(ancho_max / ancho_px, alto_max / alto_px)
    ancho = ancho_px * escala
    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(ruta), width=Inches(ancho))
    return p


def caratula(documento):
    for _ in range(2):
        documento.add_paragraph()

    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(
        "UNIVERSIDAD NACIONAL DEL CENTRO DEL PERÚ\n"
        "FACULTAD DE INGENIERÍA DE SISTEMAS\n"
        "DEPARTAMENTO ACADÉMICO DE INGENIERÍA DE SISTEMAS\n"
        "PROGRAMA DE INGENIERÍA DE SISTEMAS"
    )
    r.bold = True
    r.font.size = Pt(12)
    r.font.color.rgb = AZUL

    for _ in range(2):
        documento.add_paragraph()

    p = documento.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("INFORME TÉCNICO").add_break()
    p.add_run("DISEÑO DE APIs RESTful CON DJANGO REST FRAMEWORK")

    p = documento.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Práctica Grupal Semana 13 · Unidad II: Desarrollo Web Fullstack")
    r.bold = True
    r.font.size = Pt(12)

    tabla(documento, ["Dato", "Detalle"], [
        ("Asignatura", "Desarrollo de Aplicaciones Web (IS093A)"),
        ("Tema", "Diseño de APIs RESTful con Django REST Framework"),
        ("Casos desarrollados", "Caso 1: API de Biblioteca Universitaria UNCP\n"
                                "Caso 2: API de e-commerce TecnoMarket Perú"),
        ("Fecha", "26 de noviembre de 2026"),
        ("Modalidad", "Grupal (2 integrantes)"),
    ], anchos=[1.6, 5.0])

    documento.add_heading("Integrantes", level=2)
    p = documento.add_paragraph()
    p.add_run("Integrante 1: ")
    add_campo(p, "APELLIDOS Y NOMBRES COMPLETOS")
    p.add_run("   ·   Código: ")
    add_campo(p, "__________________")
    p = documento.add_paragraph()
    p.add_run("Integrante 2: ")
    add_campo(p, "APELLIDOS Y NOMBRES COMPLETOS")
    p.add_run("   ·   Código: ")
    add_campo(p, "__________________")

    p = documento.add_paragraph()
    r = p.add_run(
        "Nota: los campos subrayados son editables; complételos con los datos reales "
        "del grupo antes de la entrega."
    )
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = GRIS
    documento.add_page_break()


def introduccion(documento):
    documento.add_heading("1. Introducción", level=1)
    parrafo(documento,
        "La presente práctica desarrolla dos casos de estudio que requieren exponer datos "
        "de forma segura, documentada y reproducible mediante APIs RESTful construidas con "
        "Django REST Framework. El primero modela la gestión de la Biblioteca Central de la "
        "UNCP: catálogo de libros con autores y categorías, registro de préstamos con "
        "validaciones de negocio y perfiles de estudiantes, docentes y personal.")
    parrafo(documento,
        "El segundo corresponde a TecnoMarket Perú, una plataforma de comercialización de "
        "productos tecnológicos que necesita catálogo con filtros avanzados, carrito de "
        "compras, checkout, órdenes con seguimiento de estados y reseñas de compra "
        "verificada. Ambos casos fueron implementados en un mismo proyecto Django con "
        "apps separadas, de modo que se reutilicen la autenticación, los permisos base, "
        "la paginación y la documentación OpenAPI.")
    parrafo(documento,
        "Los objetivos fueron: (i) aplicar serialización avanzada con campos calculados, "
        "nested serialization e hipervínculos; (ii) diseñar ViewSets con acciones "
        "personalizadas y rutas automáticas; (iii) implementar filtrado, búsqueda, "
        "ordenamiento y paginación; (iv) proteger los recursos con autenticación Token, "
        "Session y JWT junto con permisos por rol; (v) demostrar throttling, CORS y "
        "documentación Swagger/ReDoc; y (vi) dejar datos de prueba, pruebas automáticas "
        "y una colección de Postman que permita reproducir cada evidencia.")

    documento.add_heading("1.1. Alcance y resultados", level=2)
    tabla(documento, ["Criterio", "Evidencia en este informe"], [
        ("Serialización avanzada", "Sección 3.2 y capturas 02, 04 y 05"),
        ("ViewSets, routers y @action", "Sección 3.3 y capturas 03 y 10"),
        ("Filtrado y paginación", "Captura 06"),
        ("Autenticación, permisos, throttling y CORS", "Capturas 07, 08 y 09"),
        ("Documentación OpenAPI", "Captura 10 (Swagger UI) y /api/redoc/"),
        ("Datos de prueba", "scripts/populate_data.py (semilla fija)"),
        ("Calidad y pruebas", "19 pruebas automáticas: python manage.py test"),
    ], anchos=[2.5, 4.1])


def arquitectura(documento):
    documento.add_heading("2. Arquitectura de la API", level=1)
    parrafo(documento,
        "La solución se organiza en cuatro apps dentro del proyecto api_proyecto. "
        "accounts define el usuario personalizado con el campo tipo (administrador, "
        "bibliotecario, estudiante, docente, cliente, vendedor); biblioteca y tecnomarket "
        "contienen los modelos, serializadores, filtros, permisos y ViewSets de cada caso; "
        "common agrupa los componentes transversales: permisos reutilizables, paginaciones, "
        "limitadores de velocidad con registro, manejo de excepciones y autenticación de "
        "sesión exenta de CSRF para endpoints de API.")
    imagen(documento, "arquitectura.png", ancho_max=6.4, alto_max=4.6)
    p = parrafo(documento, "Figura 1. Diagrama de capas y componentes del proyecto.",
                centrado=True, cursiva=True)
    p.paragraph_format.space_after = Pt(10)

    tabla(documento, ["Capa / app", "Responsabilidad principal"], [
        ("Clientes", "Campus virtual, aplicación móvil, Postman, Swagger UI y admin web."),
        ("api_proyecto/urls.py", "DefaultRouter con todos los recursos; rutas de autenticación y documentación."),
        ("Seguridad", "Token, Session y JWT; CORS con orígenes permitidos; throttles con logs en logs/seguridad.log."),
        ("Capa DRF", "ModelViewSet, @action, serializadores, filtros, paginación y esquema drf-spectacular."),
        ("accounts", "Modelo Usuario y registro de nuevos usuarios."),
        ("biblioteca", "Libros, autores, categorías, préstamos y serialización diferenciada de usuarios."),
        ("tecnomarket", "Productos, carrito, órdenes, reseñas, cupones y servicios de negocio."),
        ("common", "Permisos, paginaciones, throttles, excepciones y autenticación compartida."),
        ("Persistencia", "SQLite con ORM de Django y migraciones versionadas."),
    ], anchos=[2.0, 4.6])

    documento.add_heading("2.1. Decisiones de diseño", level=2)
    lista(documento, [
        "Usuario único con campo tipo: evita dos modelos de autenticación y simplifica los permisos compartidos.",
        "Un solo esquema OpenAPI con tags por caso: los desarrolladores prueban ambos escenarios desde /api/docs/.",
        "Lectura anidada y escritura por identificador: las respuestas son ricas, pero los POST reciben *_id simples.",
        "Cálculos en modelos y servicios: disponible, multa, precio_con_descuento, totales y snapshots se reutilizan en serializadores y pruebas.",
        "Acciones de negocio explícitas (@action): devolver, vencidos, agregar/actualizar/eliminar/vaciar carrito, checkout, cancelar y reseñas por producto.",
        "Throttling por IP o usuario según el scope, con registro de eventos 429 para monitoreo.",
        "Datos reproducibles: populate_data.py usa semilla fija y puede ejecutarse repetidamente.",
    ])


def evidencias(documento):
    documento.add_heading("3. Evidencias por fase", level=1)
    parrafo(documento,
        "Las siguientes capturas muestran solicitudes y respuestas reales del servidor "
        "Django ejecutado en 127.0.0.1:8080, junto con las vistas de código que las "
        "soportan. Las versiones HTML con el intercambio completo están en evidencias/html/.")
    items = [
        ("3.1. Configuración inicial (settings.py e INSTALLED_APPS)", "01_configuracion.png",
         " Dependencias instaladas, aplicaciones registradas, REST_FRAMEWORK, CORS, paginación, throttle rates y logging de seguridad."),
        ("3.2. Serializadores implementados", "02_serializadores.png",
         " ModelSerializer con campos calculados, nested serialization, HATEOAS y validaciones de ISBN, préstamos y reseñas."),
        ("3.3. ViewSets y routers configurados", "03_viewsets_routers.png",
         " Registro automático de recursos en api_proyecto/urls.py y acciones personalizadas declaradas con @action."),
        ("3.4. Endpoints del Caso 1 probados (request + response)", "04_endpoints_biblioteca.png",
         " Listado de libros, creación de préstamo (201) y devolución (200) con actualización de stock."),
        ("3.5. Endpoints del Caso 2 probados (request + response)", "05_endpoints_ecommerce.png",
         " Catálogo de productos, carrito, checkout (201) y creación de reseña verificada (201)."),
        ("3.6. Filtrado y paginación en acción", "06_filtrado_paginacion.png",
         " Filtros por categoría, año, marca y precio; búsqueda, ordenamiento y respuestas con count/next/previous/results."),
        ("3.7. Throttling demostrado (respuesta 429)", "07_throttling.png",
         " Al superar el límite del scope se devuelve 429 con Retry-After y se escribe el evento en logs/seguridad.log."),
        ("3.8. CORS configurado (headers en DevTools)", "08_cors.png",
         " Respuesta con access-control-allow-origin para los orígenes autorizados y credenciales habilitadas."),
        ("3.9. Autenticación con tokens", "09_autenticacion.png",
         " Obtención de token DRF, acceso con Authorization: Token y JWT con Authorization: Bearer."),
        ("3.10. Swagger UI funcional (/api/docs/)", "10_swagger_ui.png",
         " Documentación OpenAPI 3.0 generada por drf-spectacular con ambos casos y operaciones por tag."),
    ]
    for titulo, archivo, descripcion in items:
        documento.add_heading(titulo, level=2)
        parrafo(documento, descripcion.strip())
        imagen(documento, archivo)
        p = parrafo(documento, f"Figura {items.index((titulo, archivo, descripcion)) + 2}. {titulo}.",
                    centrado=True, cursiva=True)
        p.paragraph_format.space_after = Pt(10)


def reflexiones(documento):
    documento.add_heading("4. Reflexión individual", level=1)
    parrafo(documento,
        "Los textos siguientes son una base redactada para cada integrante; se recomienda "
        "que cada estudiante los ajuste con su experiencia real antes de la entrega.")

    documento.add_heading("4.1. Integrante 1", level=2)
    p = documento.add_paragraph()
    p.add_run("Nombre: ")
    add_campo(p, "APELLIDOS Y NOMBRES COMPLETOS")
    parrafo(documento,
        "Aprendizajes técnicos. Trabajar en el Caso 1 me permitió comprender a fondo la "
        "diferencia entre un modelo y su representación API. El uso de SerializerMethodField "
        "para disponible, dias_restantes y multa, junto con la serialización anidada del autor "
        "y el campo url de HATEOAS, hizo que las respuestas fueran útiles para un cliente sin "
        "necesitar consultas adicionales. También aprendí a colocar las reglas de negocio en "
        "el serializador y en transacciones con select_for_update, de modo que el stock se "
        "descuente de forma coherente cuando se registra un préstamo y se restaure al devolverlo.")
    parrafo(documento,
        "Dificultades y soluciones. El principal problema apareció al configurar los "
        "limitadores personalizados: con DRF 3.18 era necesario implementar get_cache_key en "
        "cada throttle para distinguir entre peticiones anónimas y autenticadas. Lo resolví "
        "con una clase base ThrottleConRegistro que decide la clave según el scope y además "
        "escribe en logs/seguridad.log cuando se produce un 429. Otra dificultad fue mantener "
        "la coherencia del stock ante operaciones concurrentes; la solución fue usar "
        "transaction.atomic y bloqueo de fila en la creación y devolución de préstamos.")
    parrafo(documento,
        "Decisiones de diseño. Opté por un único modelo de usuario con campo tipo y por "
        "concentrar en common los permisos y utilidades compartidas. También decidí documentar "
        "los dos casos en un solo esquema OpenAPI con tags, porque reduce duplicación y permite "
        "que el equipo de biblioteca y el de e-commerce prueben sus endpoints en el mismo "
        "Swagger. Esta decisión facilitó la revisión cruzada del código entre los dos integrantes.")

    documento.add_heading("4.2. Integrante 2", level=2)
    p = documento.add_paragraph()
    p.add_run("Nombre: ")
    add_campo(p, "APELLIDOS Y NOMBRES COMPLETOS")
    parrafo(documento,
        "Aprendizajes técnicos. En el Caso 2 aprendí a separar la lógica de negocio de los "
        "ViewSets: el carrito, el checkout, los cupones y el cambio de estados viven en "
        "tecnomarket/services.py. El checkout guarda un snapshot de nombre, SKU y precio en "
        "ItemOrden, de modo que una orden histórica no cambie si luego se modifica el catálogo. "
        "También puse en práctica anotaciones de ORM para el rating promedio y prefetch_related "
        "para imágenes e items, evitando consultas N+1 en el listado de productos.")
    parrafo(documento,
        "Dificultades y soluciones. La validación de compra verificada para reseñas exigió "
        "relacionar usuario, orden y producto excluyendo órdenes canceladas; la resolví con la "
        "propiedad es_compra_verificada y el permiso EsCompradorVerificado. Otro reto fue que "
        "las paginaciones fueran distintas según el recurso (20, 24 y 50 con limit/offset), "
        "lo cual resolví asignando pagination_class por ViewSet. Finalmente, el endpoint "
        "/api/reseñas/ podía fallar en clientes que no codifican ñ, por eso añadí el alias "
        "/api/resenas/ sin duplicar la lógica.")
    parrafo(documento,
        "Decisiones de diseño. Decidí modelar las operaciones del carrito y la cancelación "
        "de órdenes como acciones @action con nombres explícitos, porque hacen que el contrato "
        "HTTP sea claro en la documentación y permiten aplicar permisos y throttling "
        "diferenciados (por ejemplo, checkout con límite de 10 por hora). También prioricé "
        "datos reproducibles con semilla fija y una colección de Postman con variables, para "
        "que cualquier compañero pueda repetir las mismas pruebas sin depender de identificadores "
        "hardcodeados.")


def conclusiones(documento):
    documento.add_heading("5. Conclusiones", level=1)
    parrafo(documento,
        "Se cumplieron los dos casos solicitados con sus requisitos funcionales principales: "
        "serialización avanzada, ViewSets y routers, filtrado y paginación, autenticación "
        "Token/Session/JWT, permisos personalizados, throttling con respuesta 429, CORS y "
        "documentación automática. Las 19 pruebas automáticas pasan correctamente, el esquema "
        "OpenAPI se valida sin errores y la base de prueba supera los mínimos pedidos "
        "(60 libros, 36 préstamos, 120 productos, 55 órdenes y 110 reseñas).")
    parrafo(documento,
        "El trabajo en dos apps de dominio más una app common demostró ser una arquitectura "
        "adecuada: permitió avanzar en paralelo, reutilizar componentes y mantener una "
        "documentación única. La colección de Postman y el script de población hicieron que "
        "las evidencias fueran reproducibles, aspecto clave para la defensa de la práctica.")
    documento.add_heading("5.1. Mejoras futuras", level=2)
    lista(documento, [
        "Migrar de SQLite a PostgreSQL para carga de trabajo concurrente y consultas analíticas.",
        "Usar Redis como backend de caché para los throttles en multiples instancias.",
        "Publicar el esquema con HTTPS obligatorio, rotación de secretos y tokens con expiración configurable.",
        "Ampliar la cobertura de pruebas por encima del 80 % e integrar CI/CD con validación del esquema.",
        "Añadir webhooks de pasarelas de pago y logística, y un SDK móvil generado desde OpenAPI.",
        "Registrar auditoría estructurada de operaciones sensibles (checkout, cambio de estado, borrado).",
    ])


def anexos(documento):
    documento.add_heading("Anexo A. Ejecución y credenciales", level=1)
    parrafo(documento, "Desde la raíz del repositorio:")
    for linea in [
        "python -m pip install -r requirements.txt",
        "python manage.py migrate",
        "python scripts/populate_data.py",
        "python manage.py runserver 127.0.0.1:8080",
        "python manage.py test biblioteca tecnomarket --verbosity 1",
        "python manage.py spectacular --file api_schema.yaml --validate",
    ]:
        p = documento.add_paragraph(linea)
        p.paragraph_format.left_indent = Inches(0.3)
        for run in p.runs:
            run.font.name = "Consolas"
            run.font.size = Pt(9)

    tabla(documento, ["Usuario", "Contraseña", "Rol"], [
        ("admin", "admin123", "administrador"),
        ("bibliotecario", "Clave12345", "bibliotecario"),
        ("estudiante01", "Clave12345", "estudiante"),
        ("cliente01", "Clave12345", "cliente"),
        ("vendedor1", "Clave12345", "vendedor"),
    ], anchos=[2.0, 2.0, 2.6])

    documento.add_heading("Anexo B. Recursos de entrega", level=1)
    tabla(documento, ["Archivo", "Descripción"], [
        ("README.md", "Instalación, endpoints, arquitectura y decisiones de diseño."),
        ("requirements.txt", "Dependencias con versiones fijadas."),
        ("api_schema.yaml", "Esquema OpenAPI 3.0 validado."),
        ("postman/UNCP_APIs.postman_collection.json", "44 peticiones con variables de token e IDs."),
        ("scripts/populate_data.py", "Datos de prueba reproducibles."),
        ("scripts/capturar_evidencias.py", "Genera el HTML de evidencias con peticiones reales."),
        ("scripts/generar_arquitectura.py", "Regenera el diagrama de arquitectura."),
        ("evidencias/", "Capturas por fase y versión HTML de las mismas."),
    ], anchos=[2.9, 3.7])

    p = parrafo(documento,
        "El historial de ramas, Pull Requests y revisión de código se verifica directamente "
        "en el repositorio de GitHub entregado por el grupo.", cursiva=True)
    p.paragraph_format.space_before = Pt(8)


def main():
    documento = Document()
    configurar_estilos(documento)
    configurar_seccion(documento)
    caratula(documento)
    introduccion(documento)
    arquitectura(documento)
    evidencias(documento)
    reflexiones(documento)
    conclusiones(documento)
    anexos(documento)

    SALIDA.parent.mkdir(exist_ok=True)
    documento.save(SALIDA)
    print(f"[OK] Informe generado: {SALIDA}")


if __name__ == "__main__":
    main()
