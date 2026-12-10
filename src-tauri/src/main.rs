#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
#[tauri::command] fn start_chrome()->Result<(),String>{std::process::Command::new("cmd").args(["/C","start","","chrome"]).spawn().map(|_|()).map_err(|e|e.to_string())}
#[tauri::command] fn open_releases()->Result<(),String>{std::process::Command::new("cmd").args(["/C","start","","https://github.com/ItsYvesss/yvztoolsnet/releases"]).spawn().map(|_|()).map_err(|e|e.to_string())}
#[tauri::command] fn exit_app(app:tauri::AppHandle){app.exit(0);}
fn main(){tauri::Builder::default().invoke_handler(tauri::generate_handler![start_chrome,open_releases,exit_app]).run(tauri::generate_context!()).expect("startup failed");}