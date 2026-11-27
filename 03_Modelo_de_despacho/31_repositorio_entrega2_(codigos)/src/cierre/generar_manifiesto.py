"""Inventario del repositorio y sumas compatibles con sha256sum -c."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import os

BASE=Path(__file__).resolve().parents[2]
CONTROLES={"MANIFIESTO.json","CHECKSUMS.txt"}


def digest(p):
    h=sha256()
    with p.open('rb') as f:
        for bloque in iter(lambda:f.read(1024*1024),b''):h.update(bloque)
    return h.hexdigest()


def archivos():
    # Se omiten directorios ocultos. Los archivos ocultos fuera de ellos se
    # incluyen, porque el encargo solo excluye carpetas ocultas.
    for carpeta,dirs,files in os.walk(BASE,followlinks=False):
        dirs[:]=sorted(d for d in dirs if not d.startswith('.'))
        for nombre in sorted(files):
            p=Path(carpeta)/nombre
            if p.parent==BASE and p.name in CONTROLES:continue
            if p.is_symlink():raise RuntimeError(f'Enlace simbólico no inventariado: {p}')
            yield p


def main():
    entradas=[]
    for p in sorted(archivos()):
        st=p.stat()
        entradas.append({'ruta':p.relative_to(BASE).as_posix(),'bytes':st.st_size,'sha256':digest(p),
                         'fecha_modificacion':datetime.fromtimestamp(st.st_mtime,timezone.utc).isoformat()})
    manifiesto={'formato':1,'algoritmo':'sha256','zona_fecha_modificacion':'UTC',
                'archivos':entradas,'exclusiones':['directorios ocultos','MANIFIESTO.json','CHECKSUMS.txt'],
                'nota':'Los archivos de control se excluyen del inventario para evitar referencias circulares. CHECKSUMS.txt verifica también MANIFIESTO.json y no se incluye a sí mismo.'}
    man=BASE/'MANIFIESTO.json'
    man.write_text(json.dumps(manifiesto,indent=2,ensure_ascii=False)+'\n')
    sumas=[f"{e['sha256']}  {e['ruta']}" for e in entradas]
    sumas.append(f'{digest(man)}  MANIFIESTO.json')
    (BASE/'CHECKSUMS.txt').write_text('\n'.join(sumas)+'\n')
    # Segunda lectura independiente, incluida la fecha/longitud y la cobertura.
    actuales={p.relative_to(BASE).as_posix():p for p in archivos()}
    assert set(actuales)=={e['ruta'] for e in entradas}
    for e in entradas:
        p=actuales[e['ruta']]
        assert p.stat().st_size==e['bytes'] and digest(p)==e['sha256']
        assert datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()==e['fecha_modificacion']
    print(f'{len(entradas)} archivos inventariados; {len(sumas)} sumas por verificar con sha256sum -c CHECKSUMS.txt')


if __name__=='__main__':main()
