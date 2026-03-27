from pathlib import Path
import py3Dmol


# def view_pdb(filename):
#
#     # Obtener la raíz del proyecto
#     # BASE_DIR = Path(__file__).resolve().parent
#     BASE_DIR = Path(__file__).resolve().parents[3]
#
#     # Construir la ruta correctamente
#     # pdb_path = BASE_DIR / "files_3D" / "proteins_pdbs" / filename
#     # print(BASE_DIR)
#     pdb_path = BASE_DIR + filename


# def view_pdb(path_from_db):
#
#     BASE_DIR = Path.cwd()
#
#     # Extraer solo la parte relativa a files_3D
#     parts = Path(path_from_db).parts
#
#     if "files_3D" in parts:
#         idx = parts.index("files_3D")
#         relative_path = Path(*parts[idx:])  # desde files_3D hacia abajo
#     else:
#         # fallback: solo el nombre
#         relative_path = Path("files_3D/proteins_pdbs") / Path(path_from_db).name
#
#     pdb_path = BASE_DIR / relative_path
#
#     print(pdb_path)
#
#     with open(pdb_path, 'r') as file:
#         pdb_data = file.read()
#
# # Crear una vista 3D
#     view = py3Dmol.view(width=800, height=600)
#     view.addModel(pdb_data, 'pdb')
#     view.setStyle({'stick': {}})
#     view.zoomTo()
#     # view.show()
#     return view._make_html()


STYLES = {
    "stick":    {"stick": {}},
    "cartoon":  {"cartoon": {"color": "spectrum"}},
    "sphere":   {"sphere": {"scale": 0.3}},
    "line":     {"line": {}},
    "cross":    {"cross": {"lineWidth": 2}},
    "surface":  None,  # requiere addSurface, manejo especial
}

def view_pdb(path_from_db: str, style_name: str = "stick") -> str:
    BASE_DIR = Path.cwd()
    parts = Path(path_from_db).parts

    if "files_3D" in parts:
        idx = parts.index("files_3D")
        relative_path = Path(*parts[idx:])
    else:
        relative_path = Path("files_3D/proteins_pdbs") / Path(path_from_db).name

    pdb_path = BASE_DIR / relative_path

    with open(pdb_path, 'r') as file:
        pdb_data = file.read()

    # Escapar el contenido PDB para embeber en JS
    pdb_escaped = pdb_data.replace('\\', '\\\\').replace('`', '\\`')

    # Construir el setStyle según el modo
    if style_name == "surface":
        set_style_js = """
            viewer.setStyle({}, {cartoon: {color: 'spectrum'}});
            viewer.addSurface('VDW', {opacity: 0.7, colorscheme: 'whiteCarbon'});
        """
    elif style_name == "cartoon_rainbow":
        set_style_js = "viewer.setStyle({}, {cartoon: {color: 'spectrum'}});"
    elif style_name == "cartoon_chain":
        set_style_js = "viewer.setStyle({}, {cartoon: {colorscheme: 'chain'}});"
    elif style_name == "sphere":
        set_style_js = "viewer.setStyle({}, {sphere: {scale: 0.3}});"
    elif style_name == "line":
        set_style_js = "viewer.setStyle({}, {line: {}});"
    elif style_name == "cross":
        set_style_js = "viewer.setStyle({}, {cross: {lineWidth: 2}});"
    elif style_name == "cartoon_stick":
        set_style_js = """
            viewer.setStyle({}, {cartoon: {color: 'spectrum'}});
            viewer.addStyle({}, {stick: {radius: 0.15, colorscheme: 'grayCarbon'}});
        """
    elif style_name == "cartoon_line":
        set_style_js = """
            viewer.setStyle({}, {cartoon: {color: 'spectrum'}});
            viewer.addStyle({}, {line: {colorscheme: 'grayCarbon'}});
        """
    elif style_name == "cartoon_sphere":
        set_style_js = """
            viewer.setStyle({}, {cartoon: {color: 'spectrum'}});
            viewer.addStyle({}, {sphere: {scale: 0.2, colorscheme: 'grayCarbon'}});
        """
    elif style_name == "stick_surface":
        set_style_js = """
            viewer.setStyle({}, {stick: {}});
            viewer.addSurface('VDW', {opacity: 0.6, colorscheme: 'whiteCarbon'});
        """
    elif style_name == "cartoon_surface":
        set_style_js = """
            viewer.setStyle({}, {cartoon: {color: 'spectrum'}});
            viewer.addSurface('SES', {opacity: 0.5, colorscheme: 'whiteCarbon'});
        """
    else:  # stick por defecto
        set_style_js = "viewer.setStyle({}, {stick: {}});"

    html = f"""
    <div id="viewer-container" style="width:100%; height:100%; position:relative;"></div>
    <script>
    (function() {{
        function initViewer() {{
            if (typeof $3Dmol === 'undefined') {{
                setTimeout(initViewer, 100);
                return;
            }}
            var container = document.getElementById('viewer-container');
            if (!container) return;

            // Limpiar instancia previa si existe
            container.innerHTML = '';

            var viewer = $3Dmol.createViewer(container, {{
                backgroundColor: 'white'
            }});

            var pdbData = `{pdb_escaped}`;
            viewer.addModel(pdbData, 'pdb');
            {set_style_js}
            viewer.zoomTo();
            viewer.render();
        }}
        initViewer();
    }})();
    </script>
    """
    return html



# def view_voc_mol2(path_from_db):
#
#     # BASE_DIR = Path(__file__).resolve().parent
#     BASE_DIR = Path.cwd()
#
#     # Extraer solo la parte relativa a files_3D
#     parts = Path(path_from_db).parts
#
#     if "files_3D" in parts:
#         idx = parts.index("files_3D")
#         relative_path = Path(*parts[idx:])  # desde files_3D hacia abajo
#     else:
#         # fallback: solo el nombre
#         relative_path = Path("files_3D/vocs_mols") / Path(path_from_db).name
#
#     mol2_path = BASE_DIR / relative_path
#
#     with open(mol2_path, 'r') as file:     #cambiar el pdb para que se observe
#         pdb_data = file.read()
#
# # Crear una vista 3D
#     view = py3Dmol.view(width=800, height=600)
#     view.addModel(pdb_data, 'mol2')
#     view.setStyle({'stick': {}})
#     view.zoomTo()
#     # view.show()
#
#     return view._make_html()


def view_voc_mol2(path_from_db: str, style_name: str = "stick") -> str:
    BASE_DIR = Path.cwd()
    parts = Path(path_from_db).parts

    if "files_3D" in parts:
        idx = parts.index("files_3D")
        relative_path = Path(*parts[idx:])
    else:
        relative_path = Path("files_3D/vocs_mols") / Path(path_from_db).name

    mol2_path = BASE_DIR / relative_path

    with open(mol2_path, 'r') as file:
        mol2_data = file.read()

    mol2_escaped = mol2_data.replace('\\', '\\\\').replace('`', '\\`')

    # Estilos válidos para moléculas pequeñas
    if style_name == "sphere":
        set_style_js = "viewer.setStyle({}, {sphere: {scale: 0.4}});"

    elif style_name == "line":
        set_style_js = "viewer.setStyle({}, {line: {}});"

    elif style_name == "cross":
        set_style_js = "viewer.setStyle({}, {cross: {lineWidth: 2}});"

    elif style_name == "surface":
        set_style_js = """
            viewer.setStyle({}, {stick: {radius: 0.1}});
            viewer.addSurface('VDW', {opacity: 0.7, colorscheme: 'whiteCarbon'});
        """

    elif style_name == "stick_surface":
        set_style_js = """
            viewer.setStyle({}, {stick: {}});
            viewer.addSurface('VDW', {opacity: 0.5, colorscheme: 'whiteCarbon'});
        """

    elif style_name == "sphere_surface":
        set_style_js = """
            viewer.setStyle({}, {sphere: {scale: 0.3}});
            viewer.addSurface('VDW', {opacity: 0.4, colorscheme: 'whiteCarbon'});
        """

    else:  # stick por defecto
        set_style_js = "viewer.setStyle({}, {stick: {}});"

    html = f"""
    <div id="viewer-container" style="width:100%; height:100%; position:relative;"></div>
    <script>
    (function() {{
        function initViewer() {{
            if (typeof $3Dmol === 'undefined') {{
                setTimeout(initViewer, 100);
                return;
            }}
            var container = document.getElementById('viewer-container');
            if (!container) return;

            container.innerHTML = '';

            var viewer = $3Dmol.createViewer(container, {{
                backgroundColor: 'white'
            }});

            var mol2Data = `{mol2_escaped}`;
            viewer.addModel(mol2Data, 'mol2');
            {set_style_js}
            viewer.zoomTo();
            viewer.render();
        }}
        initViewer();
    }})();
    </script>
    """
    return html





# def view_docking_obp_voc():
#     v = py3Dmol.view()
#     v.addModel(open('/content/pdb/LbotPBP1.pdb').read())
#     v.setStyle({'cartoon':{},'stick':{'radius':.1}})
#     v.addModel(open('/content/LigandosMOL/197.mol2').read())
#     v.setStyle({'model':1},{'stick':{'colorscheme':'redCarbon','radius':.125}})
#     v.addModelsAsFrames(open('/content/DockingResults/LbotPBP1_197_docking.sdf').read())
#     v.setStyle({'model':2},{'stick':{'colorscheme':'greenCarbon'}})
#     v.animate({'interval':100})
#     v.zoomTo({'model':1})
#     v.rotate(180)
#     return view._make_html()


# def view_docking_obp_voc():
#
#     pdb_prot = "files_3D/proteins_pdbs/LbotPBP1.pdb"
#     sdf_out = "files_3D/docking_results/LbotPBP1_197_docking_prueba.sdf"
#
#     BASE_DIR = Path.cwd()
#     parts1 = Path(pdb_prot).parts
#     parts2 = Path(sdf_out).parts
#
#     if "files_3D" in parts1:
#         idx = parts1.index("files_3D")
#         relative_path1 = Path(*parts1[idx:])
#     else:
#         relative_path1 = Path("files_3D/proteins_pdbs") / Path(pdb_prot).name
#
#     if "files_3D" in parts2:
#         idx = parts2.index("files_3D")
#         relative_path2 = Path(*parts2[idx:])
#     else:
#         relative_path2 = Path("files_3D/docking_results") / Path(sdf_out).name
#
#     pdb_path = BASE_DIR / relative_path1
#     sdf_path = BASE_DIR / relative_path2
#
#     with open(pdb_path, 'r') as file:
#         pdb_data = file.read()
#
#     with open(sdf_path, 'r') as file:
#         sdf_data = file.read()
#
#     v3 = py3Dmol.view(width=800, height=550)
#
#     # Modelo 0: Proteína
#     v3.addModel(open(pdb_data).read(), 'pdb')
#     v3.setStyle({'model': 0},
#                 {'cartoon': {'color': 'spectrum'},
#                  'stick':   {'radius': 0.08, 'color': 'grey'}})
#
#     # Poses SDF animadas
#     v3.addModelsAsFrames(open(sdf_data).read(), 'sdf')
#     v3.setStyle({'model': 1}, {'stick': {'colorscheme': 'greenCarbon', 'radius': 0.18}})
#     v3.animate({'interval': 150, 'loop': 'forward', 'reps': 0})
#
#     v3.zoomTo({'model': 0})
#     v3.rotate(30, {'x': 1, 'y': 0, 'z': 0})
#     v3.show()
#
#     return v3._make_html()


def view_docking_obp_voc(
    pdb_path_db="files_3D/proteins_pdbs/LbotPBP1.pdb", 
    sdf_path_db="files_3D/docking_results/LbotPBP1_197_docking_prueba.sdf"
) -> str:

    BASE_DIR = Path.cwd()

    def resolve_path(path_str):
        parts = Path(path_str).parts
        if "files_3D" in parts:
            idx = parts.index("files_3D")
            return BASE_DIR / Path(*parts[idx:])
        return BASE_DIR / Path(path_str)

    pdb_path = resolve_path(pdb_path_db)
    sdf_path = resolve_path(sdf_path_db)

    with open(pdb_path, 'r') as f:
        pdb_data = f.read()
    with open(sdf_path, 'r') as f:
        sdf_data = f.read()

    pdb_escaped = pdb_data.replace('\\', '\\\\').replace('`', '\\`')
    sdf_escaped = sdf_data.replace('\\', '\\\\').replace('`', '\\`')

    html = f"""
    <div id="docking-home" style="width:100%; height:100%; min-height:300px; position:relative;"></div>
    <script>
    (function() {{
        function initDocking() {{
            if (typeof $3Dmol === 'undefined') {{
                setTimeout(initDocking, 100);
                return;
            }}

            var container = document.getElementById('docking-home');
            if (!container) return;

            // Tomar tamaño real del contenedor padre
            var w = container.parentElement.offsetWidth  || 420;
            var h = container.parentElement.offsetHeight || 300;
            container.style.width  = w + 'px';
            container.style.height = h + 'px';

            var viewer = $3Dmol.createViewer(container, {{
                backgroundColor: 'white',
                width:  w,
                height: h
            }});

            viewer.addModel(`{pdb_escaped}`, 'pdb');
            viewer.setStyle({{model: 0}}, {{
                cartoon: {{color: 'spectrum'}},
                stick:   {{radius: 0.08, color: 'grey'}}
            }});

            viewer.addModelsAsFrames(`{sdf_escaped}`, 'sdf');
            viewer.setStyle({{model: 1}}, {{
                stick: {{colorscheme: 'greenCarbon', radius: 0.18}}
            }});

            viewer.animate({{interval: 150, loop: 'forward', reps: 0}});
            viewer.zoomTo({{model: 0}});
            viewer.rotate(30, {{x: 1, y: 0, z: 0}});
            viewer.render();

            // Bloquear mouse
            var canvas = container.querySelector('canvas');
            if (canvas) {{
                // Crear overlay transparente encima del canvas
                var overlay = document.createElement('div');
                overlay.style.cssText = `
                    position: absolute;
                    top: 0; left: 0;
                    width: 100%; height: 100%;
                    z-index: 9999;
                    cursor: default;
                    background: transparent;
                `;
                // Bloquear TODO en el overlay
                ['mousedown','mousemove','mouseup','click','dblclick',
                 'wheel','touchstart','touchmove','touchend','contextmenu'
                ].forEach(function(evt) {{
                    overlay.addEventListener(evt, function(e) {{
                        e.stopImmediatePropagation();
                        e.preventDefault();
                    }}, {{passive: false, capture: true}});
                }});
                container.style.position = 'relative';
                container.appendChild(overlay);
            }}

            // Auto-rotación
            setInterval(function() {{
                viewer.rotate(0.5, {{x: 0, y: 1, z: 0}});
                viewer.render();
            }}, 30);
        }}

        // Esperar a que el DOM esté listo
        if (document.readyState === 'loading') {{
            document.addEventListener('DOMContentLoaded', initDocking);
        }} else {{
            initDocking();
        }}
    }})();
    </script>
    """
    return html
