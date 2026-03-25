# import torch
import py3Dmol
import requests
from pathlib import Path
from IPython.display import display
# import esm
import warnings
warnings.filterwarnings('ignore')


class ProteinPipeline:
    """Pipeline para predicción y visualización de proteínas"""

    def __init__(self, use_gpu=True, use_api=None):
        """
        Args:
            use_gpu: Usar GPU si está disponible (solo para modelo local)
            use_api: Si True, usa API. Si None, auto-detecta
        """
        # Decidir si usar API o modelo local
        if use_api is None:
            self.use_api = not ESM_AVAILABLE
        else:
            self.use_api = use_api

        if self.use_api:
            print("🌐 Modo: API de ESMFold (requiere internet)")
            print("   Límite: ~500 aminoácidos por secuencia")
            self.model = None
            self.device = None
        # else:
        #     self.device = torch.device('cuda' if use_gpu and torch.cuda.is_available() else 'cpu')
        #     self.model = None
        #     print(f"🖥️  Modo: Local")
        #     print(f"    Dispositivo: {self.device}")
        #     if torch.cuda.is_available():
        #         print(f"    GPU: {torch.cuda.get_device_name(0)}")
        #         print(f"    VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

    # def _load_model(self):
    #     """Carga el modelo ESMFold local"""
    #     if not self.use_api and self.model is None:
    #         if not ESM_AVAILABLE:
    #             raise RuntimeError(
    #                 "ESMFold local no disponible. "
    #                 "Usa pipeline = ProteinPipeline(use_api=True) "
    #                 "o instala las dependencias completas."
    #             )
    #         print("⏳ Cargando modelo ESMFold local...")
    #         import esm
    #         self.model = esm.pretrained.esmfold_v1()
    #         self.model = self.model.eval().to(self.device)
    #         print("✅ Modelo cargado")

    def _predict_api(self, sequence, timeout=300, retries=5):
        """
        Predice usando la API de ESMFold con mayor tiempo de espera y reintentos.

        Args:
            timeout (int): segundos de timeout por petición
            retries (int): número de reintentos en caso de error
        """
        url = "https://api.esmatlas.com/foldSequence/v1/pdb/"
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}

        for attempt in range(1, retries + 1):
            try:
                print(f"   ↪ Intento {attempt}/{retries} (timeout={timeout}s)")

                response = requests.post(url, headers=headers, data=sequence, timeout=timeout)

                if response.status_code == 200:
                    return response.text
                else:
                    print(f"   ⚠ Error {response.status_code}: {response.text}")

            except requests.exceptions.Timeout:
                print("   ⏳ Timeout alcanzado, reintentando...")

            except Exception as e:
                print(f"   ❌ Error inesperado: {e}")

        raise Exception("❌ No se pudo predecir después de varios reintentos.")


    # def _predict_local(self, sequence):
    #     """Predice usando modelo local"""
    #     self._load_model()
    #     with torch.no_grad():
    #         return self.model.infer_pdb(sequence)

    def predict(self, sequence, output_file="predicted.pdb", show_info=True):
        """
        Predice estructura 3D desde secuencia

        Args:
            sequence: Secuencia de aminoácidos
            output_file: Archivo PDB de salida
            show_info: Mostrar información

        Returns:
            Path al archivo PDB
        """
        # Limpiar secuencia
        seq = sequence.upper().replace(" ", "").replace("\n", "").replace("*", "")

        if show_info:
            print(f"\n{'='*60}")
            print(f"🧬 PREDICCIÓN DE ESTRUCTURA")
            print(f"{'='*60}")
            print(f"Método: {'API' if self.use_api else 'Local'}")
            print(f"Longitud: {len(seq)} aminoácidos")
            print(f"Secuencia: {seq[:60]}{'...' if len(seq) > 60 else ''}")

            if self.use_api and len(seq) > 400:
                print(f"⚠️  Advertencia: Secuencia larga, puede tardar varios minutos")

            print(f"\n⏳ Prediciendo estructura...")

        # Predecir según el método
        if self.use_api:
            pdb_string = self._predict_api(seq)
        # else:
        #     pdb_string = self._predict_local(seq)

        # Guardar
        output_path = Path(output_file)
        with open(output_path, 'w') as f:
            f.write(pdb_string)

        if show_info:
            print(f"✅ Estructura guardada: {output_path}")
            print(f"{'='*60}\n")

        return str(output_path)

    def predict_multiple(self, sequences_dict, output_dir="structures"):
        """Predice múltiples estructuras"""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)

        results = {}
        total = len(sequences_dict)

        print(f"\n🔄 Prediciendo {total} estructuras...\n")

        for i, (name, seq) in enumerate(sequences_dict.items(), 1):
            print(f"[{i}/{total}] {name}")
            output_file = output_dir / f"{name}.pdb"

            try:
                pdb_path = self.predict(seq, str(output_file), show_info=False)
                results[name] = pdb_path
                print(f"  ✓ {output_file}")
            except Exception as e:
                print(f"  ✗ Error: {e}")

        print(f"\n✅ Completado: {len(results)}/{total} estructuras\n")
        return results

    def predict_from_fasta(self, fasta_file, output_dir="structures"):
        """Predice desde archivo FASTA"""
        sequences = self._parse_fasta(fasta_file)
        return self.predict_multiple(sequences, output_dir)

    def view(self, pdb_file, style='cartoon', color='spectrum',
             width=800, height=600, surface=False, spin=False):
        """Visualiza estructura PDB"""
        with open(pdb_file, 'r') as f:
            pdb_data = f.read()

        view = py3Dmol.view(width=width, height=height)
        view.addModel(pdb_data, 'pdb')
        view.setStyle({style: {'color': color}})

        if surface:
            view.addSurface(py3Dmol.VDW, {'opacity': 0.6, 'color': 'lightblue'})

        if spin:
            view.spin(True)

        view.zoomTo()
        return view

    def view_styles(self, pdb_file, width=400, height=300):
        """Muestra diferentes estilos"""
        styles = [
            ('cartoon', '🎭 Cartoon'),
            ('stick', '🔗 Stick'),
            ('sphere', '⚫ Sphere'),
            ('line', '📏 Line')
        ]

        print(f"\n{'='*60}")
        print(f"🎨 ESTILOS DE VISUALIZACIÓN")
        print(f"{'='*60}\n")

        for style, desc in styles:
            print(f"{desc}")
            v = self.view(pdb_file, style=style, width=width, height=height)
            display(v)
            print()

    def view_comparison(self, pdb_files, labels=None, style='cartoon',
                       width=400, height=300):
        """Compara múltiples estructuras"""
        if labels is None:
            labels = [f"Estructura {i+1}" for i in range(len(pdb_files))]

        for pdb, label in zip(pdb_files, labels):
            print(f"\n{'─'*40}")
            print(f"📊 {label}")
            print(f"{'─'*40}")
            v = self.view(pdb, style=style, width=width, height=height)
            display(v)

    def view_dual(self, pdb1, pdb2, label1="Estructura 1",
                  label2="Estructura 2", width=500, height=400):
        """Compara dos estructuras"""
        print(f"\n{'='*60}")
        print(f"🔄 COMPARACIÓN")
        print(f"{'='*60}\n")

        print(f"📊 {label1}")
        v1 = self.view(pdb1, width=width, height=height)
        display(v1)

        print(f"\n📊 {label2}")
        v2 = self.view(pdb2, width=width, height=height)
        display(v2)

    def view_advanced(self, pdb_file, highlight_residues=None,
                     width=900, height=600):
        """Vista avanzada con residuos resaltados"""
        with open(pdb_file, 'r') as f:
            pdb_data = f.read()

        view = py3Dmol.view(width=width, height=height)
        view.addModel(pdb_data, 'pdb')
        view.setStyle({'cartoon': {'color': 'spectrum'}})

        if highlight_residues:
            for resn in highlight_residues:
                view.addStyle(
                    {'resn': resn},
                    {'stick': {'color': 'yellow', 'radius': 0.3}}
                )
                view.addResLabels(
                    {'resn': resn},
                    {
                        'fontSize': 12,
                        'fontColor': 'black',
                        'backgroundColor': 'yellow',
                        'backgroundOpacity': 0.8
                    }
                )

        view.addSurface(py3Dmol.VDW, {'opacity': 0.4, 'color': 'lightblue'})
        view.zoomTo()
        return view

    def download_from_alphafold_db(self, uniprot_id, output_file=None):
        """Descarga desde AlphaFold Database"""
        if output_file is None:
            output_file = f"AF-{uniprot_id}.pdb"

        url = f"https://alphafold.ebi.ac.uk/files/AF-{uniprot_id}-F1-model_v4.pdb"

        print(f"📥 Descargando {uniprot_id}...")

        response = requests.get(url)

        if response.status_code == 200:
            with open(output_file, 'wb') as f:
                f.write(response.content)
            print(f"✅ Descargado: {output_file}")
            return output_file
        else:
            raise Exception(f"❌ Error {response.status_code}")

    def get_info(self, pdb_file):
        """Muestra información del PDB"""
        with open(pdb_file, 'r') as f:
            lines = f.readlines()

        atoms = sum(1 for l in lines if l.startswith('ATOM'))
        residues = len(set(l[22:26].strip() for l in lines if l.startswith('ATOM')))

        print(f"\n{'='*60}")
        print(f"📋 INFORMACIÓN")
        print(f"{'='*60}")
        print(f"Archivo: {pdb_file}")
        print(f"Átomos: {atoms}")
        print(f"Residuos: {residues}")
        print(f"{'='*60}\n")

    def _parse_fasta(self, fasta_file):
        """Parser FASTA"""
        seqs = {}
        name = None
        seq = []

        with open(fasta_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line.startswith('>'):
                    if name:
                        seqs[name] = ''.join(seq)
                    name = line[1:].split()[0]
                    seq = []
                elif line:
                    seq.append(line)

            if name:
                seqs[name] = ''.join(seq)

        return seqs


if __name__ == "__main__":
    print("✓ Librerías básicas importadas")

    # Intentar importar ESM y verificar que funcione completamente
    ESM_AVAILABLE = False
    try:
        import esm
        # Intentar verificar que todas las dependencias están
        try:
            # Esto fallará si falta openfold u otras dependencias
            from esm.esmfold.v1 import pretrained
            ESM_AVAILABLE = True
            print("✓ ESMFold disponible (local)")
        except ImportError:
            print("⚠️  ESMFold instalado pero faltan dependencias")
            print("   Usaremos la API de ESMFold en su lugar")
    except ImportError:
        print("⚠️  ESMFold no instalado")
    print("   Usaremos la API de ESMFold en su lugar")
