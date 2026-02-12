# Dokumentacja Projektu Zamki

## 1. Wymagane Instalacje

Do obsługi skryptów automatyzacji wymagany jest **Python 3**.
Skrypty korzystają ze standardowych bibliotek, więc nie ma potrzeby instalowania dodatkowych pakietów przez `pip`.

Upewnij się, że w głównym katalogu projektu znajduje się plik `secrets.json` z danymi dostępowymi do FTP (potrzebny do wdrażania strony).

Przykład `secrets.json`:
```json
{
    "ftp_host": "twoj.serwer.ftp",
    "ftp_user": "uzytkownik",
    "ftp_pass": "haslo",
    "remote_path": "/public_html"
}
```

## 2. Skrypty Automatyzacji

W katalogu `scripts/` znajdują się narzędzia ułatwiające zarządzanie stroną.

### A. Aktualizacja Bloga (Facebook)
Skrypt pobiera posty z Facebooka i aktualizuje plik `data/posts.json`.

**Użycie:**
```bash
python3 scripts/update_blog.py --url "LINK_DO_POSTA_NA_FB"
```
*Przykład:*
`python3 scripts/update_blog.py --url "https://www.facebook.com/zamkimojewyprawy/posts/123456789"`

### B. Wdrożenie Strony (Deploy)
Skrypt automatycznie wysyła pliki z folderu `public_html` na serwer FTP, zastępując ręczne korzystanie z FileZilla.

**Użycie:**
```bash
python3 scripts/deploy.py
```

**Opcje:**
- `--dry-run`: Pokazuje, które pliki zostałyby wysłane, bez faktycznego ich przesyłania.
  ```bash
  python3 scripts/deploy.py --dry-run
  ```

## 3. Uruchomienie Lokalne
Przeglądarki blokują wczytywanie plików JSON (jak `castles.json`) bezpośrednio z dysku (protokół `file://`). Aby przetestować stronę na swoim komputerze, musisz uruchomić prosty serwer lokalny.

1. Otwórz terminal w katalogu `public_html`:
   ```bash
   cd public_html
   ```
2. Uruchom serwer Pythona:
   ```bash
   python3 -m http.server
   ```
3. Otwórz w przeglądarce adres: [http://localhost:8000](http://localhost:8000)
