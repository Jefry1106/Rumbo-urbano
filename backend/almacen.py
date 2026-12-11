import sqlite3, json
from contextlib import contextmanager
from pathlib import Path
BASE_DIR = Path(__file__).parent
DB = BASE_DIR / 'rumbo_urbano.sqlite3'
@contextmanager
def conectar():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()
def iniciar():
    with conectar() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS reportes(id INTEGER PRIMARY KEY, datos TEXT);
        CREATE TABLE IF NOT EXISTS fragmentos(id INTEGER PRIMARY KEY, fuente TEXT, texto TEXT, vector TEXT, modelo TEXT);
        CREATE TABLE IF NOT EXISTS mensajes(id INTEGER PRIMARY KEY, reporte INTEGER, rol TEXT, texto TEXT);
        CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, reporte INTEGER UNIQUE, fecha TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS recomendaciones(id INTEGER PRIMARY KEY, reporte INTEGER UNIQUE, datos TEXT NOT NULL, fecha TEXT DEFAULT CURRENT_TIMESTAMP);''')
def guardar(datos):
    with conectar() as c:
        return c.execute('INSERT INTO reportes(datos) VALUES (?)',(json.dumps(datos,ensure_ascii=False),)).lastrowid
def reportes():
    with conectar() as c:
        return [dict(json.loads(r['datos']),id=r['id']) for r in c.execute('SELECT * FROM reportes ORDER BY id DESC')]
def reporte(id):
    return next((r for r in reportes() if r['id']==id),None)

def guardar_recomendacion(reporte_id, datos):
    with conectar() as c:
        c.execute('INSERT OR REPLACE INTO recomendaciones(reporte,datos) VALUES (?,?)',
                  (reporte_id,json.dumps(datos,ensure_ascii=False)))
        r=c.execute('SELECT * FROM recomendaciones WHERE reporte=?',(reporte_id,)).fetchone()
        return dict(r, datos=json.loads(r['datos']))

def recomendaciones():
    with conectar() as c:
        return [dict(r,datos=json.loads(r['datos'])) for r in c.execute('SELECT * FROM recomendaciones ORDER BY id DESC')]
