import pdfplumber
import re
from pathlib import Path

with pdfplumber.open("enel-3.pdf") as pdf:
    texto = pdf.pages[0].extract_text()
    
    print("="*60)
    print("TODOS LOS NÚMEROS ENCONTRADOS:")
    print("="*60)
    
    # Buscar todos los números con formato de dinero
    numeros = re.findall(r'\$(\d{1,3}(?:\.\d{3})*)', texto)
    
    for i, num in enumerate(numeros):
        print(f"{i+1}. ${num}")
    
    print("\n" + "="*60)
    print("VALORES CERCANOS A 157.877:")
    print("="*60)
    
    for num in numeros:
        num_limpio = int(num.replace('.', ''))
        if 150000 < num_limpio < 160000:
            print(f"💰 ENCONTRADO: ${num} -> {num_limpio}")
    
    print("\n" + "="*60)
    print("LÍNEAS QUE CONTIENEN 'SERVICIOS AMBIENTALES':")
    print("="*60)
    
    for linea in texto.split('\n'):
        if 'SERVICIOS AMBIENTALES' in linea:
            print(f"Línea: {linea}")
            # Buscar números en esta línea
            nums = re.findall(r'\$(\d{1,3}(?:\.\d{3})*)', linea)
            if nums:
                print(f"  Números en esta línea: {nums}")