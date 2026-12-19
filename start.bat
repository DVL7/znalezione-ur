@echo off
cd /d "%~dp0"

if not exist .env (
    echo Brak pliku .env. Skopiuj .env.example jako .env i uzupelnij.
    goto :error
)

if not exist venv py -3 -m venv venv
call venv\Scripts\activate.bat || goto :error
python -m pip install -q -r backend\requirements.txt || goto :error

cd backend
alembic upgrade head || goto :error
flask --app wsgi seed || goto :error
echo Swagger: http://localhost:5001/api/docs/swagger
flask --app wsgi run --port 5001
exit /b

:error
pause
exit /b 1
