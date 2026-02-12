import zipfile
import xml.etree.ElementTree as ET
import os
import re

def parse_xlsx(file_path):
    print(f"\n--- Analiza pliku: {os.path.basename(file_path)} ---")
    try:
        with zipfile.ZipFile(file_path, 'r') as z:
            # 1. Load Shared Strings (if exists)
            shared_strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                with z.open('xl/sharedStrings.xml') as f:
                    tree = ET.parse(f)
                    root = tree.getroot()
                    # Namespace map usually needed, but let's try simple tag search
                    # tags like {http://schemas.openxmlformats.org/spreadsheetml/2006/main}si
                    for si in root: # iterate children
                        t_val = ""
                        # find <t> inside <si>
                        for child in si:
                            if child.tag.endswith('t'):
                                t_val += child.text or ""
                            # sometimes rich text <r><t>...
                            for r in child:
                                if r.tag.endswith('t'):
                                    t_val += r.text or ""
                        shared_strings.append(t_val)
            
            print(f"Znaleziono {len(shared_strings)} wspólnych ciągów znaków (shared strings).")

            # 2. Iterate Sheets
            # Find sheet mapping in workbook.xml is cleaner, but let's just grab xl/worksheets/sheet*.xml
            sheet_files = [n for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml')]
            sheet_files.sort()
            
            for sheet_file in sheet_files:
                print(f"\nArkusz: {sheet_file}")
                with z.open(sheet_file) as f:
                    tree = ET.parse(f)
                    root = tree.getroot()
                    # Rows are usually {namespace}row
                    # Cells are {namespace}c
                    
                    rows_data = []
                    # Namespace handling hack
                    ns = re.match(r'\{.*\}', root.tag).group(0) if root.tag.startswith('{') else ''
                    
                    rows = root.findall(f'.//{ns}row')
                    for row in rows[:5]: # First 5 rows only for preview
                        row_vals = []
                        cells = row.findall(f'{ns}c')
                        for c in cells:
                            t_attr = c.get('t') # type: 's' for shared string
                            v_tag = c.find(f'{ns}v')
                            val = v_tag.text if v_tag is not None else ""
                            
                            if t_attr == 's' and val.isdigit():
                                idx = int(val)
                                if idx < len(shared_strings):
                                    val = shared_strings[idx]
                            
                            row_vals.append(val)
                        rows_data.append(row_vals)
                    
                    # Display table
                    for i, r in enumerate(rows_data):
                        print(f"Row {i+1}: {r}")

    except Exception as e:
        print(f"Błąd parsowania {file_path}: {e}")

files = ['Lubelskie.xlsx', 'Nawigacja strony.xlsx']
for f in files:
    parse_xlsx(os.path.join('/home/duch/projekt-zamki/public', f))

