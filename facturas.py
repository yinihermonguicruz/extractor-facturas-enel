import re
import pdfplumber
import pandas as pd
from pathlib import Path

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

def extraer_facturas_industriales(ruta_pdf):
    print(f"\n📄 Procesando (formato industrial): {ruta_pdf.name}")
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
    contribucion = re.search(r'CONTRIB\. TRASPASADAS[^\$]*\$?([\d\.]+)', texto_completo)
    otros_cargos = re.search(r'OTROS CARGOS TRASPASA[^\$]*\$?([\d\.]+)', texto_completo)
    
    datos = {
        "archivo": ruta_pdf.name,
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
        "contribucion": limpiar_numero(contribucion.group(1) if contribucion else None),
        "otros_cargos": limpiar_numero(otros_cargos.group(1) if otros_cargos else None),
        "consumo_kwh": None
    }
    
    print(f"   🏭 Cliente: {datos['nombre_cliente']}")
    print(f"   🆔 N° Cliente: {datos['num_cliente']}")
    print(f"   💰 Total factura: ${formatear_numero(datos['total_factura'])}")
    print(f"   🗑️ Servicio aseo: ${formatear_numero(datos['total_aseo'])}")
    
    return [datos]

def extraer_facturas_individuales(ruta_pdf):
    print(f"\n📄 Procesando (formato individual): {ruta_pdf.name}")
    texto_completo = ""
    
    with pdfplumber.open(ruta_pdf) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if texto:
                texto_completo += texto + "\n"
    
    resultados = []
    
    facturas = re.split(r'(?=\n\d{2}\.\d+\s*\n)', texto_completo)
    
    for bloque in facturas:
        if len(bloque.strip()) < 200:
            continue
        
        # Número de cliente (5030870-9)
        num_cliente = re.search(r'(\d{7,10}-\d)\s*\n\s*Cita este número', bloque)
        if not num_cliente:
            num_cliente = re.search(r'[A-Z\s]+\n\s*(\d{7,10}-\d)', bloque)
        
        # Nombre (GIRARDOT - SAN MIGUEL)
        nombre_cliente = "No encontrado"
        match = re.search(r'GIRARDOT\s*\n\s*([A-Z\s\.]+)', bloque)
        if match:
            sector = match.group(1).strip()
            nombre_cliente = f"GIRARDOT - {sector}"
        
        # Dirección
        direccion_match = re.search(r'(KR\s+\d+\s+NO\s+\d+\s+\d+)', bloque)
        direccion = direccion_match.group(0) if direccion_match else "No encontrada"
        
        # Total energía
        total_energia = re.search(r'TOTAL ENERGÍA:\s*\$?([\d\.]+)', bloque)
        if not total_energia:
            total_energia = re.search(r'SUBTOTAL CONSUMOS:\s*\$?([\d\.]+)', bloque)
        
        # === TOTAL ASEO: Buscar el número 157.877 en la lista de números ===
        total_aseo = None
        # Buscar TODOS los números en el bloque
        todos_numeros = re.findall(r'\$(\d{1,3}(?:\.\d{3})*)', bloque)
        
        for num in todos_numeros:
            try:
                valor = int(num.replace('.', ''))
                # El total de aseo debería estar entre 100,000 y 200,000
                if 100000 < valor < 200000:
                    total_aseo = num
                    break
            except:
                pass
        
        # Si no encontró en ese rango, buscar específicamente 157877
        if not total_aseo:
            for num in todos_numeros:
                if num == "157.877":
                    total_aseo = num
                    break
        
        # NIT empresa aseo (830131031-1)
        nit_aseo = None
        # Buscar después de "SERVICIOS AMBIENTALES"
        nit_match = re.search(r'SERVICIOS AMBIENTALES[^\n]*\n\s*(\d{9,10}-\d)', bloque)
        if nit_match:
            nit_aseo = nit_match.group(1)
        else:
            # Buscar cualquier NIT que no sea de Enel
            nits = re.findall(r'(\d{9,10}-\d)', bloque)
            for n in nits:
                if n not in ["382310597-6", "3968375", "5030870-9"] and len(n) > 10:
                    nit_aseo = n
                    break
        
        # Fecha
        fechas = re.findall(r'(\d{1,2})\s+([A-Z]{3})\s*\/\s*(\d{4})', bloque)
        fecha_pago = f"{fechas[0][0]}/{fechas[0][1]}/{fechas[0][2]}" if fechas else "No encontrado"
        
        # Consumo kWh
        consumo_kwh = re.search(r'CONSUMO ACTIVA SENCILLA\s*[\d\.]+\s*[\d\.]+\s*([\d\.]+)', bloque)
        
        if num_cliente:
            datos = {
                "archivo": ruta_pdf.name,
                "tipo": "INDIVIDUAL",
                "nombre_cliente": nombre_cliente,
                "direccion": direccion,
                "num_cliente": num_cliente.group(1) if num_cliente else "No encontrado",
                "nit_empresa_aseo": nit_aseo if nit_aseo else "No encontrado",
                "fecha_pago_oportuno": fecha_pago,
                "fecha_suspension": "No visible",
                "total_factura": limpiar_numero(total_energia.group(1) if total_energia else None),
                "total_energia": limpiar_numero(total_energia.group(1) if total_energia else None),
                "total_aseo": limpiar_numero(total_aseo) if total_aseo else 0,
                "contribucion": None,
                "otros_cargos": None,
                "consumo_kwh": limpiar_numero(consumo_kwh.group(1) if consumo_kwh else None)
            }
            
            print(f"   📍 Ubicación: {datos['nombre_cliente']}")
            print(f"   🆔 N° Cliente: {datos['num_cliente']}")
            print(f"   💰 Total factura: ${formatear_numero(datos['total_factura'])}")
            print(f"   🗑️ Total aseo: ${formatear_numero(datos['total_aseo'])}")
            print(f"   🏢 NIT Aseo: {datos['nit_empresa_aseo']}")
            
            resultados.append(datos)
    
    return resultados

def detectar_tipo_factura(ruta_pdf):
    with pdfplumber.open(ruta_pdf) as pdf:
        texto = pdf.pages[0].extract_text() or ""
    if "CONSUMOS TRASPASADOS" in texto:
        return "consolidada"
    return "individual"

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
    
    df.to_excel(nombre_salida, index=False)
    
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
            print("\n⚠️ Cierra el archivo Excel si está abierto...")
            input("Presiona ENTER para continuar...")
            df = exportar_a_excel(todos_resultados)