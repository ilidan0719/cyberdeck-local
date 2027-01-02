# CyberDeck // Stream Deck Local (Windows + Android / iOS)

Convierte tu celular o tablet en un **Stream Deck Cyberpunk / Neón** con cuadrícula **4×2** para controlar tu PC con **Windows** por Wi-Fi local.

## ¿Qué incluye?

- **Estilo visual Cyberpunk / Neón** en PC y celular (negro profundo `#06070D`, cian `#00F0FF`, fucsia `#FF2BD6`, violeta `#A855F7` y verde ácido `#39FF14`).
- **5 páginas listas (4×2 = 8 botones por página)**:
  1. **Discord:** Mute Mic, Ensordecer, **Push-to-Talk real (mantener presionado)**, Cambiar Canal (`Ctrl+K`), Canal Anterior/Siguiente (`Alt+←`/`→`), Overlay y Macro GG.
  2. **Sistema:** **Monitor CPU en vivo**, **Monitor RAM en vivo**, Administrador de Tareas, Captura (`Win+Shift+S`), Escritorio (`Win+D`), Cambiar App (`Alt+Tab`), **Bloquear PC** y **Suspender PC**.
  3. **Soundboard:** 7 efectos WAV integrados listos para probar (`airhorn.wav`, `laser.wav`, `powerup.wav`, `fail.wav`, `alert.wav`, `glitch.wav`, `notify.wav`) + **Detener Todo**. Puedes subir tus propios `.mp3`, `.wav` u `.ogg` desde el panel PC!
  4. **Audio:** Play/Pausa, Anterior, Siguiente, Detener, Silenciar PC, Vol -10%, Vol +10%, Vol 50% y **barra de volumen maestro en tiempo real**.
  5. **OBS Studio:** Escenas, En Vivo, Grabar, Mute Mic/Audio PC con indicadores **LIVE / REC** en vivo.
- **Servidor Windows (`server/`)** con FastAPI + WebSockets + QR de emparejamiento + PIN de 6 dígitos + `psutil` + `pygame` + `pycaw` + `obsws-python`.
- **App móvil nativa Android / iOS (`mobile/`)** con React Native + Expo (TypeScript): escáner QR, vibración háptica, pantalla siempre encendida, Push-to-Talk por mantener presionado, telemetría CPU/RAM y editor integrado.

---

## 1. Instalar en Windows (App nativa, SIN Python y SIN navegador)

1. Ve a la sección **[Releases](https://github.com/ilidan0719/cyberdeck-local/releases/latest)** en GitHub.
2. Descarga **`CyberDeck-Local-Setup.exe`** (instalador clásico *Siguiente → Siguiente → Instalar*, con icono de escritorio, regla opcional de Firewall para el puerto `8765`, inicio con Windows y desinstalador).
   - También hay **`CyberDeck-Local-Portable-win64.zip`** si prefieres no instalar nada.
3. Abre **CyberDeck Local** — se abre en su **propia ventana de escritorio** (WebView2, sin consola y sin navegador) con ícono en la bandeja del sistema, **código QR**, monitor CPU/RAM, Soundboard y editor visual.
   - Tu configuración (`config.json`), registro (`cyberdeck.log`) y audios del Soundboard se guardan en `%LOCALAPPDATA%\CyberDeckLocal`.

## 1b. Instalar la App Móvil Android (SIN Expo Go)

1. En tu celular Android, descarga **`CyberDeck-Local-Android.apk`** desde **[Releases](https://github.com/ilidan0719/cyberdeck-local/releases/latest)**.
2. Ábrelo e instálalo (si Android lo pide, autoriza *"Instalar apps desconocidas"* para tu navegador).
3. Con la PC y el celular en la misma red Wi-Fi, abre **CyberDeck Local** en el celular, toca **ESCANEAR CÓDIGO QR** y apunta al QR de la ventana de tu PC.

> **iOS:** Apple exige firma de desarrollador para instalar `.ipa` independientes fuera de App Store/TestFlight, pero la app iOS sigue lista en `mobile/` para correr con Expo Go o compilarse vía EAS Build.
> **Modo desarrollador (opcional con Python):** instala Python 3.10–3.12 (marcando *"Add Python to PATH"*) y abre `start_windows.bat`.

---

## 2. Configurar atajos globales en Discord

En Discord ve a **Ajustes de usuario → Atajos de teclado** y agrega los mismos atajos configurados en el deck (o cámbialos en el editor visual del panel PC):

| Acción | Atajo por defecto |
| --- | --- |
| Silenciar (Toggle Mute) | `Ctrl + Shift + M` |
| Ensordecer (Toggle Deafen) | `Ctrl + Shift + D` |
| Pulsar para hablar (PTT) | `Ctrl + Shift + P` |

---

## 3. Soundboard (MP3 / WAV / OGG)

- Al iniciar el servidor se crea la carpeta `server/sounds/` con **7 efectos de prueba** ya generados.
- Desde el panel web de tu PC (`http://localhost:8765` → sección **Soundboard**), puedes **subir tus propios archivos `.mp3`, `.wav` o `.ogg`**, probarlos o eliminarlos.
- También puedes copiar archivos directamente dentro de `server/sounds/`.

---

## 4. Configurar OBS Studio (opcional)

1. Abre **OBS Studio 28+**.
2. Ve a **Herramientas → Ajustes del servidor WebSocket**.
3. Marca **Habilitar servidor WebSocket** (puerto `4455`).
4. Si usas contraseña, ingrésala en el panel PC → **OBS Studio** y pulsa **Guardar y conectar**.

---

## 5. Ejecutar la app móvil en Android o iOS

1. Instala **Expo Go** en tu celular (Google Play / App Store).
2. En una terminal dentro de `mobile/`:
   ```bash
   npm install
   npx expo start
   ```
3. Conecta tu celular y tu PC a la **misma red Wi-Fi**.
4. Abre el proyecto en **Expo Go** y toca **ESCANEAR CÓDIGO QR** apuntando al panel `http://localhost:8765`.
5. Gira el celular en horizontal para usar el modo **4×2 exacto**.

> Para generar APK/IPA instalable puedes usar [EAS Build](https://docs.expo.dev/build/introduction/).
