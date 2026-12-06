1. Arquitectura y Tecnologías Base
Java: JDK 22 / Maven 3.9+

Patrones de diseño: MVC (Controlador, Modelo, Vista en consola), Command (acciones de juego: disparo, sonar, misil, fin de turno) y Factory Method (instanciación desacoplada de los comandos).

Librerías principales: HttpClient nativo de Java + jackson-databind (2.18.2).

Python: 3.13 (compatible 3.11+)

Stack: FastAPI + Pydantic v2 + SQLite integrado (sqlite3 estándar, sin servidor externo) con transacciones BEGIN IMMEDIATE para concurrencia e idempotencia.

Autenticación: Tokens Bearer generados con SHA-256 y hashing de contraseñas mediante Argon2 (pwdlib).

2. Despliegue Local
2.1 Backend (Terminal 1)

En Windows:
PowerShell
cd backend
python -m venv --clear .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000

En Linux o macOS:
Bash
cd backend
python3 -m venv --clear .venv
touch app/__init__.py
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

2.2 Compilar el Cliente Java
En cualquier sistema operativo:

Bash
cd cliente-java
mvn clean package
Genera el ejecutable empaquetado en target/batalla-naval.jar.

2.3 Ejecución de Clientes (Terminales 2 y 3)
Terminal 2 (Jugador 1):

Bash
cd cliente-java
java -jar target/batalla-naval.jar
Terminal 3 (Jugador 2):

Bash
cd cliente-java
java -jar target/batalla-naval.jar
Nota: La URL base de la API se configura en cliente-java/config.properties si se cambia el host o puerto.

3. Pruebas Automatizadas
Backend (Python):

Windows:

PowerShell
cd backend
.\.venv\Scripts\activate
pytest -v

Linux / macOS:

Bash
cd backend
.venv/bin/python -m pytest -v
Cliente (Java):

Bash
cd cliente-java
mvn test

4. Swagger UI
Con la API en ejecución:

Swagger interactivo: http://127.0.0.1:8000/docs

Contrato OpenAPI JSON: http://127.0.0.1:8000/openapi.json

5. Pruebas con Postman
Abrir Postman e importar desde la carpeta docs/:

docs/postman_collection.json

docs/postman_environment.json

Seleccionar el entorno Local en el selector superior derecho.

Ejecutar las carpetas en orden secuencial (01, 02, 03, 04), ya que las primeras solicitudes generan y almacenan automáticamente los tokens y variables necesarias para el resto del flujo.