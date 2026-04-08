import io
import re
import pdfplumber
import pandas as pd
from pathlib import Path
from openpyxl.styles import Alignment, Font, PatternFill

def limpiar_numero(valor):
    if not valor or valor == "No encontrado":
        return None
    try:
        if isinstance(valor, str):
            return float(valor.replace('.', ''))
        return float(valor)
    except:
        return None

def formatear_numero(valor):
    if valor and isinstance(valor, (int, float)):
        return f"{valor:,.0f}".replace(",", ".")
    return valor

def leer_texto_de_pdf(pdf_source):
    texto_completo = ""
    with pdfplumber.open(pdf_source) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if texto:
                texto_completo += texto + "\n"
    return texto_completo


def obtener_nombre_archivo(ruta_pdf, nombre_archivo=None):
    if nombre_archivo:
        return Path(nombre_archivo).name
    if hasattr(ruta_pdf, "name"):
        return Path(ruta_pdf.name).name
    try:
        return Path(ruta_pdf).name
    except Exception:
        return "archivo.pdf"


def extraer_facturas_industriales(ruta_pdf, nombre_archivo=None):
    archivo_nombre = obtener_nombre_archivo(ruta_pdf, nombre_archivo)
    print(f"\n📄 Procesando (formato industrial): {archivo_nombre}")
    texto_completo = ""
    
    with pdfplumber.open(ruta_pdf) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if texto:
                texto_completo += texto + "\n"
    
    # Total factura
    todos_los_numeros = re.findall(r'\$(\d{1,3}\.\d{3}\.\d{3})', texto_completo)
    total_factura = todos_los_numeros[-1] if todos_los_numeros else None
    
    # Número de cliente
    numeros_cliente = re.findall(r'(\d{7,10}-\d)', texto_completo)
    num_cliente = numeros_cliente[1] if len(numeros_cliente) > 1 else (numeros_cliente[0] if numeros_cliente else "No encontrado")
    
    # Fechas
    fechas = re.findall(r'(\d{1,2})\s+([A-Z]{3})\s*\/\s*(\d{4})', texto_completo)
    fecha_pago = f"{fechas[0][0]}/{fechas[0][1]}/{fechas[0][2]}" if len(fechas) > 0 else "No encontrado"
    fecha_suspension = f"{fechas[1][0]}/{fechas[1][1]}/{fechas[1][2]}" if len(fechas) > 1 else "No encontrado"
    
    # Desglose
    consumo_energia = re.search(r'CONSUMOS TRASPASADOS[^\$]*\$?([\d\.]+)', texto_completo)
    servicio_aseo = re.search(r'SERVICIOS ASEO TRASPASA[^\$]*\$?([\d\.]+)', texto_completo)
    
    datos = {
        "archivo": archivo_nombre,
        "tipo": "CONSOLIDADA",
        "nombre_cliente": "INDUSTRIAS CENTRALES DEL ACERO SA",
        "direccion": "CL 13 NO 42-10, BOGOTA",
        "num_cliente": num_cliente,
        "nit_empresa_aseo": "No aplica",
        "fecha_pago_oportuno": fecha_pago,
        "fecha_suspension": fecha_suspension,
        "total_factura": limpiar_numero(total_factura),
        "total_energia": limpiar_numero(consumo_energia.group(1) if consumo_energia else None),
        "total_aseo": limpiar_numero(servicio_aseo.group(1) if servicio_aseo else None),
        "consumo_kwh": None
    }
    
    print(f"   🏭 Cliente: {datos['nombre_cliente']}")
    print(f"   🆔 N° Cliente: {datos['num_cliente']}")
    print(f"   💰 Total factura: ${formatear_numero(datos['total_factura'])}")
    
    return [datos]

def extraer_facturas_individuales(ruta_pdf, nombre_archivo=None):
    archivo_nombre = obtener_nombre_archivo(ruta_pdf, nombre_archivo)
    print(f"\n📄 Procesando (formato individual): {archivo_nombre}")
    texto_completo = leer_texto_de_pdf(ruta_pdf)
    
    resultados = []
    
    # Dividir por cada factura (patrón: 64.x)
    facturas = re.split(r'(?=\n64\.\d+\s*\n)', texto_completo)
    
    for bloque in facturas:
        if len(bloque.strip()) < 200:
            continue
        
        # === 1. NÚMERO DE CLIENTE (el primero que aparece después del nombre) ===
        num_cliente = None
        # Buscar patrón: número de 7-10 dígitos con guión
        numeros = re.findall(r'(\d{7,10}-\d)', bloque)
        if numeros:
            # El primer número suele ser el número de cliente
            num_cliente = numeros[0]
        
        # === 2. NOMBRE DEL CLIENTE ===
        nombre_cliente = "No encontrado"
        # Buscar el nombre después del número de versión (64.x)
        match_nombre = re.search(r'64\.\d+\s*\n\s*([A-Z\s]+)(?:\n|$)', bloque)
        if match_nombre:
            nombre_cliente = match_nombre.group(1).strip()
        else:
            # Buscar en la línea siguiente
            lineas = bloque.split('\n')
            for i, linea in enumerate(lineas):
                if re.match(r'64\.\d+', linea) and i+1 < len(lineas):
                    nombre_cliente = lineas[i+1].strip()
                    break
        
        # === 3. DIRECCIÓN ===
        direccion = "No encontrada"
        # Buscar dirección típica (KR, CL, AC, AV, etc.)
        match_dir = re.search(r'(KR|CL|AV|AC|AK|CARRERA|CALLE)\s+[\d\sA-Z\-]+', bloque, re.IGNORECASE)
        if match_dir:
            direccion = match_dir.group(0)[:50]
        
        # === 4. CIUDAD/BARRIO (opcional) ===
        ciudad = ""
        # Buscar después de la dirección
        lineas = bloque.split('\n')
        for i, linea in enumerate(lineas):
            if match_dir and linea.strip() == direccion and i+1 < len(lineas):
                ciudad = lineas[i+1].strip()
                if ciudad and len(ciudad) < 30:
                    nombre_cliente = f"{nombre_cliente} - {ciudad}"
                break
        
        # === 5. TOTAL ENERGÍA ===
        total_energia = None
        # Buscar el número más grande en el bloque (suele ser el total)
        todos_numeros = re.findall(r'\$(\d{1,3}(?:\.\d{3})*)', bloque)
        valores = []
        for num in todos_numeros:
            try:
                valor = int(num.replace('.', ''))
                if valor > 0:
                    valores.append((valor, num))
            except:
                pass
        
        if valores:
            # Ordenar por valor y tomar el más grande (suele ser el total)
            valores.sort(key=lambda x: x[0], reverse=True)
            total_energia = valores[0][1]
        
        # === 6. TOTAL ASEO ===
        total_aseo = None
        for num in todos_numeros:
            try:
                valor = int(num.replace('.', ''))
                # Buscar números entre 50k y 200k (rango típico de aseo)
                if 50000 < valor < 200000 and valor != total_energia:
                    total_aseo = num
                    break
            except:
                pass
        
        # === 7. NIT EMPRESA ASEO ===
        nit_aseo = "No encontrado"
        # Buscar después de "SERVICIOS AMBIENTALES" o similar
        nit_match = re.search(r'SERVICIOS AMBIENTALES[^\n]*\n\s*(\d{9,10}-\d)', bloque)
        if not nit_match:
            # Buscar cualquier NIT que no sea de Enel
            nits = re.findall(r'(\d{9,10}-\d)', bloque)
            for n in nits:
                if n not in ["382310597-6", "3968375", num_cliente] and len(n) > 10:
                    nit_aseo = n
                    break
        
        # === 8. FECHA ===
        fechas = re.findall(r'(\d{1,2})\s+([A-Z]{3})\s*\/\s*(\d{4})', bloque)
        fecha_pago = f"{fechas[0][0]}/{fechas[0][1]}/{fechas[0][2]}" if fechas else "No encontrado"
        
        # === 9. CONSUMO kWh ===
        consumo_kwh = None
        match_kwh = re.search(r'CONSUMO ACTIVA SENCILLA\s*[\d\.]+\s*[\d\.]+\s*([\d\.]+)', bloque)
        if match_kwh:
            consumo_kwh = match_kwh.group(1)
        else:
            # Buscar en el diagnóstico mostró "CONSUMO ACTIVA SENCILLA" con números
            match_kwh = re.search(r'CONSUMO ACTIVA SENCILLA\s*[\d\.]+\s*[\d\.]+\s*([\d\.]+)', bloque, re.IGNORECASE)
            if match_kwh:
                consumo_kwh = match_kwh.group(1)
        
        if num_cliente:
            datos = {
                "archivo": archivo_nombre,
                "tipo": "INDIVIDUAL",
                "nombre_cliente": nombre_cliente[:60],
                "direccion": direccion,
                "num_cliente": num_cliente,
                "nit_empresa_aseo": nit_aseo,
                "fecha_pago_oportuno": fecha_pago,
                "fecha_suspension": "No visible",
                "total_factura": limpiar_numero(total_energia),
                "total_energia": limpiar_numero(total_energia),
                "total_aseo": limpiar_numero(total_aseo) if total_aseo else 0,
                "consumo_kwh": limpiar_numero(consumo_kwh) if consumo_kwh else None
            }
            
            print(f"   👤 Cliente: {datos['nombre_cliente'][:50]}")
            print(f"   🆔 N° Cliente: {datos['num_cliente']}")
            print(f"   💰 Total factura: ${formatear_numero(datos['total_factura'])}")
            print(f"   🗑️ Total aseo: ${formatear_numero(datos['total_aseo'])}")
            print(f"   🏢 NIT Aseo: {datos['nit_empresa_aseo']}")
            
            resultados.append(datos)
    
    return resultados

def detectar_tipo_factura(ruta_pdf):
    texto = leer_texto_de_pdf(ruta_pdf)
    if "CONSUMOS TRASPASADOS" in texto:
        return "consolidada"
    return "individual"


def procesar_factura_en_memoria(nombre_archivo, file_bytes):
    with io.BytesIO(file_bytes) as buffer:
        tipo = detectar_tipo_factura(buffer)
        buffer.seek(0)
        if tipo == "consolidada":
            return extraer_facturas_industriales(buffer, nombre_archivo)
        return extraer_facturas_individuales(buffer, nombre_archivo)


def procesar_pdfs_en_memoria(archivos):
    resultados = []
    for archivo in archivos:
        if not archivo or not getattr(archivo, "filename", None):
            continue
        contenido = archivo.read()
        if not contenido:
            continue
        resultados.extend(procesar_factura_en_memoria(archivo.filename, contenido))
    return resultados


def aplicar_estilos_encabezado(writer, hoja_nombre="Sheet1"):
    hoja = writer.sheets.get(hoja_nombre)
    if hoja is None:
        return
    header_fill = PatternFill(start_color="C6F6D5", end_color="C6F6D5", fill_type="solid")
    header_font = Font(color="003300", bold=True)
    header_alignment = Alignment(horizontal="center", vertical="center")
    for celda in hoja[1]:
        celda.fill = header_fill
        celda.font = header_font
        celda.alignment = header_alignment


def exportar_a_excel_bytes(resultados):
    if not resultados:
        return None

    df = pd.DataFrame(resultados)
    columnas = ["archivo", "tipo", "nombre_cliente", "direccion", "num_cliente", "nit_empresa_aseo", 
                "fecha_pago_oportuno", "fecha_suspension", "total_factura", "total_energia", 
                "total_aseo", "consumo_kwh"]
    df = df[[col for col in columnas if col in df.columns]]

    for col in ["total_factura", "total_energia", "total_aseo", "consumo_kwh"]:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: f"{x:,.0f}".replace(",", ".") if isinstance(x, (int, float)) else x)

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Facturas")
        aplicar_estilos_encabezado(writer, hoja_nombre="Facturas")
    buffer.seek(0)
    return buffer


def exportar_a_excel(resultados, nombre_salida="facturas_enel_completo.xlsx"):
    if not resultados:
        print("❌ No hay datos para exportar")
        return
    
    df = pd.DataFrame(resultados)
    
    columnas = ["archivo", "tipo", "nombre_cliente", "direccion", "num_cliente", "nit_empresa_aseo", 
                "fecha_pago_oportuno", "fecha_suspension", "total_factura", "total_energia", 
                "total_aseo", "consumo_kwh"]
    df = df[[col for col in columnas if col in df.columns]]
    
    for col in ["total_factura", "total_energia", "total_aseo", "consumo_kwh"]:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: f"{x:,.0f}".replace(",", ".") if isinstance(x, (int, float)) else x)
    
    with pd.ExcelWriter(nombre_salida, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Facturas")
        aplicar_estilos_encabezado(writer, hoja_nombre="Facturas")
    
    print(f"\n{'='*80}")
    print(f"✅ ¡ÉXITO! Se exportaron {len(resultados)} facturas")
    print(f"📁 Archivo guardado: {nombre_salida}")
    print(f"\n📊 RESUMEN:")
    print(df.to_string())
    
    return df

if __name__ == "__main__":
    carpeta = Path(".")
    pdfs = list(carpeta.glob("*.pdf"))
    
    if not pdfs:
        print("❌ No se encontraron archivos PDF")
    else:
        todos_resultados = []
        
        for pdf in pdfs:
            tipo = detectar_tipo_factura(pdf)
            if tipo == "consolidada":
                resultados = extraer_facturas_industriales(pdf)
            else:
                resultados = extraer_facturas_individuales(pdf)
            todos_resultados.extend(resultados)
        
        if todos_resultados:
            print(f"\n📊 Total facturas procesadas: {len(todos_resultados)}")
            input("\n⚠️ Cierra el archivo Excel si está abierto y presiona ENTER...")
            df = exportar_a_excel(todos_resultados)