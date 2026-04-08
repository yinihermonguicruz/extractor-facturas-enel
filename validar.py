import re
import pdfplumber
import pandas as pd
from pathlib import Path

def extraer_y_validar(ruta_pdf):
    """Extrae datos y muestra validación"""
    
    print(f"\n{'='*80}")
    print(f"📄 VALIDANDO: {ruta_pdf.name}")
    print('='*80)
    
    texto_completo = ""
    with pdfplumber.open(ruta_pdf) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if texto:
                texto_completo += texto + "\n"
    
    # Dividir por facturas (patrón: número como 64.x)
    facturas = re.split(r'(?=\n\d{2}\.\d+\s*\n)', texto_completo)
    
    resultados = []
    
    for i, bloque in enumerate(facturas):
        if len(bloque.strip()) < 300:
            continue
            
        print(f"\n{'─'*60}")
        print(f"📑 FACTURA #{i+1}")
        print('─'*60)
        
        # Extraer datos
        num_cliente = re.search(r'(\d{9,10}-\d)', bloque)
        nombre = re.search(r'\d{9,10}-\d\s*\n\s*([A-Z\s]+)(?:\n|$)', bloque)
        total = re.search(r'SUBTOTAL CONSUMOS:\s*\$?([\d\.]+)', bloque)
        if not total:
            total = re.search(r'\$785,09\s*\n\s*\$([\d\.]+)', bloque)
        aseo = re.search(r'ASEO[^\$]*\$(\d{1,3}\.\d{3})', bloque)
        nit = re.search(r'(\d{3}\.\d{3}\d{3}-\d)', bloque)
        
        # Mostrar resultados de extracción
        print(f"  🆔 Número Cliente: {num_cliente.group(1) if num_cliente else '❌ NO ENCONTRADO'}")
        print(f"  👤 Nombre: {nombre.group(1).strip()[:50] if nombre else '❌ NO ENCONTRADO'}")
        print(f"  💰 Total Energía: ${total.group(1) if total else '❌ NO ENCONTRADO'}")
        print(f"  🗑️ Total Aseo: ${aseo.group(1) if aseo else '⚠️ NO ENCONTRADO'}")
        print(f"  🏢 NIT Cliente: {nit.group(1) if nit and nit.group(1) != '860.063.875-8' else '⚠️ NO APLICA'}")
        
        # Validar si los datos parecen correctos
        validacion = []
        if num_cliente:
            validacion.append("✅")
        else:
            validacion.append("❌")
        
        if total:
            # Verificar que el total sea razonable
            valor = float(total.group(1).replace('.', ''))
            if 10000 < valor < 100000000:
                validacion.append("✅")
            else:
                validacion.append("⚠️")
        else:
            validacion.append("❌")
        
        print(f"\n  📊 VALIDACIÓN: {' '.join(validacion)}")
        
        # Mostrar fragmento del texto para verificar manualmente
        print(f"\n  📝 Fragmento de la factura (primeros 300 caracteres):")
        print(f"  {bloque[:300].replace(chr(10), ' ')}...")
        
        if num_cliente and total:
            resultados.append({
                "archivo": ruta_pdf.name,
                "factura": i+1,
                "nombre": nombre.group(1).strip()[:50] if nombre else "N/D",
                "num_cliente": num_cliente.group(1),
                "total_energia": total.group(1) if total else "N/D",
                "total_aseo": aseo.group(1) if aseo else "0"
            })
    
    return resultados

# --- EJECUTAR VALIDACIÓN ---
if __name__ == "__main__":
    carpeta = Path(".")
    pdfs = list(carpeta.glob("*.pdf"))
    
    if not pdfs:
        print("❌ No se encontraron PDFs")
    else:
        todos = []
        for pdf in pdfs:
            resultados = extraer_y_validar(pdf)
            todos.extend(resultados)
        
        print(f"\n{'='*80}")
        print(f"📊 RESUMEN TOTAL: {len(todos)} facturas procesadas")
        print('='*80)
        
        if todos:
            df = pd.DataFrame(todos)
            print("\n📋 VISTA PREVIA DE DATOS EXTRAÍDOS:")
            print(df.to_string())
            
            # Guardar respaldo
            df.to_excel("validacion_facturas.xlsx", index=False)
            print(f"\n✅ Respaldo guardado en 'validacion_facturas.xlsx'")