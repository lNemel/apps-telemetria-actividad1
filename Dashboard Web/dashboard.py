# Importación de las librerías necesarias para la comunicación serial, servidor web y manejo asíncrono.
import serial
import json
import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import uvicorn
# Inicialización de la aplicación FastAPI.
app = FastAPI()

# CONFIGURACIÓN DEL PUERTO DE ESP32
PUERTO_ESP32 = 'COM3'  # Puerto físico de comunicación
# Intento de conexión con el ESP32 y verificación del enlace serial
try:
    puerto = serial.Serial(PUERTO_ESP32, 115200, timeout=1)
    print(f"\n[ÉXITO] HUD de Telemetría Avanzada enlazado en {PUERTO_ESP32}\n")
except Exception as e:
    print(f"\n[ERROR] No se pudo conectar a {PUERTO_ESP32}.\n")
    puerto = None
# Definición del código HTML, CSS y JavaScript que conforma el Dashboard de Telemetría.
html_dashboard = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>UNAM Motorsports | Telemetría Completa</title>
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg-color: #050505;
            --panel-bg: rgba(15, 15, 15, 0.85);
            --amarillo-moto: #ccff00; 
            --amarillo-trans: rgba(204, 255, 0, 0.2);
            --blanco: #ffffff;
            --rojo-ciber: #ff003c; 
            --rojo-trans: rgba(255, 0, 60, 0.2);
            --gris-llanta: #111111;
            --amarillo-oscuro: #333f00;
        }

        body { 
            font-family: 'Orbitron', sans-serif; 
            background-color: var(--bg-color);
            background-image: 
                radial-gradient(circle at center, transparent 0%, #000000 100%),
                linear-gradient(rgba(204, 255, 0, 0.01) 1px, transparent 1px),
                linear-gradient(90deg, rgba(204, 255, 0, 0.01) 1px, transparent 1px);
            background-size: 100% 100%, 40px 40px, 40px 40px;
            color: var(--blanco); 
            text-align: center; 
            margin: 0; 
            padding: 15px; 
            min-height: 100vh;
        }

        /* Scanlines */
        body::after {
            content: ""; position: fixed; top: 0; left: 0; width: 100vw; height: 100vh;
            background: repeating-linear-gradient(0deg, rgba(0,0,0,0.1), rgba(0,0,0,0.1) 1px, transparent 1px, transparent 2px);
            pointer-events: none; z-index: 9999;
        }

        .header-title {
            margin-top: 5px;
            font-weight: 900;
            font-size: 2em;
            color: var(--blanco);
            letter-spacing: 5px;
        }

        .diff-text { 
            font-size: 1.1em; 
            margin-top: 5px;
            margin-bottom: 20px; 
            color: var(--amarillo-moto); 
            letter-spacing: 2px;
            text-shadow: 0 0 5px var(--amarillo-moto);
        }

        /* --- ESCENARIO DEL AUTO --- */
        .telemetry-stage {
            position: relative;
            width: 900px;
            height: 310px;
            margin: 0 auto;
            border-bottom: 2px dashed #222;
        }

        .chassis-svg-container {
            position: absolute;
            bottom: 42px;
            left: 25px;
            width: 850px;
            height: 200px;
            z-index: 1;
        }

        .wheel-wrapper {
            position: absolute;
            z-index: 2;
            display: flex;
            flex-direction: column;
            align-items: center;
        }

        .wheel-wrapper.rear { left: 45px; bottom: -25px; }
        .wheel-wrapper.front { right: 85px; bottom: -25px; }

        .wheel-label {
            background: rgba(5, 5, 5, 0.9);
            padding: 4px 12px;
            border: 1px solid var(--amarillo-moto);
            font-size: 0.75em;
            letter-spacing: 2px;
            color: var(--blanco);
            margin-bottom: 8px;
            font-weight: bold;
        }

        .gauge-container {
            position: relative;
            width: 150px;
            height: 150px;
            border-radius: 50%;
            border: 14px solid #0d0d0d;
            box-shadow: 0 10px 25px rgba(0,0,0,0.9);
            background: #151515;
        }

        .gauge {
            width: 100%;
            height: 100%;
            border-radius: 50%;
            background: conic-gradient(var(--amarillo-moto) 0%, var(--gris-llanta) 0%);
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .gauge::before {
            content: ""; position: absolute; width: 110px; height: 110px;
            background-color: var(--bg-color); border-radius: 50%; border: 2px dashed #252525;
            animation: spin 12s linear infinite;
        }

        @keyframes spin { 100% { transform: rotate(360deg); } }

        .valor { position: relative; font-size: 2em; font-weight: 900; z-index: 10; color: var(--blanco); }

        /* --- CONTENEDOR DE LA GRÁFICA temporal --- */
        .chart-wrapper {
            width: 900px;
            height: 200px;
            margin: 25px auto 0 auto;
            background: var(--panel-bg);
            border: 1px solid var(--amarillo-oscuro);
            padding: 15px;
            box-sizing: border-box;
            clip-path: polygon(0 0, 97% 0, 100% 30px, 100% 100%, 3% 100%, 0 85%);
            filter: drop-shadow(0 0 15px rgba(204, 255, 0, 0.02));
            transition: border-color 0.2s;
        }

        #alerta-critica { 
            display: none; background: var(--rojo-ciber); color: var(--blanco); padding: 12px; 
            font-size: 1.6em; font-weight: 900; margin-top: 25px; letter-spacing: 4px;
            box-shadow: 0 0 30px var(--rojo-ciber); animation: latido 0.4s infinite; 
        }

        @keyframes latido { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.01); } }
    </style>
</head>
<body>

    <div class="header-title">MOTOR SPORTS UNAM // TELEMETRÍA CRÍTICA</div>
    <div class="diff-text" id="diferencia">/// ASIMETRÍA DEL SISTEMA: 0.0% ///</div>
    
    <div class="telemetry-stage">
        <div class="chassis-svg-container">
            <svg viewBox="0 0 850 200" width="850" height="200" style="filter: drop-shadow(0 0 8px rgba(204, 255, 0, 0.2));" id="car-svg">
                <path id="car-path" d="M 40 160 L 40 30 L 100 32 L 90 70 L 200 70 L 245 20 L 305 20 L 335 85 L 440 85 L 730 145 L 775 148 L 775 170 L 825 170 L 825 152 L 835 152 L 835 178 L 730 178 L 710 168 L 140 168 L 90 145 Z" fill="rgba(20, 20, 20, 0.7)" stroke="#ccff00" stroke-width="2.5" />
                <path id="car-lines" d="M 335 95 L 440 95 L 560 132 M 345 85 C 345 55, 390 55, 395 85" fill="none" stroke="#ccff00" stroke-width="1.5" opacity="0.4" />
                <text x="210" y="130" fill="rgba(255,255,255,0.08)" font-family="'Orbitron', sans-serif" font-weight="900" font-size="24" letter-spacing="6">UNAM</text>
                <text x="325" y="130" fill="#ccff00" id="car-text" font-family="'Orbitron', sans-serif" font-weight="900" font-size="13" letter-spacing="4" opacity="0.6">MOTORSPORTS</text>
            </svg>
        </div>

        <div class="wheel-wrapper rear">
            <div class="wheel-label">CH-1 [PRINCIPAL]</div>
            <div class="gauge-container" id="shadow1">
                <div class="gauge" id="gauge1"><div class="valor" id="val1">0%</div></div>
            </div>
        </div>

        <div class="wheel-wrapper front">
            <div class="wheel-label">CH-2 [REDUNDANTE]</div>
            <div class="gauge-container" id="shadow2">
                <div class="gauge" id="gauge2"><div class="valor" id="val2">0%</div></div>
            </div>
        </div>
    </div>

    <div class="chart-wrapper" id="chart-panel">
        <canvas id="telemetryChart"></canvas>
    </div>

    <div id="alerta-critica">ERROR CRÍTICO: ENCLAVAMIENTO DE IGNICIÓN (T.4.2)</div>

    <script>
        // --- CONFIGURACIÓN DE CHART.JS ---
        const ctx = document.getElementById('telemetryChart').getContext('2d');
        const maxMuestras = 40; 
        
        const datosGrafica = {
            labels: Array(maxMuestras).fill(''),
            datasets: [
                {
                    label: 'CH-1 Principal',
                    data: Array(maxMuestras).fill(0),
                    borderColor: '#ccff00',
                    borderWidth: 2.5,
                    pointRadius: 0,
                    tension: 0.2, 
                    fill: false
                },
                {
                    label: 'CH-2 Redundante',
                    data: Array(maxMuestras).fill(0),
                    borderColor: '#ffffff',
                    borderWidth: 1.5,
                    borderDash: [5, 5], 
                    pointRadius: 0,
                    tension: 0.2,
                    fill: false
                }
            ]
        };

        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            animation: false, 
            plugins: {
                legend: {
                    labels: { color: '#fff', font: { family: 'Orbitron', size: 10 } }
                }
            }, // 
            scales: {
                x: { display: false }, 
                y: {
                    min: 0, max: 100,
                    grid: { color: '#222' },
                    ticks: { color: '#888', font: { family: 'Orbitron', size: 10 }, stepSize: 25 }
                }
            }
        };

        const telemetryChart = new Chart(ctx, { type: 'line', data: datosGrafica, options: chartOptions });

        // --- MANEJO DE WEBSOCKETS ---
        var ws = new WebSocket("ws://127.0.0.1:8001/ws");
        
        ws.onmessage = function(event) {
            try {
                var data = JSON.parse(event.data);
                
                document.getElementById('val1').innerText = data.c1 + '%';
                document.getElementById('val2').innerText = data.c2 + '%';
                document.getElementById('diferencia').innerText = '/// ASIMETRÍA DEL SISTEMA: ' + data.dif + '% ///';

                var colorActivo = '#ccff00'; 
                var colorFondo = '#111111';  
                var colorGlow = 'rgba(204, 255, 0, 0.4)';
                
                if (data.estado !== 'OK') {
                    colorActivo = '#ff003c'; 
                    colorGlow = 'rgba(255, 0, 60, 0.6)';
                    document.getElementById('alerta-critica').style.display = 'block';
                    document.getElementById('chart-panel').style.borderColor = '#ff003c';
                    
                    document.body.style.backgroundImage = 'radial-gradient(circle at center, transparent 0%, #1a0000 100%), linear-gradient(rgba(255, 0, 60, 0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 0, 60, 0.05) 1px, transparent 1px)';
                    document.getElementById('diferencia').style.color = '#ff003c';
                    document.getElementById('diferencia').style.textShadow = '0 0 10px #ff003c';
                    
                    document.getElementById('car-path').style.stroke = '#ff003c';
                    document.getElementById('car-path').style.fill = 'rgba(40, 0, 10, 0.8)';
                    document.getElementById('car-lines').style.stroke = '#ff003c';
                    document.getElementById('car-text').style.fill = '#ff003c';
                    document.getElementById('car-svg').style.filter = 'drop-shadow(0 0 12px rgba(255, 0, 60, 0.4))';

                    telemetryChart.data.datasets[0].borderColor = '#ff003c';
                } else {
                    document.getElementById('alerta-critica').style.display = 'none';
                    document.getElementById('chart-panel').style.borderColor = '#333f00';
                    
                    document.body.style.backgroundImage = 'radial-gradient(circle at center, transparent 0%, #000000 100%), linear-gradient(rgba(204, 255, 0, 0.02) 1px, transparent 1px), linear-gradient(90deg, rgba(204, 255, 0, 0.02) 1px, transparent 1px)';
                    document.getElementById('diferencia').style.color = '#ccff00';
                    document.getElementById('diferencia').style.textShadow = '0 0 5px #ccff00';
                    
                    document.getElementById('car-path').style.stroke = '#ccff00';
                    document.getElementById('car-path').style.fill = 'rgba(20, 20, 20, 0.7)';
                    document.getElementById('car-lines').style.stroke = '#ccff00';
                    document.getElementById('car-text').style.fill = '#ccff00';
                    document.getElementById('car-svg').style.filter = 'drop-shadow(0 0 8px rgba(204, 255, 0, 0.2))';

                    telemetryChart.data.datasets[0].borderColor = '#ccff00';
                }

                document.getElementById('gauge1').style.background = `conic-gradient(${colorActivo} ${data.c1}%, ${colorFondo} ${data.c1}%)`;
                document.getElementById('gauge2').style.background = `conic-gradient(${colorActivo} ${data.c2}%, ${colorFondo} ${data.c2}%)`;
                
                document.getElementById('shadow1').style.boxShadow = `0 10px 25px rgba(0,0,0,0.9), 0 0 20px ${colorGlow}`;
                document.getElementById('shadow2').style.boxShadow = `0 10px 25px rgba(0,0,0,0.9), 0 0 20px ${colorGlow}`;

                // Empujar nuevos datos a la gráfica
                telemetryChart.data.datasets[0].data.push(data.c1);
                telemetryChart.data.datasets[1].data.push(data.c2);
                
                // Remover los más antiguos
                telemetryChart.data.datasets[0].data.shift();
                telemetryChart.data.datasets[1].data.shift();
                
                telemetryChart.update('none');

            } catch(e) {}
        };
    </script>
</body>
</html>
"""
# Ruta principal que entrega el Dashboard al navegador.
@app.get("/")
async def get_dashboard():
    return HTMLResponse(html_dashboard)
# WebSocket encargado de transmitir continuamente la información proveniente del ESP32.
@app.websocket("/ws")
async def websocket_telemetria(websocket: WebSocket):
    await websocket.accept()
# Lectura y validación de los datos recibidos por el puerto serial
    while True:
        if puerto and puerto.in_waiting > 0:
            try:
                linea = puerto.readline().decode('utf-8').strip()
                if linea.startswith("{") and linea.endswith("}"):
                    await websocket.send_text(linea)
            except:
                pass
        await asyncio.sleep(0.01)
# Punto de entrada de la aplicación y puesta en marcha del servidor Uvicorn.
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)