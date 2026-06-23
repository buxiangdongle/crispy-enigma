#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>

const char* WIFI_SSID = "your-wifi-ssid";
const char* WIFI_PASSWORD = "your-wifi-password";
const char* MQTT_HOST = "192.168.1.10";
const int MQTT_PORT = 1883;
const char* DEVICE_ID = "esp32-01";

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

void connectWifi() {
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }
}

void connectMqtt() {
  mqttClient.setServer(MQTT_HOST, MQTT_PORT);
  while (!mqttClient.connected()) {
    mqttClient.connect(DEVICE_ID);
    delay(500);
  }
}

void setup() {
  Serial.begin(115200);
  connectWifi();
  connectMqtt();
}

void loop() {
  if (!mqttClient.connected()) {
    connectMqtt();
  }

  StaticJsonDocument<256> doc;
  doc["timestamp"] = "2026-06-23T08:30:00Z";
  doc["device_id"] = DEVICE_ID;
  doc["temperature_c"] = 32.5;
  doc["vibration_g"] = 0.4;
  doc["current_a"] = 1.2;
  doc["rpm"] = 0;
  doc["status"] = "normal";

  char payload[256];
  serializeJson(doc, payload);

  char topic[96];
  snprintf(topic, sizeof(topic), "factory/line-1/%s/telemetry", DEVICE_ID);
  mqttClient.publish(topic, payload);
  mqttClient.loop();
  delay(1000);
}
