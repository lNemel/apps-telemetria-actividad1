const int pinCanal1 = 34; 
const int pinCanal2 = 35; 

// Calibración Física (Reposo a 0.5V y topes máximos)
const int S1_MIN = 620;   
const int S1_MAX = 3350;  
const int S2_MIN = 620;   
const int S2_MAX = 2750;  
const int RUIDO_MAXIMO = 150; 

unsigned long tiempoInicioFalla = 0;
bool fallaActiva = false;
bool motorEncendido = true;

void setup() {
  Serial.begin(115200);
  pinMode(pinCanal1, INPUT);
  pinMode(pinCanal2, INPUT);
  delay(3000); // 3 segundos de gracia para estabilizar perillas
}

void loop() {
  int lectura1 = leerSensorSeguro(pinCanal1);
  int lectura2 = leerSensorSeguro(pinCanal2);

  long porcentaje1 = map(lectura1, S1_MIN, S1_MAX, 0, 100);
  long porcentaje2 = map(lectura2, S2_MIN, S2_MAX, 0, 100);

  porcentaje1 = constrain(porcentaje1, 0, 100);
  porcentaje2 = constrain(porcentaje2, 0, 100);

  float diferencia = abs(porcentaje1 - porcentaje2);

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

  // Enviar JSON puro
  Serial.print("{\"c1\":"); Serial.print(porcentaje1);
  Serial.print(",\"c2\":"); Serial.print(porcentaje2);
  Serial.print(",\"dif\":"); Serial.print(diferencia, 1);
  Serial.print(",\"estado\":\""); 
  if (motorEncendido) {
    Serial.print("OK");
  } else {
    Serial.print("ERROR");
  }
  Serial.println("\"}");

  delay(50); 
}

int leerSensorSeguro(int pin) {
  int maxVal = 0;
  int minVal = 4095;
  long suma = 0;
  for(int i = 0; i < 15; i++) {
    int lectura = analogRead(pin);
    if(lectura > maxVal) maxVal = lectura;
    if(lectura < minVal) minVal = lectura;
    suma += lectura;
    delay(1); 
  }
  if((maxVal - minVal) > RUIDO_MAXIMO) return -1; 
  return suma / 15; 
}