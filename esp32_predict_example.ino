#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// Replace with your network credentials
const char* ssid = "YOUR_SSID";
const char* password = "YOUR_PASSWORD";

const char* serverUrl = "http://your-render-app-url/predict"; // set to your deployed API

// Example: send a single reading
void send_reading(float air_ppm, float temperature, float humidity, float time_since_flush, int uses_since_flush, int ventilation_on, float usage_intensity, int status_code) {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(serverUrl);
  http.addHeader("Content-Type", "application/json");

  // Build JSON payload
  StaticJsonDocument<256> doc;
  JsonObject data = doc.createNestedObject("data");
  data["air_ppm"] = air_ppm;
  data["temperature"] = temperature;
  data["humidity"] = humidity;
  data["time_since_flush"] = time_since_flush;
  data["uses_since_flush"] = uses_since_flush;
  data["ventilation_on"] = ventilation_on;
  data["usage_intensity"] = usage_intensity;
  data["status_code"] = status_code;

  String body;
  serializeJson(doc, body);

  int httpResponseCode = http.POST(body);
  if (httpResponseCode > 0) {
    String resp = http.getString();
    Serial.println("Response:");
    Serial.println(resp);
  } else {
    Serial.print("Error on sending POST: ");
    Serial.println(httpResponseCode);
  }
  http.end();
}

void setup() {
  Serial.begin(115200);
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println(" connected");

  // Example call
  send_reading(1350.0, 25.0, 60.0, 12.0, 1, 0, 0.8, 0);
}

void loop() {
  // nothing
  delay(60000);
}
