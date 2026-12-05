"""Cuentas locales del panel. La creación requiere acceso a la consola del equipo."""
import getpass
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

RUTA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "WOMPanel" / "cuentas.sqlite3"


def conectar():
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(RUTA, timeout=10)
    con.execute("""CREATE TABLE IF NOT EXISTS cuentas (
        usuario TEXT PRIMARY KEY, sal BLOB NOT NULL, resumen BLOB NOT NULL,
        fallos INTEGER DEFAULT 0, bloqueado REAL DEFAULT 0)""")
    return con


def derivar(clave, sal):
    return hashlib.scrypt(clave.encode(), salt=sal, n=2**15, r=8, p=1, maxmem=64*1024*1024)


def crear(usuario, clave):
    usuario = usuario.strip().lower()
    if not re.fullmatch(r"[a-z0-9._-]{3,40}", usuario):
        raise ValueError("Usa entre 3 y 40 letras, números, puntos, guiones o guiones bajos.")
    if not 12 <= len(clave) <= 256:
        raise ValueError("Usa una contraseña de 12 a 256 caracteres.")
    sal = secrets.token_bytes(16)
    with closing(conectar()) as con, con:
        con.execute("INSERT INTO cuentas(usuario,sal,resumen) VALUES(?,?,?)",
                    (usuario, sal, derivar(clave, sal)))


def verificar(usuario, clave):
    nombre = usuario.strip().lower()
    if len(clave) > 256:
        return False
    with closing(conectar()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        fila = con.execute("SELECT sal,resumen,fallos,bloqueado FROM cuentas WHERE usuario=?", (nombre,)).fetchone()
        esperado = derivar(clave, fila[0] if fila else bytes(16))
        if fila is None or fila[3] > time.time():
            return False
        valido = hmac.compare_digest(esperado, fila[1])
        fallos = 0 if valido else (0 if fila[3] else fila[2])+1
        bloqueo = time.time()+300 if fallos >= 5 else 0
        con.execute("UPDATE cuentas SET fallos=?,bloqueado=? WHERE usuario=?", (fallos,bloqueo,nombre))
        return valido


def inicio():
    if "--nueva" not in sys.argv:
        with closing(conectar()) as con:
            if con.execute("SELECT 1 FROM cuentas LIMIT 1").fetchone():
                return
    print("Crear cuenta local de bodega. La contraseña no se muestra mientras escribes.")
    while True:
        usuario = input("Usuario: ")
        clave = getpass.getpass("Contraseña (mínimo 12 caracteres): ")
        if clave != getpass.getpass("Repite la contraseña: "):
            print("Las contraseñas no coinciden.")
            continue
        try:
            crear(usuario, clave)
        except (ValueError, sqlite3.IntegrityError) as error:
            print(str(error) if isinstance(error, ValueError) else "Ese usuario ya existe.")
        else:
            print("Cuenta creada.")
            break


if __name__ == "__main__":
    inicio()
