/*
 * ZONE ANCHOR - Multi-PDA (2 devices for demo)
 * Tracks: MARJANE_PDA_01 + A73
 */

#include <WiFi.h>
#include <esp_now.h>
#include <BLEDevice.h>
#include <BLEUtils.h>
#include <BLEScan.h>
#include <BLEAdvertisedDevice.h>

// ==================== CONFIGURATION ====================
#define ZONE_ID 1
#define MAX_PDAS 5

// HUB MAC: 44:1B:F6:8D:62:58
uint8_t hubMAC[] = {0x44, 0x1B, 0xF6, 0x8D, 0x62, 0x58};

// Look for these prefixes
const char* TARGET_PREFIXES[] = {
  "MARJANE_PDA",  // Matches MARJANE_PDA_01, MARJANE_PDA_02...
  "A73"           // Matches "A73 de Anas"
};
const int NUM_PREFIXES = 2;

const int SCAN_TIME = 3;

// ==================== DATA STRUCTURE ====================
typedef struct {
  uint8_t zoneId;
  uint8_t pdaCount;
  struct {
    char name[32];
    int8_t rssi;
    bool found;
  } pdas[MAX_PDAS];
} multi_anchor_data_t;

// ==================== TRACKING ====================
String trackedNames[MAX_PDAS];
int trackedRSSI[MAX_PDAS];
bool trackedFound[MAX_PDAS];

BLEScan* pBLEScan = nullptr;
bool espnow_ready = false;
esp_now_peer_info_t peerInfo;

// ==================== BLE CALLBACK ====================
class AnchorCallback : public BLEAdvertisedDeviceCallbacks {
  void onResult(BLEAdvertisedDevice advertisedDevice) {
    String name = advertisedDevice.haveName() ? advertisedDevice.getName().c_str() : "";
    int rssi = advertisedDevice.getRSSI();
    
    // Check if name matches any prefix
    for (int p = 0; p < NUM_PREFIXES; p++) {
      String prefix = String(TARGET_PREFIXES[p]);
      if (name.indexOf(prefix) >= 0) {
        // Add or update tracking
        for (int i = 0; i < MAX_PDAS; i++) {
          if (trackedNames[i] == "" || trackedNames[i] == name) {
            trackedNames[i] = name;
            trackedRSSI[i] = rssi;
            trackedFound[i] = true;
            break;
          }
        }
        break;
      }
    }
  }
};

// ==================== ESP-NOW SEND CALLBACK ====================
void onDataSent(const uint8_t *mac, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) {
    // OK
  } else {
    Serial.println("Send failed");
  }
}

// ==================== SETUP ====================
void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("\n=== ZONE ANCHOR (Multi-PDA) ===");
  
  // Init tracking
  for (int i = 0; i < MAX_PDAS; i++) {
    trackedNames[i] = "";
    trackedRSSI[i] = -100;
    trackedFound[i] = false;
  }
  
  // WiFi for ESP-NOW
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(100);
  
  // ESP-NOW
  if (esp_now_init() == ESP_OK) {
    esp_now_register_send_cb(onDataSent);
    
    memset(&peerInfo, 0, sizeof(peerInfo));
    memcpy(peerInfo.peer_addr, hubMAC, 6);
    peerInfo.channel = 0;
    peerInfo.encrypt = false;
    
    if (esp_now_is_peer_exist(hubMAC)) {
      esp_now_del_peer(hubMAC);
    }
    
    if (esp_now_add_peer(&peerInfo) == ESP_OK) {
      espnow_ready = true;
      Serial.println("Hub peer added");
    }
  }
  
  // BLE
  BLEDevice::init("ZoneAnchor");
  pBLEScan = BLEDevice::getScan();
  pBLEScan->setAdvertisedDeviceCallbacks(new AnchorCallback());
  pBLEScan->setActiveScan(true);
  pBLEScan->setInterval(100);
  pBLEScan->setWindow(99);
  
  Serial.println("Looking for:");
  for (int p = 0; p < NUM_PREFIXES; p++) {
    Serial.printf("  - %s*\n", TARGET_PREFIXES[p]);
  }
  Serial.println("Ready!\n");
}

// ==================== MAIN LOOP ====================
void loop() {
  // Reset tracking
  for (int i = 0; i < MAX_PDAS; i++) {
    trackedFound[i] = false;
    trackedRSSI[i] = -100;
  }
  
  // Scan
  Serial.print("Scanning... ");
  pBLEScan->start(SCAN_TIME, false);
  
  // Count found
  int foundCount = 0;
  for (int i = 0; i < MAX_PDAS; i++) {
    if (trackedFound[i]) {
      foundCount++;
    }
  }
  
  Serial.printf("%d PDAs found", foundCount);
  for (int i = 0; i < MAX_PDAS; i++) {
    if (trackedFound[i]) {
      Serial.printf(" | %s: %d dBm", trackedNames[i].c_str(), trackedRSSI[i]);
    }
  }
  Serial.println();
  
  // Send to Hub
  if (espnow_ready) {
    multi_anchor_data_t data;
    data.zoneId = ZONE_ID;
    data.pdaCount = foundCount;
    
    int idx = 0;
    for (int i = 0; i < MAX_PDAS && idx < MAX_PDAS; i++) {
      if (trackedFound[i]) {
        strncpy(data.pdas[idx].name, trackedNames[i].c_str(), 32);
        data.pdas[idx].rssi = trackedRSSI[i];
        data.pdas[idx].found = true;
        idx++;
      }
    }
    
    esp_now_send(hubMAC, (uint8_t*)&data, sizeof(data));
  }
  
  delay(1000);
}