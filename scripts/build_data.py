import zipfile
import xml.etree.ElementTree as ET
import json
import re
import os

def dms_to_dd(dms_str):
    """Converts DMS string (e.g. 51°10′37″N) to decimal degrees."""
    if not dms_str or not isinstance(dms_str, str):
        return 0.0
    
    # Normalize: replace comma with dot, remove extra spaces
    dms_str = dms_str.replace(',', '.').strip()
    
    # Regex for one coordinate component
    # Matches: 51°10′37″N or 51°10'37"N etc.
    # We expect pairs in the input, but this helper might assist.
    # better to parse the full string pair if possible, but let's try to pass individual components if needed.
    # However, the input is usually "51°10′37″N 22°16′57″E"
    
    return 0.0

def parse_full_coord(coord_str):
    """
    Parses string like "51°10′37″N 22°16′57″E" into (lat, lng).
    Returns (0.0, 0.0) on failure.
    """
    if not coord_str:
        return 0.0, 0.0

    # Normalize
    s = coord_str.replace(',', '.').replace("''", '"')
    
    # Pattern to find all numbers and directions
    # Looking for groups of: degrees, minutes, seconds, direction
    # Regex: (\d+)[°\s]+(\d+)['′\s]+(\d+(?:\.\d+)?)["″\s]*([NSEW])
    
    # 1. DMS: 51°10'30"N
    pattern_dms = r'(\d+)[°\s]+(\d+)[\'′’\s]+(\d+(?:\.\d+)?)["″”\s]*([NSEW])'
    matches_dms = re.findall(pattern_dms, s, re.IGNORECASE)
    
    if matches_dms:
        lat, lng = 0.0, 0.0
        for deg, mn, sec, direction in matches_dms:
            val = float(deg) + float(mn)/60 + float(sec)/3600
            direction = direction.upper()
            if direction == 'S' or direction == 'W': val = -val
            if direction in ['N', 'S']: lat = val
            else: lng = val
        return lat, lng

    # 2. DM: 51°1.429'N
    pattern_dm = r'(\d+)[°\s]+(\d+(?:\.\d+)?)[\'′’\s]+([NSEW])'
    matches_dm = re.findall(pattern_dm, s, re.IGNORECASE)
    
    if matches_dm:
        lat, lng = 0.0, 0.0
        for deg, mn, direction in matches_dm:
            val = float(deg) + float(mn)/60
            direction = direction.upper()
            if direction == 'S' or direction == 'W': val = -val
            if direction in ['N', 'S']: lat = val
            else: lng = val
        return lat, lng

    return 0.0, 0.0

def parse_xlsx(file_path):
    print(f"Reading {file_path}...")
    castles = []
    
    try:
        with zipfile.ZipFile(file_path, 'r') as z:
            # 1. Load Shared Strings
            shared_strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                with z.open('xl/sharedStrings.xml') as f:
                    tree = ET.parse(f)
                    root = tree.getroot()
                    ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                    # Fallback if namespace fails or changes, but typically it is this.
                    # Or just iterate all
                    
                    for si in root.findall('.//{*}si'):
                        t_val = ""
                        for t in si.findall('.//{*}t'):
                            t_val += t.text or ""
                        shared_strings.append(t_val)
            
            # 2. Parse Sheet 1
            sheet_file = 'xl/worksheets/sheet1.xml'
            if sheet_file not in z.namelist():
                print("Sheet1 not found!")
                return []
                
            with z.open(sheet_file) as f:
                tree = ET.parse(f)
                root = tree.getroot()
                
                rows = root.findall('.//{*}row')
                
                # Skip header (row 1)
                for i, row in enumerate(rows):
                    if i == 0: continue 
                    
                    cells = row.findall('.//{*}c')
                    row_vals = {} # map col index to value
                    
                    for c in cells:
                        r_attr = c.get('r') # e.g. A1, B2. We need to extract column letter/index.
                        # Simple alphanumeric split
                        col_letter = "".join(filter(str.isalpha, r_attr))
                        # Convert column letter to 0-based index: A->0, B->1...
                        col_idx = 0
                        for char in col_letter:
                            col_idx = col_idx * 26 + (ord(char.upper()) - ord('A') + 1)
                        col_idx -= 1
                        
                        t_attr = c.get('t')
                        v_tag = c.find('.//{*}v')
                        val = v_tag.text if v_tag is not None else ""
                        
                        if t_attr == 's' and val.isdigit():
                            s_idx = int(val)
                            if s_idx < len(shared_strings):
                                val = shared_strings[s_idx]
                        
                        row_vals[col_idx] = val.strip()
                    
                    # Mapping based on observation:
                    # 0: lp
                    # 1: name (Zamek w...)
                    # 2: city
                    # 3: region (lubelskie)
                    # 4: country (Polska)
                    # 5: address (implied)
                    # 6: coords (51°...)
                    # 7: link (url)
                    # 8: status code? (2.0)
                    # 9: hotel?
                    # 10: description/visiting info
                    
                    # Validation: assume Name is present
                    if 1 not in row_vals or not row_vals[1]:
                        continue
                        
                    name = row_vals.get(1, "Nieznany")
                    city = row_vals.get(2, "")
                    region = row_vals.get(3, "lubelskie") 
                    country = row_vals.get(4, "Polska")
                    
                    # Corrected mapping:
                    # 5: Comment?
                    # 6: Address
                    # 7: Coords
                    # 8: Link
                    # 9: Status
                    # 10: Hotel
                    # 11: Desc
                    
                    address = row_vals.get(6, "")
                    raw_coords = row_vals.get(7, "")
                    lat, lng = parse_full_coord(raw_coords)
                    
                    link = row_vals.get(8, "")
                    status = row_vals.get(9, "1.0")
                    desc = row_vals.get(11, "") # Visiting info
                    
                    castle = {
                        "id": f"c_{len(castles)}",
                        "name": name,
                        "city": city,
                        "region": region.lower(),
                        "country": country,
                        "continent": "Europa",
                        "location": {
                            "lat": lat,
                            "lng": lng,
                            "raw": raw_coords
                        },
                        "description": desc,
                        "status": status,
                        "link": link
                    }
                    castles.append(castle)

    except Exception as e:
        print(f"Error parsing xlsx: {e}")
        import traceback
        traceback.print_exc()

    return castles

def main():
    folder = 'public'
    files = ['Lubelskie.xlsx']
    
    all_data = []
    
    for f in files:
        path = os.path.join(folder, f)
        if os.path.exists(path):
            data = parse_xlsx(path)
            print(f"Parsed {len(data)} castles from {f}")
            all_data.extend(data)
        else:
            print(f"File not found: {path}")

    # Re-index IDs
    for i, c in enumerate(all_data):
        c['id'] = f"c_{i}"

    out_path = os.path.join(folder, 'data', 'castles.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=4)
    print(f"Saved {len(all_data)} castles to {out_path}")

if __name__ == '__main__':
    main()
