// OmniVoice Desktop - Tauri Backend
//
// Manages the Python backend process lifecycle and provides
// IPC commands to the frontend.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::{Deserialize, Serialize};
use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::{Manager, State};

// ═══════════════════════════════════════════════════════
// State
// ═══════════════════════════════════════════════════════

struct AppState {
    backend_process: Mutex<Option<Child>>,
    backend_port: u16,
}

#[derive(Serialize, Deserialize)]
struct EngineInfo {
    running: bool,
    port: u16,
    pid: Option<u32>,
}

// ═══════════════════════════════════════════════════════
// Tauri Commands (IPC)
// ═══════════════════════════════════════════════════════

/// Start the Python backend server process.
#[tauri::command]
async fn start_backend(
    state: State<'_, AppState>,
    python_path: Option<String>,
    model_path: Option<String>,
) -> Result<EngineInfo, String> {
    let mut proc = state.backend_process.lock().map_err(|e| e.to_string())?;

    // Already running?
    if let Some(ref mut child) = *proc {
        match child.try_wait() {
            Ok(None) => {
                return Ok(EngineInfo {
                    running: true,
                    port: state.backend_port,
                    pid: Some(child.id()),
                });
            }
            _ => {
                // Process exited, clean up
                *proc = None;
            }
        }
    }

    let python = python_path.unwrap_or_else(|| "python".to_string());
    let port = state.backend_port;

    let mut cmd = Command::new(&python);
    cmd.args(["-m", "desktop.backend.server"])
        .args(["--host", "127.0.0.1"])
        .args(["--port", &port.to_string()]);

    if let Some(ref model) = model_path {
        cmd.args(["--model", model]);
    }

    let child = cmd.spawn().map_err(|e| {
        format!(
            "Failed to start Python backend with '{}': {}. \
             Make sure Python is installed and OmniVoice is accessible.",
            python, e
        )
    })?;

    let pid = child.id();
    *proc = Some(child);

    Ok(EngineInfo {
        running: true,
        port,
        pid: Some(pid),
    })
}

/// Stop the Python backend server process.
#[tauri::command]
async fn stop_backend(state: State<'_, AppState>) -> Result<(), String> {
    let mut proc = state.backend_process.lock().map_err(|e| e.to_string())?;
    if let Some(mut child) = proc.take() {
        let _ = child.kill();
        let _ = child.wait();
    }
    Ok(())
}

/// Get backend status.
#[tauri::command]
async fn get_backend_info(state: State<'_, AppState>) -> Result<EngineInfo, String> {
    let mut proc = state.backend_process.lock().map_err(|e| e.to_string())?;

    if let Some(ref mut child) = *proc {
        match child.try_wait() {
            Ok(None) => {
                return Ok(EngineInfo {
                    running: true,
                    port: state.backend_port,
                    pid: Some(child.id()),
                });
            }
            _ => {
                *proc = None;
            }
        }
    }

    Ok(EngineInfo {
        running: false,
        port: state.backend_port,
        pid: None,
    })
}

/// Check if the backend is healthy by pinging the health endpoint.
#[tauri::command]
async fn check_backend_health(state: State<'_, AppState>) -> Result<bool, String> {
    let url = format!("http://127.0.0.1:{}/api/v1/system/health", state.backend_port);
    match reqwest::get(&url).await {
        Ok(resp) => Ok(resp.status().is_success()),
        Err(_) => Ok(false),
    }
}

// ═══════════════════════════════════════════════════════
// Main
// ═══════════════════════════════════════════════════════

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(AppState {
            backend_process: Mutex::new(None),
            backend_port: 9721,
        })
        .invoke_handler(tauri::generate_handler![
            start_backend,
            stop_backend,
            get_backend_info,
            check_backend_health,
        ])
        .on_window_event(|window, event| {
            // Stop backend when window is closed
            if let tauri::WindowEvent::Destroyed = event {
                let state = window.state::<AppState>();
                if let Ok(mut proc) = state.backend_process.lock() {
                    if let Some(mut child) = proc.take() {
                        let _ = child.kill();
                        let _ = child.wait();
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
