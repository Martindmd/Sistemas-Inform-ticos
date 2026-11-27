from datetime import datetime, timezone

from quart import jsonify, request

from . import app
from .mongodb_client import books


@app.route('/library/books', methods=["POST"])
async def create_book():
    libro = await request.get_json() # Datos del libro enviados en el cuerpo (JSON)
    if await books.find_one({"isbn": libro["isbn"]}) is not None: # Si ya existe un libro con ese isbn
        response = {"error": "Ya existe un libro con ese isbn"}
        return jsonify(response), 409
    libro["loan_history"] = [] # Un libro nuevo no tiene préstamos
    await books.insert_one(libro) # Lo guardamos como nuevo documento
    response = {"msg": "Libro creado"}
    return jsonify(response), 201


@app.route('/library/books/<isbn>', methods=["DELETE"])
async def delete_book(isbn):
    resultado = await books.delete_one({"isbn": isbn, "loan_history": {"$not": {"$elemMatch": {"return_date": None}}}}) # Borra el libro solo si no tiene ningún préstamo activo, en una única operación atómica
    if resultado.deleted_count == 0: # No se ha borrado: o no existe o tiene préstamos activos
        if await books.find_one({"isbn": isbn}) is None:
            response = {"error": "Libro no encontrado"}
            return jsonify(response), 404
        response = {"error": "El libro tiene préstamos activos"}
        return jsonify(response), 409
    response = {"msg": "Libro eliminado"}
    return jsonify(response), 200


@app.route('/library/books/<isbn>', methods=["GET"])
async def get_book(isbn):
    libro = await books.find_one({"isbn": isbn}, {"_id": 0}) # Busca el libro por isbn (el WHERE de sql), sin devolver el _id de Mongo (como el SELECT)
    if libro is None:
        response = {"error": "Libro no encontrado"}
        return jsonify(response), 404
    return jsonify(libro), 200


@app.route('/library/loans/active', methods=["GET"])
async def get_active_loans():
    user_id = request.headers["X-User-Id"] # Usuario autenticado, inyectado por Nginx
    cursor = books.find({"loan_history": {"$elemMatch": {"user_id": user_id, "return_date": None}}}, {"_id": 0}) # Libros con algún préstamo de este usuario sin devolver. $elemMatch exige que se cumplan ambas condiciones para el mismo elemento para poder devolverlo.
    lista = await cursor.to_list()
    return jsonify(lista), 200


@app.route('/library/loans/history', methods=["GET"])
async def get_loan_history():
    user_id = request.headers["X-User-Id"]
    cursor = books.find({"loan_history.user_id": user_id}, {"_id": 0}) # Libros donde aparece este usuario en algún préstamo
    lista = await cursor.to_list()
    historial = []
    for libro in lista: # De cada libro donde aparece este usuario
        for prestamo in libro["loan_history"]: # De cada préstamo de ese libro
            if prestamo["user_id"] == user_id: # Miramos si el prestamo es de este usuario
                historial.append({"isbn": libro["isbn"], "title": libro["title"], "author": libro["author"], "year": libro["year"], "publisher": libro["publisher"], "loan_date": prestamo["loan_date"], "return_date": prestamo["return_date"]}) # Devolvemos los datos del libro y del préstamo pero solo la información del préstamo de este usuario
    return jsonify(historial), 200


@app.route('/library/books/out-of-stock', methods=["GET"])
async def get_out_of_stock():
    cursor = books.find({"available_stock": 0}, {"_id": 0}) # Libros con stock 0, sin el _id
    lista = await cursor.to_list() # Convierte el cursor en una lista de diccionarios
    return jsonify(lista), 200


@app.route('/library/books/<isbn>/borrow', methods=["POST"])
async def borrow_book(isbn):
    user_id = request.headers["X-User-Id"]
    prestamo = {"user_id": user_id, "loan_date": datetime.now(timezone.utc), "return_date": None} # Nuevo préstamo, activo (sin fecha de devolución)
    libro = await books.find_one_and_update(
        {"isbn": isbn, "available_stock": {"$gt": 0}}, # Filtro: el libro existe y le queda stock
        {"$inc": {"available_stock": -1}, "$push": {"loan_history": prestamo}} # Resta 1 al stock y añade el préstamo, todo en una operación atómica
    )
    if libro is None: # No se ha podido prestar: o no existe o no queda stock
        if await books.find_one({"isbn": isbn}) is None:
            response = {"error": "Libro no encontrado"}
            return jsonify(response), 404
        response = {"error": "No queda stock del libro"}
        return jsonify(response), 409
    response = {"msg": "Libro prestado"}
    return jsonify(response), 200


@app.route('/library/books/<isbn>/return', methods=["POST"])
async def return_book(isbn):
    user_id = request.headers["X-User-Id"]
    libro = await books.find_one_and_update(
        {"isbn": isbn, "loan_history": {"$elemMatch": {"user_id": user_id, "return_date": None}}}, # Filtro: el libro tiene un préstamo activo de este usuario
        {"$inc": {"available_stock": 1}, "$set": {"loan_history.$.return_date": datetime.now(timezone.utc)}} # Suma 1 al stock y pone la fecha de devolución en el préstamo que ha coincidido con el filtro ($)
    )
    if libro is None: # No se ha podido devolver: o el libro no existe o este usuario no lo tiene prestado
        if await books.find_one({"isbn": isbn}) is None:
            response = {"error": "Libro no encontrado"}
            return jsonify(response), 404
        response = {"error": "El usuario no tiene este libro prestado"}
        return jsonify(response), 409
    response = {"msg": "Libro devuelto"}
    return jsonify(response), 200
