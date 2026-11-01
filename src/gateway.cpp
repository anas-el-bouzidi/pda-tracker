/*
 * HUB CENTRAL - Multi-PDA Receiver
 * Receives multiple PDAs from anchors
 */

#include <WiFi.h>
#include <esp_now.h>

#define MAX_PDAS 5

typedef struct {
  uint8_t zoneId;
  uint8_t pdaCount;
  struct {
    char name[32];
    int8_t rssi;
    bool found;
  } pdas[MAX_PDAS];
} multi_anchor_data_t;

unsigned long lastReceiveTime = 0;
int packetCount = 0;

void onDataRecv(const uint8_t *mac, const uint8_t *incomingData, int len) {
  multi_anchor_data_t data;
  memcpy(&data, incomingData, sizeof(data));
  
  lastReceiveTime = millis();
  packetCount++;
  
  // Send JSON to PC
  Serial.print("{\"type\":\"multi_data\",");
  Serial.print("\"zone\":" + String(data.zoneId) + ",");
  Serial.print("\"count\":" + String(data.pdaCount) + ",");
  Serial.print("\"pdas\":[");
  
  for (int i = 0; i < data.pdaCount; i++) {
    if (i > 0) Serial.print(",");
    Serial.print("{\"name\":\"" + String(data.pdas[i].name) + "\",");
    Serial.print("\"rssi\":" + String(data.pdas[i].rssi) + "}");
  }
  
  Serial.println("]}");
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("=== MULTI-PDA HUB ===");
  
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  
  String myMAC = WiFi.macAddress();
  Serial.println("HUB MAC: " + myMAC);
  
  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onDataRecv);
    Serial.println("Ready for multi-PDA data");
  }
}

void loop() {
  delay(10);
}