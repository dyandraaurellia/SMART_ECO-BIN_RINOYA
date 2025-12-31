#define TRIG_PIN 14
#define ECHO_PIN 27
#define GAS_PIN 33
#define LED_PIN 23
#define BUZZER_PIN 32

long duration;
float distance;
int gasValue;
unsigned long lastSendTime = 0;

void setup() {
  Serial.begin(115200);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(GAS_PIN, INPUT);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
}

// Fungsi Sirine Pendek (Agar tidak memblokir sistem terlalu lama)
void bunyiSirine() {
  tone(BUZZER_PIN, 1000); // Nada tinggi
  delay(100);
  tone(BUZZER_PIN, 800);  // Nada rendah
  delay(100);
  noTone(BUZZER_PIN);     // Matikan setelah sirine
}

void loop() {
  // --- 1. BACA SENSOR & KIRIM DATA (Setiap 200ms) ---
  if (millis() - lastSendTime > 200) {
    digitalWrite(TRIG_PIN, LOW); 
    delayMicroseconds(2);
    digitalWrite(TRIG_PIN, HIGH); 
    delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);
    
    duration = pulseIn(ECHO_PIN, HIGH);
    distance = duration * 0.034 / 2;
    gasValue = analogRead(GAS_PIN);
    
    // Kirim data ke Python: "jarak,gas"
    Serial.print(distance);
    Serial.print(",");
    Serial.println(gasValue);
    
    lastSendTime = millis();
  }
  
  // --- 2. TERIMA PERINTAH DARI PYTHON ---
  if (Serial.available() > 0) {
    char command = Serial.read();
    
    // KASUS 0: NORMAL (Semua Mati)
    if (command == '0') {
      digitalWrite(LED_PIN, LOW);  // LED Mati
      noTone(BUZZER_PIN);          // Buzzer Mati
    }
    
    // KASUS 1: BAU BUSUK (Buzzer Sirine - dari prediksi AI)
    else if (command == '1') {
      digitalWrite(LED_PIN, LOW);  // LED Mati
      bunyiSirine();               // Buzzer Sirine
    }
    
    // KASUS 2: JARAK 0-4 CM (LED Nyala)
    else if (command == '2') {
      digitalWrite(LED_PIN, HIGH); // LED Nyala
      noTone(BUZZER_PIN);          // Buzzer Mati
    }
    
    // KASUS 3: GAS ≥ 2500 PPM (Buzzer Sirine Darurat)
    else if (command == '3') {
      bunyiSirine();               // Buzzer Sirine (prioritas gas tinggi)
    }

    // KASUS 4: PENUH DAN BAU (LED + Buzzer bersamaan)
    else if (command == '4') {
      digitalWrite(LED_PIN, HIGH); // LED Nyala
      bunyiSirine();               // Buzzer Sirine
}

  }
}