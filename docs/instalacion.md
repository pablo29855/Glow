# Instalar GLOW

Esta guía es para cualquier persona, sin conocimientos técnicos.

El instalador está en [Releases](https://github.com/pablo29855/Glow/releases).

---

## Requisitos previos

- Windows 10 u 11 de 64 bits.
- Unos 130 MB libres y una tarjeta gráfica con Direct3D 11 (cualquiera de los últimos diez años).
- No hace falta ser administrador ni instalar Python.

## Pasos

1. Descarga [GLOW-Setup.exe](https://github.com/pablo29855/Glow/releases/latest/download/GLOW-Setup.exe).
2. Haz doble clic en el archivo.
3. Si aparece **"Windows protegió su PC"** (SmartScreen), pulsa **Más información** y luego **Ejecutar de todas formas**. Sale porque el instalador no está firmado.
4. Sigue el asistente. Puedes marcar **Create a desktop shortcut** para tener un acceso directo en el escritorio.
5. Al final, deja marcado **Launch GLOW** y pulsa **Finish**.

GLOW se instala solo para tu usuario, en `%LOCALAPPDATA%\Programs\GLOW`.

## Cómo abrirlo

- Menú Inicio: busca **GLOW**.
- O el acceso directo del escritorio, si lo creaste.
- Con GLOW abierto, su icono queda en la bandeja, junto al reloj: un clic abre los ajustes; el menú permite apagar el efecto o salir.
- Para que arranque al iniciar sesión: activa **Iniciar con Windows** en la pestaña **Sistema**.

## Actualizar

Descarga el instalador nuevo y ejecútalo. Cierra GLOW, reemplaza la versión anterior y conserva tus ajustes y tus estilos. Al pasar de la versión 1 a la 2, se guarda además una copia de tus ajustes en `glow.json.bak`.

## Desinstalar

Configuración de Windows > Aplicaciones > **GLOW** > Desinstalar. El desinstalador cierra GLOW, quita el inicio con Windows y borra tus ajustes y perfiles.

## Problemas frecuentes

| Problema | Solución |
|---|---|
| No aparece "Ejecutar de todas formas" | Pulsa primero **Más información**. Si tu antivirus bloquea el archivo, revisa su cuarentena y permite `GLOW-Setup.exe`. |
| No reacciona a la música | Revisa que **Con la música** esté activado y que el audio salga por el altavoz predeterminado de Windows. |
| El brillo no aparece | Revisa que el interruptor **Efecto** (arriba a la derecha) esté encendido y prueba **Ver en mis pantallas** en la vista previa. |
| Algo falla sin aviso | GLOW anota los errores en `%LOCALAPPDATA%\GLOW\glow.log`. Adjunta ese archivo si abres un reporte. |
