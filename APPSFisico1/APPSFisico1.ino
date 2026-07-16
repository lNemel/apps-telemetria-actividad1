const int pinCanal1 = 34; 
const int pinCanal2 = 35; 

// --- CALIBRACIÓN FÍSICA (ZONAS MUERTAS) ---
const int S1_MIN = 620;   
const int S1_MAX = 3350;  

const int S2_MIN = 620;   
const int S2_MAX = 2750;  

// Tolerancia máxima de ruido antes de considerarlo "Pin Flotante" (Estática)
const int RUIDO_MAXIMO = 150; 

unsigned long tiempoInicioFalla = 0;
bool fallaActiva = false;
bool motorEncendido = true;

void setup() {
  Serial.begin(115200);
  pinMode(pinCanal1, INPUT);
  pinMode(pinCanal2, INPUT);
  
  Serial.println("--- Sistema APPS Iniciado ---");
  Serial.println("Tienes 3 segundos para estabilizar el pedal...");
  delay(3000); 
  Serial.println("¡Seguridad T.4.2 y Antirruido ACTIVADOS!");
}

void loop() {
  // 1. Lectura con Filtro de Detección de Desconexión
  int lectura1 = leerSensorSeguro(pinCanal1);
  int lectura2 = leerSensorSeguro(pinCanal2);

  // 2. Interpolación Lineal a Porcentajes
  long porcentaje1 = map(lectura1, S1_MIN, S1_MAX, 0, 100);
  long porcentaje2 = map(lectura2, S2_MIN, S2_MAX, 0, 100);

  // 3. Aplicación de topes 
  porcentaje1 = constrain(porcentaje1, 0, 100);
  porcentaje2 = constrain(porcentaje2, 0, 100);

  // 4. Lógica de Seguridad Integral
  float diferencia = abs(porcentaje1 - porcentaje2);

  // El motor se apaga si: 
  // A) La diferencia T.4.2 es mayor al 10%
  // B) La función antirruido devolvió -1 (Cable desconectado/Pin flotando)
  // C) El valor cae muy por debajo del reposo de 0.5V (Cable en corto a masa)
  if (diferencia > 10.0 || lectura1 == -1 || lectura2 == -1 || lectura1 < 500 || lectura2 < 500) {
    if (!fallaActiva) {
      tiempoInicioFalla = millis();
      fallaActiva = true;
    }
    if (millis() - tiempoInicioFalla >= 100) {
      motorEncendido = false; 
    }
  } else {
    fallaActiva = false;
    tiempoInicioFalla = 0;
  }

  // 5. Telemetría de consola esto es lo que vemos en la consola al mover las perillas
  Serial.print("C1: "); Serial.print(porcentaje1); Serial.print("% | C2: ");
  Serial.print(porcentaje2); Serial.print("% | Dif: ");
  Serial.print(diferencia, 1); Serial.print("% | ESTADO: ");
  
  if (motorEncendido) {
    Serial.println("OK");
  } else {
    Serial.println("ALERTA (APAGADO)");
  }

  delay(50); 
}

// 
// --FUNCIÓN PARA DETECTAR CABLE ROTO POR RUIDO--
// 
int leerSensorSeguro(int pin) {
  int maxVal = 0;
  int minVal = 4095;
  long suma = 0;
  
  // Tomamos 15 muestras súper rápidas
  for(int i = 0; i < 15; i++) {
    int lectura = analogRead(pin);
    if(lectura > maxVal) maxVal = lectura;
    if(lectura < minVal) minVal = lectura;
    suma += lectura;
    delay(1); 
  }
  
  // Si los saltos de voltaje superan el ruido normal, es un pin flotante
  if((maxVal - minVal) > RUIDO_MAXIMO) {
    return -1; // Código de error: Desconectado
  }
  
  // Si está estable, regresamos el promedio suavizado
  return suma / 15; 
}