
import zipfile
import xml.etree.ElementTree as ET
import os
import re
import json

def col_str_to_index(col_str):
    """Konwertuje literę kolumny (np. 'A', 'AA') na indeks 0-based."""
    idx = 0
    for char in col_str:
        idx = idx * 26 + (ord(char.upper()) - ord('A') + 1)
    return idx - 1

def parse_coords(coords_str):
    """
    Parsuje współrzędne w różnych formatach:
    1. DMS: 51°10′37″N 22°16′57″E
    2. Decimal: 51.911704, 23.611021
    """
    if not coords_str or not isinstance(coords_str, str):
        return None, None
    
    # Próba 1: Format dziesiętny (lat, lng)
    if ',' in coords_str:
        try:
            parts = [float(x.strip()) for x in coords_str.replace("°", "").split(',')]
            if len(parts) >= 2:
                return parts[0], parts[1]
        except ValueError:
            pass # Idź dalej

    # Próba 2: DMS
    dms_str = coords_str.replace('′', "'").replace('″', '"').replace("’", "'").replace("”", '"')
    parts = re.findall(r'(\d+)[°\s]+(\d+)[\'\s]+([\d\.,]+)["\s]*([NSWE]?)', dms_str)
    
    if len(parts) >= 2:
        coords = []
        for p in parts[:2]: # Bierzemy pierwsze dwie pary (Lat, Lng)
            deg, min, sec, direction = p
            dd = float(deg) + float(min)/60 + float(sec.replace(',', '.'))/3600
            if direction in ['S', 'W']:
                dd *= -1
            coords.append(dd)
        
        # Jeśli nie było kierunków, zakładamy N i E dla Polski, ale tutaj regex wymagałby dopasowania.
        # Jeśli regex złapał bez kierunku (pusty string w group 4), to ok.
        return coords[0], coords[1]

    # Próba 3: Dziesiętny w jednym stringu "52.123 21.123"
    try:
        parts = coords_str.split()
        if len(parts) == 2:
             return float(parts[0]), float(parts[1])
    except ValueError:
        pass

    print(f"Ostrzeżenie: Nieznany format współrzędnych: '{coords_str}'")
    return None, None

def get_shared_strings(z):
    shared_strings = []
    if 'xl/sharedStrings.xml' in z.namelist():
        with z.open('xl/sharedStrings.xml') as f:
            tree = ET.parse(f)
            root = tree.getroot()
            ns = re.match(r'\{.*\}', root.tag).group(0) if root.tag.startswith('{') else ''
            for si in root.findall(f'{ns}si'):
                t_val = ""
                t_node = si.find(f'{ns}t')
                if t_node is not None: t_val += t_node.text or ""
                for r in si.findall(f'{ns}r'):
                    t_rt = r.find(f'{ns}t')
                    if t_rt is not None: t_val += t_rt.text or ""
                shared_strings.append(t_val)
    return shared_strings

def extract_rows(z, sheet_filename, shared_strings):
    rows_data = []
    with z.open(sheet_filename) as f:
        tree = ET.parse(f)
        root = tree.getroot()
        ns = re.match(r'\{.*\}', root.tag).group(0) if root.tag.startswith('{') else ''
        
        sheet_data = root.find(f'{ns}sheetData')
        if sheet_data is None: return []

        for row in sheet_data.findall(f'{ns}row'):
            # Znajdź max indeks kolumny w tym wierszu
            cells = row.findall(f'{ns}c')
            if not cells: continue
            
            # Parsujemy komórki i wstawiamy pod odpowiedni indeks
            parsed_cells = {}
            max_idx = 0
            
            for c in cells:
                r_attr = c.get('r') # np. "A1", "AB12"
                if not r_attr: continue # Skip if no address (shouldnt happen)
                
                # Wyciągnij litery kolumny
                col_letters = "".join(filter(str.isalpha, r_attr))
                col_idx = col_str_to_index(col_letters)
                max_idx = max(max_idx, col_idx)
                
                t_attr = c.get('t')
                v_tag = c.find(f'{ns}v')
                val = v_tag.text if v_tag is not None else ""
                
                if t_attr == 's' and val.isdigit():
                    idx = int(val)
                    if idx < len(shared_strings):
                        val = shared_strings[idx]
                
                parsed_cells[col_idx] = val
            
            # Tworzymy listę wartości (wypełnioną pustymi stringami tam gdzie brak danych)
            row_vals = [''] * (max_idx + 1)
            for idx, val in parsed_cells.items():
                row_vals[idx] = val
                
            rows_data.append(row_vals)
    return rows_data

def map_status(status_code):
    """Maps numeric status codes to text descriptions."""
    mapping = {
        1: "zachowany",
        2: "zachowany przebudowany",
        3: "całkowicie przebudowany",
        4: "ruina",
        5: "pozostałości"
    }
    # Handle string inputs that might look like numbers (e.g. "1" or "1.0")
    try:
        val = float(status_code)
        code = int(val)
        return mapping.get(code, str(status_code))
    except (ValueError, TypeError):
        return str(status_code)

def process_file(filepath):
    print(f"Przetwarzanie pliku: {filepath}")
    if not os.path.exists(filepath):
        return []

    castles = []
    
    with zipfile.ZipFile(filepath, 'r') as z:
        print(f"Pliki w ZIP: {z.namelist()[:5]}...") 
        shared_strings = get_shared_strings(z)
        print(f"Shared strings count: {len(shared_strings)}")
        
        sheet1 = 'xl/worksheets/sheet1.xml'
        if sheet1 not in z.namelist():
            sheets = [n for n in z.namelist() if n.startswith('xl/worksheets/sheet')]
            sheet1 = sheets[0] if sheets else None
        
        print(f"Używany arkusz: {sheet1}")
        if not sheet1: return []

        rows = extract_rows(z, sheet1, shared_strings)
        print(f"Wyciągnięto wierszy: {len(rows)}")
        if len(rows) < 2: return []
            
        # Nagłówki wiersz 0
        headers = [str(h).lower().strip() for h in rows[0]]
        print(f"Nagłówki: {headers}")
        
        try:
            col_map = {
                'name': headers.index('nazwa'),
                'city': headers.index('misto') if 'misto' in headers else headers.index('miasto'),
                'region': headers.index('województwo'),
                'country': headers.index('kraj'),
                'coords': headers.index('współrzedne'),
                'desc': headers.index('komentarz') if 'komentarz' in headers else -1,
                'status': headers.index('aktualny stan') if 'aktualny stan' in headers else -1,
                'img': headers.index('strona internetowa') if 'strona internetowa' in headers else -1 # Tymczasowo mapujemy link do wiki jako img source placeholder
            }
        except ValueError as e:
            print(f"Pominięto, brak kolumny: {e}")
            return []

        for r_idx, row in enumerate(rows[1:]): 
            # Upewnij się, że wiersz jest wystarczająco długi
            if len(row) <= max(col_map.values()):
                row += [''] * (max(col_map.values()) - len(row) + 1)

            try:
                name = row[col_map['name']]
                if not name: continue 
                
                coords_raw = row[col_map['coords']]
                
                # Manual fixes for known errors
                FIX_COORDS = {
                    "Pałac w Dąbrowicy": (51.2705, 22.4542), # Dąbrowica 130a, Lubelskie
                }
                
                if name in FIX_COORDS:
                    lat, lng = FIX_COORDS[name]
                else:
                    lat, lng = parse_coords(coords_raw)
                
                # Domyślne współrzędne dla braku danych (centrum Lublina), żeby mapa działała, ale oznaczmy to
                if lat is None:
                    lat, lng = 0, 0
                
                # Wyciągnij link do wiki, może się przydać
                wiki_link = row[col_map['img']] if col_map['img'] != -1 else ""

                castle = {
                    "id": f"c_{r_idx}",
                    "name": name,
                    "city": row[col_map['city']],
                    "region": row[col_map['region']].lower(),
                    "country": row[col_map['country']],
                    "continent": "Europa",
                    "location": {
                        "lat": lat,
                        "lng": lng,
                        "raw": coords_raw
                    },
                    "description": row[col_map['desc']] if col_map['desc'] != -1 else "",
                    "status": map_status(row[col_map['status']]) if col_map['status'] != -1 else "",
                    "link": wiki_link,
                    "images": [] # Placeholder for future gallery images
                }
                castles.append(castle)
            except Exception as e:
                print(f"Błąd wiersza {r_idx}: {e}")
                continue

    return castles

def main():
    files = ['Lubelskie.xlsx'] # W przyszłości lista z directory
    base_dir = '/home/duch/projekt-zamki'
    data_raw_dir = os.path.join(base_dir, 'data_raw')
    all_castles = []
    
    for f in files:
        path = os.path.join(data_raw_dir, f)
        all_castles.extend(process_file(path))
        
    out_path = os.path.join(base_dir, 'public_html/data/castles.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(all_castles, f, ensure_ascii=False, indent=2)
        
    print(f"Zapisano {len(all_castles)} zamków do {out_path}")

if __name__ == "__main__":
    main()
