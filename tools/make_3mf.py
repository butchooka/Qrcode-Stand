#!/usr/bin/env python3
"""
QR-Code-Aufsteller: Bambu-Studio-Projekt (3MF) mit zwei Druckplatten erzeugen.

Nimmt tools/qr_stand_template.3mf als Vorlage (Drucker-, Filament- und Druckeinstellungen,
Plattennamen, Platzierung) und ersetzt die Modelle:
  Platte 1 = Fuß, Platte 2 = Karte

Eingaben sind OpenSCAD-3MF-Exporte je Teil und Farbe (color_part = koerper / motiv).
  Variante farbwechsel: beide Teile Filament 1, Farbwechsel (M600) automatisch an der
                        Unterkante des Motivs je Platte
  Variante ams:         Grundkörper Filament 1, Motiv Filament 2

Nur Python-Standardbibliothek. Aufruf siehe build.bat oder --help.
"""
import argparse
import json
import os
import re
import sys
import uuid
import zipfile

VERT_RE = re.compile(rb'<vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"')
TRI_RE = re.compile(rb'<triangle\s+v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"')
OBJ_RE = re.compile(rb'<object\b.*?</object>', re.S)


def read_mesh(path):
    """Alle Meshes aus einem (OpenSCAD-)3MF lesen und zu einem zusammenfassen."""
    if not path or not os.path.isfile(path):
        return None
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith('.model')]
        data = b''.join(z.read(n) for n in names)
    verts, tris = [], []
    for obj in OBJ_RE.findall(data):
        base = len(verts)
        verts += [(float(a), float(b), float(c)) for a, b, c in VERT_RE.findall(obj)]
        tris += [(int(a) + base, int(b) + base, int(c) + base) for a, b, c in TRI_RE.findall(obj)]
    return (verts, tris) if tris else None


def bbox(meshes):
    pts = [v for m in meshes for v in m[0]]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def mesh_xml(obj_id, name, mesh, off):
    verts, tris = mesh
    out = [f' <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n  <mesh>\n   <vertices>\n']
    out += [f'    <vertex x="{x - off[0]:.6g}" y="{y - off[1]:.6g}" z="{z - off[2]:.6g}"/>\n'
            for x, y, z in verts]
    out.append('   </vertices>\n   <triangles>\n')
    out += [f'    <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in tris]
    out.append('   </triangles>\n  </mesh>\n </object>\n')
    return ''.join(out)


def sub_model(parts_xml):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
            'requiredextensions="p">\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            ' <resources>\n' + parts_xml + ' </resources>\n <build/>\n</model>\n')


def change_z(min_z, layer, first_layer):
    """Oberkante der ersten Schicht, die im Motiv liegt (= Schicht in neuer Farbe)."""
    if min_z <= first_layer + 1e-6:
        return None
    n = round((min_z - first_layer) / layer)
    return round(first_layer + (n + 1) * layer, 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--template', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--mode', choices=['farbwechsel', 'ams'], required=True)
    ap.add_argument('--base-body', required=True)
    ap.add_argument('--base-motif')
    ap.add_argument('--card-body', required=True)
    ap.add_argument('--card-motif')
    ap.add_argument('--title', default='QR-Code-Aufsteller')
    a = ap.parse_args()

    with zipfile.ZipFile(a.template) as z:
        files = {n: z.read(n) for n in z.namelist()}

    settings = json.loads(files['Metadata/project_settings.config'])
    layer = float(settings.get('layer_height', 0.2))
    first = float(settings.get('initial_layer_print_height', layer))
    colours = settings.get('filament_colour', ['#FFFFFF', '#000000'])
    motif_colour = colours[1] if len(colours) > 1 else '#000000'

    main_model = files['3D/3dmodel.model'].decode('utf-8')
    # Platzierung (x, y) der beiden Objekte aus der Vorlage übernehmen
    items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', main_model)
    place = {int(i): [float(v) for v in tr.split()][9:11] for i, tr in items}

    # Objekt 2 = Fuß (Platte 1), Objekt 4 = Karte (Platte 2), wie in der Vorlage
    objects = [
        dict(oid=2, file='3D/Objects/object_1.model', name='Fuss',
             parts=[(1, 'Koerper', read_mesh(a.base_body), 1),
                    (5, 'Motiv', read_mesh(a.base_motif), 1 if a.mode == 'farbwechsel' else 2)]),
        dict(oid=4, file='3D/Objects/object_2.model', name='Karte',
             parts=[(3, 'Koerper', read_mesh(a.card_body), 1),
                    (6, 'Motiv', read_mesh(a.card_motif), 1 if a.mode == 'farbwechsel' else 2)]),
    ]

    resources, build, settings_obj, assemble, gcodes = [], [], [], [], []
    for plate_no, o in enumerate(objects, start=1):
        o['parts'] = [p for p in o['parts'] if p[2]]
        if not o['parts']:
            sys.exit(f"[FEHLER] Kein Mesh für {o['name']} gefunden.")
        lo, hi = bbox([p[2] for p in o['parts']])
        off = [(lo[i] + hi[i]) / 2 for i in range(3)]
        h2 = (hi[2] - lo[2]) / 2
        px, py = place.get(o['oid'], [128.0, 128.0])

        files[o['file']] = sub_model(''.join(mesh_xml(pid, n, m, off) for pid, n, m, _ in o['parts'])).encode()
        comps = ''.join(f'    <component p:path="/{o["file"]}" objectid="{pid}" p:UUID="{uuid.uuid4()}" '
                        f'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' for pid, *_ in o['parts'])
        resources.append(f'  <object id="{o["oid"]}" p:UUID="{uuid.uuid4()}" type="model">\n'
                         f'   <components>\n{comps}   </components>\n  </object>\n')
        build.append(f'  <item objectid="{o["oid"]}" p:UUID="{uuid.uuid4()}" '
                     f'transform="1 0 0 0 1 0 0 0 1 {px} {py} {h2}" printable="1"/>\n')

        parts_cfg = ''
        for vol, (pid, n, m, ext) in enumerate(o['parts']):
            parts_cfg += (f'    <part id="{pid}" subtype="normal_part">\n'
                          f'      <metadata key="name" value="{n}"/>\n'
                          f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                          f'      <metadata key="extruder" value="{ext}"/>\n'
                          f'    </part>\n')
            assemble.append(f'   <assemble_item object_id="{o["oid"]}" volume_id="{vol}" '
                            f'transform="1 0 0 0 1 0 0 0 1 0 0 0" />\n')
        settings_obj.append(f'  <object id="{o["oid"]}">\n'
                            f'    <metadata key="name" value="{o["name"]}"/>\n'
                            f'    <metadata key="extruder" value="1"/>\n{parts_cfg}  </object>\n')
        assemble.insert(len(assemble) - len(o['parts']),
                        f'   <assemble_item object_id="{o["oid"]}" instance_id="0" '
                        f'transform="1 0 0 0 1 0 0 0 1 {px} {py} {h2}" offset="0 0 0" />\n')

        # Farbwechsel an der Unterkante des Motivs (relativ zur Druckplatte)
        if a.mode == 'farbwechsel':
            motif = [p for p in o['parts'] if p[1] == 'Motiv']
            if motif:
                z = change_z(min(v[2] for v in motif[0][2][0]) - lo[2], layer, first)
                if z:
                    gcodes.append(f'<plate>\n<plate_info id="{plate_no}"/>\n'
                                  f'<layer top_z="{z}" type="0" extruder="1" color="{motif_colour}" '
                                  f'extra="" gcode="M600"/>\n<mode value="SingleExtruder"/>\n</plate>\n')
                    print(f'  Platte {plate_no} ({o["name"]}): Farbwechsel ab Schicht Z = {z} mm')

    # 3D/3dmodel.model: Kopf (Metadaten) der Vorlage behalten, Ressourcen und Build ersetzen
    head = main_model[:main_model.index('<resources>')]
    head = re.sub(r'(<metadata name="Title">)[^<]*(</metadata>)', lambda m: m.group(1) + a.title + m.group(2), head)
    files['3D/3dmodel.model'] = (head + '<resources>\n' + ''.join(resources) + ' </resources>\n'
                                 f' <build p:UUID="{uuid.uuid4()}">\n' + ''.join(build) +
                                 ' </build>\n</model>\n').encode()

    # Metadata/model_settings.config: Objekte neu, Platten aus der Vorlage, Platte 2 = "Karte"
    cfg = files['Metadata/model_settings.config'].decode('utf-8')
    plates = re.findall(r'  <plate>.*?</plate>\n', cfg, re.S)
    plates = [re.sub(r'(key="plater_name" value=")[^"]*', r'\1' + ('Fuss' if i == 0 else 'Karte'), p)
              for i, p in enumerate(plates)]
    files['Metadata/model_settings.config'] = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' +
                                               ''.join(settings_obj) + ''.join(plates) +
                                               '  <assemble>\n' + ''.join(assemble) +
                                               '  </assemble>\n</config>\n').encode()

    # Farbwechsel
    files.pop('Metadata/custom_gcode_per_layer.xml', None)
    if gcodes:
        files['Metadata/custom_gcode_per_layer.xml'] = (
            '<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n' +
            ''.join(gcodes) + '</custom_gcodes_per_layer>\n').encode()

    # Veraltete Slice-Ergebnisse der Vorlage entfernen (Bambu Studio erzeugt sie beim Slicen neu)
    for n in [n for n in files if re.match(r'Metadata/plate_\d+\.json$', n)]:
        files.pop(n)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED) as z:
        order = ['[Content_Types].xml', '_rels/.rels']
        for n in order + [n for n in files if n not in order]:
            z.writestr(n, files[n])
    print(f'[OK] {a.out}')


if __name__ == '__main__':
    main()
