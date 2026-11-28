STREAM CLIPS – WEBSITE MIT ONLINE-BACKEND

Was ist enthalten?
- index.html: deine Website mit Stream-Link-Eingabe
- server.py: Online-API, die Streams mit yt-dlp lädt
- requirements.txt: Python-Abhängigkeiten
- Dockerfile: fertiger Container inklusive FFmpeg

WICHTIG
Die App ist jetzt für ein gehostetes Backend vorbereitet. Sie läuft NICHT als reine statische HTML-Seite.
Du musst den gesamten Projektordner auf einen Server/Hosting-Anbieter deployen, der Docker unterstützt.
Nach dem Deployment werden Website und API unter derselben Domain bereitgestellt.
Auf deinem PC muss danach kein Helferprogramm laufen.

DEPLOYMENT
1. Lege ein neues Web-Service-/Docker-Projekt bei einem Anbieter an, der dauerhafte Dateispeicherung unterstützt.
2. Lade den Inhalt dieses Ordners in ein Git-Repository und verbinde das Repository mit dem Anbieter.
3. Wähle als Build-/Deployment-Methode Dockerfile.
4. Stelle sicher, dass der Dienst mindestens Port 8000 bereitstellt und ein dauerhaftes Volume für /app/data verwendet.
5. Öffne die vom Anbieter bereitgestellte HTTPS-Adresse.

LOKALER TEST (nur zur Entwicklung)
- Python 3.11 oder neuer und Docker/FFmpeg erforderlich.
- Im Projektordner: pip install -r requirements.txt
- FFmpeg muss installiert und im PATH verfügbar sein.
- Start: uvicorn server:app --reload
- Öffne http://127.0.0.1:8000

EINSCHRÄNKUNGEN / HINWEISE
- Derzeit sind öffentliche YouTube-, Twitch- und Kick-Links freigeschaltet.
- Private Streams, Login-geschützte Inhalte und Inhalte ohne Zugriffsberechtigung funktionieren nicht.
- Der Server benötigt ausreichend Speicherplatz, Bandbreite und CPU. Große VODs können viel Speicher belegen.
- Die Highlight-Erkennung ist weiterhin die vorhandene Lautstärke-basierte Analyse im Browser; sie ist noch keine KI-Szenen-/Inhaltserkennung.
- Das automatische Erstellen/Herunterladen der Clips läuft nach dem Laden im Browser. Der Tab muss dafür geöffnet bleiben.
- Bitte nur Streams verarbeiten, für die du die nötigen Rechte bzw. Erlaubnis hast.
- Für einen öffentlichen Betrieb braucht es zusätzliche Maßnahmen: Benutzerkonten/Rate-Limits, Job-Limits, automatische Dateilöschung, Monitoring und Kostenkontrolle.
