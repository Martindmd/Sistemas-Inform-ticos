from pymongo import AsyncMongoClient

client = AsyncMongoClient("mongodb://mongodb:27017") # Conexión al servidor MongoDB. Crea el cliente, que es el objeto que sabe hablar con la base de datos.
db = client["library"] # Seleccionar la base de datos "library"
books = db["books"] # Seleccionar la colección "books" dentro de la base de datos
