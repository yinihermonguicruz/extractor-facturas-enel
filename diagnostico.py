import pdfplumber
from pathlib import Path

print("="*80)
print("🔍 DIAGNÓSTICO DE FACTURAS ENEL")
print("="*80)

pdfs = list(Path(".").glob("*.pdf"))

if not pdfs:
    print("❌ No se encontraron archivos PDF en esta carpeta")
    print("💡 Asegúrate de tener los PDFs en la misma carpeta que este script")
else:
    for pdf in pdfs:
        print(f"\n{'='*80}")
        print(f"📄 ARCHIVO: {pdf.name}")
        print('='*80)
        
        with pdfplumber.open(pdf) as archivo:
            print(f"📑 Total de páginas: {len(archivo.pages)}")
            
            for i, pagina in enumerate(archivo.pages):
                texto = pagina.extract_text()
                if texto and len(texto.strip()) > 100:  # Solo páginas con contenido
                    print(f"\n--- 📃 PÁGINA {i+1} ---")
                    print("-" * 50)
                    
                    # Mostrar primeras 800 letras para ver más contexto
                    print("📝 INICIO DE LA PÁGINA:")
                    print(texto[:800])
                    print("-" * 50)
                    
                    # Buscar patrones clave en esta página
                    print("\n🔎 PATRONES ENCONTRADOS EN ESTA PÁGINA:")
                    
                    # Buscar números de cliente (formato: XXX-XXX o XXXXXXXXX-X)
                    import re
                    clientes = re.findall(r'\b(\d{7,10}-\d)\b', texto)
                    if clientes:
                        print(f"   🆔 Números de cliente: {clientes}")
                    
                    # Buscar NITs (formato: XXX.XXX.XXX-X)
                    nits = re.findall(r'\b(\d{3}\.\d{3}\.\d{3}-\d)\b', texto)
                    if nits:
                        print(f"   🏢 NITs encontrados: {nits}")
                    
                    # Buscar totales de energía
                    totales = re.findall(r'\$(\d{1,3}\.\d{3}(?:\.\d{3})?)', texto)
                    if totales:
                        print(f"   💰 Posibles totales: ${', $'.join(totales[:3])}")
                    
                    # Buscar sección ASEO
                    if 'ASEO' in texto:
                        # Extraer línea donde aparece ASEO
                        for linea in texto.split('\n'):
                            if 'ASEO' in linea and '$' in linea:
                                print(f"   🗑️ Línea ASEO encontrada: {linea[:80]}")
                                break
                    
                    # Buscar consumo en kWh
                    consumos = re.findall(r'CONSUMO ACTIVA SENCILLA\s*[\d\.]+\s*[\d\.]+\s*([\d\.]+)', texto)
                    if consumos:
                        print(f"   ⚡ Consumo kWh: {consumos[0]}")
                    
                    print("-" * 50)
                    print("... (página continúa)")
                    
                elif texto and len(texto.strip()) > 0:
                    print(f"\n--- 📃 PÁGINA {i+1} ---")
                    print(f"📝 Contenido breve: {texto[:200]}...")
                
                # Opcional: mostrar cada 3 páginas para no saturar
                if i >= 5:  # Mostrar solo primeras 5 páginas
                    print(f"\n... (mostrando solo primeras 5 páginas de {len(archivo.pages)})")
                    break
        
        print(f"\n{'='*80}")
        input("Presiona ENTER para continuar al siguiente PDF...")

print("\n✅ Diagnóstico completado!")