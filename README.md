# YVZTOOLS — REIMAGINED

## [Download the Windows installer](https://github.com/ItsYvesss/yvztoolsnet/releases/latest)

Open the release assets and download the `YVZTOOLS_*_x64-setup.exe` NSIS installer for the Reimagined version (v10.0 or newer). Run setup to install the desktop app.

## Features

- Modern glass interface and album themes
- Custom theme creator
- Gemini explanations for submitted questions and screenshots
- Keyboard shortcuts and release checker
- Separate Chrome profile launch in v10.1

## Legacy version

The original Python scanner is not yet integrated into Reimagined. Keep your existing v9.5 installation if you need legacy features. [All releases](https://github.com/ItsYvesss/yvztoolsnet/releases).

## Build

Install Node.js and Rust, run `npm install`, then `npm run tauri -- build`. The Windows release workflow prepares theme assets and application icons before building the NSIS installer.
