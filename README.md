# System Biblioteczny UsedGoodsLibrary

Aplikacja webowa do zarządzania biblioteką, napisana w Pythonie z użyciem frameworka Flask.

## Funkcjonalności

- Zarządzanie książkami (dodawanie, przeglądanie)
- Przeglądanie profili innych członków
- Wypożyczanie i zwracanie książek
- Śledzenie statystyk biblioteki

## Wymagania

- Python 3.9+
- SQLite

## Instalacja i uruchomienie

1. Sklonuj repozytorium:
```bash
git clone https://github.com/kiniaawi/Flask_Biblioteka.git
cd library_app
```
Uruchomienie:
```bash
python -m venv venv 
venv\Scripts\activate 
pip install -r requirements.txt
python app.py 
```

## Docker 
Zbuduj i uruchom kontener
```bash 
docker-compose build --no-cache
docker-compose up
```

Aby zatrzymać
```bash
docker-compose down
```

## Dostęp do aplikacji 
http://localhost:5000