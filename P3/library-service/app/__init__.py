import json
import os
from datetime import datetime

from quart import Quart

from .mongodb_client import books

app = Quart(__name__)


@app.before_serving # Decorador que indica que la función se ejecutará antes de que la aplicación comience a servir solicitudes
async def populate_db():
    if await books.count_documents({}) == 0: # Si la colección está vacía, la poblamos
        ruta = os.path.join(os.path.dirname(__file__), "populate.json") # Ruta del archivo JSON
        with open(ruta) as f:
            datos = json.load(f)
        for libro in datos:
            for prestamo in libro["loan_history"]:
                prestamo["loan_date"] = datetime.fromisoformat(prestamo["loan_date"])
                if prestamo["return_date"] is not None:
                    prestamo["return_date"] = datetime.fromisoformat(prestamo["return_date"])
        await books.insert_many(datos) # Insertamos los datos en la colección


from . import routes # Debe ir al final, después de crear app (si no, import circular)
