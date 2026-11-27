PRÁCTICA 3 - Microservicios avanzados y bases de datos NoSQL

Autores:
  - Carlos Méndez Barrasa
  - Martín Darío Marmolejo Diaz

DESCRIPCIÓN
Sistema distribuido basado en microservicios, desplegado con Docker Compose:
  - api-gateway: Nginx, único punto de entrada (puerto 8080). Valida el token
    con auth-service antes de redirigir a library-service.
  - auth-service: registro, login, validación y logout de usuarios. Usa Redis
    (usuarios permanentes con persistencia AOF y sesiones con TTL de 5 minutos).
  - library-service: gestión de libros y préstamos de una biblioteca. Usa MongoDB
    (colección "books" con el historial de préstamos embebido). Se puebla al
    arrancar con app/populate.json.
Los microservicios están hechos con Quart y Hypercorn.

DESPLIEGUE
Desde la carpeta P3:
  docker compose up -d --build
Si falla, construir antes
las imágenes a mano y levantar sin --build:
  docker build --network host -t p3-auth-service ./auth-service
  docker build --network host -t p3-library-service ./library-service
  docker compose up -d
Para detenerlo:
  docker compose down

TESTS
Con el sistema levantado:
  pip install -r p3_test_requirements.txt
  pytest
