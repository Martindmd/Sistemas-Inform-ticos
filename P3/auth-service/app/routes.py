from quart import request, jsonify
from . import app
from .redis_client import rconn
import secrets

import hashlib

# Funciones auxiliares

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def generar_token():
    return secrets.token_hex(16)

async def usuario_del_token(cabecera):
    if cabecera is None or not cabecera.startswith("Bearer "):
        return None

    token = cabecera[len("Bearer "):].strip()

    if not await rconn.exists("session:" + str(token)):
        return None

    return await rconn.get("session:" + str(token))

def credenciales_validas(datos):
    return (
        isinstance(datos,dict)
        and isinstance(datos.get("username"),str)
        and bool(datos["username"].strip())
        and isinstance(datos.get("password"),str)
        and bool(datos["password"])
    )

@app.post("/auth/register")
async def user_register():
    datos = await request.get_json(silent=True)

    if not credenciales_validas(datos) or not isinstance(datos.get("email"),str) or not datos["email"].strip():
        return jsonify({"error": "Nombre, contraseña o email no válidos"}), 400
    if await rconn.exists("user:" + datos["username"]):
        return jsonify({"error": "El usuario ya existe"}), 409

    await rconn.hset(
        "user:" + datos["username"],
        mapping={
            "password_hash": hash_password(datos["password"]),
            "email": datos["email"],
        }
    )
    return jsonify({"message": "Registrado el usuario correctamente"}), 201


@app.post("/auth/login")
async def user_login():
    datos = await request.get_json(silent=True)

    if not credenciales_validas(datos):
        return jsonify({"error": "Nombre de usuario, email o contraseña no válidos"}), 400

    if await rconn.exists("user:" + datos["username"]):
        rdatos = await rconn.hgetall("user:" + datos["username"])
        if rdatos["password_hash"] == hash_password(datos["password"]):
            token = str(generar_token())
            await rconn.set("session:" + token, datos["username"],ex=300)
            return jsonify({"message": "login successful", "token": token }), 200

    return jsonify({"error": "datos incorrectos"}), 401

@app.get("/auth/validate")
async def validate_request():
    cabecera = request.headers.get("Authorization")

    if cabecera is None or not cabecera.startswith("Bearer "):
        return jsonify({"error": "Cabecera no válida"}), 401

    token = cabecera[len("Bearer "):].strip()

    if not await rconn.exists("session:" + token):
        return jsonify({"error": "Sesión no válida"}), 401

    username = await usuario_del_token(cabecera)
    return jsonify({"message": "Validado correctamente"}), 200, {"X-User-Id": username}


@app.post("/auth/logout")
async def logout():
    cabecera = request.headers.get("Authorization")

    if cabecera is None or not cabecera.startswith("Bearer "):
        return jsonify({"error": "Cabecera no válida"}), 401

    token = cabecera[len("Bearer "):].strip()

    if not await rconn.exists("session:" + token):
        return jsonify({"error": "Sesión no existe"}), 401

    await rconn.delete("session:" + token)

    return jsonify({"message": "Sesión cerrada correctamente"}), 200

@app.after_serving
async def close_redis():
    await rconn.aclose()