import os
import sys
import json
import re

base_dir = os.path.dirname(os.path.abspath(__file__))

def extract_page_signature(filename):
    normalized = filename.replace('״', '"').replace('”', '"').strip()
    match = re.search(r'([א-ת]{1,3})\s+ע"?[אב]', normalized)
    if match:
        page_num = match.group(1)
        page_amud = 'עא' if 'א' in match.group(0) else 'עב'
        return f"{page_num} {page_amud}"
    return None

def parse_mapping_text(content):
    sections = {'gemara': '', 'rashi': [], 'tosafot': []}
    curr = 'gemara'
    for line in content.splitlines():
        trimmed = line.strip()
        if trimmed == '[גמרא]':
            curr = 'gemara'
        elif trimmed == '[רש"י]':
            curr = 'rashi'
        elif trimmed == '[תוספות]':
            curr = 'tosafot'
        else:
            if curr == 'gemara':
                sections['gemara'] += line + '\n'
            elif curr == 'rashi':
                if trimmed: sections['rashi'].append(trimmed)
            elif curr == 'tosafot':
                if trimmed: sections['tosafot'].append(trimmed)
    return sections

def extract_keys_from_mapping(rashi_arr, tosafot_arr):
    rashi_keys = []
    tosafot_keys = []
    for idx, line in enumerate(rashi_arr):
        m = re.search(r'\*\*(.*?)\*\*', line)
        if m:
            clean_key = re.sub(r'[.:.–-]$', '', m.group(1)).strip()
            rashi_keys.append({'cleanKey': clean_key, 'index': idx})
    for idx, line in enumerate(tosafot_arr):
        m = re.search(r'\*\*(.*?)\*\*', line)
        if m:
            clean_key = re.sub(r'[.:.–-]$', '', m.group(1)).strip()
            tosafot_keys.append({'cleanKey': clean_key, 'index': idx})
    return {'rashiKeys': rashi_keys, 'tosafotKeys': tosafot_keys}

def generate_content():
    library = {'gemara': {}, 'other': {}}

    for root, dirs, files in os.walk(base_dir):
        rel_path = os.path.relpath(root, base_dir)
        if rel_path == '.':
            continue
        parts = rel_path.split(os.sep)
        section = parts[0]
        
        if section == 'גמרות' and len(parts) >= 2:
            subfolder = parts[1]
            if subfolder not in library['gemara']:
                library['gemara'][subfolder] = {'pages': {}}
            
            for f in files:
                page_sig = extract_page_signature(f)
                if page_sig:
                    if page_sig not in library['gemara'][subfolder]['pages']:
                        library['gemara'][subfolder]['pages'][page_sig] = {
                            'text': '', 'rashi': [], 'tosafot': [], 'image': '', 'parsedMapping': None
                        }
                    file_rel_path = os.path.join(rel_path, f).replace('\\', '/')
                    if f.lower().endswith('.png') or f.lower().endswith('.jpg'):
                        library['gemara'][subfolder]['pages'][page_sig]['image'] = file_rel_path
                    elif f.lower().endswith('.txt') and not f.endswith('1.txt'):
                        full_path = os.path.join(root, f)
                        with open(full_path, 'r', encoding='utf-8', errors='ignore') as fp:
                            txt_content = fp.read()
                        parsed = parse_mapping_text(txt_content)
                        library['gemara'][subfolder]['pages'][page_sig]['text'] = parsed['gemara']
                        library['gemara'][subfolder]['pages'][page_sig]['rashi'] = parsed['rashi']
                        library['gemara'][subfolder]['pages'][page_sig]['tosafot'] = parsed['tosafot']
                        library['gemara'][subfolder]['pages'][page_sig]['parsedMapping'] = extract_keys_from_mapping(parsed['rashi'], parsed['tosafot'])

        elif section in ['ירושלמי', 'כללי', 'מדרש איכה רבה', 'מזמורי תהילים', 'קינות']:
            if section not in library['other']:
                library['other'][section] = {}
            for f in files:
                if f.endswith('.txt'):
                    doc_name = f[:-4]
                    full_path = os.path.join(root, f)
                    with open(full_path, 'r', encoding='utf-8', errors='ignore') as fp:
                        txt_content = fp.read()
                    library['other'][section][doc_name] = {'content': txt_content}

    data_to_save = {
        'library': library,
        'bgImage': 'תמונות/רקע.PNG',
        'logoImage': 'תמונות/אייקון.png'
    }

    content_json_path = os.path.join(base_dir, 'content.json')
    with open(content_json_path, 'w', encoding='utf-8') as out:
        json.dump(data_to_save, out, ensure_ascii=False, indent=2)

    print("Generated content.json successfully!")
    print("Gemara tractates:", list(library['gemara'].keys()))
    print("Other categories:", list(library['other'].keys()))
    print("Total size of content.json:", os.path.getsize(content_json_path), "bytes")

if __name__ == '__main__':
    generate_content()
