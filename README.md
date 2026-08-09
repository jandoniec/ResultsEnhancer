# Results Enhancer Studio

Results Enhancer Studio to narzędzie do zamiany wyników regat z **Systemu Obsługi Regat (SOR)** na estetyczne grafiki PNG gotowe do publikacji.

Program korzysta z Pythona do odczytu danych oraz HTML/CSS do generowania layoutów. Obsługuje opakowanie m.in. wyniki pojedynczych wyścigów, klasyfikację generalną, różne szablony, logo regat, partnerów i kilka formatów eksportu.

## Screenshots

![Funkcjonalność aplikacji](jakdziala.png)
![Przykładowe wyniki z serii wyścigów szablon: Basic](wyniki-3.png)
![Przykładowe wyniki z serii wyścigów szablon: Minimalistyczny](wyniki-10.png)
![Przykładowe wyniki z wyścigu szablon: Minimalistyczny](wyniki-9.png)



## Instalacja

### macOS / Linux

```bash
cd resultsenhancer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python app.py
```

### Windows

```bash
cd resultsenhancer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
python app.py
```

Po uruchomieniu aplikacja będzie dostępna zwykle pod:

```text
http://127.0.0.1:5000
```

## Użytkowanie

1. Wczytaj plik HTML z wynikami SOR.
2. Wybierz typ wyników lub pozostaw tryb `Auto`.
3. Wybierz szablon.
4. Ustaw format i kolor przewodni.
5. Opcjonalnie dodaj logo regat i logotypy partnerów.
6. Sprawdź podgląd.
7. Wyeksportuj PNG.

## System Obsługi Regat

Projekt działa dzięki strukturze danych generowanej przez **System Obsługi Regat**.

Szczególne podziękowania należą się autorowi SOR za stworzenie i rozwijanie narzędzia usprawniającego w stopniu znacznym sędziowską obsługę regat. 

Results Enhancer Studio jest niezależnym narzędziem do graficznego opracowania wyników SOR i nie zastępuje samego Systemu Obsługi Regat.

## Autor

**Jan Doniec**

Projekt i wykonanie: Jan Doniec # ResultsEnhancer
