
const int pinAPPS1 = 34; 
const int pinAPPS2 = 35; 

void setup() {
  Serial.begin(115200);
  pinMode(pinAPPS1, INPUT);
  pinMode(pinAPPS2, INPUT);
  Serial.println("--- Iniciando Calibracion RAW ---");
}

void loop() {
  // Leemos los valores crudos del hardware 
  int raw1 = analogRead(pinAPPS1);
  int raw2 = analogRead(pinAPPS2);

  Serial.print("S1_RAW: ");
  Serial.print(raw1);
  Serial.print("\t|\tS2_RAW: ");
  Serial.println(raw2);

  delay(200); // Pausa para leer cómodamente
}